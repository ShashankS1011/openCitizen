"""AAA High-Poly Monumental Sci-Fi Military Citadel & Cantilevered Fleet Airbase Kit (`military_v2`).

30 High-Poly Tier-1 Modular Components on SpaceGame's Universal `4.0 m x 3.6 m` / `8.0 m` / `16.0 m` Grid,
inspired by Star Citizen (Sherman Outpost), Halo UNSC Fleet Citadels, and Mass Effect aerospace megastructures:
  - ZERO WWII / 20th-century props (no sandbags, no Czech hedgehogs, no tiny pillboxes, no helicopter 'H'!)
  - ZERO diamond-plate on smooth architectural armor or seats (`brushed_titanium` + `concrete_brutalist` + `canvas_tarp`;
    `rusty_grate` strictly isolated to recessed floor/exhaust grates!)
  - ZERO blank white/cyan monitor quads (crisp 1024x512 tactical radar & fleet-telemetry UI textures mapped on explicit UVs!)
  - Multi-step BEVEL + WEIGHTED_NORMAL, seam-covering structural rib pillars, recessed light coves, >= 0.45 m watertight
    Lumen-safe navigable interior shells!

Categories (30 parts):
  1. Megastructure Flight Decks, Viaducts & Cantilevered Hangars (10 parts):
     - mcit_viaduct_pier_60m
     - mcit_cantilever_flight_deck_16m
     - mcit_capital_pad_24m
     - mcit_hangar_trench_arch_24m
     - mcit_approach_holo_pylon
     - mcit_overhead_gantry_boom
     - mcit_skybeam_beacon_tower
     - mcit_control_monolith_tower
     - mcit_garrison_block_16m
     - mcit_armored_skybridge_16m
  2. Orbital Defense Weapons, Fuel & Scale Props (6 parts):
     - mcit_orbital_railgun_battery
     - mcit_fuel_reactor_silo_12m
     - mcit_blast_deflector_16m
     - mcit_deck_flood_pylon
     - mcit_corvette_docked_prop
     - mcit_deck_tractor_and_crew
  3. Soaring Navigable Citadel Interiors (14 parts, >= 0.45m watertight shells):
     - mcit_int_hangar_rib_16m
     - mcit_int_hangar_wall_8m
     - mcit_int_blast_gate_8m
     - mcit_int_seam_rib_pillar
     - mcit_int_corridor_wall_4m
     - mcit_int_cove_ceiling_4m
     - mcit_int_deck_floor_4m
     - mcit_int_catwalk_gallery_8m
     - mcit_int_warroom_viewport_8m
     - mcit_int_fleet_holo_pit
     - mcit_int_tactical_station
     - mcit_int_armory_vault_4m
     - mcit_int_briefing_riser_4m
     - mcit_int_airlock_door_4m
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

MCIT_OUT_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "loc_kit", "military_v2")
MCIT_TACTICAL_UI_PATH = os.path.join(MCIT_OUT_DIR, "citadel_tactical_ui.png")
MCIT_FLIGHT_OPS_UI_PATH = os.path.join(MCIT_OUT_DIR, "citadel_flight_ops_ui.png")
MCIT_TOWER_SLITS_PATH = os.path.join(MCIT_OUT_DIR, "citadel_tower_slits.png")

# Bevel bucket definitions: (bevel_width_m, segments, angle_deg)
MCIT_BUCKETS: dict[str, tuple[float, int, float]] = {
    "mega":   (0.085, 2, 24.0),  # Colossal 60m piers, 24m hangar arches, 16m cantilevered decks, railgun barbettes
    "chunky": (0.036, 3, 24.0),  # Citadel towers, garrison monoliths, blast deflectors, heavy bulkhead frames
    "plate":  (0.016, 3, 24.0),  # Sleek aerospace hull armor, corvette fuselage, interior wall bays, consoles
    "frame":  (0.008, 2, 26.0),  # Trusses, gantries, mullions, catwalk rails, light cove lips, coil fins
    "fine":   (0.004, 1, 30.0),  # Bolts, hydraulic pistons, vents, rifles, grate bars, crew armor details
    "sculpt": (0.0,   0, 58.0),  # Ergonomic composite seats, crew helmets, smooth aerodynamic fairings
    "cable":  (0.0,   0, 56.0),  # Sagging umbilical hoses, power conduits
    "raw":    (0.0,   0, 32.0),  # Glass panes, pad tarmac, holographic beams, emissive lenses
    "screen": (0.0,   0, 32.0),  # Explicit [0..1] UV patterned tactical radar & fleet-ops displays
}

# Canonical semantic material slots (ZERO diamond-plate on armor or seats!)
MCIT_SLOTS: list[str] = [
    "mcit_armor_dark",       # Dark gunmetal/slate brushed titanium (0.28, 0.31, 0.36) — primary stealth armor
    "mcit_armor_slate",      # Lighter satin aerospace titanium plates & chamfered ribs
    "mcit_concrete",         # Monolithic brutalist bunker concrete (viaduct piers, cliff foundations)
    "mcit_hull_plated",      # Heavy weathered painted military hull plating (blast shields, silos, corvette trim)
    "mcit_deck_wet",         # Dark wet/satin flight deck armor catching cyan/red/amber specular reflections
    "mcit_hazard_amber",     # High-vis aerospace tactical amber/ochre striping & deck markings
    "mcit_grate",            # Steel industrial grating — STRICTLY recessed floor/exhaust grates ONLY!
    "mcit_composite_seat",   # Matte dark woven composite (`canvas_tarp`, metallic=0) for chairs & benches!
    "mcit_int_wall",         # Clean satin dark-slate military interior bulkhead armor
    "mcit_int_floor",        # Dark satin-reflective naval-citadel interior deck flooring
    "mcit_cable_black",      # Armored matte conduit & umbilical jacketing
    "mcit_corvette_hull",    # Sleek charcoal-slate stealth corvette aerospace plating
    "mcit_pad_surface",      # Sci-fi landing pad via `make_scifi_pad_material()` (ZERO helicopter 'H'!)
    "mcit_glass",            # Architectural armored glazing (Shadow-Ray Transparent bypass)
    "mcit_glass_frosted",    # Satin frosted balustrade & partition glass
    "mcit_emissive_cyan",    # Piercing cyan hangar floodlights, atmospheric containment strips, cove rims
    "mcit_emissive_skybeam", # High-intensity white-cyan vertical skybeam emitter cores
    "mcit_emissive_red",     # Intense tactical red approach markers & aviation warning strobes
    "mcit_emissive_amber",   # Warm amber deck beacons, blast-gate clearance lights, console strips
    "mcit_emissive_warm",    # Soft warm-white architectural task accents
    "mcit_holo_cyan",        # Translucent glowing cyan hologram shader (War Room 3D fleet & approach guide!)
    "mcit_holo_red",         # Translucent glowing red hologram shader (outer approach corridor & threat arcs!)
    "mcit_holo_amber",       # Translucent glowing amber hologram shader (orbital trajectory rings!)
    "mcit_screen_tactical",  # Crisp 1024x512 PIL/numpy military tactical radar & fleet-telemetry UI!
    "mcit_screen_ops",       # Crisp 1024x512 flight-deck approach & hangar ops telemetry UI!
    "mcit_tower_slit_lit",   # Crisp 512x512 dark illuminated command slit interior texture!
]
MCIT_SLOT_IDX: dict[str, int] = {name: i for i, name in enumerate(MCIT_SLOTS)}
SCREEN_SLOTS: set[str] = {
    "mcit_screen_tactical",
    "mcit_screen_ops",
    "mcit_tower_slit_lit",
}

# Multi-biome planetary military citadel palettes (exact same 30 meshes -> 3 radically distinct worlds!)
MCIT_BIOMES: dict[str, dict[str, Any]] = {
    "vesper": {
        "display_name": "Bastion Prime — Vesper Cloud-Gorge Fleet Citadel",
        "planet": "Vesper",
        "climate": "arctic",
        "climate_ext": 0.34,
        "climate_int": 0.0,
        "wealth": 0.84,
        "wear": 0.28,
        "armor_dark_tint":   (0.28, 0.31, 0.36),
        "armor_slate_tint":  (0.46, 0.51, 0.58),
        "concrete_tint":     (0.36, 0.39, 0.44),
        "hull_plated_tint":  (0.25, 0.30, 0.36),
        "deck_wet_tint":     (0.18, 0.21, 0.25),
        "hazard_tint":       (0.92, 0.58, 0.10),
        "int_wall_tint":     (0.38, 0.42, 0.48),
        "int_floor_tint":    (0.18, 0.21, 0.26),
        "seat_tint":         (0.14, 0.16, 0.20),
        "corvette_tint":     (0.24, 0.28, 0.34),
        "glass_tint":        (0.62, 0.82, 0.92),
        "cyan_color":        (0.14, 0.88, 1.00),
        "skybeam_color":     (0.76, 0.95, 1.00),
        "red_color":         (1.00, 0.13, 0.08),
        "amber_color":       (1.00, 0.56, 0.12),
        "warm_color":        (1.00, 0.86, 0.68),
    },
    "pelagos": {
        "display_name": "Trident Spire — Pelagos Stormy Ocean Naval Citadel",
        "planet": "Pelagos",
        "climate": "temperate",
        "climate_ext": 0.28,
        "climate_int": 0.0,
        "wealth": 0.80,
        "wear": 0.38,
        "armor_dark_tint":   (0.20, 0.26, 0.34),  # Wet storm-dark naval blue-gunmetal
        "armor_slate_tint":  (0.36, 0.46, 0.56),  # Sea-spray steel-blue armor
        "concrete_tint":     (0.28, 0.34, 0.40),  # Damp salt-stained marine concrete
        "hull_plated_tint":  (0.18, 0.28, 0.38),  # Deep naval frigate hull blue-grey
        "deck_wet_tint":     (0.13, 0.17, 0.22),  # Rain-slicked storm deck
        "hazard_tint":       (0.95, 0.68, 0.12),  # High-vis maritime deck yellow-amber
        "int_wall_tint":     (0.34, 0.40, 0.48),
        "int_floor_tint":    (0.16, 0.20, 0.25),
        "seat_tint":         (0.13, 0.17, 0.22),
        "corvette_tint":     (0.19, 0.26, 0.34),
        "glass_tint":        (0.52, 0.82, 0.94),
        "cyan_color":        (0.08, 0.84, 1.00),  # Piercing electric marine cyan
        "skybeam_color":     (0.62, 0.92, 1.00),
        "red_color":         (1.00, 0.16, 0.10),
        "amber_color":       (1.00, 0.62, 0.14),
        "warm_color":        (1.00, 0.86, 0.66),
    },
    "cinder": {
        "display_name": "Obsidian Crucible — Cinder Volcanic Dreadnought Base",
        "planet": "Cinder",
        "climate": "volcanic",
        "climate_ext": 0.56,
        "climate_int": 0.0,
        "wealth": 0.72,
        "wear": 0.48,
        "armor_dark_tint":   (0.16, 0.15, 0.16),  # Charred obsidian dreadnought iron
        "armor_slate_tint":  (0.32, 0.29, 0.28),  # Ash-dusted dark tungsten armor
        "concrete_tint":     (0.20, 0.18, 0.18),  # Volcanic basalt monolith concrete
        "hull_plated_tint":  (0.28, 0.18, 0.15),  # Heat-scorched dreadnought rust-charcoal
        "deck_wet_tint":     (0.14, 0.12, 0.12),  # Scorched dark volcanic landing deck
        "hazard_tint":       (0.98, 0.42, 0.08),  # Molten tactical crimson-amber
        "int_wall_tint":     (0.30, 0.28, 0.28),
        "int_floor_tint":    (0.14, 0.13, 0.14),
        "seat_tint":         (0.14, 0.12, 0.12),
        "corvette_tint":     (0.18, 0.16, 0.17),
        "glass_tint":        (0.82, 0.54, 0.36),  # Heat-shielded amber-tinted armored glass
        "cyan_color":        (1.00, 0.46, 0.10),  # Fiery thermal-amber hangar floodlights!
        "skybeam_color":     (1.00, 0.66, 0.28),  # Soaring magma-gold skybeams!
        "red_color":         (1.00, 0.12, 0.04),  # Blazing crimson approach rails!
        "amber_color":       (1.00, 0.44, 0.06),
        "warm_color":        (1.00, 0.74, 0.42),
    },
}


# ---------------------------------------------------------------------------
# Crisp 5x7 Bitmap Font + PIL/NumPy Procedural Tactical Military UI Generator
# (Guarantees ZERO blank white/cyan rectangles on any console or display!)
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
    "%": ["11001", "11010", "00010", "00100", "01000", "01011", "10011"],
    "_": ["00000", "00000", "00000", "00000", "00000", "00000", "11111"],
    "[": ["01110", "01000", "01000", "01000", "01000", "01000", "01110"],
    "]": ["01110", "00010", "00010", "00010", "00010", "00010", "01110"],
    "&": ["01100", "10010", "10100", "01000", "10101", "10010", "01101"],
}


def _save_png_rgb(path: str, rgb: np.ndarray) -> None:
    """Saves an HxWx3 uint8 array to PNG (via PIL if installed, else zero-dep PNG)."""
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


def _draw_txt(img: np.ndarray, text: str, x0: int, y0: int, scale: int, col: tuple[int, int, int]) -> None:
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


def ensure_military_ui_textures() -> dict[str, str]:
    """Generates crisp 1024x512 military tactical radar, flight-ops & tower-slit PNG textures."""
    os.makedirs(MCIT_OUT_DIR, exist_ok=True)
    bg = (7, 13, 21)
    panel = (11, 22, 34)
    grid_c = (18, 44, 66)
    cyan = (42, 228, 255)
    cyan_dim = (22, 118, 148)
    amber = (255, 168, 42)
    red = (255, 58, 46)
    green = (58, 242, 136)
    white = (228, 242, 252)

    # 1. citadel_tactical_ui.png (1024x512) — Hero Military Tactical Radar & Fleet Telemetry UI
    if True:
        img = np.full((512, 1024, 3), bg, dtype=np.uint8)
        # Subtle HUD scanline & grid backdrop
        for gx in range(0, 1024, 32):
            _draw_rect(img, gx, 0, gx + 1, 512, (11, 22, 34))
        for gy in range(0, 512, 32):
            _draw_rect(img, 0, gy, 1024, gy + 1, (11, 22, 34))

        _draw_outline(img, 6, 6, 1018, 506, 3, cyan_dim)
        # Top status header bar
        _draw_rect(img, 12, 12, 1012, 62, (14, 34, 52))
        _draw_rect(img, 12, 62, 1012, 65, cyan)
        _draw_txt(img, "BASTION PRIME // ORBITAL C2 TACTICAL GRID", 26, 26, 3, cyan)
        _draw_rect(img, 816, 18, 1002, 54, (64, 18, 18))
        _draw_outline(img, 816, 18, 1002, 54, 2, red)
        _draw_txt(img, "DEFCON 2", 834, 28, 3, red)

        # Left Panel: Circular Tactical Radar Sweep (center 212, 282, R=175)
        _draw_rect(img, 18, 76, 408, 494, panel)
        _draw_outline(img, 18, 76, 408, 494, 2, cyan_dim)
        _draw_txt(img, "SECTOR AIRSPACE RADAR // 400KM", 30, 86, 2, amber)

        yy, xx = np.mgrid[0:512, 0:1024]
        cx, cy = 212.0, 294.0
        rr = np.hypot(xx - cx, yy - cy)
        ang = np.arctan2(yy - cy, xx - cx)
        # Radar sweep wedge glow
        sweep_a = -0.68
        diff = (sweep_a - ang) % (2.0 * math.pi)
        in_sweep = (rr <= 168.0) & (diff < 0.72)
        fade = np.clip(1.0 - diff / 0.72, 0.0, 1.0)
        img[in_sweep, 0] = np.clip(img[in_sweep, 0] + (fade[in_sweep] * 18).astype(np.uint8), 0, 255)
        img[in_sweep, 1] = np.clip(img[in_sweep, 1] + (fade[in_sweep] * 110).astype(np.uint8), 0, 255)
        img[in_sweep, 2] = np.clip(img[in_sweep, 2] + (fade[in_sweep] * 135).astype(np.uint8), 0, 255)
        # Concentric range rings
        for rad in (42, 84, 126, 168):
            ring = (rr >= rad - 1.4) & (rr <= rad + 1.4)
            img[ring] = cyan_dim if rad < 168 else cyan
        # Crosshairs & sweep line
        _draw_rect(img, 42, 293, 382, 295, grid_c)
        _draw_rect(img, 211, 124, 213, 464, grid_c)
        _draw_line(img, 212, 294, int(212 + 168 * math.cos(sweep_a)), int(294 + 168 * math.sin(sweep_a)), cyan, 3)
        # Radar blips (friendly corvettes = cyan/green, inbound threat vectors = red/amber)
        blips = [
            (256, 232, cyan, "CV-04"),
            (164, 248, green, "CV-09"),
            (288, 342, amber, "TR-12"),
            (132, 356, red, "BOGEY-1"),
            (318, 210, red, "BOGEY-2"),
            (204, 178, cyan, "CAP-7"),
        ]
        for bx, by, bc, tag in blips:
            _draw_rect(img, bx - 5, by - 5, bx + 5, by + 5, bc)
            _draw_outline(img, bx - 9, by - 9, bx + 9, by + 9, 1, bc)
            _draw_txt(img, tag, bx + 11, by - 6, 1, bc)

        # Center Panel: Fleet Formation & Orbital Defense Railgun Telemetry
        _draw_rect(img, 422, 76, 738, 304, panel)
        _draw_outline(img, 422, 76, 738, 304, 2, cyan_dim)
        _draw_txt(img, "RAILGUNS & FLEET LINK", 434, 86, 2, cyan)
        bars = [
            ("RG-01 NORTH", 0.94, cyan),
            ("RG-02 SOUTH", 0.88, cyan),
            ("RG-03 CREST", 0.97, green),
            ("SHIELD CORE", 0.82, amber),
            ("SKYBEAM PWR", 0.91, cyan),
            ("CAPACITOR",   0.74, red),
        ]
        for idx, (label, frac, col) in enumerate(bars):
            y = 118 + idx * 29
            _draw_txt(img, label, 434, y + 3, 2, white)
            bx0, bx1 = 594, 724
            _draw_outline(img, bx0, y, bx1, y + 18, 1, cyan_dim)
            fill_x = bx0 + 2 + int((bx1 - bx0 - 4) * frac)
            _draw_rect(img, bx0 + 2, y + 2, fill_x, y + 16, col)

        # Bottom-Center Panel: Spectral Waveform / Atmospheric Telemetry
        _draw_rect(img, 422, 316, 738, 494, panel)
        _draw_outline(img, 422, 316, 738, 494, 2, cyan_dim)
        _draw_txt(img, "VESPER GORGE // 31KT", 434, 326, 2, amber)
        prev = None
        for i in range(28):
            px = 436 + i * 10
            py = int(418 + 38 * math.sin(i * 0.55) * math.cos(i * 0.19))
            _draw_rect(img, px - 2, py, px + 3, 474, (20, 74, 96))
            if prev is not None:
                _draw_line(img, prev[0], prev[1], px, py, cyan, 2)
            prev = (px, py)
        _draw_line(img, 434, 418, 726, 418, grid_c, 1)

        # Right Panel: Orbital Vector & Approach Corridor Readout
        _draw_rect(img, 752, 76, 1006, 494, panel)
        _draw_outline(img, 752, 76, 1006, 494, 2, cyan_dim)
        _draw_txt(img, "APPROACH CORRIDORS", 764, 86, 2, cyan)
        corridors = [
            ("LANE ALPHA", "LOCKED", green),
            ("LANE BETA",  "ACTIVE", cyan),
            ("TRENCH BAY", "OPEN",   green),
            ("PAD 01-W",   "CORV-4", amber),
            ("PAD 02-E",   "CLEAR",  cyan),
            ("PAD 03-N",   "ARMING", red),
        ]
        for idx, (lane, st, sc) in enumerate(corridors):
            y = 122 + idx * 34
            _draw_rect(img, 762, y - 4, 996, y + 22, (15, 29, 44))
            _draw_txt(img, lane, 770, y + 2, 2, white)
            _draw_txt(img, st, 912, y + 2, 2, sc)
        # Mini wireframe approach perspective graphic at bottom-right
        _draw_outline(img, 764, 336, 994, 482, 2, cyan_dim)
        _draw_line(img, 776, 472, 856, 368, red, 2)
        _draw_line(img, 982, 472, 902, 368, red, 2)
        _draw_line(img, 804, 472, 866, 368, cyan, 2)
        _draw_line(img, 954, 472, 892, 368, cyan, 2)
        for k in range(4):
            t = k / 3.0
            rx0 = int(792 + 64 * t)
            rx1 = int(966 - 64 * t)
            ry0 = int(456 - 82 * t)
            ry1 = int(474 - 72 * t)
            _draw_outline(img, rx0, ry0, rx1, ry1, 2, cyan if k % 2 == 0 else amber)

        _save_png_rgb(MCIT_TACTICAL_UI_PATH, img)

    # 2. citadel_flight_ops_ui.png (1024x512) — Hangar Flight Ops & Fleet Deployment Board
    if not os.path.exists(MCIT_FLIGHT_OPS_UI_PATH):
        img = np.full((512, 1024, 3), bg, dtype=np.uint8)
        _draw_outline(img, 6, 6, 1018, 506, 3, amber)
        _draw_rect(img, 12, 12, 1012, 66, (28, 22, 14))
        _draw_rect(img, 12, 66, 1012, 69, amber)
        _draw_txt(img, "FLEET AIRBASE FLIGHT-OPS // CANTILEVER DECKS", 24, 28, 3, amber)
        rows = [
            ("CV-04 VALKYRIE",  "PAD 01-W", "ARMED / FUELED", green),
            ("CV-09 SPECTRE",   "TRENCH A", "FINAL APPROACH", cyan),
            ("FG-12 AEGIS",     "ORBIT-02", "HOLDING PATTERN", amber),
            ("DR-03 LONGBOW",   "PAD 02-E", "LAUNCH READY",   green),
            ("CG-07 TITAN",     "BAY 04",   "ORDNANCE LOAD",  amber),
            ("INT-11 VIPER",    "LANE-RED", "SCRAMBLE ALERT", red),
        ]
        for i, (craft, bay, status, col) in enumerate(rows):
            y = 92 + i * 64
            _draw_rect(img, 22, y, 1002, y + 52, (13, 24, 36) if i % 2 == 0 else (10, 19, 30))
            _draw_rect(img, 22, y, 30, y + 52, col)
            _draw_txt(img, craft, 46, y + 16, 3, white)
            _draw_txt(img, bay, 388, y + 16, 3, cyan)
            _draw_txt(img, status, 614, y + 16, 3, col)
        _save_png_rgb(MCIT_FLIGHT_OPS_UI_PATH, img)

    # 3. citadel_tower_slits.png (512x512) — Dark Military Command Slit Glazing Backdrop
    if not os.path.exists(MCIT_TOWER_SLITS_PATH):
        img = np.full((512, 512, 3), (8, 12, 18), dtype=np.uint8)
        rng = np.random.default_rng(29)
        for row in range(4):
            y0 = row * 128
            _draw_rect(img, 0, y0, 512, y0 + 20, (5, 7, 10))
            _draw_rect(img, 0, y0 + 112, 512, y0 + 128, (5, 7, 10))
            for bay in range(4):
                x0 = bay * 128
                if rng.random() > 0.30:
                    cool = rng.random() > 0.32
                    top_c = (46, 152, 186) if cool else (186, 122, 48)
                    bot_c = (14, 34, 48) if cool else (46, 28, 14)
                    for py in range(y0 + 22, y0 + 110):
                        t = (py - (y0 + 22)) / 88.0
                        c = tuple(int(top_c[k] * (1.0 - t) + bot_c[k] * t) for k in range(3))
                        img[py, x0 + 8:x0 + 120] = c
                    _draw_rect(img, x0 + 20, y0 + 28, x0 + 108, y0 + 36, (150, 232, 255) if cool else (255, 198, 110))
                    # Console silhouettes inside window slit
                    _draw_rect(img, x0 + 16, y0 + 82, x0 + 112, y0 + 110, (10, 14, 20))
                else:
                    _draw_rect(img, x0 + 8, y0 + 22, x0 + 120, y0 + 110, (10, 16, 24))
                _draw_rect(img, x0, y0, x0 + 8, y0 + 128, (5, 7, 11))
                _draw_rect(img, x0 + 120, y0, x0 + 128, y0 + 128, (5, 7, 11))
        _save_png_rgb(MCIT_TOWER_SLITS_PATH, img)

    return {
        "mcit_screen_tactical": MCIT_TACTICAL_UI_PATH,
        "mcit_screen_ops": MCIT_FLIGHT_OPS_UI_PATH,
        "mcit_tower_slit_lit": MCIT_TOWER_SLITS_PATH,
    }


# ---------------------------------------------------------------------------
# Shader & Layered PBR Material Factory (ZERO diamond-plate on armor/seats!)
# ---------------------------------------------------------------------------
def _make_textured_screen_mat(mat_name: str, img_path: str, strength: float = 2.2) -> bpy.types.Material:
    existing = bpy.data.materials.get(mat_name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name=mat_name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (540, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (220, 0)
    bsdf.inputs["Roughness"].default_value = 0.14
    if bsdf.inputs.get("Specular IOR Level") is not None:
        bsdf.inputs["Specular IOR Level"].default_value = 0.48
    if bsdf.inputs.get("Emission Strength") is not None:
        bsdf.inputs["Emission Strength"].default_value = strength

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-420, 0)
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.location = (-160, 0)
    key = f"mcit_tex_{os.path.basename(img_path)}"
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
    mix_d.location = (30, 120)
    mix_d.inputs[0].default_value = 1.0
    mix_d.inputs[7].default_value = (0.22, 0.22, 0.22, 1.0)
    nt.links.new(tex.outputs["Color"], mix_d.inputs[6])
    nt.links.new(mix_d.outputs[2], bsdf.inputs["Base Color"])
    if bsdf.inputs.get("Emission Color") is not None:
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_holo_mat(
    mat_name: str,
    rgb: tuple[float, float, float],
    strength: float = 6.5,
    opacity: float = 0.72,
) -> bpy.types.Material:
    existing = bpy.data.materials.get(mat_name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name=mat_name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    mix_sh.inputs["Fac"].default_value = opacity
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*rgb, 1.0)
    em.inputs["Strength"].default_value = strength
    nt.links.new(transp.outputs["BSDF"], mix_sh.inputs[1])
    nt.links.new(em.outputs["Emission"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def get_mcit_material(slot: str, biome: str = "vesper", interior: bool = False) -> bpy.types.Material:
    """Returns a cached layered PBR material for the military_v2 citadel kit."""
    b = MCIT_BIOMES[biome]
    tag = "int" if interior else "ext"
    mat_name = f"MCIT_{biome}_{tag}_{slot}"
    existing = bpy.data.materials.get(mat_name)
    if existing is not None:
        return existing

    climate = b["climate"]
    clim_amt = b["climate_int"] if interior else b["climate_ext"]
    wealth = 0.90 if interior else b["wealth"]
    wear = 0.14 if interior else b["wear"]

    if slot in SCREEN_SLOTS:
        tex_map = ensure_military_ui_textures()
        str_map = {
            "mcit_screen_tactical": 2.45,
            "mcit_screen_ops":      2.20,
            "mcit_tower_slit_lit":  2.80,
        }
        return _make_textured_screen_mat(mat_name, tex_map[slot], strength=str_map[slot])

    if slot == "mcit_armor_dark":
        return pbr.get_layered_material(
            mat_name, "brushed_titanium",
            tint=b["armor_dark_tint"], climate=climate, climate_amount=clim_amt * 0.45,
            wealth=wealth, wear=wear, uv_scale=0.55, triplanar=True,
            rough_bias=0.04, metallic_override=0.84, bump_strength=0.52,
        )
    if slot == "mcit_armor_slate":
        return pbr.get_layered_material(
            mat_name, "brushed_titanium",
            tint=b["armor_slate_tint"], climate=climate, climate_amount=clim_amt * 0.50,
            wealth=wealth, wear=wear, uv_scale=0.58, triplanar=True,
            rough_bias=-0.04, metallic_override=0.86, bump_strength=0.56,
        )
    if slot == "mcit_concrete":
        return pbr.get_layered_material(
            mat_name, "concrete_brutalist",
            tint=b["concrete_tint"], climate=climate, climate_amount=clim_amt * 0.85,
            wealth=wealth * 0.85, wear=wear * 1.15, uv_scale=0.28, triplanar=True,
            rough_bias=0.08, bump_strength=1.18,
        )
    if slot == "mcit_hull_plated":
        return pbr.get_layered_material(
            mat_name, "painted_steel",
            tint=b["hull_plated_tint"], climate=climate, climate_amount=clim_amt * 0.55,
            wealth=wealth * 0.92, wear=wear * 1.05, uv_scale=0.52, triplanar=True,
            rough_bias=0.02, metallic_override=0.58, bump_strength=0.72,
        )
    if slot == "mcit_deck_wet":
        return pbr.get_layered_material(
            mat_name, "concrete_brutalist",
            tint=b["deck_wet_tint"], climate=climate, climate_amount=clim_amt * 0.25,
            wealth=0.82, wear=wear, uv_scale=0.40, triplanar=True,
            rough_bias=-0.28, metallic_override=0.18, bump_strength=0.68,
        )
    if slot == "mcit_hazard_amber":
        return pbr.get_layered_material(
            mat_name, "painted_steel",
            tint=b["hazard_tint"], climate=climate, climate_amount=clim_amt * 0.22,
            wealth=0.86, wear=wear * 0.75, uv_scale=0.75, triplanar=True,
            rough_bias=0.06, metallic_override=0.15, bump_strength=0.50,
        )
    if slot == "mcit_grate":
        # Used ONLY on recessed floor grates & pad exhaust pits!
        return pbr.get_layered_material(
            mat_name, "rusty_grate",
            tint=(0.40, 0.43, 0.47), climate=climate, climate_amount=clim_amt * 0.20,
            wealth=wealth, wear=wear, uv_scale=1.10, triplanar=True,
            rough_bias=-0.02, metallic_override=0.86, bump_strength=1.15,
        )
    if slot == "mcit_composite_seat":
        # Strictly matte dark woven composite (`canvas_tarp`, metallic=0) — ZERO diamond-plate!
        return pbr.get_layered_material(
            mat_name, "canvas_tarp",
            tint=b["seat_tint"], climate=climate, climate_amount=0.0,
            wealth=0.92, wear=0.12, uv_scale=2.2, triplanar=True,
            rough_bias=0.18, metallic_override=0.0, bump_strength=0.38,
        )
    if slot == "mcit_int_wall":
        return pbr.get_layered_material(
            mat_name, "brushed_titanium",
            tint=b["int_wall_tint"], climate=climate, climate_amount=0.0,
            wealth=0.92, wear=0.14, uv_scale=0.60, triplanar=True,
            rough_bias=0.08, metallic_override=0.62, bump_strength=0.40,
        )
    if slot == "mcit_int_floor":
        return pbr.get_layered_material(
            mat_name, "concrete_brutalist",
            tint=b["int_floor_tint"], climate=climate, climate_amount=0.0,
            wealth=0.92, wear=0.16, uv_scale=0.58, triplanar=True,
            rough_bias=-0.24, metallic_override=0.22, bump_strength=0.45,
        )
    if slot == "mcit_cable_black":
        return pbr.get_layered_material(
            mat_name, "painted_steel",
            tint=(0.06, 0.07, 0.09), climate=climate, climate_amount=0.0,
            wealth=0.88, wear=0.25, uv_scale=1.2, triplanar=True,
            rough_bias=0.28, metallic_override=0.14, bump_strength=0.30,
        )
    if slot == "mcit_corvette_hull":
        return pbr.get_layered_material(
            mat_name, "brushed_titanium",
            tint=b["corvette_tint"], climate=climate, climate_amount=clim_amt * 0.18,
            wealth=0.92, wear=0.22, uv_scale=0.45, triplanar=True,
            rough_bias=-0.06, metallic_override=0.88, bump_strength=0.48,
        )
    if slot == "mcit_pad_surface":
        return pbr.make_scifi_pad_material(mat_name, climate=climate, wealth=0.72)
    if slot == "mcit_glass":
        return pbr.get_glass_material(mat_name, tint=b["glass_tint"], roughness=0.03, ior=1.06)
    if slot == "mcit_glass_frosted":
        return pbr.get_glass_material(mat_name, tint=b["glass_tint"], roughness=0.22, ior=1.46)
    if slot == "mcit_emissive_cyan":
        return pbr.get_emissive_material(mat_name, b["cyan_color"], strength=5.5 if interior else 8.5)
    if slot == "mcit_emissive_skybeam":
        return pbr.get_emissive_material(mat_name, b["skybeam_color"], strength=16.0)
    if slot == "mcit_emissive_red":
        return pbr.get_emissive_material(mat_name, b["red_color"], strength=10.5)
    if slot == "mcit_emissive_amber":
        return pbr.get_emissive_material(mat_name, b["amber_color"], strength=6.5 if interior else 9.0)
    if slot == "mcit_emissive_warm":
        return pbr.get_emissive_material(mat_name, b["warm_color"], strength=4.5)
    if slot == "mcit_holo_cyan":
        return _make_holo_mat(mat_name, b["cyan_color"], strength=7.2, opacity=0.72)
    if slot == "mcit_holo_red":
        return _make_holo_mat(mat_name, b["red_color"], strength=8.0, opacity=0.76)
    if slot == "mcit_holo_amber":
        return _make_holo_mat(mat_name, b["amber_color"], strength=6.8, opacity=0.68)

    return pbr.get_layered_material(mat_name, "brushed_titanium", tint=b["armor_dark_tint"], climate=climate, wealth=wealth)


# ---------------------------------------------------------------------------
# High-Poly Nanite-Tier Military Citadel CAD Builder
# ---------------------------------------------------------------------------
class McitBuilder:
    """Hard-surface sci-fi aerospace CAD builder with multi-step bevels, weighted normals & explicit UVs."""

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
        idx = MCIT_SLOT_IDX[mat]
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

    def add_cyl(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        r0: float,
        r1: float | None = None,
        mat: str = "mcit_armor_dark",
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
        m = (
            Matrix.Translation(mid)
            @ quat.to_matrix().to_4x4()
            @ Matrix.Diagonal((w, h, length, 1.0))
        )
        bm = self._bm(bucket)
        res = bmesh.ops.create_cube(bm, size=1.0, matrix=m)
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

    def add_sphere(
        self,
        center: tuple[float, float, float],
        radius: float,
        mat: str,
        bucket: str = "sculpt",
        u_segs: int = 20,
        v_segs: int = 12,
        scale: tuple[float, float, float] = (1.0, 1.0, 1.0),
    ) -> None:
        bm = self._bm(bucket)
        m = Matrix.Translation(Vector(center)) @ Matrix.Diagonal((scale[0], scale[1], scale[2], 1.0))
        res = bmesh.ops.create_uvsphere(bm, u_segments=u_segs, v_segments=v_segs, radius=radius, matrix=m)
        verts = set(res["verts"])
        faces = [f for f in bm.faces if all(v in verts for v in f.verts)]
        self._tag_faces(faces, mat)

    def add_louver_bank(
        self,
        center: tuple[float, float, float],
        width: float,
        height: float,
        depth: float = 0.22,
        blades: int = 7,
        mat_blade: str = "mcit_armor_slate",
        mat_frame: str = "mcit_armor_dark",
    ) -> None:
        cx, cy, cz = center
        t = 0.06
        self.add_box((cx, cy, cz + height * 0.5 - t * 0.5), (width, depth, t), mat=mat_frame, bucket="frame")
        self.add_box((cx, cy, cz - height * 0.5 + t * 0.5), (width, depth, t), mat=mat_frame, bucket="frame")
        self.add_box((cx - width * 0.5 + t * 0.5, cy, cz), (t, depth, height), mat=mat_frame, bucket="frame")
        self.add_box((cx + width * 0.5 - t * 0.5, cy, cz), (t, depth, height), mat=mat_frame, bucket="frame")
        inner_h = height - 2.0 * t
        for i in range(blades):
            bz = (cz - inner_h * 0.5) + (i + 0.5) * (inner_h / blades)
            self.add_box((cx, cy, bz), (width - 2.0 * t, depth * 0.88, 0.03), mat=mat_blade, bucket="fine", rot=(0.48, 0.0, 0.0))

    def add_grate_panel(
        self,
        center: tuple[float, float, float],
        size_xy: tuple[float, float],
        thickness: float = 0.05,
        bars_x: int = 9,
        bars_y: int = 4,
    ) -> None:
        cx, cy, cz = center
        sx, sy = size_xy
        ft = 0.045
        self.add_box((cx, cy - sy * 0.5 + ft * 0.5, cz), (sx, ft, thickness), mat="mcit_armor_dark", bucket="fine")
        self.add_box((cx, cy + sy * 0.5 - ft * 0.5, cz), (sx, ft, thickness), mat="mcit_armor_dark", bucket="fine")
        self.add_box((cx - sx * 0.5 + ft * 0.5, cy, cz), (ft, sy, thickness), mat="mcit_armor_dark", bucket="fine")
        self.add_box((cx + sx * 0.5 - ft * 0.5, cy, cz), (ft, sy, thickness), mat="mcit_armor_dark", bucket="fine")
        self.add_box((cx, cy, cz - thickness * 0.65), (sx - 0.04, sy - 0.04, 0.02), mat="mcit_deck_wet", bucket="raw")
        for i in range(bars_x):
            bx = cx - (sx - 0.14) * 0.5 + (i / max(bars_x - 1, 1)) * (sx - 0.14)
            self.add_box((bx, cy, cz), (0.022, sy - 2 * ft, thickness * 0.85), mat="mcit_grate", bucket="fine")
        for j in range(bars_y):
            by = cy - (sy - 0.14) * 0.5 + (j / max(bars_y - 1, 1)) * (sy - 0.14)
            self.add_box((cx, by, cz + 0.004), (sx - 2 * ft, 0.018, thickness * 0.65), mat="mcit_grate", bucket="fine")

    def add_bolt_row(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        count: int,
        normal: tuple[float, float, float],
        radius: float = 0.024,
        height: float = 0.022,
        mat: str = "mcit_armor_slate",
    ) -> None:
        v0, v1 = Vector(p0), Vector(p1)
        n = Vector(normal).normalized()
        for i in range(count):
            t = 0.5 if count == 1 else i / (count - 1)
            c = v0.lerp(v1, t)
            self.add_cyl(tuple(c), tuple(c + n * height), radius, radius, mat=mat, bucket="fine", segs=6)

    def add_pipe_flanged(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        radius: float,
        mat: str = "mcit_armor_dark",
        flange_mat: str = "mcit_armor_slate",
        flanges: int = 3,
        segs: int = 12,
    ) -> None:
        self.add_cyl(p0, p1, radius, radius, mat=mat, bucket="frame", segs=segs)
        v0, v1 = Vector(p0), Vector(p1)
        u = (v1 - v0).normalized()
        for k in range(flanges):
            t = (k + 0.5) / max(flanges, 1)
            c = v0.lerp(v1, t)
            self.add_cyl(tuple(c - u * 0.04), tuple(c + u * 0.04), radius * 1.32, radius * 1.32, mat=flange_mat, bucket="fine", segs=segs)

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
            if m is not None and m.name.endswith("mcit_pad_surface")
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

    def finalize(
        self,
        biome: str = "vesper",
        interior: bool = False,
    ) -> tuple[bpy.types.Object, bpy.types.Object | None, dict[str, Any]]:
        mats = [get_mcit_material(slot, biome=biome, interior=interior) for slot in MCIT_SLOTS]
        temp_objs: list[bpy.types.Object] = []

        # Build screen quad bucket with explicit [0..1] UVs
        if self.screen_quads:
            bm_sc = bmesh.new()
            uv_layer = bm_sc.loops.layers.uv.verify()
            uv_corners = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
            for pts, mat_slot in self.screen_quads:
                verts = [bm_sc.verts.new(Vector(p)) for p in pts]
                try:
                    f = bm_sc.faces.new(verts)
                    f.material_index = MCIT_SLOT_IDX[mat_slot]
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

            bw, segs, ang = MCIT_BUCKETS.get(bucket_name, (0.0, 0, 32.0))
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

        # Prune unused material slots cleanly (CRITICAL: restore remapped polygon material_index AFTER materials.clear()!)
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

        # Bounds & tri count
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

        # Build collision object (<name>_c)
        col_obj = None
        if self.colliders:
            bm_c = bmesh.new()
            for box in self.colliders:
                bvs = [bm_c.verts.new(Vector(p)) for p in box["pts"]]
                for fi in box["faces"]:
                    try:
                        bm_c.faces.new([bvs[idx] for idx in fi])
                    except ValueError:
                        pass
            bmesh.ops.recalc_face_normals(bm_c, faces=list(bm_c.faces))
            cmesh = bpy.data.meshes.new(f"{self.name}_c")
            bm_c.to_mesh(cmesh)
            bm_c.free()
            col_obj = bpy.data.objects.new(f"{self.name}_c", cmesh)
            bpy.context.collection.objects.link(col_obj)
        else:
            # Fallback bounding hull collider
            bm_c = bmesh.new()
            cx = 0.5 * (bmin[0] + bmax[0])
            cy = 0.5 * (bmin[1] + bmax[1])
            cz = 0.5 * (bmin[2] + bmax[2])
            sx = max(0.2, bmax[0] - bmin[0])
            sy = max(0.2, bmax[1] - bmin[1])
            sz = max(0.2, bmax[2] - bmin[2])
            bmesh.ops.create_cube(
                bm_c, size=1.0,
                matrix=Matrix.Translation((cx, cy, cz)) @ Matrix.Diagonal((sx, sy, sz, 1.0)),
            )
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
            "sockets": self.sockets,
            "materials": [m.name for m in mesh.materials if m is not None],
        }
        return main_obj, col_obj, meta


# ---------------------------------------------------------------------------
# Geometry Helpers
# ---------------------------------------------------------------------------
def _chamfer_rect(hx: float, hy: float, ch: float) -> list[tuple[float, float]]:
    return [
        (-hx + ch, -hy), (hx - ch, -hy),
        (hx, -hy + ch), (hx, hy - ch),
        (hx - ch, hy), (-hx + ch, hy),
        (-hx, hy - ch), (-hx, -hy + ch),
    ]


# ===========================================================================
# CATEGORY 1: MEGASTRUCTURE FLIGHT DECKS, VIADUCTS & CANTILEVERED HANGARS (10)
# ===========================================================================

def _build_viaduct_pier_60m(b: McitBuilder) -> None:
    """1. Colossal 60m chamfered brutalist concrete & titanium viaduct pier with flying buttresses."""
    # Main tapered brutalist core shaft (Z = -60 .. 0)
    b.add_tapered_prism(_chamfer_rect(6.8, 6.2, 1.6), _chamfer_rect(4.6, 4.4, 1.1), -60.0, -3.5, "mcit_concrete", "mega")
    # Heavy armored capital head & bearing cradle (Z = -4.0 .. 0.0)
    b.add_tapered_prism(_chamfer_rect(5.4, 5.2, 1.2), _chamfer_rect(7.6, 7.2, 1.6), -4.2, -0.6, "mcit_armor_dark", "mega")
    b.add_prism(_chamfer_rect(7.8, 7.4, 1.6), -0.6, 0.0, "mcit_armor_slate", "chunky")
    # 4 Colossal angled diagonal flying-buttress fins descending along X and Y
    for sx in (-1.0, 1.0):
        pts_xz = [
            (sx * 4.2, -5.0), (sx * 7.8, -1.0), (sx * 7.8, -3.2),
            (sx * 5.2, -18.0), (sx * 7.4, -44.0), (sx * 8.6, -60.0),
            (sx * 5.8, -60.0), (sx * 4.0, -28.0),
        ]
        if sx < 0:
            pts_xz = list(reversed(pts_xz))
        b.add_extrude_xz(pts_xz, -1.6, 1.6, "mcit_concrete", "mega")
        # Dark titanium armored spine rib capping each flying buttress
        b.add_beam((sx * 6.8, 0.0, -56.0), (sx * 5.6, 0.0, -14.0), 0.75, 1.15, "mcit_armor_dark", "chunky")
        b.add_beam((sx * 5.6, 0.0, -14.0), (sx * 7.4, 0.0, -2.2), 0.75, 1.35, "mcit_armor_slate", "chunky")

    for sy in (-1.0, 1.0):
        pts_yz = [
            (sy * 4.0, -4.5), (sy * 7.4, -1.2), (sy * 7.4, -3.6),
            (sy * 5.4, -22.0), (sy * 7.6, -60.0), (sy * 5.2, -60.0), (sy * 3.8, -24.0),
        ]
        if sy < 0:
            pts_yz = list(reversed(pts_yz))
        b.add_extrude_yz(pts_yz, -1.35, 1.35, "mcit_armor_dark", "mega")

    # Armored horizontal tension collar rings every 12m + red/amber aviation strobes
    for zc in (-10.0, -22.0, -34.0, -46.0):
        t = (-zc) / 60.0
        hx = 4.9 + 1.9 * t
        hy = 4.7 + 1.7 * t
        b.add_prism(_chamfer_rect(hx + 0.55, hy + 0.55, 1.2), zc - 0.85, zc + 0.85, "mcit_armor_dark", "chunky")
        b.add_prism(_chamfer_rect(hx + 0.68, hy + 0.68, 1.25), zc - 0.18, zc + 0.18, "mcit_armor_slate", "frame")
        for sx in (-1.0, 1.0):
            b.add_box((sx * (hx + 0.75), 0.0, zc), (0.35, 1.4, 0.28), "mcit_emissive_amber" if zc > -25 else "mcit_emissive_red", "raw")
            b.add_box((0.0, sx * (hy + 0.75), zc), (1.4, 0.35, 0.28), "mcit_emissive_cyan", "raw")

    # Vertical armored maintenance elevator shaft & caged ladderway on -Y face
    b.add_box((0.0, -5.6, -28.0), (1.8, 1.2, 52.0), "mcit_armor_dark", "chunky")
    for zr in range(-52, -2, 4):
        b.add_box((0.0, -6.28, float(zr)), (1.5, 0.16, 0.18), "mcit_armor_slate", "frame")
    b.add_socket("top_mount", (0.0, 0.0, 0.0), (0.0, 0.0, 1.0), "tier")
    b.add_collider_box((0.0, 0.0, -30.0), (12.0, 12.0, 60.0))


def _build_cantilever_flight_deck_16m(b: McitBuilder) -> None:
    """2. Massive 16m x 16m cantilevered armored flight deck with angled diagonal under-deck blast buttresses."""
    # Top armored deck plate (Z = -1.6 .. 0.0, 16m x 16m)
    b.add_box((0.0, 0.0, -0.80), (16.0, 16.0, 1.60), "mcit_deck_wet", "mega")
    # Heavy chamfered outer structural fascia beams along edges
    for sy in (-7.65, 7.65):
        b.add_box((0.0, sy, -1.65), (16.0, 0.75, 2.30), "mcit_armor_dark", "chunky")
        b.add_box((0.0, sy * 1.035, -0.22), (15.6, 0.22, 0.32), "mcit_hazard_amber", "plate")
    for sx in (-7.65, 7.65):
        b.add_box((sx, 0.0, -1.65), (0.75, 16.0, 2.30), "mcit_armor_dark", "chunky")

    # Flush recessed steel deck cable-grate trenches & tie-down channels
    for gx in (-4.8, 4.8):
        b.add_grate_panel((gx, 0.0, -0.01), (1.35, 14.4), thickness=0.06, bars_x=4, bars_y=18)
    # Recessed tactical apron alignment stripes + glowing flush cyan deck markers
    for gy in (-5.6, 0.0, 5.6):
        b.add_box((0.0, gy, 0.015), (7.2, 0.24, 0.03), "mcit_hazard_amber", "raw")
    for sx in (-7.85, 7.85):
        for gy in (-6.0, -2.0, 2.0, 6.0):
            b.add_box((sx, gy, 0.14), (0.36, 0.65, 0.28), "mcit_armor_slate", "frame")
            b.add_box((sx + (0.16 if sx > 0 else -0.16), gy, 0.18), (0.08, 0.48, 0.16), "mcit_emissive_amber", "raw")
    for gx in (-6.0, -2.0, 2.0, 6.0):
        b.add_box((gx, -7.95, -0.45), (1.4, 0.18, 0.18), "mcit_emissive_cyan", "raw")

    # Colossal angled diagonal under-deck blast buttresses (Z = -10.4 .. -1.6)
    for bx in (-6.4, -2.15, 2.15, 6.4):
        pts_yz = [
            (-7.8, -1.6), (7.8, -1.6),
            (7.8, -10.4), (5.2, -10.4),
            (-1.2, -5.2), (-7.8, -3.2),
        ]
        b.add_extrude_yz(pts_yz, bx - 0.42, bx + 0.42, "mcit_armor_dark", "mega")
        # Diagonal armored steel flange struts
        b.add_beam((bx, 6.6, -9.8), (bx, -6.8, -2.4), 0.55, 0.72, "mcit_armor_slate", "chunky")
        b.add_beam((bx, 6.6, -6.2), (bx, 0.5, -2.0), 0.40, 0.50, "mcit_hull_plated", "frame")

    # Under-deck cross-truss bracing & armored fuel/power manifolds
    for gy, gz in ((-4.2, -3.0), (1.5, -4.8), (6.0, -7.8)):
        b.add_box((0.0, gy, gz), (15.6, 0.55, 0.70), "mcit_armor_dark", "chunky")
    for py in (-2.2, 3.2):
        b.add_pipe_flanged((-7.8, py, -2.35), (7.8, py, -2.35), 0.22, "mcit_hull_plated", "mcit_armor_slate", flanges=5)

    for sname, spos, sdir in (
        ("edge_n", (0.0, 8.0, 0.0), (0.0, 1.0, 0.0)),
        ("edge_s", (0.0, -8.0, 0.0), (0.0, -1.0, 0.0)),
        ("edge_e", (8.0, 0.0, 0.0), (1.0, 0.0, 0.0)),
        ("edge_w", (-8.0, 0.0, 0.0), (-1.0, 0.0, 0.0)),
    ):
        b.add_socket(sname, spos, sdir, "pad_edge")
    b.add_collider_box((0.0, 0.0, -1.6), (16.0, 16.0, 3.2))


def _build_capital_pad_24m(b: McitBuilder) -> None:
    """3. Huge 24m x 24m armored sci-fi fleet landing pad (make_scifi_pad_material, ZERO helicopter 'H'!)."""
    # Main octagonal/chamfered deck structure (Z = -2.8 .. 0.0)
    b.add_prism(_chamfer_rect(12.2, 12.2, 2.8), -2.8, -0.18, "mcit_armor_dark", "mega")
    # Sci-fi pad surface deck slab with explicit [0..1] UV (24m span -> ZERO helicopter H!)
    b.add_box((0.0, 0.0, -0.08), (21.6, 21.6, 0.20), "mcit_pad_surface", "raw")
    # Raised beveled octagonal titanium outer blast curb
    b.add_oct_ring(0.0, 0.0, 12.15, 10.65, -0.20, 0.36, "mcit_armor_slate", "chunky", segs=8)
    # Recessed octagonal thruster exhaust blast pit in center with steel grate
    b.add_oct_ring(0.0, 0.0, 3.85, 3.25, -0.15, 0.16, "mcit_armor_dark", "plate", segs=8)
    b.add_grate_panel((0.0, 0.0, 0.03), (5.2, 5.2), thickness=0.08, bars_x=12, bars_y=12)

    # Flush glowing cyan & amber perimeter landing guidance strips
    for s in range(8):
        a = math.radians(22.5 + s * 45.0)
        ca, sa = math.cos(a), math.sin(a)
        r = 9.45
        b.add_box((ca * r, sa * r, 0.06), (3.8, 0.24, 0.08), "mcit_emissive_cyan" if s % 2 == 0 else "mcit_emissive_amber", "raw", rot=(0.0, 0.0, a + math.pi * 0.5))

    # 4 Corner heavy armored guidance pylons with canted beacon emitter heads
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            px, py = sx * 9.8, sy * 9.8
            yaw = math.atan2(-py, -px)
            b.add_box((px, py, 1.35), (1.35, 1.35, 2.7), "mcit_armor_dark", "chunky", rot=(0.0, 0.0, yaw))
            b.add_box((px - sx * 0.35, py - sy * 0.35, 2.95), (1.15, 0.85, 0.72), "mcit_armor_slate", "plate", rot=(0.0, 0.28, yaw))
            b.add_box((px - sx * 0.65, py - sy * 0.65, 2.95), (0.16, 0.68, 0.42), "mcit_emissive_cyan", "raw", rot=(0.0, 0.28, yaw))
            b.add_cyl((px, py, 2.7), (px, py, 4.4), 0.12, 0.06, "mcit_armor_slate", "frame", segs=8)
            b.add_sphere((px, py, 4.48), 0.14, "mcit_emissive_red", "raw", u_segs=10, v_segs=6)

    # Under-pad heavy structural blast-rib subframe (Z = -6.8 .. -2.8)
    for rx in (-8.5, 0.0, 8.5):
        b.add_box((rx, 0.0, -4.4), (1.2, 20.5, 3.2), "mcit_armor_dark", "mega")
    for ry in (-8.5, 0.0, 8.5):
        b.add_box((0.0, ry, -4.4), (20.5, 1.2, 3.2), "mcit_armor_dark", "mega")

    b.add_socket("pad_center", (0.0, 0.0, 0.0), (0.0, 0.0, 1.0), "pad_edge")
    b.add_collider_box((0.0, 0.0, -1.4), (24.0, 24.0, 2.8))


def _build_hangar_trench_arch_24m(b: McitBuilder) -> None:
    """4. Monumental 24m wide x 14.4m tall faceted stealth-armored capital-ship hangar mouth."""
    # Left & right colossal 45-deg chamfered stealth armor flank pylons (X = +-9.5..14.0, Y = -5.0..+5.0)
    for sx in (-1.0, 1.0):
        pts_xz = [
            (sx * 14.2, 0.0), (sx * 12.6, 15.2),
            (sx * 9.2, 15.2), (sx * 8.4, 11.4),
            (sx * 10.6, 9.0), (sx * 10.6, 0.0),
        ]
        if sx < 0:
            pts_xz = list(reversed(pts_xz))
        b.add_extrude_xz(pts_xz, -5.2, 5.2, "mcit_concrete", "mega")
        # Faceted dark-titanium exterior armor cladding plates + structural ribs
        for ry in (-4.4, 0.0, 4.4):
            b.add_box((sx * 11.8, ry, 7.6), (3.8, 0.85, 15.2), "mcit_armor_dark", "chunky")
        # Inner hangar mouth hazard-amber blast bumpers
        b.add_box((sx * 10.45, -4.6, 3.8), (0.38, 1.1, 7.2), "mcit_hazard_amber", "plate")
        # Glowing vertical cyan atmospheric containment emitter strips lining the mouth!
        b.add_box((sx * 10.52, -4.95, 5.2), (0.20, 0.24, 9.6), "mcit_emissive_cyan", "raw")
        b.add_box((sx * 10.52, +4.95, 5.2), (0.20, 0.24, 9.6), "mcit_emissive_cyan", "raw")

    # Massive upper armored lintel & faceted stealth brow (Z = 11.2 .. 15.6)
    pts_top = [
        (-13.8, 15.6), (13.8, 15.6),
        (12.2, 11.6), (9.4, 11.2),
        (-9.4, 11.2), (-12.2, 11.6),
    ]
    b.add_extrude_xz(pts_top, -5.4, 5.4, "mcit_armor_dark", "mega")
    # Partially raised heavy ribbed armored blast shutter blades under lintel (Z = 9.8..11.4)
    for k in range(5):
        bx = -8.4 + k * 4.2
        b.add_box((bx, -3.6, 10.65), (3.8, 0.95, 1.45), "mcit_armor_slate", "chunky")
        b.add_box((bx, -4.12, 10.2), (3.4, 0.16, 0.24), "mcit_hazard_amber", "frame")

    # Piercing horizontal cyan containment strip & floodlight bank across the arch throat
    b.add_box((0.0, -5.25, 11.05), (19.2, 0.28, 0.28), "mcit_emissive_cyan", "raw")
    for fx in (-7.2, -2.4, 2.4, 7.2):
        b.add_box((fx, -4.4, 11.12), (2.6, 0.72, 0.22), "mcit_emissive_skybeam", "raw")

    # Upper canted armored flight-control observation gallery overlooking the hangar mouth (Z = 12.6..14.6)
    b.add_box((0.0, -5.55, 13.6), (16.4, 1.35, 2.15), "mcit_armor_slate", "chunky")
    b.add_screen_quad((0.0, -6.26, 13.65), 14.8, 1.25, "mcit_tower_slit_lit", facing="-Y", tilt_x=-0.16)
    for mx in (-6.0, -3.0, 0.0, 3.0, 6.0):
        b.add_box((mx, -6.22, 13.65), (0.28, 0.36, 1.55), "mcit_armor_dark", "frame", rot=(-0.16, 0.0, 0.0))

    # Red aviation beacons on upper flanks
    for sx in (-1.0, 1.0):
        b.add_box((sx * 12.6, -5.1, 15.8), (0.55, 0.55, 0.45), "mcit_emissive_red", "raw")

    b.add_socket("hangar_front", (0.0, -5.2, 0.0), (0.0, -1.0, 0.0), "door_portal")
    b.add_socket("hangar_rear", (0.0, 5.2, 0.0), (0.0, 1.0, 0.0), "door_portal")
    b.add_collider_box((-11.8, 0.0, 7.6), (4.6, 10.4, 15.2))
    b.add_collider_box((+11.8, 0.0, 7.6), (4.6, 10.4, 15.2))
    b.add_collider_box((0.0, 0.0, 13.4), (24.0, 10.8, 4.4))


def _build_approach_holo_pylon(b: McitBuilder) -> None:
    """5. Dramatic 18m cantilevered approach-corridor beacon arm projecting crisp red & cyan holo guide rails."""
    # Heavy anchored armored deck plinth
    b.add_prism(_chamfer_rect(1.8, 2.2, 0.45), -2.4, 1.8, "mcit_concrete", "chunky")
    b.add_prism(_chamfer_rect(1.5, 1.9, 0.35), 1.8, 4.6, "mcit_armor_dark", "chunky")
    # Sleek forward-cantilevered 14m lattice truss emitter arm jutting toward -Y over the gorge!
    b.add_beam((-0.65, 0.4, 4.2), (-0.42, -13.5, 5.4), 0.36, 0.44, "mcit_armor_dark", "frame")
    b.add_beam((+0.65, 0.4, 4.2), (+0.42, -13.5, 5.4), 0.36, 0.44, "mcit_armor_dark", "frame")
    b.add_beam((0.0, 0.6, 2.2), (0.0, -12.6, 4.6), 0.42, 0.42, "mcit_armor_slate", "frame")
    for k in range(6):
        y = -1.2 - k * 2.0
        z = 4.3 + k * 0.18
        b.add_box((0.0, y, z), (1.35 - k * 0.06, 0.22, 0.22), "mcit_armor_slate", "frame")
        b.add_beam((-0.55, y, z), (0.0, y + 1.0, z - 1.25), 0.14, 0.14, "mcit_armor_dark", "fine")
        b.add_beam((+0.55, y, z), (0.0, y + 1.0, z - 1.25), 0.14, 0.14, "mcit_armor_dark", "fine")
    # Armored tip holographic projector head
    b.add_box((0.0, -13.8, 5.4), (1.85, 2.1, 1.35), "mcit_armor_dark", "plate")
    b.add_box((0.0, -14.8, 5.65), (1.55, 0.24, 0.32), "mcit_emissive_red", "raw")
    b.add_box((0.0, -14.8, 5.05), (1.55, 0.24, 0.32), "mcit_emissive_cyan", "raw")
    # Built-in projecting glowing red & cyan holographic guide beams & floating chevron bracket!
    b.add_cyl((0.0, -14.9, 5.65), (0.0, -28.0, 5.65), 0.12, 0.08, "mcit_holo_red", "raw", segs=8)
    b.add_cyl((0.0, -14.9, 5.05), (0.0, -28.0, 5.05), 0.10, 0.07, "mcit_holo_cyan", "raw", segs=8)
    for ky in (-18.5, -23.0, -27.2):
        b.add_box((0.0, ky, 5.35), (2.4, 0.12, 0.12), "mcit_holo_red", "raw")
        b.add_box((-1.2, ky, 5.35), (0.12, 0.12, 1.2), "mcit_holo_cyan", "raw")
        b.add_box((+1.2, ky, 5.35), (0.12, 0.12, 1.2), "mcit_holo_cyan", "raw")
    b.add_collider_box((0.0, -6.5, 3.2), (2.8, 16.0, 6.2))


def _build_overhead_gantry_boom(b: McitBuilder) -> None:
    """6. Massive 24m lattice-truss overhead shipyard/hangar gantry crane boom suspended beneath ceilings."""
    # Upper twin mounting bogie saddles (Z = -0.5 .. 0.0)
    for gx in (-9.5, 0.0, 9.5):
        b.add_box((gx, 0.0, -0.35), (2.6, 3.2, 0.70), "mcit_armor_dark", "chunky")
        b.add_box((gx, 0.0, -0.75), (2.2, 2.8, 0.24), "mcit_hazard_amber", "plate")
    # 4 Longitudinal main steel box-truss chords spanning X = -12.0 .. +12.0, Z = -2.8 .. -0.8
    for sy in (-1.25, 1.25):
        for sz in (-0.95, -2.75):
            b.add_box((0.0, sy, sz), (24.0, 0.34, 0.34), "mcit_armor_dark", "frame")
    # Dense triangular Warren lattice web struts along the 24m span
    for i in range(12):
        x0 = -11.5 + i * 2.0
        x1 = x0 + 2.0
        for sy in (-1.25, 1.25):
            b.add_beam((x0, sy, -0.95), (x1, sy, -2.75), 0.18, 0.18, "mcit_armor_slate", "frame")
            b.add_beam((x0, sy, -2.75), (x1, sy, -0.95), 0.14, 0.14, "mcit_armor_dark", "fine")
        b.add_box((x0, 0.0, -0.95), (0.22, 2.5, 0.22), "mcit_armor_slate", "frame")
        b.add_box((x0, 0.0, -2.75), (0.22, 2.5, 0.22), "mcit_armor_dark", "frame")
    # Suspended traveling armored grapple trolley + twin hydraulic hoist claws at X = +2.5
    tx = 2.5
    b.add_box((tx, 0.0, -3.25), (3.8, 2.9, 1.15), "mcit_armor_dark", "chunky")
    b.add_box((tx, 0.0, -3.05), (3.95, 0.32, 0.28), "mcit_hazard_amber", "plate")
    for sx in (-1.2, 1.2):
        b.add_cyl((tx + sx, 0.0, -3.8), (tx + sx, 0.0, -5.6), 0.14, 0.12, "mcit_armor_slate", "frame", segs=10)
        b.add_box((tx + sx, 0.0, -5.85), (0.75, 1.65, 0.55), "mcit_armor_dark", "plate")
        b.add_box((tx + sx, -0.85, -5.85), (0.45, 0.12, 0.22), "mcit_emissive_amber", "raw")
    # High-output downward-facing industrial cyan/white hangar floodlight banks under the gantry!
    for fx in (-8.0, -3.0, 8.0):
        b.add_box((fx, 0.0, -3.05), (2.4, 1.15, 0.36), "mcit_armor_dark", "plate")
        b.add_box((fx, 0.0, -3.26), (2.1, 0.82, 0.10), "mcit_emissive_skybeam", "raw")
    b.add_socket("mount_top", (0.0, 0.0, 0.0), (0.0, 0.0, 1.0), "roof_mount")
    b.add_collider_box((0.0, 0.0, -2.0), (24.0, 3.2, 4.0))


def _build_skybeam_beacon_tower(b: McitBuilder) -> None:
    """7. Tall 28m faceted armored atmospheric transponder monolith emitting a soaring vertical skybeam."""
    # Heavy octagonal brutalist concrete base plinth
    b.add_tapered_prism(_chamfer_rect(4.8, 4.8, 1.3), _chamfer_rect(3.4, 3.4, 0.9), -2.5, 5.0, "mcit_concrete", "mega")
    # Faceted stealth armored main shaft (Z = 5.0 .. 22.0)
    b.add_tapered_prism(_chamfer_rect(3.2, 3.2, 0.85), _chamfer_rect(2.1, 2.1, 0.55), 5.0, 22.0, "mcit_armor_dark", "chunky")
    # 4 Dramatic swept armored vertical cooling/antenna fins around the spire
    for s in range(4):
        ang = s * math.pi * 0.5
        ca, sa = math.cos(ang), math.sin(ang)
        m = Matrix.Rotation(ang, 4, "Z")
        for z_seg, r_out, h_seg in ((6.0, 4.2, 6.5), (14.5, 3.5, 6.0), (22.5, 2.8, 5.5)):
            pts = [(1.6, -0.32), (r_out, -0.18), (r_out, 0.18), (1.6, 0.32)]
            b.add_prism(pts, z_seg, z_seg + h_seg, "mcit_armor_slate", "chunky", matrix=m)
            # Glowing vertical cyan conduit edge along outer fin lip
            b.add_box((ca * (r_out + 0.06), sa * (r_out + 0.06), z_seg + h_seg * 0.5), (0.14, 0.18, h_seg * 0.82), "mcit_emissive_cyan", "raw", rot=(0.0, 0.0, ang))
    # Crown collimating aperture rings & red aviation obstruction beacons
    for zr, rr in ((23.2, 2.4), (25.0, 2.1), (26.8, 1.85)):
        b.add_oct_ring(0.0, 0.0, rr, rr - 0.45, zr, zr + 0.55, "mcit_armor_slate", "plate", segs=8)
    for sx in (-1.0, 1.0):
        b.add_sphere((sx * 2.4, 0.0, 27.6), 0.24, "mcit_emissive_red", "raw", u_segs=10, v_segs=6)
        b.add_sphere((0.0, sx * 2.4, 27.6), 0.24, "mcit_emissive_red", "raw", u_segs=10, v_segs=6)
    # High-intensity skybeam emitter core dish + vertical emitter shaft stub (composer extends skybeam 180m into clouds!)
    b.add_cyl((0.0, 0.0, 22.0), (0.0, 0.0, 27.2), 1.25, 1.15, "mcit_emissive_skybeam", "raw", segs=16)
    b.add_cyl((0.0, 0.0, 27.2), (0.0, 0.0, 46.0), 0.65, 0.38, "mcit_holo_cyan", "raw", segs=16, cap=False)
    b.add_socket("base", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), "roof_mount")
    b.add_collider_box((0.0, 0.0, 14.0), (8.0, 8.0, 28.0))


def _build_control_monolith_tower(b: McitBuilder) -> None:
    """8. Iconic 36m tall sloped stealth-faceted flight-control & fleet-command citadel spire."""
    # Monolithic battered brutalist base (Z = -3.0 .. 10.0)
    b.add_tapered_prism(_chamfer_rect(7.4, 6.4, 1.8), _chamfer_rect(6.2, 5.4, 1.5), -3.0, 10.0, "mcit_concrete", "mega")
    # Mid stealth-armored faceted command shaft (Z = 10.0 .. 23.5) with dramatic forward rake
    b.add_tapered_prism(_chamfer_rect(6.0, 5.2, 1.4), _chamfer_rect(5.0, 4.4, 1.1), 10.0, 23.5, "mcit_armor_dark", "mega")
    # Heavy vertical chamfered armor spine ribs on all 4 sides
    for sx in (-1.0, 1.0):
        b.add_box((sx * 5.8, 0.0, 14.5), (1.2, 2.4, 24.0), "mcit_armor_slate", "chunky")
        b.add_box((sx * 6.45, 0.0, 15.0), (0.14, 0.28, 18.0), "mcit_emissive_cyan", "raw")
    # Recessed illuminated tactical slit windows on mid-tier command decks
    for zs in (13.5, 17.5, 21.0):
        b.add_screen_quad((0.0, -5.05 + (zs - 10.0) * 0.055, zs), 6.2, 1.05, "mcit_tower_slit_lit", facing="-Y")
        b.add_screen_quad((0.0, +5.05 - (zs - 10.0) * 0.055, zs), 6.2, 1.05, "mcit_tower_slit_lit", facing="+Y")

    # Iconic flared wraparound canted panoramic Flight-Control Bridge Deck (Z = 23.5 .. 29.8)!
    b.add_tapered_prism(_chamfer_rect(5.2, 4.6, 1.1), _chamfer_rect(7.8, 6.6, 1.8), 23.5, 25.0, "mcit_armor_slate", "mega")
    # Glowing bridge deck interior core behind canted armored glass mullions
    b.add_prism(_chamfer_rect(5.8, 4.8, 1.3), 25.0, 28.4, "mcit_armor_dark", "plate")
    b.add_screen_quad((0.0, -6.55, 26.7), 10.6, 2.9, "mcit_tower_slit_lit", facing="-Y", tilt_x=-0.18)
    b.add_screen_quad((0.0, +6.55, 26.7), 10.6, 2.9, "mcit_tower_slit_lit", facing="+Y", tilt_x=-0.18)
    b.add_screen_quad((-7.65, 0.0, 26.7), 8.2, 2.9, "mcit_tower_slit_lit", facing="-X", tilt_x=-0.18)
    b.add_screen_quad((+7.65, 0.0, 26.7), 8.2, 2.9, "mcit_tower_slit_lit", facing="+X", tilt_x=-0.18)
    # Canted armored titanium bridge mullions framing the 360-deg control gallery
    for mx in (-5.2, -2.6, 0.0, 2.6, 5.2):
        for sy in (-1.0, 1.0):
            b.add_beam((mx, sy * 6.25, 24.8), (mx, sy * 7.05, 28.6), 0.36, 0.48, "mcit_armor_dark", "frame")
    # Heavy stealth armored overhanging bridge roof crown (Z = 28.4 .. 31.4)
    b.add_tapered_prism(_chamfer_rect(8.4, 7.2, 1.9), _chamfer_rect(6.2, 5.2, 1.4), 28.4, 31.4, "mcit_armor_dark", "mega")
    b.add_oct_ring(0.0, 0.0, 8.2, 7.8, 28.35, 28.60, "mcit_emissive_cyan", "raw", segs=8)

    # Rooftop phased-array radar dome, armored comms spires & red aviation strobes (Z = 31.4 .. 39.5)
    b.add_prism(_chamfer_rect(3.2, 2.6, 0.7), 31.4, 33.4, "mcit_armor_slate", "chunky")
    b.add_cyl((-2.2, 0.0, 33.2), (-2.2, 0.0, 39.8), 0.24, 0.07, "mcit_armor_slate", "frame", segs=10)
    b.add_cyl((+2.2, 0.0, 33.2), (+2.2, 0.0, 38.2), 0.18, 0.06, "mcit_armor_slate", "frame", segs=10)
    b.add_box((0.0, -1.8, 34.4), (3.4, 0.42, 1.45), "mcit_armor_dark", "plate", rot=(0.24, 0.0, 0.0))
    b.add_sphere((-2.2, 0.0, 39.95), 0.24, "mcit_emissive_red", "raw", u_segs=10, v_segs=6)
    b.add_sphere((+2.2, 0.0, 38.35), 0.20, "mcit_emissive_red", "raw", u_segs=10, v_segs=6)

    b.add_socket("base", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), "tier")
    b.add_collider_box((0.0, 0.0, 18.0), (14.8, 12.8, 36.0))


def _build_garrison_block_16m(b: McitBuilder) -> None:
    """9. Angled faceted brutalist sci-fi barracks/ops superstructure block (16m x 16m x 14.4m)."""
    # Main battered trapezoidal brutalist fortress block
    b.add_tapered_prism(_chamfer_rect(8.2, 8.2, 1.8), _chamfer_rect(7.2, 7.2, 1.5), -3.0, 14.4, "mcit_concrete", "mega")
    # Heavy vertical dark-titanium armor buttress ribs on all 4 facades
    for pos in (-4.6, 0.0, 4.6):
        for sy in (-1.0, 1.0):
            b.add_beam((pos, sy * 8.15, 0.0), (pos, sy * 7.25, 14.4), 0.95, 0.85, "mcit_armor_dark", "chunky")
            b.add_beam((sy * 8.15, pos, 0.0), (sy * 7.25, pos, 14.4), 0.85, 0.95, "mcit_armor_dark", "chunky")
    # Horizontal armored belt cornice at mid-height & roofline
    b.add_prism(_chamfer_rect(7.95, 7.95, 1.65), 6.8, 7.7, "mcit_armor_slate", "chunky")
    b.add_prism(_chamfer_rect(7.55, 7.55, 1.55), 13.7, 14.6, "mcit_armor_dark", "chunky")
    # Recessed illuminated armored slit viewports (mapped with citadel_tower_slits.png!)
    for zs in (3.6, 10.6):
        y_off = 7.95 - zs * 0.068
        for bx in (-2.3, 2.3):
            b.add_screen_quad((bx, -y_off, zs), 3.3, 1.25, "mcit_tower_slit_lit", facing="-Y")
            b.add_screen_quad((bx, +y_off, zs), 3.3, 1.25, "mcit_tower_slit_lit", facing="+Y")
            b.add_screen_quad((-y_off, bx, zs), 3.3, 1.25, "mcit_tower_slit_lit", facing="-X")
            b.add_screen_quad((+y_off, bx, zs), 3.3, 1.25, "mcit_tower_slit_lit", facing="+X")
    # Rooftop armored HVAC louver penthouses & comms array
    for sx in (-3.2, 3.2):
        b.add_box((sx, 2.2, 15.65), (4.2, 5.2, 2.1), "mcit_armor_dark", "chunky")
        b.add_louver_bank((sx, -0.42, 15.65), 3.4, 1.45, depth=0.25, blades=6)
    b.add_box((0.0, -3.5, 15.1), (8.4, 3.6, 1.0), "mcit_armor_slate", "plate")
    b.add_box((0.0, -7.45, 14.15), (9.6, 0.20, 0.22), "mcit_emissive_cyan", "raw")

    b.add_socket("roof", (0.0, 0.0, 14.4), (0.0, 0.0, 1.0), "tier")
    b.add_collider_box((0.0, 0.0, 7.2), (16.0, 16.0, 14.4))


def _build_armored_skybridge_16m(b: McitBuilder) -> None:
    """10. Enclosed 16m faceted titanium-and-glass glowing transit skywalk tube."""
    # Floor & roof heavy faceted octagonal armored truss decks spanning X = -8.0 .. +8.0
    b.add_box((0.0, 0.0, 0.35), (16.0, 4.6, 0.70), "mcit_armor_dark", "chunky")
    b.add_box((0.0, 0.0, 4.05), (16.0, 4.2, 0.70), "mcit_armor_dark", "chunky")
    # Underbelly chamfered armored keel + glowing cyan navigation strip
    b.add_tapered_prism([(-7.8, -1.2), (7.8, -1.2), (7.8, 1.2), (-7.8, 1.2)],
                        [(-7.8, -2.2), (7.8, -2.2), (7.8, 2.2), (-7.8, 2.2)], -0.95, 0.0, "mcit_armor_slate", "chunky")
    b.add_box((0.0, 0.0, -1.02), (14.4, 0.32, 0.14), "mcit_emissive_cyan", "raw")
    # Canted side armored glazing bands + interior walkway glow strip
    for sy in (-1.0, 1.0):
        b.add_box((0.0, sy * 2.18, 2.20), (15.4, 0.12, 2.65), "mcit_glass", "raw", rot=(sy * 0.12, 0.0, 0.0))
        b.add_box((0.0, sy * 1.85, 3.62), (15.0, 0.18, 0.12), "mcit_emissive_warm", "raw")
    # External faceted octagonal exo-rib structural frames every 4.0m
    for rx in (-7.6, -4.0, 0.0, 4.0, 7.6):
        for sy in (-1.0, 1.0):
            b.add_beam((rx, sy * 2.38, 0.3), (rx, sy * 2.15, 4.1), 0.42, 0.42, "mcit_armor_slate", "chunky")
        b.add_box((rx, 0.0, 4.42), (0.55, 4.5, 0.36), "mcit_armor_slate", "chunky")
        b.add_box((rx, 0.0, -0.45), (0.55, 4.7, 0.45), "mcit_armor_dark", "chunky")
    b.add_socket("end_w", (-8.0, 0.0, 0.0), (-1.0, 0.0, 0.0), "alley_span")
    b.add_socket("end_e", (+8.0, 0.0, 0.0), (+1.0, 0.0, 0.0), "alley_span")
    b.add_collider_box((0.0, 0.0, 2.0), (16.0, 4.8, 5.2))


# ===========================================================================
# CATEGORY 2: ORBITAL DEFENSE WEAPONS, FUEL & SCALE PROPS (6)
# ===========================================================================

def _build_orbital_railgun_battery(b: McitBuilder) -> None:
    """11. Massive octagonal armored dual-rail hypervelocity orbital-defense turret."""
    # Heavy octagonal concrete & titanium armored bunker barbette (Z = -2.5 .. 4.0)
    b.add_tapered_prism(_chamfer_rect(7.2, 7.2, 2.0), _chamfer_rect(6.2, 6.2, 1.7), -2.5, 3.4, "mcit_concrete", "mega")
    b.add_oct_ring(0.0, 0.0, 6.1, 4.8, 3.4, 4.3, "mcit_armor_dark", "chunky", segs=8)
    b.add_oct_ring(0.0, 0.0, 5.6, 5.2, 4.2, 4.45, "mcit_hazard_amber", "plate", segs=8)
    # Massive faceted stealth-armored turret casemate house (Z = 4.2 .. 9.6)
    b.add_tapered_prism(_chamfer_rect(5.4, 6.4, 1.5), _chamfer_rect(4.2, 5.0, 1.2), 4.2, 9.4, "mcit_armor_dark", "mega")
    # Armored side heat-radiator capacitor wings & recoil housings
    for sx in (-1.0, 1.0):
        b.add_box((sx * 5.2, 0.8, 6.6), (1.8, 6.8, 3.2), "mcit_armor_slate", "chunky")
        for ry in (-1.8, -0.4, 1.0, 2.4):
            b.add_box((sx * 6.2, ry, 6.6), (0.35, 0.72, 2.6), "mcit_armor_dark", "frame")
            b.add_box((sx * 6.38, ry, 6.6), (0.08, 0.45, 2.1), "mcit_emissive_cyan", "raw")
    # Fire-control targeting optic pod mounted on turret brow
    b.add_box((2.8, -3.4, 9.8), (1.8, 2.4, 1.5), "mcit_armor_slate", "plate")
    b.add_box((2.8, -4.65, 9.8), (1.35, 0.16, 0.75), "mcit_emissive_red", "raw")

    # Twin Colossal 18m-long Hypervelocity Electromagnetic Railgun Barrels elevated at 32 deg toward -Y!
    elev = math.radians(32.0)
    dir_v = Vector((0.0, -math.cos(elev), math.sin(elev)))
    up_v = Vector((0.0, math.sin(elev), math.cos(elev)))
    for sx in (-1.35, +1.35):
        p_base = Vector((sx, -1.2, 7.2))
        p_tip = p_base + dir_v * 18.5
        # Upper & lower electromagnetic accelerator rails with glowing cyan plasma channel between them!
        b.add_beam(tuple(p_base + up_v * 0.42), tuple(p_tip + up_v * 0.34), 0.72, 0.42, "mcit_armor_slate", "chunky")
        b.add_beam(tuple(p_base - up_v * 0.42), tuple(p_tip - up_v * 0.34), 0.72, 0.42, "mcit_armor_dark", "chunky")
        b.add_beam(tuple(p_base + dir_v * 1.5), tuple(p_tip - dir_v * 0.4), 0.24, 0.18, "mcit_emissive_cyan", "raw")
        # Segmented electromagnetic induction coil collars along the 18m barrel
        for k in range(7):
            c = p_base + dir_v * (2.6 + k * 2.25)
            b.add_beam(tuple(c - dir_v * 0.24), tuple(c + dir_v * 0.24), 1.05, 1.38, "mcit_armor_dark", "plate")
        # Heavy armored breech recoil hydraulic pistons
        b.add_cyl(tuple(p_base - dir_v * 2.8 - up_v * 0.8), tuple(p_base + dir_v * 3.8 - up_v * 0.8), 0.26, 0.22, "mcit_armor_slate", "frame", segs=12)

    b.add_socket("base", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), "roof_mount")
    b.add_collider_box((0.0, -2.0, 6.0), (14.0, 18.0, 12.0))


def _build_fuel_reactor_silo_12m(b: McitBuilder) -> None:
    """12. Clustered heavy dark-armored fleet-fuel & coolant containment domes (12m x 12m)."""
    # Heavy chamfered concrete containment basin & blast wall
    b.add_prism(_chamfer_rect(6.0, 6.0, 1.4), -2.0, 0.8, "mcit_concrete", "mega")
    b.add_oct_ring(0.0, 0.0, 5.9, 5.3, 0.8, 2.2, "mcit_armor_dark", "chunky", segs=8)
    # Twin colossal ribbed deuterium containment spheres on armored cradle legs
    for sx in (-2.6, 2.6):
        b.add_sphere((sx, -1.2, 4.8), 2.55, "mcit_hull_plated", "sculpt", u_segs=20, v_segs=14)
        for z_ring in (3.6, 4.8, 6.0):
            r_r = math.sqrt(max(0.1, 2.62 ** 2 - (z_ring - 4.8) ** 2))
            b.add_oct_ring(sx, -1.2, r_r + 0.14, r_r - 0.05, z_ring - 0.12, z_ring + 0.12, "mcit_armor_dark", "frame", segs=12)
        for ang_d in (45, 135, 225, 315):
            a = math.radians(ang_d)
            b.add_beam((sx + math.cos(a) * 2.1, -1.2 + math.sin(a) * 2.1, 0.8), (sx + math.cos(a) * 1.4, -1.2 + math.sin(a) * 1.4, 3.2), 0.35, 0.35, "mcit_armor_slate", "frame")
        b.add_box((sx, -3.85, 4.8), (0.28, 0.18, 2.2), "mcit_emissive_cyan", "raw")
    # Twin tall vertical coolant & steam exhaust towers at rear (+Y)
    for sx in (-2.4, 2.4):
        b.add_cyl((sx, 3.1, 0.8), (sx, 3.1, 10.6), 1.45, 1.32, "mcit_armor_dark", "chunky", segs=16)
        b.add_oct_ring(sx, 3.1, 1.65, 1.35, 9.6, 10.8, "mcit_armor_slate", "plate", segs=12)
        b.add_oct_ring(sx, 3.1, 1.55, 1.38, 5.2, 5.6, "mcit_hazard_amber", "plate", segs=12)
        b.add_pipe_flanged((sx, -1.2, 7.3), (sx, 3.1, 7.3), 0.34, "mcit_armor_slate", "mcit_armor_dark", flanges=3)
    # Overhead bridge manifold connecting left & right spheres + warning beacon
    b.add_pipe_flanged((-2.6, -1.2, 7.6), (2.6, -1.2, 7.6), 0.38, "mcit_hull_plated", "mcit_armor_slate", flanges=4)
    b.add_sphere((0.0, 3.1, 10.9), 0.22, "mcit_emissive_amber", "raw", u_segs=10, v_segs=6)
    b.add_collider_box((0.0, 0.0, 5.4), (12.0, 12.0, 10.8))


def _build_blast_deflector_16m(b: McitBuilder) -> None:
    """13. Colossal 16m wide x 6.4m tall hydraulically angled multi-rib jet-blast armor shield."""
    # Heavy anchored deck track plinth
    b.add_box((0.0, 0.0, 0.35), (16.0, 5.2, 0.70), "mcit_concrete", "mega")
    b.add_box((0.0, -2.55, 0.42), (15.6, 0.24, 0.38), "mcit_hazard_amber", "plate")
    # 4 Segmented heavy canted blast-deflector armor leaves angled at 48 deg!
    tilt = math.radians(-42.0)
    for k in range(4):
        bx = -5.85 + k * 3.90
        b.add_box((bx, -0.35, 3.35), (3.55, 0.62, 6.8), "mcit_hull_plated", "chunky", rot=(tilt, 0.0, 0.0))
        # Scorched recessed deflector louvers & horizontal armor ribs on front face
        for rz in (-2.2, -0.7, 0.8, 2.3):
            p = Vector((bx, -0.35, 3.35)) + Euler((tilt, 0.0, 0.0), "XYZ").to_matrix() @ Vector((0.0, -0.36, rz))
            b.add_box(tuple(p), (3.15, 0.20, 0.32), "mcit_armor_slate", "frame", rot=(tilt, 0.0, 0.0))
        # Heavy rear hydraulic actuator struts bracing the shield against thruster exhaust!
        b.add_cyl((bx - 0.9, 2.2, 0.65), (bx - 0.9, 0.2, 4.6), 0.24, 0.18, "mcit_armor_slate", "frame", segs=12)
        b.add_cyl((bx + 0.9, 2.2, 0.65), (bx + 0.9, 0.2, 4.6), 0.24, 0.18, "mcit_armor_slate", "frame", segs=12)
        b.add_box((bx, 2.1, 0.9), (2.4, 0.85, 0.75), "mcit_armor_dark", "plate")
    # Upper warning beacon strobes along crest
    for bx in (-7.2, 0.0, 7.2):
        b.add_box((bx, 1.85, 6.15), (0.65, 0.45, 0.38), "mcit_armor_dark", "plate")
        b.add_box((bx, 1.55, 6.22), (0.48, 0.18, 0.22), "mcit_emissive_amber", "raw")
    b.add_collider_box((0.0, 0.2, 3.1), (16.0, 5.2, 6.2))


def _build_deck_flood_pylon(b: McitBuilder) -> None:
    """14. Sleek 12m forward-canted dark-titanium armored apron light mast."""
    b.add_tapered_prism(_chamfer_rect(1.1, 1.2, 0.28), _chamfer_rect(0.75, 0.85, 0.18), -1.0, 1.8, "mcit_concrete", "chunky")
    b.add_box((0.0, -0.82, 1.35), (0.72, 0.18, 0.28), "mcit_emissive_amber", "raw")
    # Forward-canted armored spine mast (Z = 1.6 .. 12.2)
    b.add_beam((0.0, 0.2, 1.6), (0.0, -1.6, 11.8), 0.68, 0.92, "mcit_armor_dark", "chunky")
    b.add_beam((0.0, 0.6, 1.6), (0.0, -0.9, 10.6), 0.36, 0.42, "mcit_armor_slate", "frame")
    # Angled twin high-output cool-cyan floodlight visor head
    b.add_box((0.0, -2.25, 11.85), (3.4, 1.55, 0.95), "mcit_armor_dark", "plate", rot=(0.45, 0.0, 0.0))
    b.add_box((0.0, -2.55, 11.45), (2.9, 0.72, 0.14), "mcit_emissive_skybeam", "raw", rot=(0.45, 0.0, 0.0))
    b.add_sphere((0.0, -1.65, 12.55), 0.18, "mcit_emissive_red", "raw", u_segs=10, v_segs=6)
    b.add_collider_box((0.0, -0.8, 6.2), (3.4, 3.6, 12.4))


def _build_corvette_docked_prop(b: McitBuilder) -> None:
    """15. Sleek angular 42m stealth military corvette / gunship silhouette for monumental scale contrast."""
    # Central faceted arrowhead stealth fuselage (Y = -21.0 nose .. +21.0 engines, resting on gear at Z = 0!)
    # Lower hull keel (Z = 2.6 .. 5.2)
    hull_bot = [
        (0.0, -21.0), (4.6, -8.0), (6.4, 6.0), (5.2, 18.5),
        (-5.2, 18.5), (-6.4, 6.0), (-4.6, -8.0),
    ]
    hull_mid = [
        (0.0, -22.2), (6.2, -7.2), (8.2, 7.0), (6.8, 19.2),
        (-6.8, 19.2), (-8.2, 7.0), (-6.2, -7.2),
    ]
    hull_top = [
        (0.0, -17.5), (3.8, -6.0), (5.2, 8.0), (4.4, 18.0),
        (-4.4, 18.0), (-5.2, 8.0), (-3.8, -6.0),
    ]
    b.add_tapered_prism(hull_bot, hull_mid, 2.5, 4.9, "mcit_armor_dark", "plate")
    b.add_tapered_prism(hull_mid, hull_top, 4.9, 7.6, "mcit_corvette_hull", "plate")

    # Recessed stealth armored forward bridge canopy & dorsal spine
    bridge_bot = [(-2.6, -7.5), (2.6, -7.5), (3.2, 4.5), (-3.2, 4.5)]
    bridge_top = [(-1.8, -5.8), (1.8, -5.8), (2.4, 3.8), (-2.4, 3.8)]
    b.add_tapered_prism(bridge_bot, bridge_top, 7.5, 9.6, "mcit_armor_slate", "plate")
    # Glowing cyan-tinted cockpit visor slit
    b.add_box((0.0, -6.95, 8.45), (3.6, 0.35, 0.65), "mcit_emissive_cyan", "raw", rot=(-0.42, 0.0, 0.0))
    # Dorsal sensor fin, twin canted stealth tail stabilizers & armored hull ribs
    b.add_extrude_yz([(4.5, 7.5), (16.0, 7.5), (17.2, 11.2), (8.5, 10.2)], -0.48, 0.48, "mcit_armor_dark", "plate")
    for sx in (-1.0, 1.0):
        # Canted twin stealth tail fins
        b.add_box((sx * 5.8, 15.2, 8.8), (0.38, 6.4, 3.6), "mcit_armor_slate", "plate", rot=(0.0, sx * 0.42, 0.0))
        # Forward stealth sensor chines & glowing side formation strips
        b.add_box((sx * 4.9, -9.8, 5.2), (0.28, 8.6, 0.32), "mcit_armor_slate", "frame", rot=(0.0, 0.0, sx * -0.26))
        b.add_box((sx * 6.85, 1.2, 5.35), (0.14, 7.8, 0.16), "mcit_emissive_cyan", "raw")
        # Dorsal recessed cooling louver panels
        b.add_box((sx * 2.6, 8.5, 7.65), (1.8, 5.4, 0.24), "mcit_armor_dark", "plate")
    # Twin nose forward-swept stealth canard/wing sponsons (total wingspan ~26m!)
    for sx in (-1.0, 1.0):
        wing_pts = [
            (sx * 6.5, -2.0), (sx * 13.4, 4.2), (sx * 13.8, 12.8),
            (sx * 11.6, 15.0), (sx * 6.8, 14.5),
        ]
        if sx < 0:
            wing_pts = list(reversed(wing_pts))
        b.add_prism(wing_pts, 4.2, 5.4, "mcit_corvette_hull", "plate")
        # Wingtip armored thruster / railgun pod + red/green nav strobe
        b.add_box((sx * 13.2, 8.6, 4.8), (1.8, 9.2, 1.65), "mcit_armor_dark", "chunky")
        b.add_box((sx * 14.15, 4.8, 4.8), (0.18, 0.65, 0.24), "mcit_emissive_red" if sx < 0 else "mcit_emissive_cyan", "raw")
        # Twin ventral nose chin rail-cannons
        b.add_cyl((sx * 2.2, -13.5, 2.3), (sx * 2.2, -20.5, 2.1), 0.22, 0.16, "mcit_armor_slate", "frame", segs=10)
        # Wing-mounted glowing blue engine nacelles (rear)
        b.add_box((sx * 9.8, 16.2, 5.2), (3.2, 6.2, 2.6), "mcit_armor_dark", "chunky")
        b.add_box((sx * 9.8, 19.35, 5.2), (2.4, 0.24, 1.75), "mcit_emissive_cyan", "raw")

    # Triple massive stern capital-grade vectored engine exhaust housings (Y = +19.2)
    for ex, ez, r_e in ((-3.2, 5.2, 1.55), (0.0, 5.6, 1.85), (+3.2, 5.2, 1.55)):
        b.add_cyl((ex, 17.5, ez), (ex, 20.6, ez), r_e * 1.15, r_e, "mcit_armor_dark", "chunky", segs=12)
        b.add_cyl((ex, 20.4, ez), (ex, 20.72, ez), r_e * 0.82, r_e * 0.78, "mcit_emissive_cyan", "raw", segs=12)

    # Dorsal tactical hull accent stripes (amber/slate military markings)
    b.add_box((0.0, -11.5, 6.8), (2.2, 5.5, 0.14), "mcit_hazard_amber", "raw", rot=(0.18, 0.0, 0.0))

    # 4 Deployed articulated hydraulic landing gear struts resting squarely at Z = 0.0!
    gear_pos = [(-3.4, -10.5), (+3.4, -10.5), (-5.8, +10.2), (+5.8, +10.2)]
    for gx, gy in gear_pos:
        b.add_box((gx, gy, 0.22), (1.65, 2.25, 0.44), "mcit_armor_dark", "chunky")
        b.add_cyl((gx, gy, 0.44), (gx * 0.88, gy, 3.0), 0.32, 0.28, "mcit_armor_slate", "frame", segs=10)
        b.add_beam((gx, gy - 0.8, 0.45), (gx * 0.82, gy + 0.6, 2.8), 0.18, 0.18, "mcit_armor_dark", "frame")
        b.add_box((gx, gy - 1.12, 0.26), (0.55, 0.10, 0.16), "mcit_emissive_amber", "raw")

    b.add_collider_box((0.0, 0.0, 5.5), (27.0, 42.0, 11.0))


def _build_deck_tractor_and_crew(b: McitBuilder) -> None:
    """16. Armored sci-fi flight-deck tow tug, ordnance loader cart & 4 tiny 1.8m armored deck-crew silhouettes."""
    # --- 1. Armored Low-Profile 6-Wheel Sci-Fi Flight-Deck Tow Tug (centered at X = -2.2, Y = 0) ---
    tx = -2.2
    b.add_tapered_prism(
        [(tx - 1.18, -2.65), (tx + 1.18, -2.65), (tx + 1.18, 2.55), (tx - 1.18, 2.55)],
        [(tx - 1.02, -2.35), (tx + 1.02, -2.35), (tx + 1.06, 2.40), (tx - 1.06, 2.40)],
        0.34, 1.12, "mcit_hull_plated", "plate",
    )
    b.add_tapered_prism(
        [(tx - 0.96, -1.65), (tx + 0.96, -1.65), (tx + 0.96, 0.95), (tx - 0.96, 0.95)],
        [(tx - 0.78, -1.25), (tx + 0.78, -1.25), (tx + 0.82, 0.78), (tx - 0.82, 0.78)],
        1.12, 1.72, "mcit_armor_dark", "plate",
    )
    b.add_box((tx, -1.48, 1.42), (1.56, 0.10, 0.42), "mcit_glass", "raw", rot=(-0.48, 0.0, 0.0))
    b.add_box((tx, 0.0, 0.78), (2.34, 4.4, 0.16), "mcit_hazard_amber", "plate")
    b.add_box((tx, -0.35, 1.80), (0.86, 0.22, 0.14), "mcit_emissive_amber", "raw")
    b.add_box((tx, -2.66, 0.76), (1.65, 0.10, 0.16), "mcit_emissive_skybeam", "raw")
    b.add_box((tx, +2.58, 0.78), (1.45, 0.10, 0.14), "mcit_emissive_red", "raw")
    # 6 Heavy armored wheels + fenders
    for wy in (-1.75, 0.0, 1.75):
        for sx in (-1.15, 1.15):
            b.add_cyl((tx + sx - 0.16, wy, 0.44), (tx + sx + 0.16, wy, 0.44), 0.44, 0.44, "mcit_cable_black", "frame", segs=12)
            b.add_cyl((tx + sx - 0.19, wy, 0.44), (tx + sx + 0.19, wy, 0.44), 0.22, 0.22, "mcit_armor_slate", "fine", segs=8)
    # Forward heavy tow-bar
    b.add_beam((tx, -2.6, 0.45), (tx, -4.6, 0.35), 0.22, 0.18, "mcit_hazard_amber", "frame")

    # --- 2. Wheeled Tactical Ordnance / Smart-Missile Loader Cart (X = +2.4, Y = +0.5) ---
    ox, oy = 2.4, 0.5
    b.add_box((ox, oy, 0.52), (1.85, 3.8, 0.34), "mcit_armor_dark", "plate")
    b.add_box((ox, oy, 0.56), (1.92, 3.6, 0.10), "mcit_hazard_amber", "frame")
    for wy in (-1.3, 1.3):
        for sx in (-0.95, 0.95):
            b.add_cyl((ox + sx - 0.12, oy + wy, 0.32), (ox + sx + 0.12, oy + wy, 0.32), 0.32, 0.32, "mcit_cable_black", "frame", segs=10)
    # 3 Sleek aerospace smart-ordnance missiles cradled on the cart
    for mx in (-0.52, 0.0, 0.52):
        b.add_cyl((ox + mx, oy - 1.5, 1.02), (ox + mx, oy + 1.4, 1.02), 0.18, 0.18, "mcit_armor_slate", "frame", segs=12)
        b.add_cyl((ox + mx, oy - 1.5, 1.02), (ox + mx, oy - 2.05, 1.02), 0.18, 0.02, "mcit_armor_dark", "frame", segs=12)
        b.add_cyl((ox + mx, oy - 0.9, 1.02), (ox + mx, oy - 0.72, 1.02), 0.19, 0.19, "mcit_emissive_cyan", "raw", segs=12)

    # --- 3. Four Sleek Sculpted 1.8m Armored Sci-Fi Flight-Deck Crew Figures (for human scale!) ---
    def add_crew_figure(cx: float, cy: float, yaw_deg: float = 0.0, marshaling: bool = False) -> None:
        yr = math.radians(yaw_deg)
        m = Matrix.Translation((cx, cy, 0.0)) @ Matrix.Rotation(yr, 4, "Z")

        def pt(x: float, y: float, z: float) -> tuple[float, float, float]:
            return tuple(m @ Vector((x, y, z)))

        # Articulated armored boots, calves, knees & thighs (natural tactical stance!)
        for sx in (-1.0, 1.0):
            b.add_box(pt(sx * 0.14, -0.04, 0.06), (0.14, 0.24, 0.12), "mcit_armor_dark", "fine", rot=(0.0, 0.0, yr))
            b.add_cyl(pt(sx * 0.14, 0.0, 0.08), pt(sx * 0.13, -0.02, 0.48), 0.072, 0.082, "mcit_armor_dark", "sculpt", segs=10)
            b.add_sphere(pt(sx * 0.13, -0.03, 0.48), 0.075, "mcit_armor_slate", "sculpt", u_segs=8, v_segs=6)
            b.add_cyl(pt(sx * 0.13, -0.02, 0.48), pt(sx * 0.11, 0.0, 0.90), 0.086, 0.098, "mcit_composite_seat", "sculpt", segs=10)
        # Pelvis, tapered waist & armored aerospace flight-deck chestplate + life-support pack
        b.add_cyl(pt(0.0, 0.0, 0.88), pt(0.0, 0.0, 1.06), 0.17, 0.15, "mcit_armor_dark", "sculpt", segs=10)
        b.add_cyl(pt(0.0, 0.0, 1.06), pt(0.0, 0.0, 1.46), 0.16, 0.22, "mcit_armor_slate", "sculpt", segs=10)
        b.add_cyl(pt(0.0, 0.0, 1.18), pt(0.0, 0.0, 1.38), 0.20, 0.23, "mcit_hazard_amber", "sculpt", segs=10)
        b.add_box(pt(0.0, +0.18, 1.28), (0.28, 0.14, 0.34), "mcit_armor_dark", "fine", rot=(0.0, 0.0, yr))
        # Shoulder pauldrons
        for sx in (-1.0, 1.0):
            b.add_sphere(pt(sx * 0.24, 0.0, 1.42), 0.095, "mcit_armor_slate", "sculpt", u_segs=10, v_segs=6)
        # Neck & sleek sealed aerospace flight helmet with glowing cyan visor
        b.add_cyl(pt(0.0, 0.0, 1.46), pt(0.0, 0.0, 1.56), 0.065, 0.062, "mcit_cable_black", "sculpt", segs=8)
        b.add_sphere(pt(0.0, 0.0, 1.66), 0.135, "mcit_armor_dark", "sculpt", u_segs=12, v_segs=10, scale=(0.92, 1.06, 1.02))
        b.add_sphere(pt(0.0, -0.09, 1.66), 0.095, "mcit_emissive_cyan", "raw", u_segs=10, v_segs=8, scale=(1.05, 0.55, 0.45))
        # Articulated arms (+ glowing amber marshaling wands!)
        if marshaling:
            for sx in (-1.0, 1.0):
                b.add_cyl(pt(sx * 0.24, 0.0, 1.40), pt(sx * 0.44, -0.10, 1.56), 0.056, 0.050, "mcit_composite_seat", "sculpt", segs=8)
                b.add_cyl(pt(sx * 0.44, -0.10, 1.56), pt(sx * 0.54, -0.22, 1.76), 0.050, 0.044, "mcit_armor_dark", "sculpt", segs=8)
                b.add_cyl(pt(sx * 0.54, -0.22, 1.76), pt(sx * 0.64, -0.34, 2.12), 0.026, 0.022, "mcit_emissive_amber", "raw", segs=8)
        else:
            for sx in (-1.0, 1.0):
                b.add_cyl(pt(sx * 0.24, 0.0, 1.40), pt(sx * 0.28, -0.04, 1.12), 0.056, 0.048, "mcit_composite_seat", "sculpt", segs=8)
                b.add_cyl(pt(sx * 0.28, -0.04, 1.12), pt(sx * 0.24, -0.12, 0.88), 0.048, 0.042, "mcit_armor_dark", "sculpt", segs=8)

    add_crew_figure(0.2, -3.2, yaw_deg=12.0, marshaling=True)
    add_crew_figure(-0.2, -1.2, yaw_deg=-25.0, marshaling=False)
    add_crew_figure(1.1, 1.8, yaw_deg=140.0, marshaling=False)
    add_crew_figure(3.8, -1.6, yaw_deg=42.0, marshaling=True)

    b.add_collider_box((0.0, 0.0, 1.1), (8.6, 8.6, 2.2))


# ===========================================================================
# CATEGORY 3: SOARING NAVIGABLE CITADEL INTERIORS (14 parts, >= 0.45m shells!)
# ===========================================================================

def _build_int_hangar_rib_16m(b: McitBuilder) -> None:
    """17. Soaring 16m wide x 12.6m tall angled vaulted interior hangar truss rib (4.0m bay depth)."""
    # Watertight >= 0.65m thick vaulted outer roof shell spanning X = -8.0..+8.0, Y = -2.0..+2.0
    b.add_box((0.0, 0.0, 12.35), (16.6, 4.0, 0.70), "mcit_armor_dark", "mega")
    # Angled vaulted haunch side-roof slopes (X = +-8.0 -> +-4.5, Z = 9.0 -> 12.0)
    for sx in (-1.0, 1.0):
        # Heavy angled structural vault arch rib (0.95m deep along Y = 0)
        pts_xz = [
            (sx * 8.3, 0.0), (sx * 8.3, 12.6),
            (sx * 4.2, 12.6), (sx * 4.2, 11.4),
            (sx * 6.8, 9.2), (sx * 7.2, 0.0),
        ]
        if sx < 0:
            pts_xz = list(reversed(pts_xz))
        b.add_extrude_xz(pts_xz, -0.58, 0.58, "mcit_armor_slate", "mega")
        # Outer watertight side-haunch backing plate
        b.add_box((sx * 7.85, 0.0, 10.6), (0.70, 4.0, 3.6), "mcit_armor_dark", "chunky")
        # Diagonal knee-brace truss & recessed angled industrial cyan/white hangar floodlight strip!
        b.add_beam((sx * 7.2, 0.0, 8.4), (sx * 4.6, 0.0, 11.5), 0.55, 0.48, "mcit_armor_dark", "chunky")
        b.add_box((sx * 5.65, 0.0, 10.2), (0.35, 3.6, 0.22), "mcit_emissive_cyan", "raw", rot=(0.0, sx * 0.72, 0.0))
        # Structural bolt plates along base
        b.add_box((sx * 7.55, 0.0, 0.65), (1.1, 1.6, 1.3), "mcit_armor_dark", "chunky")
        b.add_box((sx * 7.02, 0.0, 0.45), (0.14, 1.4, 0.24), "mcit_hazard_amber", "plate")

    # Central vaulted steel ceiling truss beam + recessed overhead industrial light bays
    b.add_box((0.0, 0.0, 11.65), (9.2, 0.95, 0.85), "mcit_armor_dark", "chunky")
    for lx in (-2.6, 2.6):
        b.add_box((lx, 0.0, 11.92), (1.8, 3.4, 0.16), "mcit_emissive_skybeam", "raw")
    # Overhead crane runway I-beams at Z = 10.6
    for cx in (-4.8, 4.8):
        b.add_box((cx, 0.0, 10.6), (0.42, 4.0, 0.55), "mcit_armor_slate", "frame")

    b.add_socket("bay_n", (0.0, 2.0, 0.0), (0.0, 1.0, 0.0), "wall_edge")
    b.add_socket("bay_s", (0.0, -2.0, 0.0), (0.0, -1.0, 0.0), "wall_edge")
    b.add_collider_box((0.0, 0.0, 12.2), (16.4, 4.0, 1.0))


def _build_int_hangar_wall_8m(b: McitBuilder) -> None:
    """18. Deep boolean-recessed two-storey armored hangar bay wall (8.0m wide x 10.8m tall, >= 0.55m thick!)."""
    # Watertight solid outer armored hull backing (Y = +0.15 .. +0.75, 0.60m thick!)
    b.add_box((0.0, 0.45, 5.4), (8.0, 0.60, 10.8), "mcit_armor_dark", "mega")
    # Heavy vertical blast bulkhead columns at edges & center
    for bx in (-3.85, 0.0, 3.85):
        b.add_box((bx, -0.10, 5.4), (0.72, 0.95, 10.8), "mcit_armor_slate", "chunky")
        b.add_box((bx, -0.58, 2.4), (0.14, 0.08, 3.6), "mcit_emissive_cyan", "raw")
    # Lower storey deeply recessed equipment alcoves & pressurized armored service hatches (Z = 0..4.2)
    b.add_box((0.0, -0.05, 0.35), (8.0, 0.65, 0.70), "mcit_armor_dark", "chunky")
    b.add_box((0.0, -0.38, 0.45), (7.6, 0.12, 0.24), "mcit_hazard_amber", "plate")
    for ax in (-1.95, +1.95):
        # Recessed armored service hatch & flanged conduit manifold
        b.add_box((ax, 0.06, 2.25), (2.8, 0.24, 2.6), "mcit_int_wall", "plate")
        b.add_box((ax, -0.08, 2.25), (2.2, 0.14, 1.9), "mcit_hull_plated", "plate")
        b.add_pipe_flanged((ax - 1.25, -0.18, 0.8), (ax - 1.25, -0.18, 4.0), 0.12, "mcit_armor_dark", "mcit_armor_slate", flanges=3)
        b.add_screen_quad((ax + 0.65, -0.16, 2.35), 0.85, 0.52, "mcit_screen_ops", facing="-Y")
    # Mid-height heavy structural mezzanine & crane-track ledge (Z = 4.2 .. 5.2)
    b.add_box((0.0, -0.25, 4.65), (8.0, 1.15, 0.95), "mcit_armor_dark", "chunky")
    b.add_box((0.0, -0.84, 4.65), (7.6, 0.10, 0.18), "mcit_emissive_amber", "raw")
    # Upper storey canted dark-glass observation gallery window strip (Z = 5.4 .. 8.8)
    for ax in (-1.95, +1.95):
        b.add_screen_quad((ax, -0.12, 7.1), 3.1, 2.6, "mcit_tower_slit_lit", facing="-Y", tilt_x=-0.12)
        b.add_box((ax, -0.22, 8.65), (3.3, 0.55, 0.48), "mcit_armor_slate", "plate")
        b.add_box((ax, -0.22, 5.55), (3.3, 0.55, 0.42), "mcit_armor_slate", "plate")
    # Upper cornice soffit & recessed flood wash (Z = 9.0 .. 10.8)
    b.add_box((0.0, -0.18, 9.9), (8.0, 1.0, 1.8), "mcit_armor_dark", "chunky")
    b.add_socket("edge_w", (-4.0, 0.0, 0.0), (-1.0, 0.0, 0.0), "wall_edge")
    b.add_socket("edge_e", (+4.0, 0.0, 0.0), (+1.0, 0.0, 0.0), "wall_edge")
    b.add_collider_box((0.0, 0.25, 5.4), (8.0, 1.0, 10.8))


def _build_int_blast_gate_8m(b: McitBuilder) -> None:
    """19. Monumental parted octagonal armored hangar pressure bulkhead doorway (5.2m x 4.8m clear opening!)."""
    # Left & right thick armored bulkhead jambs (X = -4.0..-2.6 and +2.6..+4.0, Y = -0.5..+0.5 -> 1.0m thick!)
    for sx in (-1.0, 1.0):
        b.add_box((sx * 3.30, 0.0, 3.60), (1.40, 0.96, 7.20), "mcit_armor_dark", "mega")
        # Chamfered octagonal portal corner gussets (leaving clean 5.2m x 4.8m walkable opening!)
        pts_xz = [(sx * 2.62, 4.80), (sx * 2.62, 3.95), (sx * 1.95, 4.80)]
        if sx < 0:
            pts_xz = list(reversed(pts_xz))
        b.add_extrude_xz(pts_xz, -0.45, 0.45, "mcit_armor_slate", "chunky")
        # Retracted massive interlocking blast-door leaf edge peeking inside pocket
        b.add_box((sx * 2.75, 0.0, 2.35), (0.42, 0.48, 4.55), "mcit_hull_plated", "plate")
        b.add_box((sx * 2.52, -0.26, 2.35), (0.12, 0.10, 4.20), "mcit_hazard_amber", "frame")
        # Heavy hydraulic locking rams on front face
        b.add_cyl((sx * 3.55, -0.58, 1.2), (sx * 3.55, -0.58, 4.8), 0.16, 0.14, "mcit_armor_slate", "frame", segs=12)
        b.add_box((sx * 3.25, -0.54, 4.9), (0.45, 0.18, 0.22), "mcit_emissive_amber", "raw")
    # Heavy armored lintel header (Z = 4.8 .. 7.2)
    b.add_box((0.0, 0.0, 6.0), (8.0, 0.98, 2.40), "mcit_armor_dark", "mega")
    b.add_box((0.0, -0.52, 5.15), (4.8, 0.16, 0.24), "mcit_emissive_cyan", "raw")
    # Flush armored threshold ramp
    b.add_box((0.0, 0.0, 0.03), (5.2, 0.92, 0.06), "mcit_hazard_amber", "raw")

    b.add_socket("portal", (0.0, 0.0, 0.0), (0.0, -1.0, 0.0), "door_portal")
    b.add_collider_box((-3.3, 0.0, 3.6), (1.4, 1.0, 7.2))
    b.add_collider_box((+3.3, 0.0, 3.6), (1.4, 1.0, 7.2))
    b.add_collider_box((0.0, 0.0, 6.0), (8.0, 1.0, 2.4))


def _build_int_seam_rib_pillar(b: McitBuilder) -> None:
    """20. Epic-guide chamfered 4.0m seam-covering interior structural bulkhead rib with vertical light strip."""
    # Main chamfered structural titanium rib column (Z = 0.0 .. 3.6, 0.62m wide x 0.62m deep)
    b.add_prism(_chamfer_rect(0.30, 0.30, 0.09), 0.16, 3.44, "mcit_armor_dark", "plate")
    # Bolted deck anchor shoe & upper capital gusset
    b.add_prism(_chamfer_rect(0.38, 0.38, 0.10), 0.0, 0.24, "mcit_armor_slate", "chunky")
    b.add_prism(_chamfer_rect(0.38, 0.38, 0.10), 3.36, 3.60, "mcit_armor_slate", "chunky")
    b.add_bolt_row((-0.26, -0.36, 0.25), (0.26, -0.36, 0.25), 4, (0, 0, 1), radius=0.02, height=0.02)
    # Recessed vertical accent light channel on front & rear faces
    for sy in (-1.0, 1.0):
        b.add_box((0.0, sy * 0.31, 1.80), (0.08, 0.05, 2.75), "mcit_emissive_cyan", "raw")
        b.add_box((-0.14, sy * 0.30, 1.80), (0.08, 0.08, 2.95), "mcit_armor_slate", "frame")
        b.add_box((+0.14, sy * 0.30, 1.80), (0.08, 0.08, 2.95), "mcit_armor_slate", "frame")
    b.add_collider_box((0.0, 0.0, 1.8), (0.68, 0.68, 3.6))


def _build_int_corridor_wall_4m(b: McitBuilder) -> None:
    """21. Epic-guide deep-recessed angled sci-fi military corridor armor bay (4.0m x 3.6m, >= 0.48m shell!)."""
    # Watertight 0.48m solid outer armored shell (Y = +0.02 .. +0.50)
    b.add_box((0.0, 0.26, 1.80), (4.0, 0.48, 3.60), "mcit_armor_dark", "chunky")
    # Angled lower armored kick-plate & recessed floor cyan cove light strip
    b.add_extrude_yz([(-0.24, 0.0), (0.04, 0.0), (0.04, 0.56), (-0.14, 0.56)], -2.0, 2.0, "mcit_armor_slate", "plate")
    b.add_box((0.0, -0.18, 0.14), (3.4, 0.08, 0.07), "mcit_emissive_cyan", "raw")
    # Deeply inset bevel-framed military bulkhead wall armor panels (left & right bays)
    for bx in (-1.02, +1.02):
        b.add_box((bx, -0.06, 1.86), (1.72, 0.14, 2.18), "mcit_int_wall", "plate")
        b.add_box((bx, -0.14, 2.68), (1.42, 0.08, 0.36), "mcit_armor_slate", "frame")
        b.add_box((bx, -0.14, 1.04), (1.42, 0.08, 0.36), "mcit_armor_slate", "frame")
    # Horizontal armored conduit chase & flanged data pipes across mid-band
    b.add_pipe_flanged((-1.9, -0.13, 1.48), (1.9, -0.13, 1.48), 0.045, "mcit_armor_dark", "mcit_armor_slate", flanges=4)
    # Integrated backlit tactical telemetry wall display (crisp UI texture, ZERO blank white!)
    b.add_box((0.0, -0.14, 1.88), (1.28, 0.14, 0.78), "mcit_armor_dark", "frame")
    b.add_screen_quad((0.0, -0.22, 1.88), 1.12, 0.62, "mcit_screen_tactical", facing="-Y")
    # Upper angled soffit bulkhead header (Z = 3.05 .. 3.60)
    b.add_extrude_yz([(-0.10, 3.05), (0.05, 3.05), (0.05, 3.60), (-0.28, 3.60)], -2.0, 2.0, "mcit_armor_dark", "plate")

    b.add_socket("edge_w", (-2.0, 0.0, 0.0), (-1.0, 0.0, 0.0), "wall_edge")
    b.add_socket("edge_e", (+2.0, 0.0, 0.0), (+1.0, 0.0, 0.0), "wall_edge")
    b.add_collider_box((0.0, 0.22, 1.8), (4.0, 0.60, 3.6))


def _build_int_cove_ceiling_4m(b: McitBuilder) -> None:
    """22. Deep chamfered armored ceiling (4.0m x 4.0m, >= 0.55m watertight slab) with recessed light coves."""
    # Watertight upper armored slab (Z = 0.28 .. 0.62 -> 0.34m core + 0.28m coffer ribs = 0.62m total!)
    b.add_box((0.0, 0.0, 0.45), (4.0, 4.0, 0.34), "mcit_armor_dark", "chunky")
    # Heavy perimeter coffer beams framing deep recessed central light cove
    for s in (-1.75, 1.75):
        b.add_box((0.0, s, 0.14), (4.0, 0.50, 0.32), "mcit_armor_slate", "plate")
        b.add_box((s, 0.0, 0.14), (0.50, 3.0, 0.32), "mcit_armor_slate", "plate")
    # Central transverse structural baffle beam & acoustic louvers
    b.add_box((0.0, 0.0, 0.16), (3.1, 0.46, 0.28), "mcit_armor_dark", "plate")
    for sy in (-0.95, 0.95):
        # Recessed indirect cyan/white cove light diffuser strips tucked up inside the coffer!
        b.add_box((0.0, sy, 0.25), (2.8, 0.24, 0.06), "mcit_emissive_cyan", "raw")
        for gx in (-1.1, -0.36, 0.36, 1.1):
            b.add_box((gx, sy, 0.14), (0.08, 0.72, 0.16), "mcit_armor_dark", "frame")
    b.add_collider_box((0.0, 0.0, 0.32), (4.0, 4.0, 0.64))


def _build_int_deck_floor_4m(b: McitBuilder) -> None:
    """23. Satin wet-slate armored deck (4.0m x 4.0m, >= 0.48m watertight slab) with recessed grate trench."""
    # Watertight 0.48m structural floor slab (Z = -0.48 .. 0.0)
    b.add_box((0.0, 0.0, -0.26), (4.0, 4.0, 0.44), "mcit_int_floor", "chunky")
    # Left & right beveled armored deck plates framing central recessed cable-grate trench
    for sx in (-1.35, 1.35):
        b.add_box((sx, 0.0, -0.02), (1.26, 3.92, 0.06), "mcit_int_floor", "plate")
        # Flush tactical amber/cyan lane striping along trench edge
        b.add_box((sx * 0.50, 0.0, 0.008), (0.09, 3.88, 0.016), "mcit_hazard_amber", "raw")
    # Central recessed steel cable-grate trench (`rusty_grate` strictly inside floor grate!)
    b.add_grate_panel((0.0, 0.0, -0.008), (1.16, 3.88), thickness=0.04, bars_x=6, bars_y=12)
    b.add_collider_box((0.0, 0.0, -0.24), (4.0, 4.0, 0.48))


def _build_int_catwalk_gallery_8m(b: McitBuilder) -> None:
    """24. Elevated cantilevered interior observation gallery & heavy steel stairway climbing 3.6m."""
    # Upper cantilevered observation gallery deck (X = 0.0 .. +4.0, Y = -1.2 .. +1.2, Z = 3.6)
    b.add_box((2.0, 0.0, 3.45), (4.2, 2.4, 0.30), "mcit_armor_dark", "plate")
    b.add_grate_panel((2.0, 0.0, 3.60), (3.8, 1.85), thickness=0.04, bars_x=10, bars_y=5)
    # Heavy diagonal cantilevered support brackets underneath gallery
    for bx in (0.4, 2.0, 3.6):
        b.add_beam((bx, 1.1, 1.6), (bx, -1.05, 3.35), 0.24, 0.32, "mcit_armor_slate", "frame")
    # Heavy armored steel stair flight climbing X = -4.0 (Z=0) -> 0.0 (Z=3.6)
    n_steps = 14
    for i in range(n_steps):
        t = (i + 0.5) / n_steps
        sx = -4.0 + t * 4.0
        sz = t * 3.6
        b.add_box((sx, 0.0, sz - 0.05), (0.34, 2.1, 0.09), "mcit_armor_slate", "frame")
        b.add_box((sx - 0.16, 0.0, sz - 0.06), (0.04, 1.9, 0.05), "mcit_emissive_cyan", "raw")
    # Twin heavy sloped stringer beams
    for sy in (-1.05, 1.05):
        b.add_beam((-4.0, sy, 0.0), (0.0, sy, 3.55), 0.22, 0.36, "mcit_armor_dark", "chunky")
        # Handrail stanchions & frosted-glass safety balustrade along stairs & upper gallery
        b.add_beam((-4.0, sy, 1.05), (0.0, sy, 4.65), 0.08, 0.08, "mcit_armor_slate", "frame")
        b.add_box((2.0, sy, 4.65), (4.1, 0.08, 0.08), "mcit_armor_slate", "frame")
        for gx in (0.1, 1.35, 2.65, 3.9):
            b.add_box((gx, sy, 4.10), (0.09, 0.09, 1.10), "mcit_armor_dark", "frame")
    b.add_box((2.0, -1.05, 4.10), (3.8, 0.05, 0.85), "mcit_glass_frosted", "raw")
    b.add_socket("stair_bottom", (-4.0, 0.0, 0.0), (-1.0, 0.0, 0.0), "stair_bottom")
    b.add_socket("stair_top", (4.0, 0.0, 3.6), (1.0, 0.0, 0.0), "stair_top")
    b.add_collider_box((2.0, 0.0, 3.45), (4.2, 2.4, 0.4))
    b.add_collider_box((-2.0, 0.0, 1.8), (4.2, 2.4, 3.6))


def _build_int_warroom_viewport_8m(b: McitBuilder) -> None:
    """25. Sweeping canted double-height 7.2m panoramic armored flight-control & War Room window bay."""
    # Watertight lower armored sill spandrel & tactical console ledge (Z = 0.0 .. 1.05, Y = -0.35..+0.45)
    b.add_box((0.0, 0.05, 0.52), (8.0, 0.78, 1.05), "mcit_armor_dark", "chunky")
    b.add_box((0.0, -0.38, 0.96), (7.8, 0.45, 0.14), "mcit_armor_slate", "plate")
    b.add_box((0.0, -0.45, 0.16), (7.6, 0.08, 0.08), "mcit_emissive_cyan", "raw")
    # Watertight heavy armored overhead header soffit (Z = 6.25 .. 7.20, canted forward along +Y!)
    b.add_box((0.0, 0.95, 6.72), (8.0, 1.25, 0.96), "mcit_armor_dark", "mega")
    b.add_box((0.0, 0.32, 6.26), (7.6, 0.18, 0.10), "mcit_emissive_cyan", "raw")
    # Sweeping outward-canted heavy titanium structural mullions (tilted 13 deg toward +Y exterior!)
    for mx in (-3.85, -1.30, +1.30, +3.85):
        w = 0.48 if abs(mx) > 3.0 else 0.28
        b.add_beam((mx, 0.05, 1.0), (mx, 1.22, 6.30), w, 0.55, "mcit_armor_dark", "chunky")
        b.add_beam((mx, -0.20, 1.05), (mx, 0.95, 6.25), w * 0.42, 0.12, "mcit_armor_slate", "frame")
    # Horizontal mid-transom reinforcing beam at Z = 4.65
    b.add_box((0.0, 0.85, 4.65), (7.9, 0.36, 0.28), "mcit_armor_slate", "frame")
    # Ultra-clear canted panoramic armored glass sheet (Shadow-Ray Transparent bypass lets skybeams & sunlight in!)
    b.add_box((0.0, 0.64, 3.65), (7.55, 0.08, 5.45), "mcit_glass", "raw", rot=(-0.215, 0.0, 0.0))

    b.add_socket("edge_w", (-4.0, 0.0, 0.0), (-1.0, 0.0, 0.0), "wall_edge")
    b.add_socket("edge_e", (+4.0, 0.0, 0.0), (+1.0, 0.0, 0.0), "wall_edge")
    b.add_collider_box((0.0, 0.45, 3.6), (8.0, 1.2, 7.2))


def _build_int_fleet_holo_pit(b: McitBuilder) -> None:
    """26. Hero grand sunken octagonal Citadel War Room tactical theatre table with 3D holographic fleet projection."""
    # Stepped octagonal theatre podium & surround rim (R = 3.25m)
    b.add_oct_ring(0.0, 0.0, 3.35, 2.35, 0.0, 0.28, "mcit_armor_dark", "chunky", segs=8)
    b.add_oct_ring(0.0, 0.0, 2.55, 1.85, 0.28, 0.96, "mcit_armor_dark", "chunky", segs=8)
    b.add_oct_ring(0.0, 0.0, 2.68, 2.48, 0.92, 1.04, "mcit_armor_slate", "plate", segs=8)
    b.add_oct_ring(0.0, 0.0, 1.92, 1.78, 0.94, 1.02, "mcit_emissive_cyan", "raw", segs=8)
    # Recessed glowing holographic projector lens basin inside table
    b.add_cyl((0.0, 0.0, 0.28), (0.0, 0.0, 0.72), 1.78, 1.78, "mcit_deck_wet", "plate", segs=16)
    b.add_cyl((0.0, 0.0, 0.72), (0.0, 0.0, 0.78), 1.45, 1.45, "mcit_emissive_cyan", "raw", segs=16)
    # 8 Angled tactical console display screens inlaid around the octagonal table rim!
    for s in range(8):
        a = math.radians(s * 45.0)
        ca, sa = math.cos(a), math.sin(a)
        r = 2.26
        b.add_screen_quad(
            (ca * r, sa * r, 1.01), 0.98, 0.44,
            "mcit_screen_tactical" if s % 2 == 0 else "mcit_screen_ops",
            facing="-Y", tilt_x=1.08, yaw_z=a + math.pi * 0.5,
        )

    # --- Breathtaking 3D Holographic Star-System, Orbital Trajectories & Fleet Formation (Z = 1.15 .. 3.05)! ---
    # Central glowing wireframe/holo target planet sphere + equatorial & polar orbital trajectory rings
    b.add_sphere((0.0, 0.0, 2.02), 0.44, "mcit_holo_cyan", "raw", u_segs=18, v_segs=12)
    b.add_oct_ring(0.0, 0.0, 0.95, 0.89, 1.98, 2.05, "mcit_holo_cyan", "raw", segs=24)
    b.add_oct_ring(0.0, 0.0, 1.42, 1.36, 1.92, 1.99, "mcit_holo_amber", "raw", segs=28)
    b.add_oct_ring(0.0, 0.0, 1.72, 1.67, 1.72, 1.77, "mcit_holo_red", "raw", segs=28)
    # Vertical projection light cone ribs rising from emitter core
    for s in range(8):
        a = math.radians(s * 45.0)
        b.add_cyl((math.cos(a) * 1.15, math.sin(a) * 1.15, 0.80), (math.cos(a) * 1.62, math.sin(a) * 1.62, 1.75), 0.015, 0.015, "mcit_holo_cyan", "raw", segs=6)
    # Hovering 3D miniature holographic fleet ships & threat vectors!
    fleet_pos = [
        (0.95, -0.45, 2.28, 0.4, "mcit_holo_cyan"),
        (1.18, +0.25, 2.15, -0.3, "mcit_holo_cyan"),
        (-0.88, -0.75, 2.38, 1.2, "mcit_holo_cyan"),
        (-1.25, +0.42, 2.08, -1.0, "mcit_holo_amber"),
        (0.25, +1.35, 2.48, 2.6, "mcit_holo_red"),
        (-0.45, +1.22, 2.35, 2.9, "mcit_holo_red"),
    ]
    for fx, fy, fz, fyaw, fmat in fleet_pos:
        b.add_box((fx, fy, fz), (0.14, 0.38, 0.07), fmat, "raw", rot=(0.0, 0.0, fyaw))
        b.add_box((fx, fy, fz), (0.28, 0.14, 0.04), fmat, "raw", rot=(0.0, 0.0, fyaw))
        b.add_cyl((fx, fy, 1.10), (fx, fy, fz - 0.04), 0.010, 0.010, fmat, "raw", segs=6)

    b.add_collider_box((0.0, 0.0, 0.55), (6.4, 6.4, 1.1))


def _build_int_tactical_station(b: McitBuilder) -> None:
    """27. Multi-screen angled military C2 console desk (crisp PIL UI screens!) + matte dark composite chair."""
    # Heavy chamfered titanium console pedestal & desk chassis
    b.add_box((0.0, 0.18, 0.42), (2.75, 0.92, 0.84), "mcit_armor_dark", "plate")
    b.add_box((0.0, -0.18, 0.78), (2.82, 0.56, 0.12), "mcit_armor_slate", "plate")
    # Recessed backlit keyboard/trackball control deck
    b.add_box((0.0, -0.22, 0.86), (1.35, 0.34, 0.04), "mcit_armor_dark", "fine")
    b.add_box((0.0, -0.22, 0.89), (1.18, 0.22, 0.015), "mcit_emissive_amber", "raw")
    # 3 Crisp angled tactical monitor housings mapped with `citadel_tactical_ui.png` & `citadel_flight_ops_ui.png`!
    screens = [
        (0.0,   0.18, 1.32, 1.24, 0.68, 0.0,   "mcit_screen_tactical"),
        (-1.12, 0.02, 1.30, 0.88, 0.64, 0.34,  "mcit_screen_ops"),
        (+1.12, 0.02, 1.30, 0.88, 0.64, -0.34, "mcit_screen_ops"),
    ]
    for sx, sy, sz, sw, sh, yaw, smat in screens:
        b.add_box((sx, sy, sz), (sw + 0.12, 0.10, sh + 0.12), "mcit_armor_dark", "frame", rot=(0.14, 0.0, yaw))
        # Offset quad slightly in front of bezel along rotated -Y normal
        off = Euler((0.14, 0.0, yaw), "XYZ").to_matrix() @ Vector((0.0, -0.06, 0.0))
        b.add_screen_quad((sx + off.x, sy + off.y, sz + off.z), sw, sh, smat, facing="-Y", tilt_x=0.14, yaw_z=yaw)
        b.add_cyl((sx, sy + 0.08, 0.84), (sx, sy + 0.04, sz - sh * 0.45), 0.055, 0.045, "mcit_armor_slate", "frame", segs=8)

    # Ergonomic Military Swivel Chair (MATTE DARK COMPOSITE `canvas_tarp` — ZERO diamond-plate!)
    cy = -0.95
    b.add_cyl((0.0, cy, 0.08), (0.0, cy, 0.46), 0.05, 0.05, "mcit_armor_slate", "frame", segs=10)
    for s in range(5):
        a = math.radians(s * 72.0)
        b.add_beam((0.0, cy, 0.10), (math.cos(a) * 0.36, cy + math.sin(a) * 0.36, 0.05), 0.05, 0.04, "mcit_armor_dark", "fine")
    b.add_box((0.0, cy, 0.48), (0.56, 0.54, 0.10), "mcit_composite_seat", "sculpt")
    b.add_box((0.0, cy - 0.24, 0.86), (0.52, 0.10, 0.72), "mcit_composite_seat", "sculpt", rot=(-0.12, 0.0, 0.0))
    b.add_box((0.0, cy - 0.30, 0.86), (0.44, 0.05, 0.62), "mcit_armor_dark", "frame", rot=(-0.12, 0.0, 0.0))
    for ax in (-0.30, 0.30):
        b.add_box((ax, cy, 0.66), (0.06, 0.36, 0.05), "mcit_armor_slate", "fine")

    b.add_collider_box((0.0, -0.25, 0.85), (2.9, 1.9, 1.7))


def _build_int_armory_vault_4m(b: McitBuilder) -> None:
    """28. High-tech illuminated sci-fi tactical rifle/railgun wall bay & powered exo-armor stands (4.0m x 3.6m)."""
    # Watertight armored vault shell (0.65m deep)
    b.add_box((0.0, 0.32, 1.80), (4.0, 0.64, 3.60), "mcit_armor_dark", "chunky")
    for sx in (-1.85, 0.0, 1.85):
        b.add_box((sx, -0.10, 1.80), (0.30, 0.82, 3.60), "mcit_armor_slate", "plate")
    b.add_box((0.0, -0.10, 3.38), (4.0, 0.82, 0.44), "mcit_armor_dark", "plate")
    b.add_box((0.0, -0.12, 0.32), (4.0, 0.86, 0.64), "mcit_armor_dark", "plate")
    # Overhead warm/cyan display strip lighting the weapon & exo-suit alcoves
    b.add_box((-0.92, -0.22, 3.12), (1.45, 0.14, 0.08), "mcit_emissive_cyan", "raw")
    b.add_box((+0.92, -0.22, 3.12), (1.45, 0.14, 0.08), "mcit_emissive_amber", "raw")
    # Left Alcove: Sculpted sci-fi bullpup rail-rifles on illuminated magnetic rack
    for rz in (1.15, 1.75, 2.35):
        b.add_box((-0.92, -0.04, rz), (1.15, 0.08, 0.12), "mcit_armor_slate", "fine")
        b.add_box((-0.52, -0.04, rz + 0.04), (0.58, 0.06, 0.05), "mcit_armor_dark", "fine")
        b.add_box((-1.15, -0.04, rz - 0.12), (0.14, 0.06, 0.18), "mcit_armor_dark", "fine")
        b.add_box((-0.78, -0.09, rz + 0.02), (0.28, 0.03, 0.03), "mcit_emissive_cyan", "raw")
    # Right Alcove: Powered Sci-Fi Exo-Armor Combat Suit Stand
    ex = 0.92
    b.add_cyl((ex, -0.12, 0.64), (ex, -0.12, 0.82), 0.42, 0.42, "mcit_armor_slate", "plate", segs=10)
    b.add_box((ex, -0.10, 1.78), (0.62, 0.34, 0.72), "mcit_hull_plated", "plate")
    b.add_box((ex - 0.38, -0.10, 2.02), (0.24, 0.28, 0.30), "mcit_armor_slate", "plate")
    b.add_box((ex + 0.38, -0.10, 2.02), (0.24, 0.28, 0.30), "mcit_armor_slate", "plate")
    b.add_sphere((ex, -0.10, 2.38), 0.18, "mcit_armor_dark", "sculpt", u_segs=12, v_segs=8)
    b.add_box((ex, -0.26, 2.39), (0.22, 0.06, 0.09), "mcit_emissive_amber", "raw")
    for lx in (-0.18, 0.18):
        b.add_cyl((ex + lx, -0.10, 0.82), (ex + lx, -0.10, 1.44), 0.11, 0.12, "mcit_armor_dark", "frame", segs=8)
    b.add_collider_box((0.0, 0.15, 1.8), (4.0, 0.9, 3.6))


def _build_int_briefing_riser_4m(b: McitBuilder) -> None:
    """29. Tiered 2-level dark-composite tactical squad briefing benches (4.0m wide x 2.8m deep)."""
    # Tier 1 & Tier 2 stepped dark-slate armored risers
    b.add_box((0.0, -0.65, 0.16), (4.0, 1.4, 0.32), "mcit_armor_dark", "chunky")
    b.add_box((0.0, +0.70, 0.38), (4.0, 1.4, 0.76), "mcit_armor_dark", "chunky")
    b.add_box((0.0, -1.36, 0.08), (3.85, 0.06, 0.06), "mcit_emissive_cyan", "raw")
    b.add_box((0.0, 0.00, 0.42), (3.85, 0.06, 0.06), "mcit_emissive_cyan", "raw")
    # Matte dark composite (`canvas_tarp`, ZERO diamond-plate!) squad benches on both tiers
    for ry, rz in ((-0.55, 0.32), (+0.80, 0.76)):
        b.add_box((0.0, ry, rz + 0.44), (3.65, 0.56, 0.12), "mcit_composite_seat", "sculpt")
        b.add_box((0.0, ry + 0.28, rz + 0.82), (3.65, 0.12, 0.68), "mcit_composite_seat", "sculpt", rot=(-0.10, 0.0, 0.0))
        for bx in (-1.55, 0.0, 1.55):
            b.add_box((bx, ry, rz + 0.22), (0.14, 0.46, 0.44), "mcit_armor_slate", "frame")
    # Rear safety guardrail
    b.add_box((0.0, 1.34, 1.65), (3.9, 0.08, 0.08), "mcit_armor_slate", "frame")
    for px in (-1.85, 0.0, 1.85):
        b.add_box((px, 1.34, 1.22), (0.09, 0.09, 0.90), "mcit_armor_dark", "frame")
    b.add_collider_box((0.0, 0.0, 0.85), (4.0, 2.8, 1.7))


def _build_int_airlock_door_4m(b: McitBuilder) -> None:
    """30. Walkable 2.2m x 2.6m armored interior personnel bulkhead door in open position (4.0m x 3.6m, 0.55m shell)."""
    # Left & right watertight bulkhead wall jambs (X = -2.0..-1.12 and +1.12..+2.0 -> 2.24m clear width!)
    for sx in (-1.0, 1.0):
        b.add_box((sx * 1.56, 0.0, 1.80), (0.88, 0.56, 3.60), "mcit_armor_dark", "chunky")
        # Chamfered octagonal door frame corner trim
        pts_xz = [(sx * 1.12, 2.65), (sx * 1.12, 2.18), (sx * 0.72, 2.65)]
        if sx < 0:
            pts_xz = list(reversed(pts_xz))
        b.add_extrude_xz(pts_xz, -0.32, 0.32, "mcit_armor_slate", "plate")
        # Parted open armored door leaf edges inside pockets
        b.add_box((sx * 1.16, 0.0, 1.32), (0.16, 0.24, 2.55), "mcit_hull_plated", "plate")
    # Overhead armored header & hydraulic lock housing (Z = 2.65 .. 3.60 -> 2.65m clear height!)
    b.add_box((0.0, 0.0, 3.12), (4.0, 0.58, 0.96), "mcit_armor_dark", "chunky")
    b.add_box((0.0, -0.30, 2.76), (1.85, 0.08, 0.12), "mcit_emissive_cyan", "raw")
    b.add_box((0.0, +0.30, 2.76), (1.85, 0.08, 0.12), "mcit_emissive_cyan", "raw")
    # Crisp backlit holographic access keypad on right jamb
    b.add_box((1.48, -0.32, 1.38), (0.34, 0.10, 0.44), "mcit_armor_slate", "frame")
    b.add_screen_quad((1.48, -0.38, 1.38), 0.26, 0.34, "mcit_screen_tactical", facing="-Y")
    # Flush threshold plate
    b.add_box((0.0, 0.0, 0.02), (2.24, 0.54, 0.04), "mcit_hazard_amber", "raw")

    b.add_socket("portal", (0.0, 0.0, 0.0), (0.0, -1.0, 0.0), "door_portal")
    b.add_collider_box((-1.56, 0.0, 1.8), (0.88, 0.6, 3.6))
    b.add_collider_box((+1.56, 0.0, 1.8), (0.88, 0.6, 3.6))
    b.add_collider_box((0.0, 0.0, 3.12), (4.0, 0.6, 0.96))


# ===========================================================================
# Component Registry (30 Monumental High-Poly Tier-1 Parts)
# ===========================================================================
MCIT_COMPONENTS: dict[str, dict[str, Any]] = {
    # Category 1: Megastructure Flight Decks, Viaducts & Cantilevered Hangars (10)
    "mcit_viaduct_pier_60m":          {"fn": _build_viaduct_pier_60m,          "category": "1_megastructure", "interior": False},
    "mcit_cantilever_flight_deck_16m":{"fn": _build_cantilever_flight_deck_16m,"category": "1_megastructure", "interior": False},
    "mcit_capital_pad_24m":           {"fn": _build_capital_pad_24m,           "category": "1_megastructure", "interior": False, "pad_uv_span": 21.6},
    "mcit_hangar_trench_arch_24m":    {"fn": _build_hangar_trench_arch_24m,    "category": "1_megastructure", "interior": False},
    "mcit_approach_holo_pylon":       {"fn": _build_approach_holo_pylon,       "category": "1_megastructure", "interior": False},
    "mcit_overhead_gantry_boom":      {"fn": _build_overhead_gantry_boom,      "category": "1_megastructure", "interior": False},
    "mcit_skybeam_beacon_tower":      {"fn": _build_skybeam_beacon_tower,      "category": "1_megastructure", "interior": False},
    "mcit_control_monolith_tower":    {"fn": _build_control_monolith_tower,    "category": "1_megastructure", "interior": False},
    "mcit_garrison_block_16m":        {"fn": _build_garrison_block_16m,        "category": "1_megastructure", "interior": False},
    "mcit_armored_skybridge_16m":     {"fn": _build_armored_skybridge_16m,     "category": "1_megastructure", "interior": False},
    # Category 2: Orbital Defense Weapons, Fuel & Scale Props (6)
    "mcit_orbital_railgun_battery":   {"fn": _build_orbital_railgun_battery,   "category": "2_weapons_props", "interior": False},
    "mcit_fuel_reactor_silo_12m":     {"fn": _build_fuel_reactor_silo_12m,     "category": "2_weapons_props", "interior": False},
    "mcit_blast_deflector_16m":       {"fn": _build_blast_deflector_16m,       "category": "2_weapons_props", "interior": False},
    "mcit_deck_flood_pylon":          {"fn": _build_deck_flood_pylon,          "category": "2_weapons_props", "interior": False},
    "mcit_corvette_docked_prop":      {"fn": _build_corvette_docked_prop,      "category": "2_weapons_props", "interior": False},
    "mcit_deck_tractor_and_crew":     {"fn": _build_deck_tractor_and_crew,     "category": "2_weapons_props", "interior": False},
    # Category 3: Soaring Navigable Citadel Interiors (14)
    "mcit_int_hangar_rib_16m":        {"fn": _build_int_hangar_rib_16m,        "category": "3_interiors",     "interior": True},
    "mcit_int_hangar_wall_8m":        {"fn": _build_int_hangar_wall_8m,        "category": "3_interiors",     "interior": True},
    "mcit_int_blast_gate_8m":         {"fn": _build_int_blast_gate_8m,         "category": "3_interiors",     "interior": True},
    "mcit_int_seam_rib_pillar":       {"fn": _build_int_seam_rib_pillar,       "category": "3_interiors",     "interior": True},
    "mcit_int_corridor_wall_4m":      {"fn": _build_int_corridor_wall_4m,      "category": "3_interiors",     "interior": True},
    "mcit_int_cove_ceiling_4m":       {"fn": _build_int_cove_ceiling_4m,       "category": "3_interiors",     "interior": True},
    "mcit_int_deck_floor_4m":         {"fn": _build_int_deck_floor_4m,         "category": "3_interiors",     "interior": True},
    "mcit_int_catwalk_gallery_8m":    {"fn": _build_int_catwalk_gallery_8m,    "category": "3_interiors",     "interior": True},
    "mcit_int_warroom_viewport_8m":   {"fn": _build_int_warroom_viewport_8m,   "category": "3_interiors",     "interior": True},
    "mcit_int_fleet_holo_pit":        {"fn": _build_int_fleet_holo_pit,        "category": "3_interiors",     "interior": True},
    "mcit_int_tactical_station":      {"fn": _build_int_tactical_station,      "category": "3_interiors",     "interior": True},
    "mcit_int_armory_vault_4m":       {"fn": _build_int_armory_vault_4m,       "category": "3_interiors",     "interior": True},
    "mcit_int_briefing_riser_4m":     {"fn": _build_int_briefing_riser_4m,     "category": "3_interiors",     "interior": True},
    "mcit_int_airlock_door_4m":       {"fn": _build_int_airlock_door_4m,       "category": "3_interiors",     "interior": True},
}


def build_component(
    name: str,
    biome: str = "vesper",
) -> tuple[bpy.types.Object, bpy.types.Object | None, dict[str, Any]]:
    spec = MCIT_COMPONENTS[name]
    b = McitBuilder(name, pad_uv_span=spec.get("pad_uv_span"))
    spec["fn"](b)
    obj, col_obj, meta = b.finalize(biome=biome, interior=bool(spec["interior"]))
    meta["category"] = spec["category"]
    meta["interior"] = bool(spec["interior"])
    return obj, col_obj, meta


def export_all_components(out_dir: str = MCIT_OUT_DIR, biome: str = "vesper") -> dict[str, Any]:
    """Exports all 30 visual .glb + 30 collision _c.glb + military_v2_components.json."""
    os.makedirs(out_dir, exist_ok=True)
    ensure_military_ui_textures()
    t0 = time.time()
    records: dict[str, Any] = {}
    total_tris = 0

    for idx, (pname, spec) in enumerate(MCIT_COMPONENTS.items(), start=1):
        clear_scene()
        obj, col_obj, meta = build_component(pname, biome=biome)
        vis_path = os.path.join(out_dir, f"{pname}.glb")
        col_path = os.path.join(out_dir, f"{pname}_c.glb")

        # Export visual mesh alone
        if col_obj is not None:
            col_obj.hide_viewport = True
        export_glb(obj, vis_path)

        # Export collision mesh alone
        if col_obj is not None:
            col_obj.hide_viewport = False
            export_glb(col_obj, col_path)

        meta["mesh_file"] = f"{pname}.glb"
        meta["collision_file"] = f"{pname}_c.glb"
        records[pname] = meta
        total_tris += int(meta["tris"])
        print(f"  [{idx:02d}/30] {pname:<34s} tris={meta['tris']:>6,d}  bounds={meta['bounds_min']}..{meta['bounds_max']}", flush=True)

    manifest = {
        "kit": "military_v2",
        "grid_m": GRID_M,
        "grid_h": GRID_H,
        "component_count": len(records),
        "total_triangles": total_tris,
        "avg_triangles": round(total_tris / max(len(records), 1), 1),
        "elapsed_s": round(time.time() - t0, 2),
        "tactical_ui_texture": "citadel_tactical_ui.png",
        "components": records,
    }
    jpath = os.path.join(out_dir, "military_v2_components.json")
    with open(jpath, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    print(f"[military_v2_components] Exported 30 visual + 30 collision GLBs ({total_tris:,d} total tris) in {manifest['elapsed_s']:.1f}s -> {jpath}", flush=True)
    return manifest


if __name__ == "__main__":
    export_all_components()
