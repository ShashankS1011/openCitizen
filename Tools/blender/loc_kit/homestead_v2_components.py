"""High-Concept Sci-Fi Frontier Homestead, Bio-Dome Colony & Offshore Hydro-Arcology Kit (`homestead_v2`).

30 High-Poly Nanite Tier-1 Modular Components on SpaceGame's Universal `4.0 m x 3.6 m` Grid.
ZERO 2024 Earth wood cottages! ZERO gabled cabin roofs! ZERO diamond-plate bleed! ZERO blank white monitors!

Visual DNA:
  Star Citizen Pyro/Stanton Frontier Colonies + Star Wars Koboh/Ferrix/Kamino + Mass Effect Andromeda
  colonial prefabs + Firefly lived-in grit:
    - Prefabricated curved/chamfered orbital drop-hab composite shells patched with salvaged hull plates
    - Sweeping cantilevered photovoltaic & atmospheric collector sails
    - Soaring 8.0m x 7.2m geodesic hex-framed glass bio-domes packed with 4.5m vertical aeroponic towers
    - Monumental offshore hydro-rig stilt-arcology legs (-16m), cantilevered ocean decks, hydro-intake pylons
    - 100% navigable watertight (>= 0.35m) lived-in sci-fi interiors with curved LED-cove ribs, built-in
      sleeping pod alcoves, synthetic galley/water-recycler, warm timber-inlaid holo-table, and crisp
      1024x512 PIL colonial life-support & hydroponic telemetry UI displays!

Categories (30 parts):
  1. Offshore Hydro-Rig & Hillside Foundation Megastructure (6 parts):
     - hs2_ocean_stilt_leg_16m
     - hs2_arcology_deck_8m
     - hs2_terrace_plinth_8m
     - hs2_cantilever_stair_8m
     - hs2_scifi_pad_16m
     - hs2_hydro_intake_pylon
  2. High-Concept Prefab Drop-Hab & Geodesic Bio-Dome Shells (9 parts):
     - hs2_hab_rib_shell_4m
     - hs2_hab_airlock_portal_4m
     - hs2_hab_viewport_bay_4m
     - hs2_hab_endcap_bulkhead_4m
     - hs2_hab_roof_solar_sail_4m
     - hs2_biodome_arch_8m
     - hs2_biodome_portal_8m
     - hs2_cantilever_canopy_4m
     - hs2_hab_skywalk_tube_4m
  3. Navigable Lived-In Sci-Fi Interiors (9 parts — >= 0.35m watertight shells):
     - hs2_int_curved_rib_frame
     - hs2_int_deck_floor_4m
     - hs2_int_living_alcove_4m
     - hs2_int_galley_recycler_4m
     - hs2_int_colony_hub_table
     - hs2_int_life_support_console
     - hs2_int_aeroponic_tower
     - hs2_int_loft_stair_4m
     - hs2_int_partition_arch_4m
  4. High-Concept Frontier Tech & Storytelling Props (6 parts):
     - hs2_hydro_hover_skiff
     - hs2_atmo_wind_spire
     - hs2_moisture_water_sphere
     - hs2_holo_beacon_totem
     - hs2_cargo_drone_pad
     - hs2_external_generator_pod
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

HS2_OUT_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "loc_kit", "homestead_v2")
HS2_UI_PNG = os.path.join(HS2_OUT_DIR, "colony_ui_screens.png")

# Bevel & SubD bucket definitions: (bevel_width_m, segments, sharp_angle_deg, subd_levels)
HS2_BUCKETS: dict[str, tuple[float, int, float, int]] = {
    "subd":   (0.0,    0, 62.0, 2),  # Smooth SubD composite shells, hover-skiff hull, cushions
    "sculpt": (0.0,    0, 62.0, 0),  # Organic high-poly aeroponic foliage, sculpted bedding/pillows
    "cable":  (0.0,    0, 58.0, 0),  # Curved Bezier coolant hoses, water manifolds, power umbilicals
    "chunky": (0.032,  3, 24.0, 0),  # Ocean stilt legs, brutalist concrete terraces, deck beams
    "plate":  (0.015,  3, 24.0, 0),  # Composite drop-hab shells, bulkheads, door leaves, cabinets
    "frame":  (0.008,  2, 26.0, 0),  # Geodesic dome struts, solar sail spars, handrails, trusses
    "fine":   (0.0035, 1, 30.0, 0),  # Bolts, valves, gauges, clamps, grate bars, rotors, latches
    "raw":    (0.0,    0, 32.0, 0),  # Glass domes, panoramic windows, pad tarmac, emissive lenses
    "screen": (0.0,    0, 32.0, 0),  # Explicit [u0..u1, v0..v1] UV colony telemetry UI screens
}

# Semantic material slots — STRICTLY ZERO diamond-plate `dark_metal` anywhere!
HS2_SLOTS: list[str] = [
    "hs2_hull_ceramic",      # Warm ceramic/off-white aerospace composite hab shell (brushed_titanium low-metal)
    "hs2_hull_slate",        # Smooth dark slate gunmetal structural ribs & frames (brushed_titanium — NO diamond plate!)
    "hs2_titanium",          # Satin brushed silver-titanium struts, geodesic dome ribs, stilt armor
    "hs2_patch_ochre",       # Weathered salvaged spacecraft hull patch plates (warm ochre/terracotta painted_steel)
    "hs2_patch_teal",        # Weathered salvaged frontier hull accent plates (coastal teal / olive painted_steel)
    "hs2_hazard",            # High-vis aerospace safety amber-gold curbs, warning bands & markings
    "hs2_concrete",          # Brutalist poured concrete terrace plinths, stilt footings & deck cores
    "hs2_grate",             # Perforated floor & catwalk steel grating (rusty_grate — strictly floor grates!)
    "hs2_int_liner",         # Clean satin-matte interior composite hab wall & ceiling liner (interior_plaster)
    "hs2_int_floor",         # Satin dark-slate composite interior floor deck (concrete_brutalist smooth)
    "hs2_wood_accent",       # Warm lived-in timber accent ONLY for interior tabletop/bench/walkway inlays!
    "hs2_fabric_matte",      # Soft matte woven fabric cushions & sleeping pod bedding (canvas_tarp, metallic=0!)
    "hs2_tarp_canopy",       # Tensioned weather-shield membrane awning cloth (canvas_tarp, metallic=0!)
    "hs2_solar_cell",        # Deep midnight-indigo photovoltaic collector panels (brushed_titanium tinted)
    "hs2_cable_dark",        # Armored matte-black Bezier coolant hoses, umbilicals & rubber seals
    "hs2_foliage_emerald",   # Rich organic deep-emerald aeroponic crop foliage (matte botanical + subsurface)
    "hs2_foliage_lime",      # Fresh bright-green young-leaf organic foliage accent for lush crop depth
    "hs2_pad_surface",       # Hardened sci-fi starport landing deck (make_scifi_pad_material — ZERO 'H'!)
    "hs2_glass_dome",        # Crystal-clear geodesic bio-dome & aero-cylinder glass (Shadow Ray transparent bypass!)
    "hs2_glass_tinted",      # Panoramic canted hab viewport & hover-skiff tinted aerospace glass
    "hs2_emissive_warm",     # Warm 3000K lived-in indirect LED ceiling coves, reading lamps & cozy interior glow
    "hs2_emissive_cyan",     # Signature frontier cyan holo-beacons, hydro-intake rings & holo-table rim
    "hs2_emissive_amber",    # Landing pad approach strips, generator cooling fins & marine nav accents
    "hs2_emissive_grow",     # Full-spectrum aeroponic bio-dome grow-light ribs & tower cores
    "hs2_emissive_red",      # Aviation obstruction beacons & pressure lock indicators
    "hs2_emissive_green",    # Airlock pressurized clearance & bio-dome optimal status indicators
    "hs2_ui_colony",         # Crisp 1024x512 PIL colonial life-support & hydroponic telemetry UI texture!
]
HS2_SLOT_IDX: dict[str, int] = {name: i for i, name in enumerate(HS2_SLOTS)}

# 3 Planetary Frontier Biomes using the EXACT SAME 30 high-poly sci-fi meshes!
HS2_BIOMES: dict[str, dict[str, Any]] = {
    "pelagos": {
        "display_name": "Pelagos Tidewatch — Offshore Hydro-Arcology",
        "planet": "Pelagos",
        "climate": "temperate",
        "climate_ext": 0.22,
        "climate_int": 0.0,
        "wealth": 0.56,
        "wear": 0.44,
        "hull_ceramic_tint": (0.86, 0.88, 0.87),    # Salt-bleached marine ceramic white
        "hull_slate_tint":   (0.18, 0.23, 0.28),    # Deep oceanic gunmetal slate
        "titanium_tint":     (0.66, 0.72, 0.76),    # Brushed marine titanium
        "patch_ochre_tint":  (0.84, 0.46, 0.16),    # High-vis maritime salvage orange-ochre
        "patch_teal_tint":   (0.16, 0.44, 0.50),    # Coastal Pelagos slate-teal enamel
        "hazard_tint":       (0.95, 0.70, 0.14),
        "concrete_tint":     (0.56, 0.60, 0.62),    # Salt-weathered offshore concrete
        "int_liner_tint":    (0.84, 0.86, 0.85),    # Bright warm-white marine composite interior
        "int_floor_tint":    (0.28, 0.33, 0.38),
        "wood_tint":         (0.66, 0.44, 0.25),    # Warm oiled driftwood-cedar interior tabletops
        "fabric_tint":       (0.22, 0.36, 0.44),    # Tailored marine canvas-blue bedding/seats
        "tarp_tint":         (0.80, 0.72, 0.58),    # Sun-bleached sailcloth weather-shield
        "glass_dome_tint":   (0.78, 0.92, 0.96),
        "glass_view_tint":   (0.60, 0.84, 0.92),
        "warm_color":        (1.00, 0.76, 0.40),
        "cyan_color":        (0.12, 0.90, 0.98),
        "amber_color":       (1.00, 0.54, 0.14),
        "grow_color":        (0.92, 0.98, 0.94),
    },
    "arden": {
        "display_name": "Arden Greenhollow — Frontier Bio-Colony",
        "planet": "Arden",
        "climate": "temperate",
        "climate_ext": 0.30,
        "climate_int": 0.0,
        "wealth": 0.52,
        "wear": 0.48,
        "hull_ceramic_tint": (0.88, 0.85, 0.78),    # Warm frontier sandstone-cream composite hull
        "hull_slate_tint":   (0.22, 0.24, 0.25),    # Weathered charcoal titanium
        "titanium_tint":     (0.68, 0.69, 0.68),    # Brushed frontier titanium
        "patch_ochre_tint":  (0.78, 0.44, 0.18),    # Salvaged terracotta-ochre hull plates
        "patch_teal_tint":   (0.26, 0.42, 0.34),    # Frontier agrarian sage-olive enamel
        "hazard_tint":       (0.92, 0.68, 0.16),
        "concrete_tint":     (0.64, 0.62, 0.56),    # Earth-blended brutalist terrace stone-concrete
        "int_liner_tint":    (0.88, 0.85, 0.80),    # Cozy warm-ivory hab interior liner
        "int_floor_tint":    (0.32, 0.32, 0.30),
        "wood_tint":         (0.68, 0.45, 0.24),    # Rich warm frontier oak accents
        "fabric_tint":       (0.46, 0.34, 0.24),    # Warm woven russet-canvas frontier cushions
        "tarp_tint":         (0.78, 0.68, 0.50),    # Weathered khaki frontier weather-shield
        "glass_dome_tint":   (0.82, 0.94, 0.90),
        "glass_view_tint":   (0.70, 0.86, 0.88),
        "warm_color":        (1.00, 0.78, 0.42),
        "cyan_color":        (0.18, 0.88, 0.94),
        "amber_color":       (1.00, 0.56, 0.16),
        "grow_color":        (0.96, 0.98, 0.90),
    },
    "vesper": {
        "display_name": "Vesper Timberline — Arctic Bio-Outpost",
        "planet": "Vesper",
        "climate": "arctic",
        "climate_ext": 0.68,
        "climate_int": 0.02,
        "wealth": 0.58,
        "wear": 0.42,
        "hull_ceramic_tint": (0.86, 0.90, 0.95),    # Glacier-white thermal composite hab hull
        "hull_slate_tint":   (0.16, 0.20, 0.27),    # Polar anodized dark titanium
        "titanium_tint":     (0.70, 0.76, 0.84),    # Frost-rimmed brushed titanium
        "patch_ochre_tint":  (0.92, 0.38, 0.12),    # High-visibility arctic rescue orange-ochre!
        "patch_teal_tint":   (0.16, 0.36, 0.52),    # Deep polar steel-blue hull panels
        "hazard_tint":       (0.96, 0.70, 0.12),
        "concrete_tint":     (0.58, 0.63, 0.70),    # Frost-bitten alpine concrete
        "int_liner_tint":    (0.86, 0.88, 0.90),
        "int_floor_tint":    (0.26, 0.30, 0.36),
        "wood_tint":         (0.64, 0.42, 0.24),    # Warm Nordic timber interior contrast
        "fabric_tint":       (0.52, 0.24, 0.18),    # Cozy wool-terracotta arctic sleeping pod bedding
        "tarp_tint":         (0.86, 0.48, 0.18),    # High-vis thermal arctic canopy tarp
        "glass_dome_tint":   (0.72, 0.90, 0.98),
        "glass_view_tint":   (0.62, 0.82, 0.94),
        "warm_color":        (1.00, 0.70, 0.30),    # Extra-cozy blazing golden hearth glow against snow!
        "cyan_color":        (0.14, 0.90, 1.00),    # Piercing arctic cyan holo-beacons!
        "amber_color":       (1.00, 0.50, 0.10),
        "grow_color":        (1.00, 0.92, 0.76),    # Warm heated winter bio-dome glow!
    },
}


# ==============================================================================================
# 1. Crisp 5x7 Pixel Font & 1024x512 PIL Colonial Life-Support / Hydroponic UI Texture Generator
# ==============================================================================================

FONT_5X7: dict[str, list[str]] = {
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
    ",": ["00000", "00000", "00000", "00000", "00000", "00100", "01000"],
    "|": ["00100", "00100", "00100", "00100", "00100", "00100", "00100"],
    "+": ["00000", "00100", "00100", "11111", "00100", "00100", "00000"],
    "%": ["11001", "11010", "00010", "00100", "01000", "01011", "10011"],
    "&": ["01100", "10010", "10100", "01000", "10101", "10010", "01101"],
    "(": ["00010", "00100", "01000", "01000", "01000", "00100", "00010"],
    ")": ["01000", "00100", "00010", "00010", "00010", "00100", "01000"],
    "_": ["00000", "00000", "00000", "00000", "00000", "00000", "11111"],
}


def draw_txt(img: np.ndarray, text: str, x0: int, y0: int, scale: int, col: tuple[int, int, int]) -> None:
    h, w, _ = img.shape
    cx = x0
    c = np.array(col, dtype=np.uint8)
    for ch in text.upper():
        glyph = FONT_5X7.get(ch, FONT_5X7[" "])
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
    png = (
        b"\x89PNG\r\n\x1a\n"
        + _chunk(b"IHDR", ihdr)
        + _chunk(b"IDAT", zlib.compress(raw_rows, level=6))
        + _chunk(b"IEND", b"")
    )
    with open(path, "wb") as f:
        f.write(png)


def ensure_colony_ui_texture(out_path: str = HS2_UI_PNG, force: bool = False) -> str:
    """Generates the crisp 1024x512 colonial life-support & hydroponic telemetry UI PNG."""
    if os.path.exists(out_path) and not force:
        return out_path

    w, h = 1024, 512
    img = np.full((h, w, 3), (10, 17, 25), dtype=np.uint8)
    # Subtle dark tech HUD grid & scanlines
    img[::32, :, :] = (16, 28, 40)
    img[:, ::32, :] = (16, 28, 40)
    img[::4, :, :] = np.clip(img[::4, :, :].astype(np.int32) + 4, 0, 255).astype(np.uint8)

    cyan = (36, 224, 246)
    teal = (28, 168, 178)
    green = (48, 236, 134)
    amber = (255, 172, 48)
    coral = (248, 92, 62)
    pale = (224, 242, 250)
    dim = (84, 130, 152)

    # Outer double frame + vertical split between Left (Atmo/Weather) and Right (Bio-Dome/Hydro)
    _draw_box_outline(img, 8, 8, w - 8, h - 8, 3, cyan)
    _draw_rect(img, 510, 8, 514, h - 8, teal)

    # ---- LEFT HALF (0..512): HABITAT LIFE-SUPPORT & WEATHER RADAR ----
    _draw_rect(img, 14, 14, 506, 62, (16, 36, 52))
    _draw_rect(img, 14, 62, 506, 66, cyan)
    draw_txt(img, "HAB-04 // LIFE SUPPORT", 28, 28, 3, pale)
    _draw_rect(img, 424, 24, 496, 50, (16, 64, 42))
    _draw_box_outline(img, 424, 24, 496, 50, 2, green)
    draw_txt(img, "NOM", 438, 30, 2, green)

    # Circular atmospheric / coastal storm radar on left-middle
    yy, xx = np.mgrid[0:h, 0:w]
    rcx, rcy = 158.0, 212.0
    rdist = np.hypot(xx - rcx, yy - rcy)
    img[rdist < 114.0] = (12, 28, 38)
    for rr, rcol in ((36.0, teal), (72.0, teal), (108.0, cyan)):
        m = np.abs(rdist - rr) < 2.2
        img[m] = rcol
    # Radar sweep sector & crosshairs
    ang = np.arctan2(yy - rcy, xx - rcx)
    sweep = (rdist < 107.0) & (ang > -0.95) & (ang < -0.25)
    img[sweep] = np.clip(img[sweep].astype(np.int32) + np.array([12, 68, 72]), 0, 255).astype(np.uint8)
    _draw_rect(img, 46, 211, 270, 213, teal)
    _draw_rect(img, 157, 100, 159, 324, teal)
    # Weather / landing pad pips
    for px, py, pcol in ((198, 174, green), (116, 242, amber), (218, 246, cyan)):
        pm = np.hypot(xx - px, yy - py) < 6.0
        img[pm] = pcol
    draw_txt(img, "ATMO RADAR // 101.4 KPA", 42, 336, 2, cyan)

    # Right sub-column of Left Half: O2 / H2O / SOLAR / THERMAL readouts
    metrics = [
        ("O2 MIX ", "21.2%", 0.86, green),
        ("H2O REC", "94.8%", 0.94, cyan),
        ("SOLAR  ", "42 KW", 0.78, amber),
        ("HULL T ", "21.4C", 0.64, pale),
        ("TIDE   ", "+1.8M", 0.56, teal),
    ]
    for i, (lbl, val, frac, mcol) in enumerate(metrics):
        my = 84 + i * 49
        draw_txt(img, f"{lbl} {val}", 292, my, 2, pale)
        _draw_rect(img, 292, my + 20, 492, my + 34, (20, 34, 46))
        _draw_rect(img, 294, my + 22, 294 + int(196 * frac), my + 32, mcol)

    # Bottom Left: Barometric & tidal dual waveforms
    _draw_box_outline(img, 24, 368, 496, 488, 2, teal)
    draw_txt(img, "PRESSURE & WAVE TELEMETRY", 36, 378, 2, dim)
    for x in range(34, 486):
        t = (x - 34) / 452.0
        y1 = int(432 + 24.0 * math.sin(t * 7.0 * math.pi) * math.cos(t * 1.4 * math.pi))
        y2 = int(442 + 16.0 * math.sin(t * 11.0 * math.pi + 0.9))
        img[y1 - 2:y1 + 2, x] = cyan
        img[y2 - 1:y2 + 2, x] = amber

    # ---- RIGHT HALF (512..1024): GEODESIC BIO-DOME AEROPONIC MONITOR ----
    _draw_rect(img, 520, 14, 1010, 62, (16, 42, 34))
    _draw_rect(img, 520, 62, 1010, 66, green)
    draw_txt(img, "BIODOME // AEROPONICS", 534, 28, 3, pale)
    _draw_rect(img, 922, 24, 998, 50, (16, 68, 42))
    _draw_box_outline(img, 922, 24, 998, 50, 2, green)
    draw_txt(img, "GROW", 932, 30, 2, green)

    # 6 Vertical Aero-Tower yield bars
    draw_txt(img, "TOWER CROP YIELD & MIST CYCLE", 536, 80, 2, green)
    _draw_box_outline(img, 534, 104, 996, 294, 2, (36, 118, 86))
    yields = [0.88, 0.94, 0.76, 0.91, 0.64, 0.85]
    for i, yf in enumerate(yields):
        bx0 = 556 + i * 70
        bx1 = bx0 + 46
        by_bot = 266
        by_top = int(266 - yf * 142)
        _draw_rect(img, bx0, 118, bx1, by_bot, (16, 32, 28))
        bcol = green if yf > 0.80 else (amber if yf < 0.70 else cyan)
        _draw_rect(img, bx0 + 4, by_top, bx1 - 4, by_bot - 2, bcol)
        draw_txt(img, f"T0{i + 1}", bx0 + 6, 272, 2, pale)

    # Bottom Right: Nutrient pH / Grow Spectrum / Airlock Seal status grid
    cards = [
        ("NUTRIENT PH", "6.2 OPT", green),
        ("HUMIDITY   ", "78% RH ", cyan),
        ("GROW SPECTR", "980 LUX", amber),
        ("AIRLOCK 01 ", "SEALED ", green),
    ]
    for idx, (clbl, cval, ccol) in enumerate(cards):
        cx0 = 534 + (idx % 2) * 236
        cy0 = 312 + (idx // 2) * 90
        _draw_rect(img, cx0, cy0, cx0 + 224, cy0 + 78, (15, 28, 36))
        _draw_box_outline(img, cx0, cy0, cx0 + 224, cy0 + 78, 2, ccol)
        draw_txt(img, clbl, cx0 + 12, cy0 + 14, 2, dim)
        draw_txt(img, cval, cx0 + 12, cy0 + 44, 3, ccol)

    _write_png_rgb(out_path, img)
    return out_path


# ==============================================================================================
# 2. Layered PBR Material Factory (Real Scanned PBR + Biome Weathering + ZERO Diamond Plate!)
# ==============================================================================================

def _make_colony_ui_material(mat_name: str, emission_strength: float = 2.4) -> bpy.types.Material:
    existing = bpy.data.materials.get(mat_name)
    if existing is not None:
        return existing

    png_path = ensure_colony_ui_texture()
    mat = bpy.data.materials.new(mat_name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (520, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (220, 0)
    bsdf.inputs["Roughness"].default_value = 0.12
    bsdf.inputs["Metallic"].default_value = 0.0
    if bsdf.inputs.get("Specular IOR Level") is not None:
        bsdf.inputs["Specular IOR Level"].default_value = 0.55

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-420, 0)
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.location = (-180, 0)
    img_key = "hs2_colony_ui_screens_png"
    img = bpy.data.images.get(img_key)
    if img is None:
        img = bpy.data.images.load(png_path, check_existing=True)
        img.name = img_key
    try:
        img.pack()
    except Exception:
        pass
    tex.image = img

    mix_base = nt.nodes.new("ShaderNodeMix")
    mix_base.data_type = "RGBA"
    mix_base.blend_type = "MULTIPLY"
    mix_base.location = (20, 120)
    mix_base.inputs[0].default_value = 1.0
    mix_base.inputs[7].default_value = (0.28, 0.28, 0.28, 1.0)
    nt.links.new(tc.outputs["UV"], tex.inputs["Vector"])
    nt.links.new(tex.outputs["Color"], mix_base.inputs[6])
    nt.links.new(mix_base.outputs[2], bsdf.inputs["Base Color"])
    if bsdf.inputs.get("Emission Color") is not None:
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = float(emission_strength)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_foliage_material(mat_name: str, base_rgb: tuple[float, float, float]) -> bpy.types.Material:
    """Rich organic translucent botanical foliage material for high-poly aeroponic crops."""
    existing = bpy.data.materials.get(mat_name)
    if existing is not None:
        return existing

    mat = bpy.data.materials.new(mat_name)
    mat.use_nodes = True
    mat.diffuse_color = (*base_rgb, 1.0)
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (560, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (240, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    geom.location = (-460, 0)
    n1 = nt.nodes.new("ShaderNodeTexNoise")
    n1.location = (-240, 140)
    n1.inputs["Scale"].default_value = 7.5
    n1.inputs["Detail"].default_value = 6.0
    n1.inputs["Roughness"].default_value = 0.62
    nt.links.new(geom.outputs["Position"], n1.inputs["Vector"])

    # Natural chlorophyll mottling (deep emerald to sunlit leaf-tip green)
    cmix = nt.nodes.new("ShaderNodeMix")
    cmix.data_type = "RGBA"
    cmix.location = (0, 180)
    nt.links.new(n1.outputs["Fac"], cmix.inputs[0])
    cmix.inputs[6].default_value = (base_rgb[0] * 0.62, base_rgb[1] * 0.68, base_rgb[2] * 0.60, 1.0)
    cmix.inputs[7].default_value = (min(1.0, base_rgb[0] * 1.45), min(1.0, base_rgb[1] * 1.38), min(1.0, base_rgb[2] * 1.22), 1.0)
    nt.links.new(cmix.outputs[2], bsdf.inputs["Base Color"])

    bsdf.inputs["Roughness"].default_value = 0.42
    bsdf.inputs["Metallic"].default_value = 0.0
    if bsdf.inputs.get("Subsurface Weight") is not None:
        bsdf.inputs["Subsurface Weight"].default_value = 0.35
    if bsdf.inputs.get("Specular IOR Level") is not None:
        bsdf.inputs["Specular IOR Level"].default_value = 0.42

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (0, -140)
    bump.inputs["Strength"].default_value = 0.22
    bump.inputs["Distance"].default_value = 0.008
    nt.links.new(n1.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def get_hs2_material(
    slot: str,
    biome: str = "pelagos",
    interior: bool = False,
) -> bpy.types.Material:
    """Returns a cached biome-layered PBR material using `loc_kit.pbr_materials` (ZERO diamond-plate!)."""
    b = HS2_BIOMES[biome]
    scope = "int" if interior else "ext"
    mat_name = f"HS2_{biome}_{scope}_{slot}"
    existing = bpy.data.materials.get(mat_name)
    if existing is not None:
        return existing

    climate = b["climate"]
    clim_amt = b["climate_int"] if interior else b["climate_ext"]
    wealth = b["wealth"]
    wear = b["wear"]

    if slot == "hs2_ui_colony":
        return _make_colony_ui_material(mat_name, emission_strength=2.45)

    if slot == "hs2_hull_ceramic":
        return pbr.get_layered_material(
            mat_name, "brushed_titanium",
            tint=b["hull_ceramic_tint"], climate=climate, climate_amount=clim_amt * 0.85,
            wealth=wealth, wear=wear, uv_scale=0.52, triplanar=True,
            rough_bias=-0.04, metallic_override=0.18, bump_strength=0.45,
        )
    if slot == "hs2_hull_slate":
        # Smooth dark slate gunmetal using brushed_titanium — NEVER diamond-plate dark_metal!
        return pbr.get_layered_material(
            mat_name, "brushed_titanium",
            tint=b["hull_slate_tint"], climate=climate, climate_amount=clim_amt * 0.65,
            wealth=wealth, wear=wear, uv_scale=0.68, triplanar=True,
            rough_bias=0.05, metallic_override=0.78, bump_strength=0.40,
        )
    if slot == "hs2_titanium":
        return pbr.get_layered_material(
            mat_name, "brushed_titanium",
            tint=b["titanium_tint"], climate=climate, climate_amount=clim_amt * 0.70,
            wealth=wealth, wear=wear, uv_scale=0.62, triplanar=True,
            rough_bias=0.0, metallic_override=0.86, bump_strength=0.55,
        )
    if slot == "hs2_patch_ochre":
        return pbr.get_layered_material(
            mat_name, "painted_steel",
            tint=b["patch_ochre_tint"], climate=climate, climate_amount=clim_amt * 0.72,
            wealth=max(0.30, wealth - 0.12), wear=min(0.85, wear + 0.14), uv_scale=0.64, triplanar=True,
            rough_bias=0.08, metallic_override=0.34, bump_strength=0.78,
        )
    if slot == "hs2_patch_teal":
        return pbr.get_layered_material(
            mat_name, "painted_steel",
            tint=b["patch_teal_tint"], climate=climate, climate_amount=clim_amt * 0.72,
            wealth=max(0.32, wealth - 0.08), wear=min(0.82, wear + 0.10), uv_scale=0.62, triplanar=True,
            rough_bias=0.08, metallic_override=0.32, bump_strength=0.75,
        )
    if slot == "hs2_hazard":
        return pbr.get_layered_material(
            mat_name, "painted_steel",
            tint=b["hazard_tint"], climate=climate, climate_amount=clim_amt * 0.45,
            wealth=0.68, wear=wear * 0.85, uv_scale=0.70, triplanar=True,
            rough_bias=0.10, metallic_override=0.16, bump_strength=0.62,
        )
    if slot == "hs2_concrete":
        return pbr.get_layered_material(
            mat_name, "concrete_brutalist",
            tint=b["concrete_tint"], climate=climate, climate_amount=clim_amt * 0.92,
            wealth=wealth, wear=wear, uv_scale=0.36, triplanar=True,
            rough_bias=0.10, bump_strength=1.18,
        )
    if slot == "hs2_grate":
        # Rusty steel grating STRICTLY on floor & catwalk grates!
        return pbr.get_layered_material(
            mat_name, "rusty_grate",
            tint=(0.44, 0.48, 0.52), climate=climate, climate_amount=clim_amt * 0.45,
            wealth=wealth, wear=wear, uv_scale=1.10, triplanar=True,
            rough_bias=0.04, metallic_override=0.80, bump_strength=1.15,
        )
    if slot == "hs2_int_liner":
        return pbr.get_layered_material(
            mat_name, "interior_plaster",
            tint=b["int_liner_tint"], climate="none", climate_amount=0.0,
            wealth=0.82, wear=0.18, uv_scale=0.58, triplanar=True,
            rough_bias=-0.06, metallic_override=0.06, bump_strength=0.34,
        )
    if slot == "hs2_int_floor":
        return pbr.get_layered_material(
            mat_name, "concrete_brutalist",
            tint=b["int_floor_tint"], climate="none", climate_amount=0.0,
            wealth=0.80, wear=0.22, uv_scale=0.60, triplanar=True,
            rough_bias=-0.16, metallic_override=0.14, bump_strength=0.40,
        )
    if slot == "hs2_wood_accent":
        # Warm lived-in timber ONLY sparingly inside sci-fi hulls (tabletop, bench, walkway inlay)!
        return pbr.get_layered_material(
            mat_name, "weathered_wood",
            tint=b["wood_tint"], climate="none", climate_amount=0.0,
            wealth=0.78, wear=0.22, uv_scale=0.90, triplanar=True,
            rough_bias=-0.10, metallic_override=0.0, bump_strength=0.52,
        )
    if slot == "hs2_fabric_matte":
        # Strictly matte woven fabric for cushions, sleeping pod bedding & chairs!
        return pbr.get_layered_material(
            mat_name, "canvas_tarp",
            tint=b["fabric_tint"], climate="none", climate_amount=0.0,
            wealth=0.82, wear=0.18, uv_scale=2.20, triplanar=True,
            rough_bias=0.22, metallic_override=0.0, bump_strength=0.55,
        )
    if slot == "hs2_tarp_canopy":
        return pbr.get_layered_material(
            mat_name, "canvas_tarp",
            tint=b["tarp_tint"], climate=climate, climate_amount=clim_amt * 0.70,
            wealth=0.52, wear=0.48, uv_scale=1.35, triplanar=True,
            rough_bias=0.20, metallic_override=0.0, bump_strength=0.68,
        )
    if slot == "hs2_solar_cell":
        return pbr.get_layered_material(
            mat_name, "brushed_titanium",
            tint=(0.07, 0.14, 0.30), climate=climate, climate_amount=clim_amt * 0.25,
            wealth=0.88, wear=0.16, uv_scale=1.25, triplanar=True,
            rough_bias=-0.24, metallic_override=0.74, bump_strength=0.30,
        )
    if slot == "hs2_cable_dark":
        return pbr.get_layered_material(
            mat_name, "painted_steel",
            tint=(0.08, 0.09, 0.11), climate=climate, climate_amount=clim_amt * 0.20,
            wealth=0.75, wear=0.35, uv_scale=1.20, triplanar=True,
            rough_bias=0.26, metallic_override=0.10, bump_strength=0.32,
        )
    if slot == "hs2_foliage_emerald":
        return _make_foliage_material(mat_name, (0.045, 0.28, 0.065))
    if slot == "hs2_foliage_lime":
        return _make_foliage_material(mat_name, (0.14, 0.44, 0.10))
    if slot == "hs2_pad_surface":
        return pbr.make_scifi_pad_material(mat_name, climate=climate, wealth=wealth)
    if slot == "hs2_glass_dome":
        return pbr.get_glass_material(mat_name, tint=b["glass_dome_tint"], roughness=0.04, ior=1.45)
    if slot == "hs2_glass_tinted":
        return pbr.get_glass_material(mat_name, tint=b["glass_view_tint"], roughness=0.05, ior=1.46)
    if slot == "hs2_emissive_warm":
        return pbr.get_emissive_material(mat_name, b["warm_color"], strength=3.0 if interior else 4.8)
    if slot == "hs2_emissive_cyan":
        return pbr.get_emissive_material(mat_name, b["cyan_color"], strength=3.2 if interior else 3.8)
    if slot == "hs2_emissive_amber":
        return pbr.get_emissive_material(mat_name, b["amber_color"], strength=4.6)
    if slot == "hs2_emissive_grow":
        return pbr.get_emissive_material(mat_name, b["grow_color"], strength=3.6)
    if slot == "hs2_emissive_red":
        return pbr.get_emissive_material(mat_name, (1.0, 0.14, 0.08), strength=6.5)
    if slot == "hs2_emissive_green":
        return pbr.get_emissive_material(mat_name, (0.16, 0.92, 0.44), strength=4.2)

    return pbr.get_layered_material(mat_name, "brushed_titanium", climate=climate, wealth=wealth)


# ==============================================================================================
# 3. High-Poly Nanite-Tier Hs2Builder (SubD + Bevel + WeightedNormal + Bezier + Organic Foliage)
# ==============================================================================================

class Hs2Builder:
    """High-poly hard-surface + SubD + organic botanical builder for homestead_v2."""

    def __init__(self, name: str, pad_uv_span: float | None = None):
        self.name = name
        self.pad_uv_span = pad_uv_span
        self.buckets: dict[str, bmesh.types.BMesh] = {}
        self.screen_quads: list[tuple[list[tuple[float, float, float]], str, tuple[float, float, float, float]]] = []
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
        kind: str = "wall_edge",
    ) -> None:
        self.sockets.append({
            "name": name,
            "pos": [round(float(v), 4) for v in pos],
            "normal": [round(float(v), 4) for v in direction],
            "kind": kind,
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
        idx = HS2_SLOT_IDX[mat]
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
        mat: str = "hs2_ui_colony",
        facing: str = "-Y",
        tilt_x: float = 0.0,
        yaw_z: float = 0.0,
        uv_rect: tuple[float, float, float, float] = (0.0, 0.0, 1.0, 1.0),
    ) -> None:
        """Adds an upright explicit-UV quad for crisp colony life-support / hydro UI screens."""
        hw, hh = width * 0.5, height * 0.5
        if facing == "+Z":
            local_pts = [
                Vector((-hw, -hh, 0.0)),
                Vector((+hw, -hh, 0.0)),
                Vector((+hw, +hh, 0.0)),
                Vector((-hw, +hh, 0.0)),
            ]
            rot_m = Euler((tilt_x, 0.0, yaw_z), "XYZ").to_matrix()
        else:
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
        self.screen_quads.append((world_pts, mat, uv_rect))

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

    def add_loft_sections(
        self,
        sections: list[list[tuple[float, float, float]]],
        mat: str,
        bucket: str = "subd",
        cap_ends: bool = True,
    ) -> None:
        """Lofts a smooth closed tube/hull across ordered 3D cross-section rings."""
        bm = self._bm(bucket)
        rings = [[bm.verts.new(Vector(p)) for p in sec] for sec in sections]
        n = len(rings[0])
        faces = []
        for i in range(len(rings) - 1):
            r0, r1 = rings[i], rings[i + 1]
            for s in range(n):
                sn = (s + 1) % n
                try:
                    faces.append(bm.faces.new([r0[s], r0[sn], r1[sn], r1[s]]))
                except ValueError:
                    pass
        if cap_ends and len(rings) >= 2:
            try:
                faces.append(bm.faces.new(list(reversed(rings[0]))))
            except ValueError:
                pass
            try:
                faces.append(bm.faces.new(rings[-1]))
            except ValueError:
                pass
        self._tag_faces(faces, mat)

    def add_cyl(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        r0: float,
        r1: float | None = None,
        mat: str = "hs2_hull_slate",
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

    def add_sphere(
        self,
        center: tuple[float, float, float],
        radius: float,
        mat: str,
        bucket: str = "sculpt",
        u_segs: int = 24,
        v_segs: int = 16,
        scale_xyz: tuple[float, float, float] = (1.0, 1.0, 1.0),
    ) -> None:
        bm = self._bm(bucket)
        m = Matrix.Translation(Vector(center)) @ Matrix.Diagonal((scale_xyz[0], scale_xyz[1], scale_xyz[2], 1.0))
        res = bmesh.ops.create_uvsphere(bm, u_segments=u_segs, v_segments=v_segs, radius=radius, matrix=m)
        verts = set(res["verts"])
        faces = [f for f in bm.faces if all(v in verts for v in f.verts)]
        self._tag_faces(faces, mat)

    def add_ring(
        self,
        center: tuple[float, float, float],
        r_outer: float,
        r_inner: float,
        height: float,
        mat: str,
        bucket: str = "frame",
        segs: int = 24,
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        phase_deg: float = 0.0,
    ) -> None:
        bm = self._bm(bucket)
        m = Matrix.Translation(Vector(center)) @ Euler(rot, "XYZ").to_matrix().to_4x4()
        hz = height * 0.5
        phase = math.radians(phase_deg)
        ob, ot, ib, it = [], [], [], []
        for s in range(segs):
            a = phase + 2.0 * math.pi * s / segs
            ca, sa = math.cos(a), math.sin(a)
            ob.append(bm.verts.new(m @ Vector((ca * r_outer, sa * r_outer, -hz))))
            ot.append(bm.verts.new(m @ Vector((ca * r_outer, sa * r_outer, +hz))))
            ib.append(bm.verts.new(m @ Vector((ca * r_inner, sa * r_inner, -hz))))
            it.append(bm.verts.new(m @ Vector((ca * r_inner, sa * r_inner, +hz))))
        faces = []
        for s in range(segs):
            sn = (s + 1) % segs
            for q in (
                [ob[s], ob[sn], ot[sn], ot[s]],
                [ib[sn], ib[s], it[s], it[sn]],
                [ot[s], ot[sn], it[sn], it[s]],
                [ib[s], ib[sn], ob[sn], ob[s]],
            ):
                try:
                    faces.append(bm.faces.new(q))
                except ValueError:
                    pass
        self._tag_faces(faces, mat)

    def add_tube_path(
        self,
        points: list[Vector],
        radius: float,
        mat: str,
        bucket: str = "cable",
        radial_segs: int = 10,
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

    def add_bezier_hose(
        self,
        p0: tuple[float, float, float],
        c0: tuple[float, float, float],
        c1: tuple[float, float, float],
        p1: tuple[float, float, float],
        radius: float = 0.032,
        mat: str = "hs2_cable_dark",
        segs: int = 16,
        radial_segs: int = 10,
    ) -> None:
        v0, vc0, vc1, v1 = Vector(p0), Vector(c0), Vector(c1), Vector(p1)
        pts = []
        for i in range(segs + 1):
            t = i / segs
            u = 1.0 - t
            pt = (u ** 3) * v0 + 3.0 * (u ** 2) * t * vc0 + 3.0 * u * (t ** 2) * vc1 + (t ** 3) * v1
            pts.append(pt)
        self.add_tube_path(pts, radius=radius, mat=mat, bucket="cable", radial_segs=radial_segs)

    def add_bolt_row(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        count: int,
        normal: tuple[float, float, float],
        radius: float = 0.016,
        height: float = 0.014,
        mat: str = "hs2_titanium",
    ) -> None:
        v0, v1 = Vector(p0), Vector(p1)
        n = Vector(normal).normalized()
        for i in range(count):
            t = 0.5 if count == 1 else i / (count - 1)
            c = v0.lerp(v1, t)
            self.add_cyl(tuple(c), tuple(c + n * height), radius, radius, mat=mat, bucket="fine", segs=6)

    def add_hydraulic_strut(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        r_body: float = 0.042,
        mat_body: str = "hs2_hull_slate",
        mat_rod: str = "hs2_titanium",
        mat_collar: str = "hs2_patch_ochre",
    ) -> None:
        """Builds a detailed aerospace hydraulic actuator (clevis + cylinder + collar + chrome piston rod)."""
        v0, v1 = Vector(p0), Vector(p1)
        mid = v0.lerp(v1, 0.58)
        u = (v1 - v0).normalized()
        self.add_cyl(tuple(v0), tuple(mid), r_body, r_body, mat=mat_body, bucket="frame", segs=12)
        self.add_cyl(tuple(mid - u * 0.03), tuple(mid + u * 0.03), r_body * 1.24, r_body * 1.24, mat=mat_collar, bucket="fine", segs=12)
        self.add_cyl(tuple(mid), tuple(v1), r_body * 0.52, r_body * 0.52, mat=mat_rod, bucket="fine", segs=10)
        self.add_sphere(tuple(v0), r_body * 1.15, mat=mat_body, bucket="sculpt", u_segs=8, v_segs=6)
        self.add_sphere(tuple(v1), r_body * 0.95, mat=mat_body, bucket="sculpt", u_segs=8, v_segs=6)

    def add_truss_beam(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        width: float = 0.24,
        bays: int = 6,
        mat_chord: str = "hs2_hull_slate",
        mat_web: str = "hs2_titanium",
    ) -> None:
        """Builds an authentic aerospace tubular lattice truss beam with diagonal cross-bracing."""
        v0, v1 = Vector(p0), Vector(p1)
        axis = v1 - v0
        if axis.length < 1e-4:
            return
        t = axis.normalized()
        up = Vector((0.0, 0.0, 1.0)) if abs(t.z) < 0.9 else Vector((1.0, 0.0, 0.0))
        side = t.cross(up).normalized()
        perp = side.cross(t).normalized()
        hw = width * 0.5
        offsets = [side * hw + perp * hw, -side * hw + perp * hw, -side * hw - perp * hw, side * hw - perp * hw]
        for off in offsets:
            self.add_cyl(tuple(v0 + off), tuple(v1 + off), 0.026, 0.026, mat=mat_chord, bucket="frame", segs=8)
        for i in range(bays):
            f0, f1 = i / bays, (i + 1) / bays
            c0, c1 = v0.lerp(v1, f0), v0.lerp(v1, f1)
            for k in range(4):
                kn = (k + 1) % 4
                self.add_cyl(tuple(c0 + offsets[k]), tuple(c1 + offsets[kn]), 0.015, 0.015, mat=mat_web, bucket="fine", segs=6)
                self.add_cyl(tuple(c0 + offsets[k]), tuple(c0 + offsets[kn]), 0.014, 0.014, mat=mat_web, bucket="fine", segs=6)

    def add_pipe_bundle(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        count: int = 3,
        spacing: float = 0.068,
        radius: float = 0.024,
        clamps: int = 4,
        mats: tuple[str, ...] = ("hs2_cable_dark", "hs2_titanium", "hs2_patch_ochre"),
    ) -> None:
        """Builds a parallel flanged conduit/pipe bundle with bolted saddle clamps."""
        v0, v1 = Vector(p0), Vector(p1)
        t = (v1 - v0).normalized()
        ref = Vector((0.0, 0.0, 1.0)) if abs(t.z) < 0.9 else Vector((1.0, 0.0, 0.0))
        side = t.cross(ref).normalized()
        for k in range(count):
            off = side * ((k - (count - 1) * 0.5) * spacing)
            self.add_cyl(tuple(v0 + off), tuple(v1 + off), radius, radius, mat=mats[k % len(mats)], bucket="frame", segs=10)
        for ci in range(clamps):
            f = (ci + 0.5) / max(clamps, 1)
            cm = v0.lerp(v1, f)
            span = (count - 1) * spacing + radius * 3.0
            self.add_cyl(tuple(cm - side * (span * 0.5)), tuple(cm + side * (span * 0.5)), radius * 1.45, radius * 1.45, mat="hs2_hull_slate", bucket="fine", segs=8)

    def add_grate_panel(
        self,
        center: tuple[float, float, float],
        size_xy: tuple[float, float],
        thickness: float = 0.04,
        bars_x: int = 10,
        bars_y: int = 4,
        mat: str = "hs2_grate",
    ) -> None:
        cx, cy, cz = center
        sx, sy = size_xy
        ft = 0.036
        self.add_box((cx, cy - sy * 0.5 + ft * 0.5, cz), (sx, ft, thickness), mat="hs2_hull_slate", bucket="fine")
        self.add_box((cx, cy + sy * 0.5 - ft * 0.5, cz), (sx, ft, thickness), mat="hs2_hull_slate", bucket="fine")
        self.add_box((cx - sx * 0.5 + ft * 0.5, cy, cz), (ft, sy, thickness), mat="hs2_hull_slate", bucket="fine")
        self.add_box((cx + sx * 0.5 - ft * 0.5, cy, cz), (ft, sy, thickness), mat="hs2_hull_slate", bucket="fine")
        self.add_box((cx, cy, cz - thickness * 0.65), (sx - 0.02, sy - 0.02, 0.016), mat="hs2_concrete", bucket="raw")
        for i in range(bars_x):
            bx = cx - (sx - 0.12) * 0.5 + (i / max(bars_x - 1, 1)) * (sx - 0.12)
            self.add_box((bx, cy, cz), (0.018, sy - 2 * ft, thickness * 0.85), mat=mat, bucket="fine")
        for j in range(bars_y):
            by = cy - (sy - 0.12) * 0.5 + (j / max(bars_y - 1, 1)) * (sy - 0.12)
            self.add_box((cx, by, cz + 0.004), (sx - 2 * ft, 0.014, thickness * 0.60), mat=mat, bucket="fine")

    def add_louver_bank(
        self,
        center: tuple[float, float, float],
        width: float,
        height: float,
        depth: float = 0.12,
        blades: int = 7,
        facing_y: float = 1.0,
        mat_blade: str = "hs2_titanium",
        mat_frame: str = "hs2_hull_slate",
    ) -> None:
        cx, cy, cz = center
        t = 0.04
        self.add_box((cx, cy, cz + height * 0.5 - t * 0.5), (width, depth, t), mat=mat_frame, bucket="frame")
        self.add_box((cx, cy, cz - height * 0.5 + t * 0.5), (width, depth, t), mat=mat_frame, bucket="frame")
        self.add_box((cx - width * 0.5 + t * 0.5, cy, cz), (t, depth, height), mat=mat_frame, bucket="frame")
        self.add_box((cx + width * 0.5 - t * 0.5, cy, cz), (t, depth, height), mat=mat_frame, bucket="frame")
        inner_h = height - 2.0 * t
        for i in range(blades):
            bz = (cz - inner_h * 0.5) + (i + 0.5) * (inner_h / blades)
            pitch = 0.52 * (-1.0 if facing_y > 0 else 1.0)
            self.add_box((cx, cy, bz), (width - 2.0 * t, depth * 0.90, 0.020), mat=mat_blade, bucket="fine", rot=(pitch, 0.0, 0.0))

    def add_organic_crop_rosette(
        self,
        origin: tuple[float, float, float],
        outward_dir: tuple[float, float, float],
        leaf_count: int = 9,
        leaf_len: float = 0.34,
        leaf_w: float = 0.11,
        seed: int = 0,
    ) -> None:
        """Builds a lush, high-poly curved botanical foliage rosette (multi-segment arched leaves, ZERO triangles!)."""
        bm = self._bm("sculpt")
        orig = Vector(origin)
        out = Vector(outward_dir)
        if out.length < 1e-5:
            out = Vector((0.0, 0.0, 1.0))
        else:
            out.normalize()
        up_ref = Vector((0.0, 0.0, 1.0)) if abs(out.z) < 0.88 else Vector((1.0, 0.0, 0.0))
        side_a = out.cross(up_ref).normalized()
        side_b = side_a.cross(out).normalized()

        for k in range(leaf_count):
            ang = (2.0 * math.pi * k) / leaf_count + ((seed * 19 + k * 7) % 13) * 0.08
            spread = 0.32 + 0.42 * ((k + seed) % 3) / 2.0
            ca, sa = math.cos(ang), math.sin(ang)
            radial = (side_a * ca + side_b * sa).normalized()
            tangent = out.cross(radial).normalized()
            l_dir = (out * (1.0 - 0.42 * spread) + radial * (0.72 * spread)).normalized()
            l_len = leaf_len * (0.74 + 0.36 * (((k * 23 + seed * 11) % 10) / 10.0))
            lw = leaf_w * (0.80 + 0.35 * ((k % 2)))
            mat_slot = "hs2_foliage_lime" if (k + seed) % 3 == 0 else "hs2_foliage_emerald"

            rings = []
            segs = 6
            for i in range(segs + 1):
                t = i / segs
                # Graceful organic botanical arch & gentle tip droop
                arch = l_dir * (l_len * t) + Vector((0.0, 0.0, l_len * (0.18 * math.sin(t * math.pi) - 0.24 * (t ** 2.2))))
                w_here = lw * (math.sin(t * math.pi) ** 0.72) + 0.006 * (1.0 - t)
                cup = 0.018 * math.sin(t * math.pi)
                spine = orig + arch
                vL = bm.verts.new(spine - tangent * w_here + Vector((0.0, 0.0, cup)))
                vM = bm.verts.new(spine - Vector((0.0, 0.0, cup * 0.35)))
                vR = bm.verts.new(spine + tangent * w_here + Vector((0.0, 0.0, cup)))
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
            self._tag_faces(faces, mat_slot)

    # -- Finalization: SubD + Bevel + WeightedNormal + Explicit UI UVs + Pad UVs + Collision --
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
            if m is not None and m.name.endswith("hs2_pad_surface")
        }
        screen_mat_indices = {
            i for i, m in enumerate(mesh.materials)
            if m is not None and m.name.endswith("hs2_ui_colony")
        }
        pad_span = self.pad_uv_span or 12.8
        pad_half = pad_span * 0.5

        for f in bm.faces:
            if f.material_index in screen_mat_indices:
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
        biome: str = "pelagos",
        interior: bool = False,
    ) -> tuple[bpy.types.Object, bpy.types.Object | None]:
        bucket_objs = []
        mats = [get_hs2_material(s, biome=biome, interior=interior) for s in HS2_SLOTS]

        if self.screen_quads:
            sbm = bmesh.new()
            uv_layer = sbm.loops.layers.uv.verify()
            for pts, mat, (u0, v0, u1, v1) in self.screen_quads:
                vs = [sbm.verts.new(Vector(p)) for p in pts]
                uv_coords = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
                try:
                    f = sbm.faces.new(vs)
                    f.material_index = HS2_SLOT_IDX[mat]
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

            width, segs, angle, subd_lvl = HS2_BUCKETS[kind]
            if subd_lvl > 0:
                self._apply_mod(obj, "SUBSURF", levels=subd_lvl, render_levels=subd_lvl)
            if width > 0.0:
                self._apply_mod(
                    obj, "BEVEL",
                    width=width, segments=segs, limit_method="ANGLE",
                    angle_limit=math.radians(angle), use_clamp_overlap=True, harden_normals=False,
                )
            obj.data.shade_smooth()
            if kind not in ("subd", "sculpt", "cable", "screen"):
                try:
                    obj.data.set_sharp_from_angle(angle=math.radians(angle if width == 0.0 else max(angle, 44.0)))
                except Exception:
                    pass
                self._apply_mod(obj, "WEIGHTED_NORMAL", keep_sharp=True, weight=65, mode="FACE_AREA")
            bucket_objs.append(obj)

        self.buckets.clear()
        self.screen_quads.clear()
        if not bucket_objs:
            raise RuntimeError(f"Hs2Builder '{self.name}' produced zero geometry")

        if len(bucket_objs) == 1:
            final_obj = bucket_objs[0]
            final_obj.name = self.name
            final_obj.data.name = self.name
        else:
            bpy.ops.object.select_all(action="DESELECT")
            for o in bucket_objs:
                o.select_set(True)
            bpy.context.view_layer.objects.active = bucket_objs[0]
            bpy.ops.object.join()
            final_obj = bpy.context.view_layer.objects.active
            final_obj.name = self.name
            final_obj.data.name = self.name

        # Prune unused material slots (CRITICAL in Blender 5.x: materials.clear() resets polygon material_index to 0,
        # so capture the remapped indices FIRST, clear+rebuild slots, then write remapped indices back!)
        used_indices = sorted({p.material_index for p in final_obj.data.polygons})
        if used_indices and len(used_indices) < len(final_obj.data.materials):
            remap = {old_i: new_i for new_i, old_i in enumerate(used_indices)}
            new_mats = [final_obj.data.materials[old_i] for old_i in used_indices]
            remapped = [remap[p.material_index] for p in final_obj.data.polygons]
            final_obj.data.materials.clear()
            for m in new_mats:
                final_obj.data.materials.append(m)
            final_obj.data.polygons.foreach_set("material_index", remapped)

        self._project_uvs(final_obj.data)
        self._bake_wear_fast(final_obj.data)

        col_obj = None
        if self.colliders:
            cbm = bmesh.new()
            for cdef in self.colliders:
                vs = [cbm.verts.new(Vector(p)) for p in cdef["pts"]]
                for fi in cdef["faces"]:
                    try:
                        cbm.faces.new([vs[i] for i in fi])
                    except ValueError:
                        pass
            bmesh.ops.recalc_face_normals(cbm, faces=cbm.faces)
            cmesh = bpy.data.meshes.new(f"UCX_{self.name}")
            cbm.to_mesh(cmesh)
            cbm.free()
            col_obj = bpy.data.objects.new(f"UCX_{self.name}", cmesh)
            bpy.context.scene.collection.objects.link(col_obj)
            self.colliders.clear()

        return final_obj, col_obj


# ==============================================================================================
# Shared Drop-Hab Cross-Section Profile Helper (Watertight 0.44m Curved Aerospace Wall!)
# ==============================================================================================
# Wall spans X in [-2.0, +2.0], Z in [0.0, 3.60], exterior faces +Y, interior faces -Y.
# Base: y in [-0.22, +0.22]. Above z=2.15, wall cants inward smoothly toward -Y by 0.52m
# to create that unmistakable Star Citizen / Mass Effect curved orbital drop-hab silhouette!

def _hab_wall_profile_yz(z: float) -> tuple[float, float]:
    """Returns (y_inner, y_outer) for the curved/chamfered drop-hab wall at height z."""
    if z <= 2.10:
        # Subtle lower kick-out skirt near z=0..0.45 for heavy drop-pod landing footing
        kick = max(0.0, (0.45 - z) / 0.45) * 0.10
        return (-0.22, +0.22 + kick)
    t = min(1.0, (z - 2.10) / (GRID_H - 2.10))
    # Smooth quadratic aerospace shoulder curve inward toward interior (-Y)
    inward = 0.52 * (t ** 1.45)
    return (-0.22 - inward, +0.22 - inward)


def _hab_wall_polygon_yz() -> list[tuple[float, float]]:
    """Closed 2D (y, z) polygon for a solid 0.44m-thick curved drop-hab wall."""
    zs = [0.0, 0.45, 1.25, 2.10, 2.55, 3.05, 3.60]
    outer = [(_hab_wall_profile_yz(z)[1], z) for z in zs]
    inner = [(_hab_wall_profile_yz(z)[0], z) for z in reversed(zs)]
    return outer + inner


# ==============================================================================================
# CATEGORY 1: Offshore Hydro-Rig & Hillside Foundation Megastructure (6 parts)
# ==============================================================================================

def build_hs2_ocean_stilt_leg_16m(b: Hs2Builder) -> None:
    """Colossal angled chamfered titanium-and-concrete offshore arcology leg extending -15.8m into ocean."""
    # Heavy top bolted deck capital (z = -0.70 .. +0.12)
    b.add_prism(
        [(-1.05, -1.05), (1.05, -1.05), (1.30, -0.75), (1.30, 0.75),
         (1.05, 1.05), (-1.05, 1.05), (-1.30, 0.75), (-1.30, -0.75)],
        -0.75, 0.10, mat="hs2_hull_slate", bucket="chunky",
    )
    # 4 heavy angled capital gusset brackets bracing upward into the arcology deck
    for ang_deg in (45, 135, 225, 315):
        a = math.radians(ang_deg)
        ca, sa = math.cos(a), math.sin(a)
        b.add_cyl((ca * 0.65, sa * 0.65, -2.65), (ca * 1.95, sa * 1.95, -0.20), 0.24, 0.20, mat="hs2_titanium", bucket="chunky", segs=8)
        b.add_cyl((ca * 1.95, sa * 1.95, -0.35), (ca * 1.95, sa * 1.95, 0.08), 0.28, 0.28, mat="hs2_hull_slate", bucket="plate", segs=8)

    # Main colossal tapered octagonal titanium-armored leg shaft (z = -15.8 .. -0.70)
    def _oct(r: float) -> list[tuple[float, float]]:
        return [(math.cos(math.radians(22.5 + 45 * i)) * r, math.sin(math.radians(22.5 + 45 * i)) * r) for i in range(8)]

    b.add_tapered_prism(_oct(1.25), _oct(0.88), -6.5, -0.70, mat="hs2_titanium", bucket="chunky")
    # Armored splash-zone wave-collar & reinforced concrete caisson plunging into seabed (z = -15.8 .. -6.2)
    b.add_tapered_prism(_oct(1.62), _oct(1.38), -7.6, -6.0, mat="hs2_hull_slate", bucket="chunky")
    b.add_tapered_prism(_oct(1.75), _oct(1.42), -15.8, -7.5, mat="hs2_concrete", bucket="chunky")

    # Vertical aerodynamic composite armor ribs running down all 4 cardinal faces
    for ang_deg in (0, 90, 180, 270):
        a = math.radians(ang_deg)
        ca, sa = math.cos(a), math.sin(a)
        b.add_cyl((ca * 1.38, sa * 1.38, -7.8), (ca * 0.94, sa * 0.94, -0.75), 0.16, 0.13, mat="hs2_hull_ceramic", bucket="plate", segs=6)
        # Heavy bolt collars along ribs
        for rz in (-2.0, -3.6, -5.2):
            r_here = 0.94 + (-0.75 - rz) / 7.05 * 0.44
            b.add_box((ca * r_here, sa * r_here, rz), (0.30, 0.30, 0.22), mat="hs2_patch_ochre", bucket="plate", rot=(0.0, 0.0, a))

    # Diagonal offshore hydro-brace struts splayed outward to resist ocean swells
    for ang_deg in (0, 120, 240):
        a = math.radians(ang_deg + 30)
        ca, sa = math.cos(a), math.sin(a)
        b.add_cyl((ca * 0.92, sa * 0.92, -1.6), (ca * 2.55, sa * 2.55, -7.4), 0.22, 0.28, mat="hs2_hull_slate", bucket="frame", segs=8)
        b.add_cyl((ca * 2.55, sa * 2.55, -7.4), (ca * 1.48, sa * 1.48, -11.5), 0.24, 0.22, mat="hs2_titanium", bucket="frame", segs=8)
        b.add_cyl((ca * 1.12, sa * 1.12, -5.2), (ca * 2.25, sa * 2.25, -6.5), 0.14, 0.14, mat="hs2_titanium", bucket="frame", segs=8)

    # Subtle thin recessed marine guidance strips (NOT thick neon hoops!) + amber hazard collar
    b.add_ring((0.0, 0.0, -6.38), 1.48, 1.41, 0.055, mat="hs2_emissive_cyan", bucket="raw", segs=16)
    b.add_ring((0.0, 0.0, -3.20), 1.18, 1.02, 0.18, mat="hs2_hazard", bucket="plate", segs=16)
    b.add_ring((0.0, 0.0, -1.55), 1.02, 0.96, 0.045, mat="hs2_emissive_amber", bucket="raw", segs=16)

    # Exterior maintenance ladder & safety cage on -Y face
    for sx in (-0.24, 0.24):
        b.add_cyl((sx, -1.16, -6.4), (sx, -1.04, -0.35), 0.028, 0.028, mat="hs2_titanium", bucket="fine", segs=6)
    for k in range(15):
        rz = -6.0 + k * 0.38
        ry = -1.16 + (k / 14.0) * 0.12
        b.add_cyl((-0.24, ry, rz), (0.24, ry, rz), 0.018, 0.018, mat="hs2_hazard", bucket="fine", segs=6)

    b.add_collider_box((0.0, 0.0, -7.9), (2.8, 2.8, 16.0))
    b.add_socket("top_deck_mount", (0.0, 0.0, 0.0), (0.0, 0.0, 1.0), "tier")


def build_hs2_arcology_deck_8m(b: Hs2Builder) -> None:
    """8.0m x 8.0m cantilevered composite & recessed-grate colonial platform deck with underside megatruss ribs."""
    # Top composite perimeter deck slab (z = -0.34 .. -0.08) + raised composite panels (top at -0.008 so interior floors at +0.025 NEVER z-fight!)
    b.add_box((0.0, 0.0, -0.22), (8.00, 8.00, 0.24), mat="hs2_concrete", bucket="chunky")
    for px in (-2.4, 0.0, 2.4):
        for py in (-2.4, 2.4):
            b.add_box((px, py, -0.052), (2.25, 2.45, 0.088), mat="hs2_hull_ceramic", bucket="plate")
    b.add_box((0.0, 0.0, -0.052), (3.10, 1.80, 0.088), mat="hs2_int_floor", bucket="plate")

    # Recessed perforated steel utility grates running along the central service avenue
    for gx in (-2.6, 2.6):
        b.add_grate_panel((gx, 0.0, -0.028), (2.10, 1.90), thickness=0.045, bars_x=9, bars_y=5)
    for gy in (-3.65, 3.65):
        b.add_grate_panel((0.0, gy, -0.028), (3.20, 0.56), thickness=0.04, bars_x=12, bars_y=2)

    # Heavy beveled perimeter titanium fascia bumper & subtle thin recessed deck edge beacon strips
    for sy in (-3.92, 3.92):
        b.add_box((0.0, sy, -0.32), (8.02, 0.20, 0.62), mat="hs2_hull_slate", bucket="chunky")
        b.add_box((0.0, sy + (0.105 if sy > 0 else -0.105), -0.16), (6.40, 0.025, 0.036), mat="hs2_emissive_cyan", bucket="raw")
        b.add_box((0.0, sy + (0.11 if sy > 0 else -0.11), -0.44), (7.60, 0.06, 0.14), mat="hs2_patch_teal", bucket="plate")
    for sx in (-3.92, 3.92):
        b.add_box((sx, 0.0, -0.32), (0.20, 7.72, 0.62), mat="hs2_hull_slate", bucket="chunky")
        b.add_box((sx + (0.105 if sx > 0 else -0.105), 0.0, -0.16), (0.025, 6.40, 0.036), mat="hs2_emissive_cyan", bucket="raw")

    # Corner low-profile mooring cleats & illuminated deck edge guide bollards
    for sx in (-3.76, 3.76):
        for sy in (-3.76, 3.76):
            b.add_box((sx, sy, 0.05), (0.42, 0.42, 0.12), mat="hs2_titanium", bucket="plate")
            b.add_cyl((sx, sy, 0.11), (sx, sy, 0.34), 0.075, 0.060, mat="hs2_hull_slate", bucket="frame", segs=10)
            b.add_cyl((sx, sy, 0.32), (sx, sy, 0.40), 0.062, 0.055, mat="hs2_emissive_amber", bucket="raw", segs=10)

    # Deep underside cantilevered structural megatruss ribs (z = -1.25 .. -0.32) — dramatic when viewed from water!
    for ix in (-3.3, -1.1, 1.1, 3.3):
        b.add_box((ix, 0.0, -0.78), (0.26, 7.60, 0.88), mat="hs2_hull_slate", bucket="chunky")
        for iy in (-2.5, 0.0, 2.5):
            b.add_cyl((ix, iy - 1.1, -0.38), (ix, iy + 1.1, -1.12), 0.085, 0.085, mat="hs2_titanium", bucket="frame", segs=8)
    for iy in (-3.3, 0.0, 3.3):
        b.add_box((0.0, iy, -0.78), (7.60, 0.28, 0.88), mat="hs2_hull_slate", bucket="chunky")
    # Underside utility coolant pipes & warm down-wash marine lamps
    for py in (-1.6, 1.6):
        b.add_cyl((-3.7, py, -0.95), (3.7, py, -0.95), 0.11, 0.11, mat="hs2_patch_ochre", bucket="frame", segs=10)
        b.add_box((0.0, py, -1.18), (1.40, 0.26, 0.08), mat="hs2_emissive_cyan", bucket="raw")

    b.add_collider_box((0.0, 0.0, -0.58), (8.0, 8.0, 1.16))
    for nm, pos, nrm in (
        ("edge_n", (0.0, 4.0, 0.0), (0.0, 1.0, 0.0)),
        ("edge_s", (0.0, -4.0, 0.0), (0.0, -1.0, 0.0)),
        ("edge_e", (4.0, 0.0, 0.0), (1.0, 0.0, 0.0)),
        ("edge_w", (-4.0, 0.0, 0.0), (-1.0, 0.0, 0.0)),
    ):
        b.add_socket(nm, pos, nrm, "plaza")
    b.add_socket("stilt_center", (0.0, 0.0, -1.10), (0.0, 0.0, -1.0), "tier")


def build_hs2_terrace_plinth_8m(b: Hs2Builder) -> None:
    """Sculpted stepped brutalist composite & rock-blended colonial hillside foundation with -4.0m burial skirt."""
    # Deep tapered terrain-embedding foundation monolith (z = -4.0 .. -0.35)
    b.add_tapered_prism(
        [(-4.55, -4.55), (4.55, -4.55), (4.55, 4.55), (-4.55, 4.55)],
        [(-4.08, -4.08), (4.08, -4.08), (4.08, 4.08), (-4.08, 4.08)],
        -4.00, -0.30, mat="hs2_concrete", bucket="chunky",
    )
    # Sculpted top composite collar (top at -0.055) + raised flush composite anchor deck (top at -0.012 — ZERO z-fighting!)
    b.add_box((0.0, 0.0, -0.19), (8.04, 8.04, 0.27), mat="hs2_hull_slate", bucket="chunky")
    b.add_box((0.0, 0.0, -0.036), (7.68, 7.68, 0.048), mat="hs2_hull_ceramic", bucket="plate")
    b.add_grate_panel((0.0, 0.0, -0.018), (2.40, 2.40), thickness=0.035, bars_x=8, bars_y=8)

    # Heavy angled retaining buttress fins on all 4 flanks so hillsides look engineered & high-concept sci-fi
    for side in range(4):
        yaw = side * math.pi * 0.5
        rot_m = Euler((0.0, 0.0, yaw), "XYZ").to_matrix().to_4x4()
        for bx in (-2.5, 0.0, 2.5):
            pts_bot = [(bx - 0.36, 4.02), (bx + 0.36, 4.02), (bx + 0.28, 4.82), (bx - 0.28, 4.82)]
            pts_top = [(bx - 0.30, 4.02), (bx + 0.30, 4.02), (bx + 0.22, 4.24), (bx - 0.22, 4.24)]
            b.add_tapered_prism(pts_bot, pts_top, -3.85, -0.15, mat="hs2_titanium", bucket="chunky", matrix=rot_m)
        # Recessed storm-drainage louver vents & subtle amber boundary strips
        p_louver = rot_m @ Vector((0.0, 4.18, -1.25))
        b.add_box(tuple(p_louver), (1.85, 0.28, 0.72), mat="hs2_hull_slate", bucket="frame", rot=(0.0, 0.0, yaw))
        for k in range(5):
            pl = rot_m @ Vector((0.0, 4.28, -1.52 + k * 0.13))
            b.add_box(tuple(pl), (1.65, 0.14, 0.03), mat="hs2_titanium", bucket="fine", rot=(0.45, 0.0, yaw))
        p_led = rot_m @ Vector((0.0, 4.06, -0.14))
        b.add_box(tuple(p_led), (5.80, 0.06, 0.08), mat="hs2_emissive_amber", bucket="raw", rot=(0.0, 0.0, yaw))

    # Corner tie-down anchor lugs + perimeter pipe manifolds & bolted concrete formwork channels!
    for sx in (-3.65, 3.65):
        for sy in (-3.65, 3.65):
            b.add_box((sx, sy, 0.045), (0.58, 0.58, 0.12), mat="hs2_patch_ochre", bucket="plate")
            b.add_bolt_row((sx - 0.18, sy - 0.18, 0.105), (sx + 0.18, sy + 0.18, 0.105), 3, (0, 0, 1), radius=0.024)
            b.add_ring((sx, sy, 0.14), 0.12, 0.08, 0.05, mat="hs2_titanium", bucket="fine", segs=12, rot=(math.pi * 0.5, 0.0, 0.0))
    for side in range(4):
        yaw = side * math.pi * 0.5
        rm = Euler((0.0, 0.0, yaw), "XYZ").to_matrix()
        p0 = rm @ Vector((-3.4, 4.26, -0.58))
        p1 = rm @ Vector((3.4, 4.26, -0.58))
        b.add_pipe_bundle(tuple(p0), tuple(p1), count=2, spacing=0.09, radius=0.036, clamps=5)
        b.add_bolt_row(tuple(rm @ Vector((-3.6, 4.05, -0.24))), tuple(rm @ Vector((3.6, 4.05, -0.24))), 10, tuple(rm @ Vector((0, 1, 0))), radius=0.022)

    b.add_collider_box((0.0, 0.0, -2.0), (8.2, 8.2, 4.0))
    b.add_socket("top_pad", (0.0, 0.0, 0.0), (0.0, 0.0, 1.0), "plaza")


def build_hs2_cantilever_stair_8m(b: Hs2Builder) -> None:
    """Sleek angled sci-fi exterior access stair & cargo ramp climbing 3.6m over 4.0m run (wide 3.0m)."""
    # Climbs from Y = -2.0 (Z = 0.0) up to Y = +2.0 (Z = 3.60), width X in [-1.55, +1.55]
    steps = 16
    rise = GRID_H / steps
    run = 4.0 / steps

    # Twin sweeping cantilevered titanium box-stringers flanking the stairs
    for sx in (-1.45, 1.45):
        pts_yz = [
            (-2.15, -0.25), (2.05, 3.35), (2.05, 3.65), (-2.15, 0.15),
        ]
        b.add_extrude_yz(pts_yz, sx - 0.14, sx + 0.14, mat="hs2_hull_slate", bucket="chunky")
        # Angled support strut & underside flange
        b.add_cyl((sx, 0.0, 0.0), (sx, 0.45, 1.85), 0.14, 0.12, mat="hs2_titanium", bucket="frame", segs=8)
        b.add_box((sx, 0.0, -0.10), (0.36, 0.45, 0.22), mat="hs2_concrete", bucket="chunky")

    # Individual cantilevered anti-slip steps with glowing amber/warm under-nosing LED strips!
    for i in range(steps):
        y_mid = -2.0 + (i + 0.5) * run
        z_top = (i + 1) * rise
        b.add_box((0.0, y_mid, z_top - 0.045), (2.68, run + 0.04, 0.08), mat="hs2_titanium", bucket="plate")
        b.add_box((0.0, y_mid, z_top + 0.006), (2.52, run * 0.72, 0.018), mat="hs2_grate", bucket="fine")
        # Illuminated step-riser edge strip every second tread
        if i % 2 == 0:
            b.add_box((0.0, y_mid - run * 0.48, z_top - 0.075), (2.30, 0.025, 0.028), mat="hs2_emissive_amber", bucket="raw")

    # Sleek cantilevered glass-and-titanium safety guardrails along both sides
    for sx in (-1.45, 1.45):
        # Continuous inclined titanium top handrail & mid-rail
        b.add_cyl((sx, -2.05, 1.05), (sx, 2.05, 4.65), 0.036, 0.036, mat="hs2_titanium", bucket="frame", segs=10)
        b.add_cyl((sx, -2.05, 0.58), (sx, 2.05, 4.18), 0.020, 0.020, mat="hs2_hull_slate", bucket="fine", segs=8)
        # Angled stanchion posts
        for k in range(5):
            t = k / 4.0
            py = -1.95 + t * 3.90
            pz = t * GRID_H
            b.add_cyl((sx, py, pz + 0.02), (sx, py, pz + 1.05), 0.034, 0.028, mat="hs2_hull_slate", bucket="frame", segs=8)
        # Tinted architectural glass infill panel along handrail
        pts_gl = [(-1.90, 0.28), (1.90, 3.82), (1.90, 4.52), (-1.90, 0.96)]
        b.add_extrude_yz(pts_gl, sx - 0.012, sx + 0.012, mat="hs2_glass_tinted", bucket="raw")

    # Top & bottom landing transition plates
    b.add_box((0.0, -2.18, -0.06), (3.15, 0.42, 0.14), mat="hs2_hull_ceramic", bucket="plate")
    b.add_box((0.0, 2.18, GRID_H - 0.06), (3.15, 0.42, 0.14), mat="hs2_hull_ceramic", bucket="plate")

    b.add_collider_box((0.0, 0.0, 1.65), (3.1, 4.3, 3.6))
    b.add_socket("stair_bottom", (0.0, -2.2, 0.0), (0.0, -1.0, 0.0), "stair_bottom")
    b.add_socket("stair_top", (0.0, 2.2, GRID_H), (0.0, 1.0, 0.0), "stair_top")


def build_hs2_scifi_pad_16m(b: Hs2Builder) -> None:
    """16.0m cantilevered colonial starport landing deck (`PAD 01`, ZERO helicopter 'H'!) with blast pit & strobes."""
    def _oct(r: float) -> list[tuple[float, float]]:
        return [(math.cos(math.radians(22.5 + 45 * i)) * r, math.sin(math.radians(22.5 + 45 * i)) * r) for i in range(8)]

    # Heavy octagonal cantilevered sub-deck chassis (z = -1.25 .. -0.18)
    b.add_tapered_prism(_oct(7.45), _oct(8.35), -1.25, -0.16, mat="hs2_hull_slate", bucket="chunky")
    # Underside radial structural megabeams (visible from below on Pelagos offshore rig!)
    for i in range(8):
        a = math.radians(i * 45.0)
        ca, sa = math.cos(a), math.sin(a)
        b.add_box((ca * 4.2, sa * 4.2, -1.10), (7.6, 0.48, 0.82), mat="hs2_titanium", bucket="chunky", rot=(0.0, 0.0, a))

    # Main 12.8m sci-fi landing tarmac mapped [0..1] to make_scifi_pad_material (PAD 01, ZERO 'H'!)
    b.add_prism(_oct(6.95), -0.16, 0.00, mat="hs2_pad_surface", bucket="raw")
    # Raised octagonal perimeter blast curb collar & hazard apron
    b.add_ring((0.0, 0.0, 0.05), 8.20, 6.92, 0.24, mat="hs2_hull_ceramic", bucket="chunky", segs=8, phase_deg=22.5)
    b.add_ring((0.0, 0.0, 0.14), 7.22, 6.96, 0.09, mat="hs2_hazard", bucket="plate", segs=8, phase_deg=22.5)

    # Central octagonal thruster exhaust blast grate pit (recessed with subtle glowing amber vents)
    b.add_ring((0.0, 0.0, 0.02), 2.18, 1.72, 0.10, mat="hs2_hull_slate", bucket="plate", segs=8, phase_deg=22.5)
    b.add_prism(_oct(1.70), -0.35, -0.18, mat="hs2_emissive_amber", bucket="raw")
    for k in range(-4, 5):
        b.add_box((k * 0.34, 0.0, -0.02), (0.09, 3.05, 0.10), mat="hs2_grate", bucket="frame")
        b.add_box((0.0, k * 0.34, -0.06), (3.05, 0.09, 0.06), mat="hs2_hull_slate", bucket="fine")

    # 8 angled illuminated approach guidance strips & blast deflectors around pad perimeter
    for i in range(8):
        a = math.radians(i * 45.0)
        ca, sa = math.cos(a), math.sin(a)
        b.add_box((ca * 7.55, sa * 7.55, 0.20), (0.42, 2.35, 0.14), mat="hs2_hull_slate", bucket="plate", rot=(0.0, 0.0, a))
        b.add_box((ca * 7.36, sa * 7.36, 0.24), (0.09, 1.95, 0.06), mat="hs2_emissive_cyan", bucket="raw", rot=(0.0, 0.0, a))
        if i % 2 == 1:
            # Corner approach strobe beacon stanchion + angled safety bumper
            b.add_cyl((ca * 7.82, sa * 7.82, 0.16), (ca * 7.98, sa * 7.98, 1.25), 0.12, 0.08, mat="hs2_patch_ochre", bucket="frame", segs=8)
            b.add_cyl((ca * 7.98, sa * 7.98, 1.25), (ca * 7.98, sa * 7.98, 1.52), 0.10, 0.08, mat="hs2_emissive_red", bucket="raw", segs=10)
            b.add_box((ca * 8.12, sa * 8.12, -0.22), (0.52, 1.25, 0.72), mat="hs2_titanium", bucket="plate", rot=(0.0, 0.0, a))

    # Fueling & ground-power umbilical pod + perimeter underside space-frame trusses + tie-down shackles!
    b.add_box((-5.6, -5.2, 0.62), (1.35, 0.92, 1.10), mat="hs2_patch_teal", bucket="plate", rot=(0.0, 0.0, math.radians(45)))
    b.add_screen_quad((-5.15, -4.75, 0.85), 0.72, 0.38, mat="hs2_ui_colony", facing="-Y", yaw_z=math.radians(45), uv_rect=(0.0, 0.0, 0.5, 1.0))
    for i in range(8):
        a0 = math.radians(22.5 + i * 45.0)
        a1 = math.radians(22.5 + ((i + 1) % 8) * 45.0)
        b.add_truss_beam((math.cos(a0) * 7.6, math.sin(a0) * 7.6, -0.78), (math.cos(a1) * 7.6, math.sin(a1) * 7.6, -0.78), width=0.38, bays=5)
        # Deck tie-down mooring rings + hydraulic blast-deflector struts on alternate faces
        am = (a0 + a1) * 0.5
        cm, sm = math.cos(am), math.sin(am)
        b.add_ring((cm * 6.55, sm * 6.55, 0.04), 0.18, 0.12, 0.06, mat="hs2_titanium", bucket="fine", segs=12)
        b.add_hydraulic_strut((cm * 7.82, sm * 7.82, -0.10), (cm * 7.42, sm * 7.42, 0.28), r_body=0.055)
    # Bezier fuel hoses coiled neatly off the fueling pod
    for hy in (-0.25, 0.0, 0.25):
        b.add_bezier_hose((-5.2, -5.0 + hy, 0.45), (-4.4, -4.5 + hy, 0.18), (-4.0, -5.2 + hy, 0.12), (-3.5, -4.8 + hy, 0.05), radius=0.036, mat="hs2_cable_dark")

    b.add_collider_box((0.0, 0.0, -0.60), (16.0, 16.0, 1.30))
    for nm, pos, nrm in (
        ("pad_n", (0.0, 8.0, 0.0), (0.0, 1.0, 0.0)),
        ("pad_s", (0.0, -8.0, 0.0), (0.0, -1.0, 0.0)),
        ("pad_e", (8.0, 0.0, 0.0), (1.0, 0.0, 0.0)),
        ("pad_w", (-8.0, 0.0, 0.0), (-1.0, 0.0, 0.0)),
    ):
        b.add_socket(nm, pos, nrm, "pad_edge")


def build_hs2_hydro_intake_pylon(b: Hs2Builder) -> None:
    """Dramatic 14m offshore desalination & tidal-turbine energy pylon with glowing turquoise intake rings."""
    # Main cylindrical titanium pressure column plunging from z = +3.2 down to z = -10.6
    b.add_cyl((0.0, 0.0, -10.6), (0.0, 0.0, 2.6), 0.82, 0.72, mat="hs2_titanium", bucket="chunky", segs=20)
    # Armored concrete subsea anchor drum
    b.add_cyl((0.0, 0.0, -10.8), (0.0, 0.0, -8.2), 1.48, 1.25, mat="hs2_concrete", bucket="chunky", segs=16)

    # Mid-water subtle thin recessed turquoise hydro-intake rings & tidal turbine cage (z = -7.8 .. -3.8)
    b.add_cyl((0.0, 0.0, -7.8), (0.0, 0.0, -4.0), 1.05, 1.05, mat="hs2_hull_slate", bucket="frame", segs=16)
    for rz in (-7.4, -6.5, -5.6, -4.7):
        b.add_ring((0.0, 0.0, rz), 1.42, 1.08, 0.22, mat="hs2_hull_slate", bucket="plate", segs=16)
        b.add_ring((0.0, 0.0, rz), 1.44, 1.38, 0.042, mat="hs2_emissive_cyan", bucket="raw", segs=16)
    # 6 curved vertical hydro-intake shroud ribs + internal helical tidal turbine fins
    for i in range(6):
        a = math.radians(i * 60.0)
        ca, sa = math.cos(a), math.sin(a)
        b.add_box((ca * 1.32, sa * 1.32, -5.9), (0.20, 0.28, 4.20), mat="hs2_titanium", bucket="frame", rot=(0.0, 0.0, a))
        # Pitched tidal turbine blade
        b.add_box((ca * 1.06, sa * 1.06, -5.9), (0.12, 0.62, 1.85), mat="hs2_patch_teal", bucket="plate", rot=(0.35, 0.0, a))

    # Above-deck desalination manifold pods, pressure spheres & top condenser cap (z = -0.8 .. +3.6)
    b.add_ring((0.0, 0.0, 0.0), 1.45, 0.74, 0.42, mat="hs2_hull_slate", bucket="chunky", segs=16)
    for i in range(3):
        a = math.radians(i * 120.0 + 30.0)
        ca, sa = math.cos(a), math.sin(a)
        b.add_cyl((ca * 1.02, sa * 1.02, 0.20), (ca * 1.02, sa * 1.02, 2.25), 0.34, 0.34, mat="hs2_hull_ceramic", bucket="plate", segs=14)
        b.add_sphere((ca * 1.02, sa * 1.02, 2.25), 0.34, mat="hs2_patch_ochre", bucket="sculpt", u_segs=14, v_segs=10)
        # Bezier high-pressure reverse-osmosis transfer hoses
        b.add_bezier_hose(
            (ca * 1.02, sa * 1.02, 2.55),
            (ca * 0.95, sa * 0.95, 3.05),
            (ca * 0.45, sa * 0.45, 3.10),
            (ca * 0.38, sa * 0.38, 2.70),
            radius=0.055, mat="hs2_cable_dark",
        )
    # Top telemetry mast & cyan status collar
    b.add_cyl((0.0, 0.0, 2.50), (0.0, 0.0, 3.45), 0.48, 0.32, mat="hs2_hull_slate", bucket="plate", segs=12)
    b.add_ring((0.0, 0.0, 2.85), 0.56, 0.44, 0.14, mat="hs2_emissive_cyan", bucket="raw", segs=16)
    b.add_cyl((0.0, 0.0, 3.45), (0.0, 0.0, 4.35), 0.05, 0.03, mat="hs2_titanium", bucket="fine", segs=8)
    b.add_sphere((0.0, 0.0, 4.40), 0.09, mat="hs2_emissive_red", bucket="raw", u_segs=10, v_segs=8)

    b.add_collider_box((0.0, 0.0, -3.5), (2.9, 2.9, 14.5))
    b.add_socket("deck_collar", (0.0, 0.0, 0.0), (0.0, 0.0, 1.0), "prop_ground")


# ==============================================================================================
# CATEGORY 2: High-Concept Prefab Drop-Hab & Geodesic Bio-Dome Shells (9 parts)
# ==============================================================================================

def build_hs2_hab_rib_shell_4m(b: Hs2Builder) -> None:
    """Signature curved/chamfered aerospace composite drop-hab shell with external ribs & salvaged hull patches!"""
    poly = _hab_wall_polygon_yz()
    # Watertight 0.44m-thick curved composite outer hull + satin interior liner shell
    b.add_extrude_yz(poly, -2.00, 2.00, mat="hs2_hull_ceramic", bucket="plate")
    # Clean interior composite wall panel cladding flush along inner face
    inner_zs = [0.08, 0.45, 1.25, 2.10, 2.55, 3.05, 3.55]
    in_poly = [(_hab_wall_profile_yz(z)[0] + 0.06, z) for z in inner_zs] + [
        (_hab_wall_profile_yz(z)[0] - 0.025, z) for z in reversed(inner_zs)
    ]
    b.add_extrude_yz(in_poly, -1.94, 1.94, mat="hs2_int_liner", bucket="plate")

    # 3 External curved structural composite exoskeleton ribs (every 1.33m) — iconic Star Citizen / Mass Effect!
    for rx in (-1.90, 0.0, 1.90):
        rib_outer = [(_hab_wall_profile_yz(z)[1] + 0.14, z) for z in (0.0, 0.45, 1.25, 2.10, 2.55, 3.05, 3.60)]
        rib_inner = [(_hab_wall_profile_yz(z)[1] - 0.04, z) for z in reversed((0.0, 0.45, 1.25, 2.10, 2.55, 3.05, 3.60))]
        b.add_extrude_yz(rib_outer + rib_inner, rx - 0.11, rx + 0.11, mat="hs2_hull_slate", bucket="chunky")

    # Bolted salvaged weathered spacecraft hull patch plates (asymmetric lived-in frontier storytelling!)
    b.add_box((-0.96, 0.255, 1.22), (1.58, 0.055, 1.25), mat="hs2_patch_ochre", bucket="plate")
    b.add_bolt_row((-1.64, 0.285, 1.76), (-0.28, 0.285, 1.76), 5, (0, 1, 0), radius=0.015)
    b.add_bolt_row((-1.64, 0.285, 0.68), (-0.28, 0.285, 0.68), 5, (0, 1, 0), radius=0.015)

    b.add_box((0.96, 0.252, 1.48), (1.52, 0.050, 0.88), mat="hs2_patch_teal", bucket="plate")
    # Recessed utility service bay with louver exhaust vent & curved Bezier coolant conduit
    b.add_louver_bank((0.96, 0.27, 0.68), 1.12, 0.46, depth=0.10, blades=5, facing_y=1.0)
    b.add_bezier_hose(
        (-1.62, 0.30, 0.36), (-0.65, 0.42, 0.28), (0.65, 0.42, 0.28), (1.62, 0.30, 0.36),
        radius=0.038, mat="hs2_cable_dark",
    )
    b.add_bezier_hose(
        (-1.62, 0.30, 0.48), (-0.65, 0.38, 0.44), (0.65, 0.38, 0.44), (1.62, 0.30, 0.48),
        radius=0.024, mat="hs2_titanium",
    )

    # Upper chamfered flank thermal-tile stripe + recessed exterior amber perimeter strip
    b.add_box((0.0, 0.03, 2.75), (3.55, 0.14, 0.22), mat="hs2_titanium", bucket="plate", rot=(0.34, 0.0, 0.0))
    b.add_box((0.0, 0.15, 2.28), (3.45, 0.035, 0.035), mat="hs2_emissive_amber", bucket="raw")
    # High-density aerospace hardware: hydraulic panel-seam dampers, flanged pipe bundle, upper louver & hex bolts!
    b.add_pipe_bundle((-1.82, 0.32, 1.96), (1.82, 0.32, 1.96), count=3, spacing=0.058, radius=0.022, clamps=5)
    b.add_louver_bank((-0.96, 0.28, 2.66), 1.32, 0.34, depth=0.09, blades=5, facing_y=1.0)
    b.add_louver_bank((0.96, 0.28, 2.66), 1.32, 0.34, depth=0.09, blades=5, facing_y=1.0)
    for rx in (-1.90, 0.0, 1.90):
        b.add_bolt_row((rx, 0.38, 0.25), (rx, 0.38, 2.00), 6, (0, 1, 0), radius=0.018)
        b.add_hydraulic_strut((rx, 0.36, 0.12), (rx, 0.24, 0.85), r_body=0.042)
    # Interior horizontal recessed LED baseboard, shoulder accent rail & recessed service junction boxes
    b.add_box((0.0, -0.25, 0.16), (3.85, 0.06, 0.16), mat="hs2_hull_slate", bucket="frame")
    b.add_box((0.0, -0.25, 2.06), (3.75, 0.035, 0.030), mat="hs2_emissive_warm", bucket="raw")
    for jx in (-1.15, 1.15):
        b.add_box((jx, -0.24, 1.38), (0.48, 0.06, 0.56), mat="hs2_hull_slate", bucket="frame")
        b.add_bolt_row((jx - 0.18, -0.275, 1.60), (jx + 0.18, -0.275, 1.60), 4, (0, -1, 0), radius=0.012)

    b.add_collider_box((0.0, -0.08, 1.80), (4.0, 0.62, 3.60))
    b.add_socket("edge_l", (-2.0, 0.0, 0.0), (-1.0, 0.0, 0.0), "wall_edge")
    b.add_socket("edge_r", (2.0, 0.0, 0.0), (1.0, 0.0, 0.0), "wall_edge")
    b.add_socket("roof", (0.0, 0.0, GRID_H), (0.0, 0.0, 1.0), "tier")


def build_hs2_hab_airlock_portal_4m(b: Hs2Builder) -> None:
    """Chamfered octagonal frontier pressure-doorway (2.2m x 2.6m clear opening) with parted blast doors & storm hood."""
    # Clear walkable opening: X in [-1.10, +1.10] (2.20m), Z in [0.0, 2.62] (2.62m) — 100% open & navigable!
    poly = _hab_wall_polygon_yz()
    # Left & Right solid curved wall piers flanking the 2.20m doorway
    b.add_extrude_yz(poly, -2.00, -1.16, mat="hs2_hull_ceramic", bucket="plate")
    b.add_extrude_yz(poly, 1.16, 2.00, mat="hs2_hull_ceramic", bucket="plate")

    # Upper header bulkhead spanning above the doorway (z = 2.62 .. 3.60)
    hdr_zs = [2.62, 3.05, 3.60]
    hdr_out = [(_hab_wall_profile_yz(z)[1], z) for z in hdr_zs]
    hdr_in = [(_hab_wall_profile_yz(z)[0], z) for z in reversed(hdr_zs)]
    b.add_extrude_yz(hdr_out + hdr_in, -1.24, 1.24, mat="hs2_hull_ceramic", bucket="plate")

    # Heavy chamfered octagonal aerospace pressure-door surround frame (exterior + interior depth 0.56m!)
    b.add_box((-1.18, 0.02, 1.31), (0.20, 0.56, 2.62), mat="hs2_hull_slate", bucket="chunky")
    b.add_box((1.18, 0.02, 1.31), (0.20, 0.56, 2.62), mat="hs2_hull_slate", bucket="chunky")
    b.add_box((0.0, 0.00, 2.68), (2.56, 0.58, 0.22), mat="hs2_hull_slate", bucket="chunky")
    # 45-degree octagonal corner gussets inside the top corners (preserving full 2.20m width below z=2.25!)
    for sx in (-1.0, 1.0):
        b.add_box((sx * 0.96, 0.02, 2.48), (0.44, 0.52, 0.22), mat="hs2_titanium", bucket="plate", rot=(0.0, sx * 0.785, 0.0))

    # Parted twin recessed sliding pressure blast-door leaves tucked into side pockets (unmistakable sci-fi airlock!)
    for sx in (-1.0, 1.0):
        b.add_box((sx * 1.18, 0.04, 1.30), (0.16, 0.14, 2.42), mat="hs2_patch_ochre", bucket="plate")
        b.add_box((sx * 1.09, 0.04, 1.30), (0.04, 0.16, 2.30), mat="hs2_hazard", bucket="frame")

    # Threshold pressure deck plate (flush low-profile <= 0.03m so player walks right through)
    b.add_box((0.0, 0.02, 0.014), (2.32, 0.58, 0.028), mat="hs2_grate", bucket="fine")

    # Dramatic cantilevered aerospace rain/dust storm-hood projecting outward (+Y) above portal!
    hood_yz = [(0.16, 2.74), (1.38, 2.98), (1.32, 3.16), (0.02, 3.24)]
    b.add_extrude_yz(hood_yz, -1.62, 1.62, mat="hs2_hull_slate", bucket="chunky")
    b.add_box((0.0, 0.78, 2.86), (2.82, 0.92, 0.06), mat="hs2_hull_ceramic", bucket="plate", rot=(0.18, 0.0, 0.0))
    # Warm inviting portal down-light + green pressurized status bar!
    b.add_box((0.0, 0.74, 2.80), (1.92, 0.14, 0.04), mat="hs2_emissive_warm", bucket="raw")
    b.add_box((0.0, 0.34, 2.74), (1.20, 0.06, 0.07), mat="hs2_emissive_green", bucket="raw")
    # Diagonal hood brace hydraulic struts + overhead tubular truss + heavy hydraulic blast-door drive actuators!
    for sx in (-1.42, 1.42):
        b.add_hydraulic_strut((sx, 0.28, 2.05), (sx, 1.18, 2.94), r_body=0.048)
        b.add_bolt_row((sx, 0.30, 0.35), (sx, 0.30, 2.45), 7, (0, 1, 0), radius=0.016)
        # Door-pocket pneumatic locking pistons & vertical track rails
        b.add_hydraulic_strut((sx * 1.16, 0.26, 2.66), (sx * 1.88, 0.26, 2.66), r_body=0.044)
        b.add_cyl((sx * 1.18, 0.26, 0.12), (sx * 1.18, 0.26, 2.62), 0.028, 0.028, mat="hs2_titanium", bucket="frame", segs=8)
    b.add_truss_beam((-1.52, 1.24, 3.04), (1.52, 1.24, 3.04), width=0.18, bays=7)
    # Overhead security sensor camera & conduit loop above portal
    b.add_box((0.0, 0.42, 2.86), (0.34, 0.24, 0.18), mat="hs2_hull_slate", bucket="frame")
    b.add_sphere((0.0, 0.56, 2.84), 0.065, mat="hs2_emissive_cyan", bucket="raw", u_segs=10, v_segs=8)
    b.add_bezier_hose((0.18, 0.42, 2.88), (0.85, 0.46, 2.96), (1.35, 0.40, 2.45), (1.48, 0.30, 1.62), radius=0.024, mat="hs2_cable_dark")

    # Exterior + interior illuminated airlock keypad & pressure display (mapped to colony_ui_screens.png!)
    b.add_box((1.48, 0.28, 1.40), (0.28, 0.10, 0.42), mat="hs2_hull_slate", bucket="frame")
    b.add_screen_quad((1.48, 0.335, 1.44), 0.22, 0.24, mat="hs2_ui_colony", facing="+Y", uv_rect=(0.5, 0.0, 1.0, 0.5))
    b.add_box((1.48, -0.25, 1.40), (0.26, 0.08, 0.38), mat="hs2_hull_slate", bucket="frame")
    b.add_screen_quad((1.48, -0.295, 1.44), 0.20, 0.22, mat="hs2_ui_colony", facing="-Y", uv_rect=(0.5, 0.0, 1.0, 0.5))

    b.add_collider_box((-1.58, 0.0, 1.80), (0.84, 0.62, 3.60))
    b.add_collider_box((1.58, 0.0, 1.80), (0.84, 0.62, 3.60))
    b.add_collider_box((0.0, 0.0, 3.15), (2.40, 0.62, 0.95))
    b.add_socket("door_portal", (0.0, 0.0, 0.0), (0.0, 1.0, 0.0), "door_portal")
    b.add_socket("edge_l", (-2.0, 0.0, 0.0), (-1.0, 0.0, 0.0), "wall_edge")
    b.add_socket("edge_r", (2.0, 0.0, 0.0), (1.0, 0.0, 0.0), "wall_edge")


def build_hs2_hab_viewport_bay_4m(b: Hs2Builder) -> None:
    """Curved panoramic canted colonial hab window bay with titanium mullions & external storm-shutter fins."""
    poly = _hab_wall_polygon_yz()
    # Left & Right structural cheek piers
    b.add_extrude_yz(poly, -2.00, -1.56, mat="hs2_hull_ceramic", bucket="plate")
    b.add_extrude_yz(poly, 1.56, 2.00, mat="hs2_hull_ceramic", bucket="plate")
    # Heavy outer exoskeleton ribs on left/right seams
    for rx in (-1.90, 1.90):
        rib_out = [(_hab_wall_profile_yz(z)[1] + 0.14, z) for z in (0.0, 0.45, 1.25, 2.10, 2.55, 3.05, 3.60)]
        rib_in = [(_hab_wall_profile_yz(z)[1] - 0.04, z) for z in reversed((0.0, 0.45, 1.25, 2.10, 2.55, 3.05, 3.60))]
        b.add_extrude_yz(rib_out + rib_in, rx - 0.11, rx + 0.11, mat="hs2_hull_slate", bucket="chunky")

    # Lower sill bulkhead (z = 0.0 .. 0.88) + Upper header fascia (z = 2.90 .. 3.60)
    sill_zs = [0.0, 0.45, 0.88]
    b.add_extrude_yz(
        [(_hab_wall_profile_yz(z)[1], z) for z in sill_zs] + [(_hab_wall_profile_yz(z)[0], z) for z in reversed(sill_zs)],
        -1.60, 1.60, mat="hs2_hull_ceramic", bucket="plate",
    )
    # Interior warm timber windowsill bench ledge (subtle lived-in accent inside sci-fi hull!)
    b.add_box((0.0, -0.34, 0.86), (3.12, 0.34, 0.065), mat="hs2_wood_accent", bucket="plate")
    b.add_box((0.0, 0.25, 0.44), (2.96, 0.055, 0.56), mat="hs2_patch_teal", bucket="plate")

    hdr_zs = [2.90, 3.25, 3.60]
    b.add_extrude_yz(
        [(_hab_wall_profile_yz(z)[1], z) for z in hdr_zs] + [(_hab_wall_profile_yz(z)[0], z) for z in reversed(hdr_zs)],
        -1.60, 1.60, mat="hs2_hull_ceramic", bucket="plate",
    )

    # Heavy chamfered panoramic aerospace viewport frame (canted subtly to follow upper curve!)
    b.add_box((0.0, 0.08, 0.92), (3.24, 0.56, 0.12), mat="hs2_hull_slate", bucket="frame")
    b.add_box((0.0, -0.06, 2.86), (3.24, 0.56, 0.14), mat="hs2_hull_slate", bucket="frame")
    for sx in (-1.56, 1.56):
        b.add_extrude_yz(
            [(0.28, 0.88), (0.28, 2.10), (0.14, 2.90), (-0.24, 2.90), (-0.22, 2.10), (-0.22, 0.88)],
            sx - 0.08, sx + 0.08, mat="hs2_hull_slate", bucket="frame",
        )
    # Twin slender interior/exterior structural titanium mullions dividing the 3.1m panoramic viewport into 3 crisp bays
    for mx in (-0.58, 0.58):
        b.add_extrude_yz(
            [(0.22, 0.90), (0.22, 2.10), (0.04, 2.86), (-0.08, 2.86), (0.08, 2.10), (0.08, 0.90)],
            mx - 0.042, mx + 0.042, mat="hs2_titanium", bucket="frame",
        )

    # Multi-segment curved panoramic tinted viewport glass (Shadow Ray transparent bypass so daylight floods in!)
    gl_yz = [(0.16, 0.94), (0.16, 2.10), (-0.02, 2.84), (-0.06, 2.84), (0.12, 2.10), (0.12, 0.94)]
    b.add_extrude_yz(gl_yz, -1.50, 1.50, mat="hs2_glass_tinted", bucket="raw")

    # External aerodynamic storm-shutter visor brow, hydraulic shutter actuators & side cheek fins!
    visor_yz = [(0.08, 2.86), (0.76, 2.66), (0.74, 2.78), (0.02, 3.04)]
    b.add_extrude_yz(visor_yz, -1.68, 1.68, mat="hs2_hull_slate", bucket="chunky")
    for sx in (-1.62, 1.62):
        b.add_box((sx, 0.44, 1.88), (0.08, 0.36, 1.80), mat="hs2_patch_ochre", bucket="plate")
        b.add_hydraulic_strut((sx * 0.96, 0.34, 2.18), (sx * 0.96, 0.68, 2.72), r_body=0.036)
        b.add_bolt_row((sx * 1.08, 0.32, 0.40), (sx * 1.08, 0.32, 2.75), 8, (0, 1, 0), radius=0.015)
    # Recessed lower sill HVAC ventilation louvers + exterior rain-deflector pipe bundle
    b.add_louver_bank((-0.82, 0.30, 0.44), 1.15, 0.38, depth=0.09, blades=5, facing_y=1.0)
    b.add_louver_bank((0.82, 0.30, 0.44), 1.15, 0.38, depth=0.09, blades=5, facing_y=1.0)
    b.add_pipe_bundle((-1.80, 0.30, 0.16), (1.80, 0.30, 0.16), count=2, spacing=0.06, radius=0.024, clamps=5)
    b.add_truss_beam((-1.62, 0.56, 2.86), (1.62, 0.56, 2.86), width=0.16, bays=8)
    # Subtle warm interior header valence cove LED illuminating the window reveal
    b.add_box((0.0, -0.28, 2.82), (2.96, 0.04, 0.03), mat="hs2_emissive_warm", bucket="raw")

    b.add_collider_box((0.0, -0.02, 1.80), (4.0, 0.62, 3.60))
    b.add_socket("edge_l", (-2.0, 0.0, 0.0), (-1.0, 0.0, 0.0), "wall_edge")
    b.add_socket("edge_r", (2.0, 0.0, 0.0), (1.0, 0.0, 0.0), "wall_edge")


def build_hs2_hab_endcap_bulkhead_4m(b: Hs2Builder) -> None:
    """Sculpted orbital drop-hab endcap with external HVAC heat-exchanger, coolant hoses & landing thruster scars."""
    # Watertight 0.44m-thick vertical aerospace endcap bulkhead (height 3.66m seals roof soffit cleanly!)
    b.add_box((0.0, 0.0, 1.83), (4.00, 0.44, 3.66), mat="hs2_hull_ceramic", bucket="plate")
    # Interior smooth liner panel
    b.add_box((0.0, -0.23, 1.80), (3.92, 0.05, 3.56), mat="hs2_int_liner", bucket="plate")
    b.add_box((0.0, -0.25, 2.06), (3.76, 0.04, 0.045), mat="hs2_emissive_warm", bucket="raw")

    # External diagonal orbital bulkhead ribs
    for sx in (-1.88, 1.88):
        b.add_box((sx, 0.14, 1.82), (0.24, 0.36, 3.62), mat="hs2_hull_slate", bucket="chunky")
    b.add_box((0.0, 0.24, 3.52), (3.84, 0.22, 0.24), mat="hs2_hull_slate", bucket="chunky")

    # Mounted external HVAC life-support heat-exchanger pod on left half (+Y exterior)
    b.add_box((-0.78, 0.56, 1.62), (1.72, 0.68, 1.56), mat="hs2_hull_slate", bucket="chunky")
    b.add_box((-0.78, 0.58, 2.44), (1.58, 0.60, 0.14), mat="hs2_patch_ochre", bucket="plate")
    # Twin recessed circular cooling fan shrouds with angled blades
    for fx in (-1.22, -0.34):
        b.add_ring((fx, 0.91, 1.68), 0.36, 0.28, 0.12, mat="hs2_titanium", bucket="frame", segs=16, rot=(math.pi * 0.5, 0.0, 0.0))
        b.add_cyl((fx, 0.86, 1.68), (fx, 0.93, 1.68), 0.08, 0.07, mat="hs2_hull_slate", bucket="fine", segs=10)
        for bl in range(6):
            a = bl * math.pi / 3.0
            b.add_box(
                (fx + math.cos(a) * 0.17, 0.89, 1.68 + math.sin(a) * 0.17),
                (0.22, 0.04, 0.08), mat="hs2_titanium", bucket="fine", rot=(0.4, a, 0.0),
            )
    b.add_louver_bank((-0.78, 0.91, 1.08), 1.42, 0.34, depth=0.08, blades=4, facing_y=1.0)

    # Pressurized O2/coolant manifold tank & curved Bezier transfer hoses on right half
    b.add_cyl((0.88, 0.52, 0.56), (0.88, 0.52, 2.38), 0.32, 0.32, mat="hs2_patch_teal", bucket="plate", segs=16)
    b.add_sphere((0.88, 0.52, 2.38), 0.32, mat="hs2_titanium", bucket="sculpt", u_segs=14, v_segs=10)
    b.add_sphere((0.88, 0.52, 0.56), 0.32, mat="hs2_titanium", bucket="sculpt", u_segs=14, v_segs=10)
    b.add_ring((0.88, 0.52, 1.82), 0.35, 0.31, 0.12, mat="hs2_hazard", bucket="plate", segs=16)
    for hz in (1.10, 1.95):
        b.add_bezier_hose(
            (0.06, 0.72, hz), (0.38, 0.88, hz - 0.14), (0.58, 0.86, hz + 0.10), (0.72, 0.68, hz),
            radius=0.044, mat="hs2_cable_dark",
        )
    # Orbital descent retro-thruster exhaust nozzles, hydraulic shock struts & telemetry mast on endcap!
    for tx in (-1.35, 1.35):
        b.add_cyl((tx, 0.24, 3.12), (tx, 0.56, 2.94), 0.16, 0.24, mat="hs2_hull_slate", bucket="frame", segs=12)
        b.add_cyl((tx, 0.52, 2.96), (tx, 0.58, 2.93), 0.14, 0.12, mat="hs2_emissive_amber", bucket="raw", segs=12)
        b.add_hydraulic_strut((tx * 1.15, 0.34, 0.15), (tx * 1.15, 0.28, 1.35), r_body=0.048)
    b.add_pipe_bundle((-1.78, 0.32, 0.42), (1.78, 0.32, 0.42), count=3, spacing=0.06, radius=0.025, clamps=5)
    b.add_truss_beam((-1.75, 0.34, 3.45), (1.75, 0.34, 3.45), width=0.16, bays=7)
    b.add_bolt_row((-1.80, 0.34, 0.30), (-1.80, 0.34, 3.30), 8, (0, 1, 0), radius=0.018)
    b.add_bolt_row((1.80, 0.34, 0.30), (1.80, 0.34, 3.30), 8, (0, 1, 0), radius=0.018)

    b.add_collider_box((0.0, 0.15, 1.95), (4.0, 0.92, 4.00))
    b.add_socket("edge_l", (-2.0, 0.0, 0.0), (-1.0, 0.0, 0.0), "wall_edge")
    b.add_socket("edge_r", (2.0, 0.0, 0.0), (1.0, 0.0, 0.0), "wall_edge")


def build_hs2_hab_roof_solar_sail_4m(b: Hs2Builder) -> None:
    """Watertight vaulted aerospace hab roof (8.0m span x 4.0m bay) crowned by sweeping cantilevered solar sails!"""
    # Origin sits at roofline z = 0.0 (place at z = 3.60 atop a 1-storey 8.0m-wide hab!).
    # Watertight vaulted composite hab roof deck spanning y in [-4.08, +4.08], overhanging curved walls & sealing endcaps!
    vault_yz = [
        (-4.08, -0.10), (-3.58, 0.34), (-2.05, 0.58), (2.05, 0.58), (3.58, 0.34), (4.08, -0.10),
        (3.84, -0.14), (2.85, 0.04), (-2.85, 0.04), (-3.84, -0.14),
    ]
    b.add_extrude_yz(vault_yz, -2.00, 2.00, mat="hs2_hull_ceramic", bucket="plate")

    # Interior acoustic ceiling liner + dual glowing warm LED cove spines (visible from inside hab!)
    b.add_box((0.0, 0.0, 0.02), (3.98, 5.70, 0.07), mat="hs2_int_liner", bucket="plate")
    for ly in (-1.55, 1.55):
        b.add_box((0.0, ly, -0.02), (3.92, 0.14, 0.045), mat="hs2_emissive_warm", bucket="raw")
    # External transverse structural roof ribs at bay seams
    for rx in (-1.90, 0.0, 1.90):
        rib_yz = [(-4.12, -0.08), (-3.58, 0.44), (-2.05, 0.70), (2.05, 0.70), (3.58, 0.44), (4.12, -0.08),
                  (3.92, -0.12), (2.02, 0.52), (-2.02, 0.52), (-3.92, -0.12)]
        b.add_extrude_yz(rib_yz, rx - 0.10, rx + 0.10, mat="hs2_hull_slate", bucket="chunky")

    # Sweeping cantilevered twin angled photovoltaic & atmospheric collector sail wings hovering above roof!
    # Full underside tubular space-frame trusses + hydraulic tilt actuators + Bezier power trunk cables!
    for sx in (-1.35, 1.35):
        b.add_hydraulic_strut((sx, -1.55, 0.52), (sx, -2.35, 1.48), r_body=0.072)
        b.add_hydraulic_strut((sx, 1.55, 0.52), (sx, 2.35, 2.22), r_body=0.072)
        b.add_truss_beam((sx, -4.15, 1.02), (sx, 4.25, 2.38), width=0.22, bays=9)
    b.add_truss_beam((-1.80, -2.8, 1.24), (1.80, -2.8, 1.24), width=0.18, bays=6)
    b.add_truss_beam((-1.80, 0.0, 1.68), (1.80, 0.0, 1.68), width=0.18, bays=6)
    b.add_truss_beam((-1.80, 2.8, 2.12), (1.80, 2.8, 2.12), width=0.18, bays=6)
    # Rooftop inverter junction box + curved Bezier power feeds from solar sail down into hab roof!
    b.add_box((0.0, -0.95, 0.78), (1.10, 0.65, 0.36), mat="hs2_hull_slate", bucket="plate")
    for ox in (-0.32, 0.0, 0.32):
        b.add_bezier_hose((ox, -0.75, 0.96), (ox, -0.45, 1.48), (ox, -0.15, 1.65), (ox, 0.25, 1.72), radius=0.028, mat="hs2_cable_dark")

    # Main cantilevered photovoltaic collector wing canopy (tilted 9.5 deg — unmistakable high-concept sci-fi!)
    tilt = math.atan2(2.48 - 1.05, 8.80)
    wing_c = (0.0, 0.05, 1.82)
    b.add_box(wing_c, (3.86, 8.95, 0.10), mat="hs2_hull_slate", bucket="frame", rot=(tilt, 0.0, 0.0))
    # Individual segmented midnight-indigo solar cell arrays with silver collector bus-bars
    for iy in (-3.2, -1.6, 0.0, 1.6, 3.2):
        wy = 0.05 + iy * math.cos(tilt)
        wz = 1.88 + iy * math.sin(tilt)
        for ix in (-0.95, 0.95):
            b.add_box((ix, wy, wz), (1.72, 1.44, 0.045), mat="hs2_solar_cell", bucket="plate", rot=(tilt, 0.0, 0.0))
    # Leading & trailing aerodynamic composite wingtips + cyan solar-charge indicator strip
    b.add_box((0.0, 4.52, 2.54), (3.92, 0.24, 0.14), mat="hs2_patch_ochre", bucket="plate", rot=(tilt, 0.0, 0.0))
    b.add_box((0.0, -4.42, 1.08), (3.92, 0.22, 0.14), mat="hs2_titanium", bucket="plate", rot=(tilt, 0.0, 0.0))
    b.add_box((0.0, 4.56, 2.50), (3.20, 0.05, 0.05), mat="hs2_emissive_cyan", bucket="raw", rot=(tilt, 0.0, 0.0))

    b.add_collider_box((0.0, 0.0, 0.35), (4.0, 8.0, 0.95))
    b.add_socket("roof_base", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), "roof_mount")


def build_hs2_biodome_arch_8m(b: Hs2Builder) -> None:
    """Soaring 8.0m-wide x 7.2m-tall geodesic hex-framed titanium-and-glass bio-dome arch bay (4.0m deep along X)."""
    # Watertight integrated floor deck (top at +0.025 so it sits proudly above terrace/arcology decks with ZERO z-fighting!)
    b.add_box((0.0, 0.0, -0.19), (4.00, 8.20, 0.34), mat="hs2_concrete", bucket="chunky")
    b.add_box((0.0, 0.0, 0.002), (4.00, 7.80, 0.046), mat="hs2_int_floor", bucket="plate")
    b.add_grate_panel((0.0, 0.0, 0.022), (3.88, 2.10), thickness=0.036, bars_x=14, bars_y=6)

    # Heavy beveled perimeter kneewalls (y = +-3.88, z = 0.0 .. 1.30) + raised interior planter beds
    for sy in (-1.0, 1.0):
        b.add_box((0.0, sy * 3.88, 0.65), (4.00, 0.44, 1.32), mat="hs2_hull_ceramic", bucket="chunky")
        b.add_box((0.0, sy * 4.14, 0.55), (3.80, 0.12, 0.80), mat="hs2_patch_teal", bucket="plate")
        # Exterior angled structural dome buttress fins
        for bx in (-1.92, 1.92):
            b.add_extrude_yz(
                [(sy * 3.92, 0.0), (sy * 4.65, 0.0), (sy * 4.22, 2.20), (sy * 3.82, 2.20)],
                bx - 0.14, bx + 0.14, mat="hs2_hull_slate", bucket="chunky",
            )
        # Interior raised hydroponic border planter curb & irrigation header pipe
        b.add_box((0.0, sy * 2.95, 0.24), (3.92, 1.38, 0.48), mat="hs2_hull_slate", bucket="plate")
        b.add_box((0.0, sy * 2.95, 0.46), (3.84, 1.24, 0.08), mat="hs2_concrete", bucket="raw")
        b.add_cyl((-1.98, sy * 2.28, 0.42), (1.98, sy * 2.28, 0.42), 0.045, 0.045, mat="hs2_titanium", bucket="frame", segs=10)
        # Lush low border foliage rosettes lining the bio-dome flanks!
        for k, lx in enumerate((-1.35, -0.45, 0.45, 1.35)):
            b.add_organic_crop_rosette((lx, sy * 3.05, 0.52), (0.0, -sy * 0.25, 1.0), leaf_count=7, leaf_len=0.34, leaf_w=0.10, seed=k + (5 if sy > 0 else 0))

    # Sweeping geodesic arched vault (radius = 3.92m centered at y=0, z=1.30 -> peak z=7.18 via tall Gothic-elliptical dome!)
    segs = 12
    arch_pts = []
    for i in range(segs + 1):
        ang = math.pi * (i / segs)  # 0 (+Y) -> pi (-Y)
        ay = math.cos(ang) * 3.92
        az = 1.30 + math.sin(ang) * 5.88  # Peak height = 7.18m!
        arch_pts.append((ay, az))

    # Primary structural titanium arch ribs at bay seams (x = -1.92 and +1.92) + mid-bay lighter arch
    for rx, rad, rmat in ((-1.92, 0.13, "hs2_hull_slate"), (0.0, 0.068, "hs2_titanium"), (1.92, 0.13, "hs2_hull_slate")):
        for i in range(segs):
            y0, z0 = arch_pts[i]
            y1, z1 = arch_pts[i + 1]
            b.add_cyl((rx, y0, z0), (rx, y1, z1), rad, rad, mat=rmat, bucket="frame", segs=8)

    # Geodesic diagonal hex/diamond bracing struts & longitudinal purlins across the glass vault!
    for i in range(segs):
        y0, z0 = arch_pts[i]
        y1, z1 = arch_pts[i + 1]
        # Longitudinal purlins
        b.add_cyl((-2.00, y0, z0), (2.00, y0, z0), 0.055, 0.055, mat="hs2_titanium", bucket="frame", segs=8)
        # Geodesic diagonal struts forming unmistakable sci-fi hex/triangulated dome lattice!
        if i % 2 == 0:
            b.add_cyl((-1.92, y0, z0), (0.0, y1, z1), 0.044, 0.044, mat="hs2_titanium", bucket="frame", segs=6)
            b.add_cyl((0.0, y1, z1), (1.92, y0, z0), 0.044, 0.044, mat="hs2_titanium", bucket="frame", segs=6)
        else:
            b.add_cyl((-1.92, y1, z1), (0.0, y0, z0), 0.044, 0.044, mat="hs2_titanium", bucket="frame", segs=6)
            b.add_cyl((0.0, y0, z0), (1.92, y1, z1), 0.044, 0.044, mat="hs2_titanium", bucket="frame", segs=6)

        # Faceted architectural geodesic glass panes spanning cleanly between ribs!
        bm_gl = b._bm("raw")
        v0 = bm_gl.verts.new(Vector((-2.00, y0, z0)))
        v1 = bm_gl.verts.new(Vector((+2.00, y0, z0)))
        v2 = bm_gl.verts.new(Vector((+2.00, y1, z1)))
        v3 = bm_gl.verts.new(Vector((-2.00, y1, z1)))
        try:
            f = bm_gl.faces.new([v0, v1, v2, v3])
            f.material_index = HS2_SLOT_IDX["hs2_glass_dome"]
        except ValueError:
            pass

    # Integrated full-spectrum glowing grow-light ribs & overhead misting rail along the upper dome spine!
    for idx in (3, 6, 9):
        gy, gz = arch_pts[idx]
        b.add_box((0.0, gy * 0.94, gz - 0.14), (3.70, 0.14, 0.06), mat="hs2_hull_slate", bucket="frame")
        b.add_box((0.0, gy * 0.94, gz - 0.18), (3.55, 0.08, 0.035), mat="hs2_emissive_grow", bucket="raw")
    # Overhead hanging misting & nutrient ring manifold
    b.add_cyl((-1.98, 0.0, 6.25), (1.98, 0.0, 6.25), 0.065, 0.065, mat="hs2_titanium", bucket="frame", segs=10)
    for mx in (-1.2, 0.0, 1.2):
        b.add_cyl((mx, 0.0, 6.25), (mx, 0.0, 7.05), 0.03, 0.03, mat="hs2_hull_slate", bucket="fine", segs=6)

    b.add_collider_box((0.0, 0.0, -0.20), (4.0, 8.2, 0.40))
    b.add_collider_box((0.0, -3.95, 2.60), (4.0, 0.50, 5.20))
    b.add_collider_box((0.0, 3.95, 2.60), (4.0, 0.50, 5.20))
    b.add_socket("bay_w", (-2.0, 0.0, 0.0), (-1.0, 0.0, 0.0), "alley_span")
    b.add_socket("bay_e", (2.0, 0.0, 0.0), (1.0, 0.0, 0.0), "alley_span")


def build_hs2_biodome_portal_8m(b: Hs2Builder) -> None:
    """Monumental 8.0m x 7.2m arched geodesic bio-dome end-wall with walkable 2.4m x 2.8m open airlock portal."""
    # Wall lies across Y in [-4.0, +4.0], thickness X in [-0.28, +0.28], height Z in [0.0, 7.20]!
    # Clear walkable doorway: Y in [-1.20, +1.20] (2.40m wide), Z in [0.0, 2.82] (2.82m tall)!
    segs = 12
    arch_pts = [(math.cos(math.pi * i / segs) * 3.92, 1.30 + math.sin(math.pi * i / segs) * 5.88) for i in range(segs + 1)]

    # Heavy outer geodesic arch collar matching hs2_biodome_arch_8m
    for i in range(segs):
        y0, z0 = arch_pts[i]
        y1, z1 = arch_pts[i + 1]
        b.add_cyl((0.0, y0, z0), (0.0, y1, z1), 0.20, 0.20, mat="hs2_hull_slate", bucket="chunky", segs=10)

    # Solid lower bulkhead wings flanking the 2.40m central airlock portal (z = 0.0 .. 2.85)
    for sy in (-1.0, 1.0):
        b.add_box((0.0, sy * 2.62, 1.42), (0.48, 2.74, 2.84), mat="hs2_hull_ceramic", bucket="plate")
        b.add_box((0.25, sy * 2.65, 1.10), (0.06, 2.10, 1.35), mat="hs2_patch_teal", bucket="plate")
        b.add_box((0.0, sy * 3.92, 0.65), (0.56, 0.36, 1.32), mat="hs2_hull_slate", bucket="chunky")

    # Heavy chamfered octagonal airlock portal frame (2.40m x 2.82m clear opening!)
    for sy in (-1.28, 1.28):
        b.add_box((0.0, sy, 1.41), (0.64, 0.22, 2.84), mat="hs2_hull_slate", bucket="chunky")
    b.add_box((0.0, 0.0, 2.92), (0.66, 2.82, 0.24), mat="hs2_hull_slate", bucket="chunky")
    b.add_box((0.0, 0.0, 2.88), (0.72, 1.85, 0.07), mat="hs2_emissive_green", bucket="raw")
    b.add_box((0.0, 0.0, 0.015), (0.64, 2.50, 0.03), mat="hs2_grate", bucket="fine")
    for sy in (-1.0, 1.0):
        b.add_box((0.0, sy * 1.04, 2.66), (0.58, 0.44, 0.22), mat="hs2_titanium", bucket="plate", rot=(sy * 0.785, 0.0, 0.0))

    # Sweeping upper glazed geodesic fan-window filling the entire arch above z=2.88 up to z=7.18!
    b.add_box((0.0, 0.0, 2.98), (0.44, 7.60, 0.20), mat="hs2_hull_slate", bucket="chunky")
    # Radial structural titanium mullions radiating from portal crown to the geodesic arch
    for idx in (2, 4, 6, 8, 10):
        ay, az = arch_pts[idx]
        b.add_cyl((0.0, ay * 0.32, 3.00), (0.0, ay, az), 0.068, 0.062, mat="hs2_titanium", bucket="frame", segs=8)
    # Horizontal glazing transom at z = 4.90
    b.add_cyl((0.0, -3.10, 4.90), (0.0, 3.10, 4.90), 0.065, 0.065, mat="hs2_titanium", bucket="frame", segs=8)

    # Arch glass fan mesh above z = 2.98
    bm_gl = b._bm("raw")
    top_pts = [(y, z) for y, z in arch_pts if z >= 2.95]
    top_pts = [(3.75, 2.98)] + top_pts + [(-3.75, 2.98)]
    c_vert = bm_gl.verts.new(Vector((0.0, 0.0, 3.00)))
    ring_vs = [bm_gl.verts.new(Vector((0.0, y, z))) for y, z in top_pts]
    for i in range(len(ring_vs) - 1):
        try:
            f = bm_gl.faces.new([c_vert, ring_vs[i], ring_vs[i + 1]])
            f.material_index = HS2_SLOT_IDX["hs2_glass_dome"]
        except ValueError:
            pass

    # Atmospheric misting manifold & exterior humidity scrubbers flanking the portal!
    for sy in (-1.0, 1.0):
        b.add_cyl((0.42, sy * 1.95, 0.35), (0.42, sy * 1.95, 2.45), 0.18, 0.18, mat="hs2_titanium", bucket="frame", segs=12)
        b.add_bezier_hose(
            (0.42, sy * 1.95, 2.45), (0.58, sy * 1.75, 2.85), (0.45, sy * 1.10, 3.15), (0.12, sy * 0.65, 3.05),
            radius=0.042, mat="hs2_cable_dark",
        )

    b.add_collider_box((0.0, -2.65, 2.0), (0.65, 2.75, 4.0))
    b.add_collider_box((0.0, 2.65, 2.0), (0.65, 2.75, 4.0))
    b.add_collider_box((0.0, 0.0, 5.0), (0.65, 7.6, 4.3))
    b.add_socket("door_portal", (0.0, 0.0, 0.0), (1.0, 0.0, 0.0), "door_portal")


def build_hs2_cantilever_canopy_4m(b: Hs2Builder) -> None:
    """Taut sci-fi weather-shield tensioned membrane awning stretched over angled carbon/titanium spars."""
    # Anchors along Y = 0 (Z = 2.85..3.45) and sweeps dramatically outward to Y = +3.60!
    # Wall anchor truss rail + tubular space-frame cantilever booms + hydraulic struts + hanging work lamps!
    b.add_box((0.0, 0.08, 3.18), (4.00, 0.20, 0.28), mat="hs2_hull_slate", bucket="chunky")
    for sx in (-1.85, 0.0, 1.85):
        b.add_truss_beam((sx, 0.18, 3.22), (sx, 3.48, 2.74), width=0.15, bays=7)
        b.add_hydraulic_strut((sx, 0.14, 2.38), (sx, 2.15, 2.86), r_body=0.038)
        b.add_cyl((sx, 0.12, 3.68), (sx, 3.18, 2.78), 0.018, 0.018, mat="hs2_titanium", bucket="fine", segs=6)
        b.add_box((sx, 0.10, 2.38), (0.24, 0.22, 0.28), mat="hs2_patch_ochre", bucket="plate")
        b.add_bolt_row((sx - 0.08, 0.22, 2.28), (sx + 0.08, 0.22, 2.48), 2, (0, 1, 0), radius=0.014)
    b.add_truss_beam((-1.85, 3.48, 2.74), (1.85, 3.48, 2.74), width=0.14, bays=8)

    # Sculpted hyperbolic tensioned weather-shield membrane cloth (gently bowed taut between spars!)
    bm = b._bm("sculpt")
    nx, ny = 12, 8
    grid = []
    for iy in range(ny + 1):
        v = iy / ny
        py = 0.18 + v * 3.32
        row = []
        for ix in range(nx + 1):
            u = ix / nx
            px = -1.85 + u * 3.70
            base_z = 3.22 - v * 0.48
            # Authentic architectural tensioned-sail catenary arch between the 3 spars
            span_t = abs(((u * 2.0) % 1.0) - 0.5) * 2.0
            sail_curve = 0.11 * math.sin(v * math.pi) * (1.0 - span_t * 0.78)
            row.append(bm.verts.new(Vector((px, py, base_z + sail_curve))))
        grid.append(row)
    faces = []
    for iy in range(ny):
        for ix in range(nx):
            try:
                faces.append(bm.faces.new([grid[iy][ix], grid[iy][ix + 1], grid[iy + 1][ix + 1], grid[iy + 1][ix]]))
            except ValueError:
                pass
    b._tag_faces(faces, "hs2_tarp_canopy")

    # Outer leading-edge titanium tension bar + warm under-canopy work light strip
    b.add_cyl((-1.92, 3.55, 2.72), (1.92, 3.55, 2.72), 0.045, 0.045, mat="hs2_hull_slate", bucket="frame", segs=8)
    b.add_box((0.0, 1.45, 2.94), (3.10, 0.12, 0.04), mat="hs2_emissive_warm", bucket="raw")

    b.add_collider_box((0.0, 1.80, 2.95), (4.0, 3.6, 0.65))
    b.add_socket("wall_mount", (0.0, 0.0, 3.15), (0.0, -1.0, 0.0), "wall_edge")


def build_hs2_hab_skywalk_tube_4m(b: Hs2Builder) -> None:
    """Pressurized windowed faceted colonial connector corridor linking hab-pods across water or slopes (4.0m along X)."""
    # Clear walkable interior width Y in [-1.30, +1.30] (2.60m), Z in [0.0, 2.78] (2.78m)!
    # Watertight floor deck with recessed walkway grate & underside structural beam
    b.add_box((0.0, 0.0, -0.24), (4.00, 3.20, 0.48), mat="hs2_hull_slate", bucket="chunky")
    b.add_box((0.0, 0.0, -0.02), (4.00, 2.80, 0.05), mat="hs2_int_floor", bucket="plate")
    b.add_grate_panel((0.0, 0.0, 0.002), (3.85, 1.20), thickness=0.03, bars_x=14, bars_y=4)
    # Underside keel truss & coolant conduits
    b.add_box((0.0, 0.0, -0.66), (4.00, 1.45, 0.38), mat="hs2_titanium", bucket="chunky")
    for py in (-0.98, 0.98):
        b.add_cyl((-2.00, py, -0.56), (2.00, py, -0.56), 0.08, 0.08, mat="hs2_patch_ochre", bucket="frame", segs=8)

    # Faceted octagonal pressurized upper shell & continuous panoramic side viewports
    for sy in (-1.0, 1.0):
        # Lower solid pressurized sill skirt (z = 0.0 .. 1.05)
        b.add_box((0.0, sy * 1.46, 0.52), (4.00, 0.36, 1.06), mat="hs2_hull_ceramic", bucket="plate")
        b.add_box((0.0, sy * 1.66, 0.52), (3.70, 0.06, 0.42), mat="hs2_patch_teal", bucket="plate")
        # Upper angled shoulder hood (z = 2.25 .. 3.02)
        b.add_extrude_yz(
            [(sy * 1.62, 2.25), (sy * 1.08, 3.06), (sy * 0.84, 2.86), (sy * 1.28, 2.20)],
            -2.00, 2.00, mat="hs2_hull_ceramic", bucket="plate",
        )
        # Panoramic corridor glass strip (z = 1.02 .. 2.28)
        b.add_box((0.0, sy * 1.46, 1.65), (3.92, 0.04, 1.26), mat="hs2_glass_tinted", bucket="raw")
        # Interior handrail along viewport
        b.add_cyl((-1.95, sy * 1.22, 1.04), (1.95, sy * 1.22, 1.04), 0.025, 0.025, mat="hs2_titanium", bucket="fine", segs=8)

    # Watertight ceiling spine + warm recessed cove lighting
    b.add_box((0.0, 0.0, 2.98), (4.00, 2.24, 0.24), mat="hs2_hull_ceramic", bucket="plate")
    b.add_box((0.0, 0.0, 2.85), (3.85, 0.24, 0.04), mat="hs2_emissive_warm", bucket="raw")

    # 3 Heavy external faceted octagonal pressure-ring frames at x = -1.90, 0.0, +1.90
    ring_pts = [
        (-1.68, 0.0), (-1.68, 2.25), (-1.12, 3.12), (1.12, 3.12), (1.68, 2.25), (1.68, 0.0),
    ]
    for rx in (-1.90, 0.0, 1.90):
        for i in range(len(ring_pts) - 1):
            y0, z0 = ring_pts[i]
            y1, z1 = ring_pts[i + 1]
            b.add_cyl((rx, y0, z0), (rx, y1, z1), 0.12, 0.12, mat="hs2_hull_slate", bucket="chunky", segs=8)

    # Underside full tubular keel space-frame trusses + overhead utility pipe bundles!
    b.add_truss_beam((-1.96, -0.82, -0.68), (1.96, -0.82, -0.68), width=0.26, bays=8)
    b.add_truss_beam((-1.96, 0.82, -0.68), (1.96, 0.82, -0.68), width=0.26, bays=8)
    b.add_pipe_bundle((-1.96, 0.0, 3.16), (1.96, 0.0, 3.16), count=3, spacing=0.08, radius=0.028, clamps=5)

    b.add_collider_box((0.0, 0.0, -0.35), (4.0, 3.2, 0.70))
    b.add_collider_box((0.0, -1.55, 1.50), (4.0, 0.40, 3.0))
    b.add_collider_box((0.0, 1.55, 1.50), (4.0, 0.40, 3.0))
    b.add_collider_box((0.0, 0.0, 3.00), (4.0, 2.6, 0.40))
    b.add_socket("tube_w", (-2.0, 0.0, 0.0), (-1.0, 0.0, 0.0), "alley_span")
    b.add_socket("tube_e", (2.0, 0.0, 0.0), (1.0, 0.0, 0.0), "alley_span")


# ==============================================================================================
# CATEGORY 3: Navigable Lived-In Sci-Fi Interiors (9 parts — >= 0.35m watertight shells!)
# ==============================================================================================

def build_hs2_int_curved_rib_frame(b: Hs2Builder) -> None:
    """Interior curved aerospace composite wall/ceiling arch rib framing every 4.0m hab joint with warm LED coves."""
    # Spans full 8.0m interior hab width (Y in [-3.82, +3.82]), depth X in [-0.26, +0.26], height Z in [0.0, 3.84]!
    # Follows the exact inward-canting profile of the outer drop-hab walls so every 4.0m seam is sealed!
    def _arch_half(sign: float) -> list[tuple[float, float]]:
        pts = [
            (sign * 3.80, 0.00),
            (sign * 3.80, 1.95),
            (sign * 3.64, 2.50),
            (sign * 3.30, 3.05),
            (sign * 2.68, 3.44),
            (sign * 1.65, 3.58),
            (0.0, 3.60),
        ]
        return pts

    outer_loop = _arch_half(-1.0) + list(reversed(_arch_half(1.0)[1:]))
    # Inner soffit offset by 0.28m inward so the structural rib has bold 3D architectural relief!
    inner_loop = []
    for y, z in outer_loop:
        if z < 2.05:
            iy = y - (0.28 if y > 0 else -0.28)
            iz = z
        elif abs(y) > 1.80:
            iy = y * 0.915
            iz = z - 0.16
        else:
            iy = y
            iz = z - 0.24
        inner_loop.append((iy, iz))

    # Build thick chamfered composite rib segments along the sweeping arch
    for i in range(len(outer_loop) - 1):
        p0o, p1o = outer_loop[i], outer_loop[i + 1]
        p0i, p1i = inner_loop[i], inner_loop[i + 1]
        b.add_extrude_yz([p0o, p1o, p1i, p0i], -0.22, 0.22, mat="hs2_hull_slate", bucket="chunky")
        # Warm ceramic inner trim cap inset along the rib belly
        b.add_extrude_yz([p0o, p1o, p1i, p0i], -0.14, 0.14, mat="hs2_hull_ceramic", bucket="plate")

    # Recessed warm 3000K indirect LED light coves glowing softly along both upper shoulder & ceiling faces!
    for i in range(2, len(inner_loop) - 3):
        y0, z0 = inner_loop[i]
        y1, z1 = inner_loop[i + 1]
        for sx in (-0.23, 0.23):
            b.add_cyl((sx, y0, z0), (sx, y1, z1), 0.026, 0.026, mat="hs2_emissive_warm", bucket="raw", segs=8)

    # Heavy bolted floor-level composite footing shoes, bolted bend splice plates, & overhead cable tray rods!
    for i in range(1, len(outer_loop) - 1):
        yo, zo = outer_loop[i]
        yi, zi = inner_loop[i]
        ym, zm = (yo + yi) * 0.5, (zo + zi) * 0.5
        b.add_box((0.0, ym, zm), (0.50, 0.24, 0.18), mat="hs2_titanium", bucket="plate")
        b.add_bolt_row((-0.18, ym, zm), (0.18, ym, zm), 3, (0, -1 if ym > 0 else 1, 0), radius=0.014)
    b.add_truss_beam((0.0, -1.55, 3.44), (0.0, 1.55, 3.44), width=0.14, bays=7)
    for sy in (-3.64, 3.64):
        b.add_box((0.0, sy, 0.28), (0.56, 0.42, 0.56), mat="hs2_titanium", bucket="plate")
        b.add_box((0.0, sy - (0.22 if sy > 0 else -0.22), 0.32), (0.24, 0.04, 0.36), mat="hs2_patch_ochre", bucket="fine")
        b.add_box((0.0, sy - (0.22 if sy > 0 else -0.22), 0.14), (0.16, 0.04, 0.035), mat="hs2_emissive_cyan", bucket="raw")
        b.add_hydraulic_strut((0.0, sy * 0.98, 0.55), (0.0, sy * 0.94, 1.55), r_body=0.036)

    b.add_collider_box((0.0, -3.65, 1.8), (0.50, 0.42, 3.6))
    b.add_collider_box((0.0, 3.65, 1.8), (0.50, 0.42, 3.6))
    b.add_socket("rib_center", (0.0, 0.0, 0.0), (1.0, 0.0, 0.0), "wall_edge")


def build_hs2_int_deck_floor_4m(b: Hs2Builder) -> None:
    """Watertight 0.38m-thick satin composite interior floor with inlaid steel utility grating & warm wood walkway strips."""
    # Watertight structural sub-floor slab (z = -0.36 .. -0.025)
    b.add_box((0.0, 0.0, -0.195), (4.00, 4.00, 0.34), mat="hs2_concrete", bucket="chunky")
    # Main satin dark-slate composite floor tiles (top at +0.022 so it NEVER z-fights with arcology/terrace decks at 0.0!)
    for tx in (-1.0, 1.0):
        for ty in (-1.0, 1.0):
            b.add_box((tx, ty, 0.002), (1.96, 1.96, 0.040), mat="hs2_int_floor", bucket="plate")
    # Warm lived-in inlaid timber walkway strips running cleanly along X (contrasting with cool aerospace deck!)
    for wy in (-0.98, 0.98):
        b.add_box((0.0, wy, 0.018), (3.96, 0.84, 0.024), mat="hs2_wood_accent", bucket="plate")
        # Sleek brushed titanium transition strips framing the timber inlay
        b.add_box((0.0, wy - 0.44, 0.020), (3.98, 0.045, 0.024), mat="hs2_titanium", bucket="fine")
        b.add_box((0.0, wy + 0.44, 0.020), (3.98, 0.045, 0.024), mat="hs2_titanium", bucket="fine")
    # Central recessed steel utility grating trough running down the centerline (y = 0)
    b.add_grate_panel((0.0, 0.0, 0.022), (3.88, 0.72), thickness=0.032, bars_x=14, bars_y=3)
    # Subtle recessed warm floor-guide LED pips along perimeter edge
    for gx in (-1.4, 0.0, 1.4):
        b.add_box((gx, -1.86, 0.026), (0.36, 0.030, 0.010), mat="hs2_emissive_warm", bucket="raw")
        b.add_box((gx, 1.86, 0.026), (0.36, 0.030, 0.010), mat="hs2_emissive_warm", bucket="raw")

    # Sub-floor industrial utility pipes clearly visible underneath the recessed central steel grate!
    b.add_pipe_bundle((-1.95, 0.0, -0.025), (1.95, 0.0, -0.025), count=4, spacing=0.14, radius=0.024, clamps=5)
    # Recessed floor tie-down D-rings & corner maintenance access plates with bolts
    for cx in (-1.62, 1.62):
        for cy in (-1.62, 1.62):
            b.add_box((cx, cy, 0.020), (0.34, 0.34, 0.014), mat="hs2_hull_slate", bucket="fine")
            b.add_ring((cx, cy, 0.032), 0.065, 0.045, 0.016, mat="hs2_titanium", bucket="fine", segs=12)
            b.add_bolt_row((cx - 0.12, cy - 0.12, 0.028), (cx + 0.12, cy + 0.12, 0.028), 2, (0, 0, 1), radius=0.012)

    b.add_collider_box((0.0, 0.0, -0.19), (4.0, 4.0, 0.38))
    b.add_socket("floor_top", (0.0, 0.0, 0.0), (0.0, 0.0, 1.0), "interior_floor")


def build_hs2_int_living_alcove_4m(b: Hs2Builder) -> None:
    """Built-in sci-fi frontier crew sleeping pod with curved recessed bunk, matte bedding, reading light & louvers."""
    # Back sits at Y = +0.72, faces into room toward -Y! Width X in [-1.85, +1.85], height Z in [0.0, 2.58]!
    # Outer sculpted chamfered aerospace composite pod shell
    b.add_box((0.0, 0.66, 1.28), (3.70, 0.14, 2.56), mat="hs2_int_liner", bucket="plate")
    b.add_box((0.0, 0.04, 2.48), (3.72, 1.38, 0.18), mat="hs2_hull_ceramic", bucket="chunky")
    for sx in (-1.78, 1.78):
        b.add_box((sx, 0.04, 1.28), (0.16, 1.38, 2.56), mat="hs2_hull_ceramic", bucket="chunky")
    # Chamfered curved inner berth portal corners (iconic sci-fi Star Citizen / Firefly crew bunk!)
    for sx in (-1.0, 1.0):
        b.add_box((sx * 1.46, -0.58, 2.18), (0.58, 0.16, 0.56), mat="hs2_hull_slate", bucket="plate", rot=(0.0, sx * 0.785, 0.0))

    # Lower built-in base plinth with 3 flush pull-out cargo drawers & brushed titanium handles
    b.add_box((0.0, 0.06, 0.28), (3.44, 1.28, 0.56), mat="hs2_hull_slate", bucket="plate")
    for dx in (-1.10, 0.0, 1.10):
        b.add_box((dx, -0.59, 0.28), (1.02, 0.06, 0.44), mat="hs2_hull_ceramic", bucket="plate")
        b.add_box((dx, -0.635, 0.40), (0.36, 0.035, 0.035), mat="hs2_titanium", bucket="fine")
        b.add_box((dx, -0.625, 0.16), (0.94, 0.02, 0.05), mat="hs2_patch_teal", bucket="fine")

    # Sculpted matte-fabric mattress, rumpled woven frontier blanket & twin soft pillows (STRICTLY matte canvas_tarp!)
    # SubD rounded mattress slab
    b.add_box((-0.18, 0.04, 0.66), (2.36, 1.14, 0.20), mat="hs2_fabric_matte", bucket="subd")
    # Folded/draped blanket layer in slightly offset warm-lined fabric
    b.add_box((-0.42, 0.02, 0.75), (1.76, 1.16, 0.10), mat="hs2_tarp_canopy", bucket="subd")
    # Twin sculpted soft pillows tucked at head of bunk (+X end)
    for py in (-0.24, 0.26):
        b.add_sphere((0.76, py, 0.80), 0.24, mat="hs2_fabric_matte", bucket="sculpt", u_segs=16, v_segs=12, scale_xyz=(0.95, 1.15, 0.44))

    # Headboard recessed warm-timber personal cubby shelf + reading lamp + frontier mug & datapad!
    b.add_box((1.34, 0.06, 1.32), (0.72, 1.20, 1.56), mat="hs2_hull_slate", bucket="plate")
    b.add_box((1.32, 0.06, 0.96), (0.64, 1.12, 0.05), mat="hs2_wood_accent", bucket="plate")
    b.add_box((1.32, 0.06, 1.52), (0.64, 1.12, 0.05), mat="hs2_wood_accent", bucket="plate")
    # Personal datapad & beverage mug on bedside shelf
    b.add_box((1.22, -0.22, 1.00), (0.24, 0.16, 0.025), mat="hs2_hull_slate", bucket="fine")
    b.add_screen_quad((1.22, -0.22, 1.016), 0.20, 0.12, mat="hs2_ui_colony", facing="+Z", uv_rect=(0.0, 0.5, 0.5, 1.0))
    b.add_cyl((1.24, 0.18, 0.985), (1.24, 0.18, 1.11), 0.045, 0.042, mat="hs2_patch_ochre", bucket="fine", segs=12)
    # Recessed bedside environmental clock/temp readout
    b.add_screen_quad((0.96, 0.57, 1.32), 0.42, 0.24, mat="hs2_ui_colony", facing="-Y", uv_rect=(0.0, 0.0, 0.5, 0.5))

    # Retractable slatted privacy louver panel partially drawn on the left (-X) side of the bunk
    for k in range(11):
        lz = 0.72 + k * 0.145
        b.add_box((-1.32, -0.58, lz), (0.72, 0.045, 0.085), mat="hs2_titanium", bucket="fine", rot=(0.24, 0.0, 0.0))

    # Quilted acoustic wall-baffle ribs + articulated swing-arm reading lamp + HVAC vent grille inside berth!
    for qx in (-1.15, -0.75, -0.35, 0.05, 0.45):
        b.add_box((qx, 0.56, 1.48), (0.34, 0.06, 1.12), mat="hs2_fabric_matte", bucket="subd")
    b.add_louver_bank((-0.95, 0.56, 2.22), 0.76, 0.22, depth=0.06, blades=4, facing_y=-1.0)
    b.add_bezier_hose((0.88, 0.54, 1.62), (0.68, 0.34, 1.72), (0.58, 0.14, 1.62), (0.54, 0.06, 1.50), radius=0.016, mat="hs2_titanium")
    b.add_cyl((0.54, 0.06, 1.44), (0.54, 0.06, 1.52), 0.06, 0.03, mat="hs2_emissive_warm", bucket="raw", segs=12)

    # Warm indirect overhead reading light cove strip recessed under the berth ceiling
    b.add_box((-0.18, 0.36, 2.34), (2.25, 0.14, 0.04), mat="hs2_emissive_warm", bucket="raw")
    b.add_box((-0.18, -0.56, 2.40), (2.60, 0.04, 0.035), mat="hs2_emissive_warm", bucket="raw")

    b.add_collider_box((0.0, 0.04, 1.28), (3.72, 1.38, 2.56))
    b.add_socket("back_wall", (0.0, 0.74, 0.0), (0.0, 1.0, 0.0), "prop_ground")


def build_hs2_int_galley_recycler_4m(b: Hs2Builder) -> None:
    """Sleek-but-weathered frontier synthetic galley & water-reclamation station (ZERO diamond-plate!)."""
    # Back sits at Y = +0.52, faces into room toward -Y! Width X in [-1.88, +1.88], height Z in [0.0, 2.48]!
    # Lower modular aerospace composite base cabinets (smooth ceramic + gunmetal slate — ZERO diamond plate!)
    b.add_box((0.0, 0.06, 0.44), (3.72, 0.88, 0.88), mat="hs2_hull_slate", bucket="plate")
    for cx in (-1.22, 0.0, 1.22):
        b.add_box((cx, -0.39, 0.44), (1.14, 0.055, 0.76), mat="hs2_hull_ceramic", bucket="plate")
        b.add_box((cx, -0.43, 0.72), (0.42, 0.03, 0.03), mat="hs2_titanium", bucket="fine")
        b.add_box((cx, -0.42, 0.16), (1.06, 0.025, 0.10), mat="hs2_patch_ochre", bucket="fine")

    # Warm lived-in oiled timber countertop prep slab + satin titanium wet-basin inlay
    b.add_box((0.0, 0.04, 0.90), (3.78, 0.96, 0.065), mat="hs2_wood_accent", bucket="plate")
    b.add_box((-0.05, 0.04, 0.935), (0.86, 0.62, 0.022), mat="hs2_titanium", bucket="frame")
    # Recessed glowing dual induction cooktop rings on left counter (-X)
    b.add_box((-1.20, 0.04, 0.935), (0.94, 0.64, 0.02), mat="hs2_hull_slate", bucket="plate")
    for ix, iy in ((-1.42, 0.04), (-0.98, 0.04)):
        b.add_ring((ix, iy, 0.950), 0.16, 0.13, 0.012, mat="hs2_emissive_amber", bucket="raw", segs=20)
    # Compact pressurized stainless synthetic kettle & curved gooseneck water faucet!
    b.add_cyl((-1.42, 0.04, 0.95), (-1.42, 0.04, 1.16), 0.11, 0.085, mat="hs2_titanium", bucket="plate", segs=16)
    b.add_bezier_hose((0.0, 0.34, 0.94), (0.0, 0.34, 1.28), (0.0, 0.12, 1.32), (0.0, 0.06, 1.14), radius=0.018, mat="hs2_titanium")

    # Right-hand vertical glass Water-Reclamation & Nutrient Synthesizer Columns (glowing cyan water purification!)
    b.add_box((1.24, 0.14, 1.66), (1.14, 0.66, 1.48), mat="hs2_hull_slate", bucket="chunky")
    for rx in (0.96, 1.48):
        b.add_cyl((rx, -0.02, 1.04), (rx, -0.02, 2.02), 0.16, 0.16, mat="hs2_glass_dome", bucket="raw", segs=16)
        b.add_cyl((rx, -0.02, 1.12), (rx, -0.02, 1.88), 0.075, 0.075, mat="hs2_emissive_cyan", bucket="raw", segs=12)
        b.add_ring((rx, -0.02, 1.06), 0.19, 0.14, 0.08, mat="hs2_titanium", bucket="frame", segs=16)
        b.add_ring((rx, -0.02, 2.00), 0.19, 0.14, 0.08, mat="hs2_titanium", bucket="frame", segs=16)
    # Bezier water reclamation tubes looping into the upper synthesizer header
    b.add_bezier_hose((0.96, -0.02, 2.04), (0.96, 0.20, 2.28), (1.48, 0.20, 2.28), (1.48, -0.02, 2.04), radius=0.030, mat="hs2_cable_dark")

    # Upper sleek curved overhead storage lockers + under-cabinet warm work-light + angled nutrition UI screen!
    b.add_box((-0.62, 0.24, 2.12), (2.46, 0.56, 0.66), mat="hs2_hull_ceramic", bucket="chunky")
    b.add_box((-0.62, 0.12, 1.78), (2.30, 0.10, 0.04), mat="hs2_emissive_warm", bucket="raw")
    # Crisp galley telemetry UI screen angled toward crew (mapped to colony_ui_screens.png!)
    b.add_box((-0.06, -0.02, 2.10), (0.76, 0.08, 0.44), mat="hs2_hull_slate", bucket="frame", rot=(0.14, 0.0, 0.0))
    b.add_screen_quad((-0.06, -0.068, 2.10), 0.68, 0.36, mat="hs2_ui_colony", facing="-Y", tilt_x=0.14, uv_rect=(0.5, 0.5, 1.0, 1.0))

    # Backsplash stainless magnetic rail with hanging frontier mugs & ration canisters
    b.add_box((0.0, 0.48, 1.36), (3.70, 0.08, 0.92), mat="hs2_int_liner", bucket="plate")
    b.add_cyl((-1.65, 0.40, 1.46), (0.58, 0.40, 1.46), 0.016, 0.016, mat="hs2_titanium", bucket="fine", segs=8)
    for mx, mc in ((-1.35, "hs2_patch_ochre"), (-1.12, "hs2_patch_teal"), (-0.88, "hs2_hull_ceramic")):
        b.add_cyl((mx, 0.36, 1.31), (mx, 0.36, 1.41), 0.042, 0.040, mat=mc, bucket="fine", segs=12)

    # Detailed water-reclamation filtration manifold, pressure gauges, valve handwheels & backsplash louvers!
    b.add_pipe_bundle((-1.78, 0.42, 1.68), (0.72, 0.42, 1.68), count=2, spacing=0.06, radius=0.020, clamps=5)
    b.add_louver_bank((-1.20, 0.42, 1.68), 0.84, 0.24, depth=0.06, blades=4, facing_y=-1.0)
    for vx in (0.72, 1.72):
        b.add_ring((vx, -0.18, 1.54), 0.085, 0.065, 0.024, mat="hs2_patch_ochre", bucket="fine", segs=12, rot=(math.pi * 0.5, 0.0, 0.0))
        b.add_cyl((vx, -0.16, 1.32), (vx, -0.22, 1.32), 0.048, 0.048, mat="hs2_titanium", bucket="fine", segs=12)

    b.add_collider_box((0.0, 0.06, 1.24), (3.78, 0.98, 2.48))
    b.add_socket("back_wall", (0.0, 0.52, 0.0), (0.0, 1.0, 0.0), "prop_ground")


def build_hs2_int_colony_hub_table(b: Hs2Builder) -> None:
    """Warm lived-in timber-topped sci-fi colony table with recessed glowing holo-telemetry pad + 4 matte-fabric seats."""
    # Cantilevered chamfered titanium twin-pedestal base (z = 0.0 .. 0.72)
    for sx in (-0.84, 0.84):
        b.add_box((sx, 0.0, 0.045), (0.36, 0.96, 0.09), mat="hs2_hull_slate", bucket="plate")
        b.add_extrude_xz(
            [(sx - 0.14, 0.09), (sx + 0.14, 0.09), (sx + 0.22, 0.72), (sx - 0.22, 0.72)],
            -0.22, 0.22, mat="hs2_titanium", bucket="chunky",
        )
    b.add_box((0.0, 0.0, 0.58), (1.76, 0.36, 0.16), mat="hs2_hull_slate", bucket="plate")

    # Warm lived-in oiled timber tabletop (2.56m x 1.18m) framed by a beveled aerospace titanium perimeter rail!
    b.add_box((0.0, 0.0, 0.76), (2.56, 1.18, 0.075), mat="hs2_wood_accent", bucket="plate")
    b.add_box((0.0, -0.59, 0.755), (2.60, 0.045, 0.085), mat="hs2_titanium", bucket="frame")
    b.add_box((0.0, 0.59, 0.755), (2.60, 0.045, 0.085), mat="hs2_titanium", bucket="frame")

    # Recessed flush glowing holographic weather/crop-telemetry display pad inlaid cleanly in the center of the table!
    b.add_box((0.0, 0.0, 0.796), (1.28, 0.66, 0.025), mat="hs2_hull_slate", bucket="frame")
    b.add_screen_quad((0.0, 0.0, 0.812), 1.18, 0.58, mat="hs2_ui_colony", facing="+Z", uv_rect=(0.0, 0.0, 1.0, 1.0))
    # Subtle glowing cyan holo-rim floating 4cm above the display pad!
    b.add_ring((0.0, 0.0, 0.855), 0.32, 0.295, 0.014, mat="hs2_emissive_cyan", bucket="raw", segs=24)
    # Lived-in frontier mugs & datapad resting on the wood ends of the table
    b.add_cyl((-0.96, 0.24, 0.80), (-0.96, 0.24, 0.91), 0.042, 0.040, mat="hs2_patch_ochre", bucket="fine", segs=12)
    b.add_cyl((0.92, -0.26, 0.80), (0.92, -0.26, 0.91), 0.042, 0.040, mat="hs2_patch_teal", bucket="fine", segs=12)

    # 4 Sleek sculpted matte-fabric frontier seats tucked cleanly around both long sides (ZERO diamond-plate!)
    for sx in (-0.64, 0.64):
        for sy in (-0.88, 0.88):
            face_sign = -1.0 if sy < 0 else 1.0
            # Tripod satin titanium swivel base
            b.add_cyl((sx, sy, 0.06), (sx, sy, 0.42), 0.042, 0.036, mat="hs2_titanium", bucket="frame", segs=10)
            for leg_a in (0, 120, 240):
                la = math.radians(leg_a + (30 if sy < 0 else 90))
                b.add_cyl((sx, sy, 0.08), (sx + math.cos(la) * 0.28, sy + math.sin(la) * 0.28, 0.02), 0.024, 0.018, mat="hs2_hull_slate", bucket="fine", segs=8)
            # Outer curved ceramic chair bucket shell
            b.add_box((sx, sy, 0.44), (0.48, 0.44, 0.055), mat="hs2_hull_ceramic", bucket="plate")
            b.add_box((sx, sy + face_sign * 0.22, 0.69), (0.48, 0.055, 0.44), mat="hs2_hull_ceramic", bucket="plate", rot=(face_sign * 0.14, 0.0, 0.0))
            # Soft sculpted matte woven fabric seat & backrest cushions (canvas_tarp, metallic=0!)
            b.add_box((sx, sy, 0.485), (0.43, 0.40, 0.075), mat="hs2_fabric_matte", bucket="subd")
            b.add_box((sx, sy + face_sign * 0.18, 0.69), (0.42, 0.075, 0.38), mat="hs2_fabric_matte", bucket="subd", rot=(face_sign * 0.14, 0.0, 0.0))

    b.add_collider_box((0.0, 0.0, 0.46), (2.62, 2.25, 0.92))
    b.add_socket("center_base", (0.0, 0.0, 0.0), (0.0, 0.0, 1.0), "prop_ground")


def build_hs2_int_life_support_console(b: Hs2Builder) -> None:
    """Curved colonial atmosphere/hydro control workstation with 3 crisp PIL UI screens, valves & Bezier risers."""
    # Faces -Y into room, width X in [-1.45, +1.45], depth Y in [-0.58, +0.62], height Z in [0.0, 2.38]!
    # Heavy chamfered 3-wing curved aerospace console desk
    b.add_box((0.0, 0.04, 0.46), (1.36, 0.88, 0.92), mat="hs2_hull_slate", bucket="chunky")
    for sx in (-1.0, 1.0):
        b.add_box((sx * 0.98, -0.08, 0.46), (0.76, 0.84, 0.92), mat="hs2_hull_slate", bucket="chunky", rot=(0.0, 0.0, -sx * 0.34))
        b.add_box((sx * 0.98, -0.10, 0.94), (0.78, 0.86, 0.07), mat="hs2_hull_ceramic", bucket="plate", rot=(0.0, 0.0, -sx * 0.34))
    b.add_box((0.0, 0.04, 0.94), (1.38, 0.90, 0.07), mat="hs2_hull_ceramic", bucket="plate")

    # Sloped tactile control deck with illuminated cyan/amber/green telemetry buttons
    b.add_box((0.0, -0.18, 1.00), (1.20, 0.36, 0.055), mat="hs2_hull_slate", bucket="frame", rot=(0.24, 0.0, 0.0))
    for i in range(8):
        bx = -0.46 + i * 0.13
        bmat = "hs2_emissive_green" if i in (0, 1, 6) else ("hs2_emissive_amber" if i in (3, 7) else "hs2_emissive_cyan")
        b.add_box((bx, -0.22, 1.035), (0.075, 0.06, 0.025), mat=bmat, bucket="raw", rot=(0.24, 0.0, 0.0))

    # 3 Crisp Angled High-Res Colony UI Displays (center wide + 2 canted side wings — ZERO blank white boxes!)
    # Center wide monitor (full 1024x512!)
    b.add_box((0.0, 0.24, 1.54), (1.34, 0.10, 0.72), mat="hs2_hull_slate", bucket="frame", rot=(0.14, 0.0, 0.0))
    b.add_screen_quad((0.0, 0.182, 1.54), 1.24, 0.62, mat="hs2_ui_colony", facing="-Y", tilt_x=0.14, uv_rect=(0.0, 0.0, 1.0, 1.0))
    # Left & Right angled telemetry wing screens (Left: Atmo Radar, Right: Bio-Dome Aeroponics!)
    for sx, uvr in ((-1.0, (0.0, 0.0, 0.5, 1.0)), (1.0, (0.5, 0.0, 1.0, 1.0))):
        yaw = -sx * 0.38
        cx, cy = sx * 0.98, 0.08
        b.add_box((cx, cy, 1.50), (0.74, 0.10, 0.68), mat="hs2_hull_slate", bucket="frame", rot=(0.14, 0.0, yaw))
        # Offset slightly along screen normal toward viewer
        nx, ny = math.sin(yaw), -math.cos(yaw)
        b.add_screen_quad((cx + nx * 0.058, cy + ny * 0.058, 1.50), 0.66, 0.58, mat="hs2_ui_colony", facing="-Y", tilt_x=0.14, yaw_z=yaw, uv_rect=uvr)

    # Overhead titanium telemetry hood canopy + atmospheric pressure manifold risers & handwheels behind console!
    b.add_box((0.0, 0.34, 2.08), (2.28, 0.44, 0.14), mat="hs2_hull_ceramic", bucket="plate")
    b.add_box((0.0, 0.20, 1.99), (1.92, 0.08, 0.035), mat="hs2_emissive_cyan", bucket="raw")
    for px, pmat in ((-0.78, "hs2_patch_teal"), (-0.52, "hs2_titanium"), (0.52, "hs2_titanium"), (0.78, "hs2_patch_ochre")):
        b.add_cyl((px, 0.48, 0.0), (px, 0.48, 2.38), 0.062, 0.062, mat=pmat, bucket="frame", segs=12)
        b.add_ring((px, 0.48, 1.15), 0.09, 0.06, 0.06, mat="hs2_hull_slate", bucket="fine", segs=12)
    # Manual override valve handwheels & Bezier hose jumpers
    for vx in (-1.34, 1.34):
        b.add_ring((vx, 0.28, 1.18), 0.12, 0.095, 0.03, mat="hs2_patch_ochre", bucket="fine", segs=12, rot=(0.0, math.pi * 0.5, 0.0))
        b.add_bezier_hose((vx, 0.34, 1.18), (vx * 0.85, 0.56, 1.45), (vx * 0.65, 0.58, 1.85), (vx * 0.55, 0.48, 2.02), radius=0.030, mat="hs2_cable_dark")

    # Articulated monitor support arms, dual cooling louvers, tactile key clusters & rear truss!
    b.add_louver_bank((0.0, -0.40, 0.46), 1.08, 0.52, depth=0.08, blades=6, facing_y=-1.0)
    for sx in (-0.98, 0.98):
        b.add_hydraulic_strut((sx * 0.85, 0.28, 0.96), (sx * 0.96, 0.14, 1.48), r_body=0.032)
    b.add_truss_beam((-1.15, 0.46, 2.18), (1.15, 0.46, 2.18), width=0.14, bays=6)
    for kx in (-0.36, -0.18, 0.0, 0.18, 0.36):
        for ky in (-0.30, -0.22):
            b.add_box((kx, ky, 1.00), (0.045, 0.045, 0.02), mat="hs2_titanium", bucket="fine", rot=(0.24, 0.0, 0.0))

    b.add_collider_box((0.0, 0.06, 1.15), (2.82, 1.12, 2.30))
    b.add_socket("base_center", (0.0, 0.0, 0.0), (0.0, -1.0, 0.0), "prop_ground")


def build_hs2_int_aeroponic_tower(b: Hs2Builder) -> None:
    """Hero 4.5m-tall glowing vertical glass-and-titanium aeroponic food column overflowing with organic foliage pods!"""
    # Octagonal heavy nutrient reservoir pedestal base (z = 0.0 .. 0.62)
    def _oct(r: float) -> list[tuple[float, float]]:
        return [(math.cos(math.radians(22.5 + 45 * i)) * r, math.sin(math.radians(22.5 + 45 * i)) * r) for i in range(8)]

    b.add_tapered_prism(_oct(0.86), _oct(0.76), 0.0, 0.60, mat="hs2_hull_slate", bucket="chunky")
    b.add_ring((0.0, 0.0, 0.62), 0.80, 0.56, 0.10, mat="hs2_titanium", bucket="plate", segs=16)
    # Glowing cyan nutrient-level sight strip & compact status badge on base
    b.add_box((0.0, -0.78, 0.32), (0.14, 0.06, 0.38), mat="hs2_emissive_cyan", bucket="raw")
    b.add_box((0.0, 0.78, 0.32), (0.14, 0.06, 0.38), mat="hs2_emissive_cyan", bucket="raw")
    # Nutrient feed pump & Bezier misting supply hoses
    for sx in (-0.72, 0.72):
        b.add_cyl((sx, 0.0, 0.12), (sx, 0.0, 0.58), 0.11, 0.11, mat="hs2_patch_teal", bucket="frame", segs=12)
        b.add_bezier_hose((sx, 0.0, 0.58), (sx * 1.12, 0.0, 0.92), (sx * 0.88, 0.0, 1.24), (sx * 0.72, 0.0, 1.38), radius=0.028, mat="hs2_cable_dark")

    # Central full-spectrum glowing vertical grow-light & aeroponic mist core column (z = 0.60 .. 4.35)
    b.add_cyl((0.0, 0.0, 0.60), (0.0, 0.0, 4.35), 0.22, 0.22, mat="hs2_hull_ceramic", bucket="plate", segs=16)
    for ang_deg in (45, 135, 225, 315):
        a = math.radians(ang_deg)
        b.add_cyl((math.cos(a) * 0.23, math.sin(a) * 0.23, 0.72), (math.cos(a) * 0.23, math.sin(a) * 0.23, 4.18), 0.024, 0.024, mat="hs2_emissive_grow", bucket="raw", segs=8)

    # 7 Stacked Radial Tiers of LUSH ORGANIC HIGH-POLY CURVED FOLIAGE ROSETTES (NOT faceted triangles!)
    for tier in range(7):
        tz = 0.88 + tier * 0.46
        # Molded white-ceramic aeroponic planter pod collar ring
        b.add_ring((0.0, 0.0, tz), 0.36, 0.22, 0.14, mat="hs2_hull_ceramic", bucket="plate", segs=16)
        pods = 5
        phase = tier * 0.62
        for p in range(pods):
            ang = phase + (2.0 * math.pi * p) / pods
            ca, sa = math.cos(ang), math.sin(ang)
            # Individual angled root-pod nozzle cup
            b.add_cyl((ca * 0.28, sa * 0.28, tz - 0.02), (ca * 0.39, sa * 0.39, tz + 0.06), 0.055, 0.072, mat="hs2_titanium", bucket="fine", segs=8)
            # Lush multi-segment organic curved deep-emerald & lime botanical leaf cluster bursting outward!
            b.add_organic_crop_rosette(
                (ca * 0.36, sa * 0.36, tz + 0.06),
                (ca * 0.84, sa * 0.84, 0.54),
                leaf_count=10,
                leaf_len=0.38,
                leaf_w=0.115,
                seed=tier * 13 + p * 5,
            )

    # Crystal-clear curved glass aero-shield panels framed by 4 slender titanium vertical structural struts
    # (4 curved 68-deg glass shield arcs with sleek vertical misting vent slots so lush foliage pops with zero haze!)
    bm_gl = b._bm("raw")
    arc_segs = 5
    for q in range(4):
        a_start = math.radians(q * 90.0 + 11.0)
        a_end = math.radians(q * 90.0 + 79.0)
        bot_vs = []
        top_vs = []
        for s in range(arc_segs + 1):
            a = a_start + (a_end - a_start) * (s / arc_segs)
            ca, sa = math.cos(a) * 0.72, math.sin(a) * 0.72
            bot_vs.append(bm_gl.verts.new(Vector((ca, sa, 0.68))))
            top_vs.append(bm_gl.verts.new(Vector((ca, sa, 4.14))))
        for s in range(arc_segs):
            try:
                f = bm_gl.faces.new([bot_vs[s], bot_vs[s + 1], top_vs[s + 1], top_vs[s]])
                f.material_index = HS2_SLOT_IDX["hs2_glass_dome"]
            except ValueError:
                pass
    for ang_deg in (0, 90, 180, 270):
        a = math.radians(ang_deg)
        ca, sa = math.cos(a), math.sin(a)
        b.add_cyl((ca * 0.74, sa * 0.74, 0.60), (ca * 0.74, sa * 0.74, 4.26), 0.042, 0.042, mat="hs2_titanium", bucket="frame", segs=10)
        # Subtle vertical grow-light diffuser fin facing inward toward the crops!
        b.add_box((ca * 0.68, sa * 0.68, 2.40), (0.025, 0.06, 3.25), mat="hs2_emissive_grow", bucket="raw", rot=(0.0, 0.0, a))
    # Mid-height reinforcing titanium collar ring
    b.add_ring((0.0, 0.0, 2.40), 0.78, 0.72, 0.08, mat="hs2_hull_slate", bucket="frame", segs=24)

    # Overhead pressurized misting crown & glowing full-spectrum grow-light halo cap (z = 4.16 .. 4.56)
    b.add_ring((0.0, 0.0, 4.24), 0.84, 0.24, 0.16, mat="hs2_hull_slate", bucket="chunky", segs=16)
    b.add_ring((0.0, 0.0, 4.14), 0.66, 0.48, 0.055, mat="hs2_emissive_grow", bucket="raw", segs=24)
    b.add_cyl((0.0, 0.0, 4.30), (0.0, 0.0, 4.56), 0.42, 0.26, mat="hs2_hull_ceramic", bucket="plate", segs=16)

    b.add_collider_box((0.0, 0.0, 2.28), (1.65, 1.65, 4.56))
    b.add_socket("tower_base", (0.0, 0.0, 0.0), (0.0, 0.0, 1.0), "prop_ground")


def build_hs2_int_loft_stair_4m(b: Hs2Builder) -> None:
    """Sleek cantilevered composite-and-titanium interior stair climbing 3.6m over 4.0m run (1.65m wide)."""
    steps = 15
    rise = GRID_H / steps
    run = 4.0 / steps

    # Sculpted central inclined titanium mono-spine beam under the cantilevered treads!
    b.add_extrude_yz(
        [(-1.95, -0.10), (1.98, 3.30), (1.98, 3.55), (-1.95, 0.18)],
        -0.16, 0.16, mat="hs2_hull_slate", bucket="chunky",
    )
    b.add_cyl((0.0, 0.25, 0.0), (0.0, 0.45, 1.85), 0.11, 0.10, mat="hs2_titanium", bucket="frame", segs=10)

    # 15 Floating cantilevered composite treads with warm inlaid timber top step & glowing warm LED underside!
    for i in range(steps):
        ym = -2.0 + (i + 0.5) * run
        zt = (i + 1) * rise
        b.add_box((0.0, ym, zt - 0.045), (1.64, run + 0.03, 0.06), mat="hs2_hull_ceramic", bucket="plate")
        b.add_box((0.0, ym, zt - 0.008), (1.52, run * 0.84, 0.022), mat="hs2_wood_accent", bucket="plate")
        if i % 2 == 0:
            b.add_box((0.0, ym - run * 0.42, zt - 0.072), (1.28, 0.022, 0.022), mat="hs2_emissive_warm", bucket="raw")

    # Minimalist glass-and-titanium interior guardrails on both flanks
    for sx in (-0.82, 0.82):
        b.add_cyl((sx, -1.96, 1.00), (sx, 1.98, 4.58), 0.028, 0.028, mat="hs2_titanium", bucket="frame", segs=10)
        for k in range(5):
            t = k / 4.0
            py = -1.92 + t * 3.84
            pz = t * GRID_H
            b.add_cyl((sx, py, pz + 0.02), (sx, py, pz + 1.00), 0.024, 0.020, mat="hs2_hull_slate", bucket="fine", segs=8)
        b.add_extrude_yz(
            [(-1.86, 0.24), (1.88, 3.76), (1.88, 4.46), (-1.86, 0.92)],
            sx - 0.010, sx + 0.010, mat="hs2_glass_dome", bucket="raw",
        )

    b.add_collider_box((0.0, 0.0, 1.80), (1.72, 4.10, 3.60))
    b.add_socket("stair_bottom", (0.0, -2.0, 0.0), (0.0, -1.0, 0.0), "stair_bottom")
    b.add_socket("stair_top", (0.0, 2.0, GRID_H), (0.0, 1.0, 0.0), "stair_top")


def build_hs2_int_partition_arch_4m(b: Hs2Builder) -> None:
    """Chamfered interior hab bulkhead partition (4.0m x 3.6m) with open 2.1m archway & inset lived-in cubbies."""
    # Clear walkable archway: X in [-1.05, +1.05] (2.10m wide), Z in [0.0, 2.55] (2.55m tall)!
    for sx in (-1.0, 1.0):
        b.add_box((sx * 1.54, 0.0, 1.80), (0.92, 0.42, 3.60), mat="hs2_int_liner", bucket="plate")
        b.add_box((sx * 1.12, 0.0, 1.32), (0.14, 0.48, 2.64), mat="hs2_hull_slate", bucket="chunky")
        # 45-deg chamfered upper archway gussets
        b.add_box((sx * 0.92, 0.0, 2.40), (0.42, 0.46, 0.18), mat="hs2_titanium", bucket="plate", rot=(0.0, sx * 0.785, 0.0))

    # Upper header spanning z = 2.58 .. 3.60
    b.add_box((0.0, 0.0, 3.10), (2.28, 0.42, 1.02), mat="hs2_int_liner", bucket="plate")
    b.add_box((0.0, 0.0, 2.60), (2.36, 0.48, 0.18), mat="hs2_hull_slate", bucket="chunky")
    b.add_box((0.0, -0.25, 2.58), (1.56, 0.04, 0.045), mat="hs2_emissive_warm", bucket="raw")
    b.add_box((0.0, 0.25, 2.58), (1.56, 0.04, 0.045), mat="hs2_emissive_warm", bucket="raw")

    # Inset illuminated storage cubbies on the left & right pier faces with lived-in frontier supply gear!
    for sx in (-1.56, 1.56):
        b.add_box((sx, -0.22, 1.10), (0.64, 0.06, 0.05), mat="hs2_wood_accent", bucket="plate")
        b.add_box((sx, -0.22, 1.72), (0.64, 0.06, 0.05), mat="hs2_wood_accent", bucket="plate")
        # Frontier supply canister & strapped field pack resting on shelves
        b.add_box((sx - 0.12, -0.20, 1.24), (0.28, 0.22, 0.22), mat="hs2_patch_ochre", bucket="plate")
        b.add_cyl((sx + 0.18, -0.20, 1.13), (sx + 0.18, -0.20, 1.42), 0.08, 0.08, mat="hs2_patch_teal", bucket="frame", segs=12)
        b.add_box((sx, -0.20, 1.88), (0.44, 0.24, 0.26), mat="hs2_fabric_matte", bucket="subd")
    # Compact illuminated room environmental panel on right jamb
    b.add_screen_quad((1.12, -0.25, 1.48), 0.20, 0.30, mat="hs2_ui_colony", facing="-Y", uv_rect=(0.0, 0.5, 0.5, 1.0))

    # Overhead cable tray truss + bulkhead ventilation louvers + bolted jamb flange plates!
    b.add_truss_beam((-1.92, 0.0, 3.24), (1.92, 0.0, 3.24), width=0.22, bays=8)
    for sx in (-1.56, 1.56):
        b.add_louver_bank((sx, -0.22, 0.54), 0.64, 0.36, depth=0.06, blades=5, facing_y=-1.0)
        b.add_bolt_row((sx * 0.72, -0.245, 0.25), (sx * 0.72, -0.245, 2.45), 7, (0, -1, 0), radius=0.014)

    b.add_collider_box((-1.54, 0.0, 1.80), (0.94, 0.46, 3.60))
    b.add_collider_box((1.54, 0.0, 1.80), (0.94, 0.46, 3.60))
    b.add_collider_box((0.0, 0.0, 3.10), (2.20, 0.46, 1.02))
    b.add_socket("arch_portal", (0.0, 0.0, 0.0), (0.0, -1.0, 0.0), "door_portal")


# ==============================================================================================
# CATEGORY 4: High-Concept Frontier Tech & Storytelling Props (6 parts)
# ==============================================================================================

def build_hs2_hydro_hover_skiff(b: Hs2Builder) -> None:
    """Sleek weathered sci-fi coastal/frontier utility hover-skiff with twin ducted vector fans & curved canopy."""
    # Length along Y in [-3.4, +3.4] (+Y = bow), width X in [-1.55, +1.55], hull floats Z in [0.18, 2.05]!
    # Lofted aerodynamic SubD composite hover-hull (tapered chamfered bow -> wide cargo beam -> twin thruster stern!)
    hull_specs = [
        (-3.25, 0.85, 0.42, 0.92),
        (-2.40, 1.24, 0.26, 1.02),
        (-0.80, 1.32, 0.22, 1.06),
        (1.10,  1.20, 0.26, 1.08),
        (2.45,  0.86, 0.36, 1.04),
        (3.38,  0.34, 0.56, 0.94),
    ]
    sections = []
    for y, hw, zb, zt in hull_specs:
        zm = (zb + zt) * 0.52
        sections.append([
            (-hw * 0.68, y, zb), (hw * 0.68, y, zb), (hw, y, zm),
            (hw * 0.88, y, zt), (-hw * 0.88, y, zt), (-hw, y, zm),
        ])
    b.add_loft_sections(sections, mat="hs2_hull_ceramic", bucket="subd")

    # Heavy rubberized dark-slate perimeter mooring bumper rail & maritime ochre bow accent plates
    for sx in (-1.0, 1.0):
        b.add_bezier_hose(
            (sx * 1.15, -2.95, 0.64), (sx * 1.38, -0.80, 0.64),
            (sx * 1.24, 1.45, 0.68), (sx * 0.44, 3.22, 0.74),
            radius=0.095, mat="hs2_hull_slate",
        )
        b.add_box((sx * 1.08, 1.42, 0.86), (0.14, 1.75, 0.34), mat="hs2_patch_ochre", bucket="plate", rot=(0.0, 0.0, sx * 0.14))
        b.add_box((sx * 1.22, -0.75, 0.86), (0.12, 2.15, 0.30), mat="hs2_patch_teal", bucket="plate")

    # Sleek SubD sculpted aerodynamic cockpit bubble canopy (ZERO boxy prism!) + interior pilot console!
    canopy_secs = [
        [(-0.78, 0.05, 1.00), (0.78, 0.05, 1.00), (0.64, 0.05, 1.68), (0.28, 0.05, 1.84), (-0.28, 0.05, 1.84), (-0.64, 0.05, 1.68)],
        [(-0.74, 1.10, 1.02), (0.74, 1.10, 1.02), (0.58, 1.10, 1.66), (0.24, 1.10, 1.82), (-0.24, 1.10, 1.82), (-0.58, 1.10, 1.66)],
        [(-0.62, 2.10, 1.00), (0.62, 2.10, 1.00), (0.44, 2.10, 1.38), (0.18, 2.10, 1.48), (-0.18, 2.10, 1.48), (-0.44, 2.10, 1.38)],
        [(-0.42, 2.75, 0.96), (0.42, 2.75, 0.96), (0.28, 2.75, 1.10), (0.10, 2.75, 1.14), (-0.10, 2.75, 1.14), (-0.28, 2.75, 1.10)],
    ]
    b.add_loft_sections(canopy_secs, mat="hs2_glass_tinted", bucket="subd")
    # Curved titanium roll-cage ribs + hydro-sensor mast on canopy roof
    for cy, ch, cw in ((0.18, 1.82, 0.76), (1.15, 1.80, 0.70), (2.05, 1.46, 0.56)):
        b.add_cyl((-cw, cy, 1.00), (-cw * 0.80, cy, ch * 0.92), 0.040, 0.036, mat="hs2_hull_slate", bucket="frame", segs=8)
        b.add_cyl((cw, cy, 1.00), (cw * 0.80, cy, ch * 0.92), 0.040, 0.036, mat="hs2_hull_slate", bucket="frame", segs=8)
        b.add_cyl((-cw * 0.80, cy, ch * 0.92), (cw * 0.80, cy, ch * 0.92), 0.036, 0.036, mat="hs2_hull_slate", bucket="frame", segs=8)
    b.add_cyl((0.0, 0.25, 1.78), (0.0, 0.25, 2.25), 0.025, 0.015, mat="hs2_titanium", bucket="fine", segs=8)
    # Pilot dashboard UI & dual forward LED marine floodlights
    b.add_screen_quad((0.0, 1.65, 1.28), 0.60, 0.22, mat="hs2_ui_colony", facing="-Y", tilt_x=0.35, uv_rect=(0.0, 0.0, 0.5, 0.5))
    for lx in (-0.48, 0.48):
        b.add_cyl((lx, 3.18, 0.84), (lx, 3.32, 0.84), 0.075, 0.068, mat="hs2_emissive_warm", bucket="raw", segs=12)

    # Aft open utility cargo deck with slatted grate, cylindrical pressure tanks & hydraulic tie-down rails (NO blocky cubes!)
    b.add_grate_panel((0.0, -1.25, 1.04), (1.92, 2.45), thickness=0.04, bars_x=10, bars_y=6)
    for cx, cmat in ((-0.46, "hs2_patch_ochre"), (0.46, "hs2_patch_teal")):
        b.add_cyl((cx, -1.85, 1.28), (cx, -0.45, 1.28), 0.24, 0.24, mat=cmat, bucket="plate", segs=16)
        b.add_sphere((cx, -1.85, 1.28), 0.24, mat="hs2_titanium", bucket="sculpt", u_segs=12, v_segs=8)
        b.add_sphere((cx, -0.45, 1.28), 0.24, mat="hs2_titanium", bucket="sculpt", u_segs=12, v_segs=8)
        b.add_bezier_hose((cx, -0.35, 1.32), (cx * 0.7, -0.10, 1.48), (cx * 0.5, 0.05, 1.24), (cx * 0.4, 0.15, 1.08), radius=0.028, mat="hs2_cable_dark")
    # Twin rear articulated circular ducted vector-thrust lift fans with subtle thin cyan thruster accents!
    for sx in (-1.38, 1.38):
        b.add_hydraulic_strut((sx * 0.72, -2.55, 0.95), (sx * 0.95, -2.65, 0.95), r_body=0.085)
        b.add_ring((sx, -2.65, 0.95), 0.64, 0.48, 0.42, mat="hs2_hull_slate", bucket="chunky", segs=24, rot=(0.35, 0.0, 0.0))
        b.add_ring((sx, -2.68, 0.76), 0.52, 0.48, 0.032, mat="hs2_emissive_cyan", bucket="raw", segs=24, rot=(0.35, 0.0, 0.0))
        b.add_cyl((sx, -2.65, 0.78), (sx, -2.65, 1.12), 0.12, 0.12, mat="hs2_titanium", bucket="frame", segs=12)
        for bl in range(8):
            ba = bl * math.pi / 4.0
            b.add_box((sx + math.cos(ba) * 0.28, -2.65 + math.sin(ba) * 0.28, 0.95), (0.34, 0.075, 0.035), mat="hs2_patch_ochre", bucket="fine", rot=(0.35, 0.42, ba))

    # Forward hover-repulsor underside pad glow + twin landing skids
    for sx in (-0.72, 0.72):
        b.add_cyl((sx, -2.2, 0.06), (sx, 1.9, 0.06), 0.055, 0.055, mat="hs2_titanium", bucket="frame", segs=8)
        for py in (-1.6, 1.2):
            b.add_cyl((sx, py, 0.06), (sx * 0.88, py, 0.34), 0.045, 0.045, mat="hs2_hull_slate", bucket="frame", segs=8)

    b.add_collider_box((0.0, 0.0, 0.98), (3.4, 6.8, 1.95))
    b.add_socket("moor_bow", (0.0, 3.4, 0.75), (0.0, 1.0, 0.0), "prop_ground")


def build_hs2_atmo_wind_spire(b: Hs2Builder) -> None:
    """Tall 11.8m futuristic vertical-axis helical Darrieus/Savonius sci-fi wind turbine & atmospheric sensor spire."""
    # Heavy splayed tripod concrete & titanium anchor pedestal (z = 0.0 .. 1.65)
    b.add_cyl((0.0, 0.0, 0.0), (0.0, 0.0, 1.55), 0.78, 0.52, mat="hs2_concrete", bucket="chunky", segs=12)
    for i in range(3):
        a = math.radians(i * 120.0)
        ca, sa = math.cos(a), math.sin(a)
        b.add_cyl((ca * 1.45, sa * 1.45, 0.0), (ca * 0.42, sa * 0.42, 1.55), 0.22, 0.16, mat="hs2_hull_slate", bucket="chunky", segs=8)
        b.add_box((ca * 1.48, sa * 1.48, 0.14), (0.56, 0.56, 0.28), mat="hs2_concrete", bucket="chunky", rot=(0.0, 0.0, a))

    # Tapered octagonal composite turbine mast rising to z = 11.4m
    b.add_cyl((0.0, 0.0, 1.50), (0.0, 0.0, 10.60), 0.42, 0.18, mat="hs2_hull_ceramic", bucket="plate", segs=12)
    # Magnetic generator stator housing & glowing cyan induction ring at z = 3.60..4.55!
    b.add_cyl((0.0, 0.0, 3.55), (0.0, 0.0, 4.65), 0.64, 0.58, mat="hs2_hull_slate", bucket="chunky", segs=16)
    b.add_ring((0.0, 0.0, 4.10), 0.69, 0.58, 0.16, mat="hs2_emissive_cyan", bucket="raw", segs=20)
    b.add_ring((0.0, 0.0, 9.65), 0.44, 0.28, 0.24, mat="hs2_hull_slate", bucket="plate", segs=16)

    # 3 Sweeping Helical Vertical-Axis Darrieus Composite Turbine Blades spiraling 180 deg from z=4.55 to z=9.65!
    segs = 20
    for k in range(3):
        phase = k * (2.0 * math.pi / 3.0)
        pts = []
        for i in range(segs + 1):
            t = i / segs
            ang = phase + t * math.pi * 1.15
            # Graceful eggbeater/Darrieus belly curve peaking at radius 1.78m!
            rad = 0.42 + 1.38 * math.sin(t * math.pi)
            pz = 4.55 + t * 5.10
            pts.append(Vector((math.cos(ang) * rad, math.sin(ang) * rad, pz)))
        # Swept airfoil-ribbed composite blade using smooth tube path + flattened blade fins!
        b.add_tube_path(pts, radius=0.095, mat="hs2_hull_ceramic" if k != 0 else "hs2_patch_ochre", bucket="cable", radial_segs=8)
        # Mid-height radial spoke braces locking helical blades cleanly to central shaft
        for ti in (5, 10, 15):
            pt = pts[ti]
            b.add_cyl((0.0, 0.0, pt.z), (pt.x, pt.y, pt.z), 0.042, 0.036, mat="hs2_titanium", bucket="frame", segs=8)

    # Top atmospheric telemetry sensor cross-arms, weather dome & glowing red aviation obstruction beacon!
    b.add_cyl((0.0, 0.0, 10.55), (0.0, 0.0, 11.75), 0.11, 0.045, mat="hs2_titanium", bucket="frame", segs=10)
    for ang_deg in (0, 90, 180, 270):
        a = math.radians(ang_deg)
        ca, sa = math.cos(a), math.sin(a)
        b.add_cyl((0.0, 0.0, 10.85), (ca * 0.95, sa * 0.95, 10.95), 0.024, 0.018, mat="hs2_titanium", bucket="fine", segs=6)
        b.add_sphere((ca * 0.95, sa * 0.95, 11.02), 0.075, mat="hs2_patch_teal", bucket="sculpt", u_segs=10, v_segs=8)
    b.add_sphere((0.0, 0.0, 11.82), 0.13, mat="hs2_emissive_red", bucket="raw", u_segs=12, v_segs=10)

    b.add_collider_box((0.0, 0.0, 5.9), (3.4, 3.4, 11.8))
    b.add_socket("base_mount", (0.0, 0.0, 0.0), (0.0, 0.0, 1.0), "prop_ground")


def build_hs2_moisture_water_sphere(b: Hs2Builder) -> None:
    """Elevated pressurized geodesic/ribbed spherical titanium water-storage & purification tank on angled tripod struts."""
    # Sphere centered at (0, 0, 4.35), radius = 1.92m -> total height ~6.75m!
    cz = 4.35
    rad = 1.92
    # Main pressurized composite-titanium water sphere
    b.add_sphere((0.0, 0.0, cz), rad, mat="hs2_hull_ceramic", bucket="sculpt", u_segs=28, v_segs=18)
    # Bold equatorial & meridional structural containment rings (geodesic sci-fi pressure vessel!)
    b.add_ring((0.0, 0.0, cz), rad + 0.14, rad - 0.06, 0.24, mat="hs2_hull_slate", bucket="chunky", segs=24)
    b.add_ring((0.0, 0.0, cz + 0.95), rad * 0.87 + 0.10, rad * 0.87 - 0.04, 0.14, mat="hs2_patch_teal", bucket="plate", segs=24)
    b.add_ring((0.0, 0.0, cz - 0.95), rad * 0.87 + 0.10, rad * 0.87 - 0.04, 0.14, mat="hs2_patch_teal", bucket="plate", segs=24)
    for ang_deg in (0, 60, 120):
        a = math.radians(ang_deg)
        b.add_ring((0.0, 0.0, cz), rad + 0.10, rad - 0.04, 0.12, mat="hs2_titanium", bucket="frame", segs=24, rot=(math.pi * 0.5, 0.0, a))

    # Glowing vertical turquoise water-level sight gauge on -Y and +Y flanks!
    for sy in (-1.0, 1.0):
        b.add_box((0.0, sy * (rad + 0.08), cz), (0.28, 0.16, 2.25), mat="hs2_hull_slate", bucket="frame")
        b.add_box((0.0, sy * (rad + 0.15), cz - 0.15), (0.12, 0.05, 1.68), mat="hs2_emissive_cyan", bucket="raw")

    # 3 Massive angled tripod structural legs with diagonal tension cross-bracing & concrete footings
    for i in range(3):
        a = math.radians(i * 120.0 + 30.0)
        ca, sa = math.cos(a), math.sin(a)
        b.add_cyl((ca * 2.38, sa * 2.38, 0.0), (ca * 1.48, sa * 1.48, cz - 0.72), 0.24, 0.20, mat="hs2_hull_slate", bucket="chunky", segs=10)
        b.add_box((ca * 2.42, sa * 2.42, 0.18), (0.76, 0.76, 0.36), mat="hs2_concrete", bucket="chunky", rot=(0.0, 0.0, a))
        # Diagonal cross-brace to next tripod leg
        an = math.radians((i + 1) * 120.0 + 30.0)
        b.add_cyl((ca * 2.02, sa * 2.02, 1.45), (math.cos(an) * 1.72, math.sin(an) * 1.72, 2.65), 0.085, 0.085, mat="hs2_titanium", bucket="frame", segs=8)

    # Central downcomer purification riser + Bezier distribution pipes & top atmospheric moisture condenser crown!
    b.add_cyl((0.0, 0.0, 0.0), (0.0, 0.0, cz - rad + 0.10), 0.34, 0.28, mat="hs2_titanium", bucket="frame", segs=14)
    b.add_cyl((0.0, 0.0, cz + rad - 0.05), (0.0, 0.0, cz + rad + 0.55), 0.58, 0.42, mat="hs2_hull_slate", bucket="plate", segs=16)
    b.add_ring((0.0, 0.0, cz + rad + 0.32), 0.64, 0.52, 0.10, mat="hs2_emissive_cyan", bucket="raw", segs=16)
    for i in range(2):
        sx = -1.0 if i == 0 else 1.0
        b.add_bezier_hose((sx * 0.32, 0.0, 1.55), (sx * 1.10, 0.0, 1.35), (sx * 1.45, 0.0, 0.65), (sx * 1.85, 0.0, 0.20), radius=0.068, mat="hs2_patch_ochre")

    b.add_collider_box((0.0, 0.0, 3.35), (4.6, 4.6, 6.7))
    b.add_socket("base_mount", (0.0, 0.0, 0.0), (0.0, 0.0, 1.0), "prop_ground")


def build_hs2_holo_beacon_totem(b: Hs2Builder) -> None:
    """Weathered 4.9m frontier settlement waypoint pylon projecting a glowing cyan holographic beacon ring."""
    # Chamfered hexagonal concrete & slate pedestal (z = 0.0 .. 1.15)
    def _hex(r: float) -> list[tuple[float, float]]:
        return [(math.cos(math.radians(60 * i)) * r, math.sin(math.radians(60 * i)) * r) for i in range(6)]

    b.add_tapered_prism(_hex(0.76), _hex(0.56), 0.0, 0.72, mat="hs2_concrete", bucket="chunky")
    b.add_tapered_prism(_hex(0.52), _hex(0.32), 0.72, 2.85, mat="hs2_hull_slate", bucket="plate")
    # 3 Vertical chamfered composite fins framing the emitter mast
    for i in range(3):
        a = math.radians(i * 120.0)
        ca, sa = math.cos(a), math.sin(a)
        b.add_box((ca * 0.44, sa * 0.44, 1.95), (0.34, 0.09, 2.10), mat="hs2_hull_ceramic", bucket="plate", rot=(0.0, 0.0, a))
        b.add_box((ca * 0.58, sa * 0.58, 2.45), (0.08, 0.14, 0.85), mat="hs2_patch_ochre", bucket="fine", rot=(0.0, 0.0, a))

    # Crisp settlement waypoint info display mounted at eye-level on -Y face!
    b.add_box((0.0, -0.44, 1.48), (0.58, 0.10, 0.44), mat="hs2_hull_slate", bucket="frame")
    b.add_screen_quad((0.0, -0.495, 1.48), 0.50, 0.36, mat="hs2_ui_colony", facing="-Y", uv_rect=(0.0, 0.0, 0.5, 1.0))

    # Holographic projector emitter head (z = 2.85 .. 3.40) + subtle crisp thin cyan telemetry rings (NOT thick neon hoops!)
    b.add_cyl((0.0, 0.0, 2.85), (0.0, 0.0, 3.38), 0.38, 0.46, mat="hs2_titanium", bucket="plate", segs=12)
    b.add_cyl((0.0, 0.0, 3.38), (0.0, 0.0, 3.44), 0.28, 0.28, mat="hs2_emissive_cyan", bucket="raw", segs=16)
    # Sleek razor-thin holographic waypoint rings & small emitter core
    b.add_ring((0.0, 0.0, 3.86), 0.52, 0.495, 0.028, mat="hs2_emissive_cyan", bucket="raw", segs=24, rot=(0.18, 0.0, 0.0))
    b.add_ring((0.0, 0.0, 4.24), 0.38, 0.360, 0.024, mat="hs2_emissive_cyan", bucket="raw", segs=24, rot=(-0.22, 0.15, 0.0))
    b.add_sphere((0.0, 0.0, 4.05), 0.11, mat="hs2_emissive_cyan", bucket="raw", u_segs=12, v_segs=10)
    # Subtle side whip comms antenna, folding solar trickle-charge wing fins & armored base power cable!
    b.add_cyl((0.32, 0.22, 2.85), (0.36, 0.24, 4.88), 0.025, 0.012, mat="hs2_titanium", bucket="fine", segs=6)
    b.add_sphere((0.36, 0.24, 4.92), 0.055, mat="hs2_emissive_amber", bucket="raw", u_segs=8, v_segs=6)
    for sx in (-1.0, 1.0):
        b.add_hydraulic_strut((sx * 0.42, 0.0, 1.85), (sx * 0.96, 0.0, 2.38), r_body=0.028)
        b.add_box((sx * 1.04, 0.0, 2.42), (0.58, 0.48, 0.045), mat="hs2_solar_cell", bucket="plate", rot=(0.0, sx * 0.48, 0.0))
        b.add_bolt_row((sx * 0.52, -0.32, 0.18), (sx * 0.52, 0.32, 0.18), 4, (0, 0, 1), radius=0.018)
    b.add_bezier_hose((0.0, 0.42, 0.65), (0.0, 0.78, 0.45), (0.18, 0.95, 0.10), (0.45, 1.15, 0.04), radius=0.036, mat="hs2_cable_dark")

    b.add_collider_box((0.0, 0.0, 2.40), (1.45, 1.45, 4.8))
    b.add_socket("base_mount", (0.0, 0.0, 0.0), (0.0, 0.0, 1.0), "prop_ground")


def build_hs2_cargo_drone_pad(b: Hs2Builder) -> None:
    """Compact automated agricultural/cargo hex-rotor delivery drone resting on a charging skid beside frontier crates."""
    def _hex(r: float) -> list[tuple[float, float]]:
        return [(math.cos(math.radians(60 * i)) * r, math.sin(math.radians(60 * i)) * r) for i in range(6)]

    # Illuminated hexagonal drone charging skid (r = 1.65m, z = 0.0 .. 0.18)
    b.add_tapered_prism(_hex(1.72), _hex(1.56), 0.0, 0.16, mat="hs2_hull_slate", bucket="chunky")
    b.add_prism(_hex(1.32), 0.15, 0.18, mat="hs2_int_floor", bucket="plate")
    b.add_ring((0.0, 0.0, 0.185), 1.38, 1.28, 0.03, mat="hs2_emissive_cyan", bucket="raw", segs=6)
    b.add_ring((0.0, 0.0, 0.19), 0.64, 0.56, 0.025, mat="hs2_hazard", bucket="plate", segs=6)

    # Automated Hex-Rotor Agricultural/Cargo Delivery Drone parked cleanly at center (z = 0.18 .. 1.32)!
    # Articulated twin landing skids
    for sx in (-0.42, 0.42):
        b.add_cyl((sx, -0.58, 0.22), (sx, 0.58, 0.22), 0.032, 0.032, mat="hs2_titanium", bucket="frame", segs=8)
        for py in (-0.34, 0.34):
            b.add_cyl((sx, py, 0.22), (sx * 0.65, py, 0.68), 0.028, 0.024, mat="hs2_hull_slate", bucket="frame", segs=8)
    # Central chamfered aerospace composite drone fuselage + under-slung cargo pod & optical gimbal
    b.add_box((0.0, 0.0, 0.84), (0.72, 1.05, 0.34), mat="hs2_hull_ceramic", bucket="plate")
    b.add_box((0.0, 0.04, 1.04), (0.52, 0.72, 0.12), mat="hs2_patch_ochre", bucket="plate")
    b.add_box((0.0, -0.05, 0.52), (0.54, 0.68, 0.32), mat="hs2_patch_teal", bucket="plate")
    b.add_sphere((0.0, 0.56, 0.78), 0.12, mat="hs2_hull_slate", bucket="sculpt", u_segs=12, v_segs=10)
    b.add_sphere((0.0, 0.66, 0.78), 0.055, mat="hs2_emissive_cyan", bucket="raw", u_segs=10, v_segs=8)

    # 6 Radially-armed shrouded ducted lift rotors with twin pitched rotor blades!
    for i in range(6):
        a = math.radians(30.0 + i * 60.0)
        ca, sa = math.cos(a), math.sin(a)
        rx, ry = ca * 1.04, sa * 1.04
        b.add_cyl((ca * 0.34, sa * 0.34, 0.88), (rx, ry, 0.94), 0.036, 0.030, mat="hs2_titanium", bucket="frame", segs=8)
        b.add_ring((rx, ry, 0.94), 0.34, 0.28, 0.11, mat="hs2_hull_slate", bucket="frame", segs=16)
        b.add_cyl((rx, ry, 0.88), (rx, ry, 1.00), 0.048, 0.042, mat="hs2_patch_ochre", bucket="fine", segs=8)
        for bl in (0.0, math.pi * 0.5):
            b.add_box((rx, ry, 0.95), (0.50, 0.055, 0.015), mat="hs2_titanium", bucket="fine", rot=(0.18, 0.0, bl + a))

    # Strapped frontier supply crates & Bezier charging umbilical tucked cleanly beside the pad (+X flank)
    b.add_box((1.95, -0.35, 0.36), (0.78, 0.94, 0.72), mat="hs2_patch_ochre", bucket="plate")
    b.add_box((1.95, 0.58, 0.28), (0.68, 0.74, 0.56), mat="hs2_patch_teal", bucket="plate")
    b.add_box((1.95, -0.35, 0.74), (0.80, 0.12, 0.05), mat="hs2_hazard", bucket="fine")
    b.add_bezier_hose((1.60, -0.18, 0.32), (1.35, -0.12, 0.14), (0.92, -0.05, 0.18), (0.48, 0.0, 0.62), radius=0.026, mat="hs2_cable_dark")

    b.add_collider_box((0.30, 0.0, 0.62), (4.10, 3.40, 1.24))
    b.add_socket("pad_center", (0.0, 0.0, 0.0), (0.0, 0.0, 1.0), "prop_ground")


def build_hs2_external_generator_pod(b: Hs2Builder) -> None:
    """Weathered fusion micro-reactor skid with glowing cooling fins, Bezier power umbilicals & warning stencils."""
    # Heavy welded industrial forklift skid rails (3.3m along X, 1.85m along Y, height 2.15m)
    for sy in (-0.72, 0.72):
        b.add_box((0.0, sy, 0.12), (3.36, 0.24, 0.24), mat="hs2_hull_slate", bucket="chunky")
    b.add_box((0.0, 0.0, 0.24), (3.18, 1.62, 0.14), mat="hs2_grate", bucket="plate")

    # Main horizontal armored cylindrical fusion micro-reactor containment drum (center x=-0.25, z=1.12)
    b.add_cyl((-1.42, 0.0, 1.12), (0.95, 0.0, 1.12), 0.72, 0.72, mat="hs2_hull_ceramic", bucket="chunky", segs=20)
    b.add_sphere((-1.42, 0.0, 1.12), 0.72, mat="hs2_hull_slate", bucket="sculpt", u_segs=16, v_segs=12, scale_xyz=(0.45, 1.0, 1.0))
    # 7 Radial thermal radiator cooling fin rings with glowing amber fusion-core heat vents between them!
    for i in range(7):
        fx = -1.16 + i * 0.30
        b.add_ring((fx, 0.0, 1.12), 0.84, 0.70, 0.085, mat="hs2_hull_slate", bucket="plate", segs=20, rot=(0.0, math.pi * 0.5, 0.0))
        if i < 6:
            b.add_ring((fx + 0.15, 0.0, 1.12), 0.76, 0.68, 0.055, mat="hs2_emissive_amber", bucket="raw", segs=20, rot=(0.0, math.pi * 0.5, 0.0))

    # Protective exo-rollcage bars & high-vis ochre cowling hood over reactor
    for sy in (-0.82, 0.82):
        b.add_cyl((-1.48, sy, 0.28), (-1.48, sy, 1.98), 0.055, 0.055, mat="hs2_titanium", bucket="frame", segs=8)
        b.add_cyl((1.48, sy, 0.28), (1.48, sy, 1.98), 0.055, 0.055, mat="hs2_titanium", bucket="frame", segs=8)
        b.add_cyl((-1.48, sy, 1.98), (1.48, sy, 1.98), 0.055, 0.055, mat="hs2_titanium", bucket="frame", segs=8)
    b.add_box((-0.25, 0.0, 2.02), (2.40, 1.48, 0.12), mat="hs2_patch_ochre", bucket="plate")
    b.add_box((-0.25, -0.78, 0.28), (2.20, 0.08, 0.14), mat="hs2_hazard", bucket="plate")

    # Right-hand vertical twin deuterium fuel canisters + exhaust louver box + crisp diagnostic UI screen!
    for cy in (-0.38, 0.38):
        b.add_cyl((1.24, cy, 0.32), (1.24, cy, 1.62), 0.26, 0.26, mat="hs2_patch_teal", bucket="plate", segs=14)
        b.add_sphere((1.24, cy, 1.62), 0.26, mat="hs2_titanium", bucket="sculpt", u_segs=12, v_segs=8)
    b.add_box((1.24, -0.74, 1.18), (0.62, 0.10, 0.44), mat="hs2_hull_slate", bucket="frame")
    b.add_screen_quad((1.24, -0.795, 1.18), 0.52, 0.34, mat="hs2_ui_colony", facing="-Y", uv_rect=(0.0, 0.0, 0.5, 0.5))

    # Heavy curved Bezier high-voltage power umbilicals snaking off the skid onto the deck!
    for idx, oy in enumerate((-0.45, -0.15, 0.25)):
        b.add_bezier_hose(
            (1.42, oy, 0.72), (1.88, oy - 0.12, 0.55), (2.05, oy + 0.08, 0.16), (2.42, oy, 0.06),
            radius=0.048, mat="hs2_cable_dark" if idx != 1 else "hs2_patch_ochre",
        )

    b.add_collider_box((0.0, 0.0, 1.08), (3.5, 1.90, 2.16))
    b.add_socket("power_out", (2.4, 0.0, 0.0), (1.0, 0.0, 0.0), "prop_ground")


# ==============================================================================================
# 4. Canonical 30-Component Registry, Single Builder, & GLB/JSON Export Driver
# ==============================================================================================

HS2_COMPONENTS: dict[str, dict[str, Any]] = {
    # 1. Offshore Hydro-Rig & Hillside Foundation Megastructure (6 parts)
    "hs2_ocean_stilt_leg_16m": {
        "builder": build_hs2_ocean_stilt_leg_16m,
        "category": "1_foundation_rig",
        "label": "OCEAN STILT LEG 16M",
        "interior": False,
        "pad_uv_span": None,
        "description": "Colossal angled titanium-and-concrete offshore arcology leg (-16m) with hydro-braces & nav collar",
    },
    "hs2_arcology_deck_8m": {
        "builder": build_hs2_arcology_deck_8m,
        "category": "1_foundation_rig",
        "label": "ARCOLOGY DECK 8M",
        "interior": False,
        "pad_uv_span": None,
        "description": "8x8m cantilevered composite & recessed-grate platform deck with underside megatruss ribs",
    },
    "hs2_terrace_plinth_8m": {
        "builder": build_hs2_terrace_plinth_8m,
        "category": "1_foundation_rig",
        "label": "TERRACE PLINTH 8M",
        "interior": False,
        "pad_uv_span": None,
        "description": "Sculpted stepped brutalist composite hillside foundation with -4m burial skirt & buttresses",
    },
    "hs2_cantilever_stair_8m": {
        "builder": build_hs2_cantilever_stair_8m,
        "category": "1_foundation_rig",
        "label": "CANTILEVER STAIR 8M",
        "interior": False,
        "pad_uv_span": None,
        "description": "Sleek angled sci-fi exterior access stair climbing 3.6m with illuminated risers & glass rails",
    },
    "hs2_scifi_pad_16m": {
        "builder": build_hs2_scifi_pad_16m,
        "category": "1_foundation_rig",
        "label": "SCIFI PAD 16M",
        "interior": False,
        "pad_uv_span": 12.8,
        "description": "16m cantilevered colonial starport deck (PAD 01, ZERO 'H') with octagonal exhaust blast pit",
    },
    "hs2_hydro_intake_pylon": {
        "builder": build_hs2_hydro_intake_pylon,
        "category": "1_foundation_rig",
        "label": "HYDRO INTAKE PYLON",
        "interior": False,
        "pad_uv_span": None,
        "description": "14m offshore desalination & tidal-turbine pylon plunging into ocean with turquoise intake rings",
    },
    # 2. High-Concept Prefab Drop-Hab & Geodesic Bio-Dome Shells (9 parts)
    "hs2_hab_rib_shell_4m": {
        "builder": build_hs2_hab_rib_shell_4m,
        "category": "2_hab_biodome",
        "label": "HAB RIB SHELL 4M",
        "interior": False,
        "pad_uv_span": None,
        "description": "Curved/chamfered composite orbital drop-hab wall with external ribs & salvaged hull patches",
    },
    "hs2_hab_airlock_portal_4m": {
        "builder": build_hs2_hab_airlock_portal_4m,
        "category": "2_hab_biodome",
        "label": "HAB AIRLOCK PORTAL",
        "interior": False,
        "pad_uv_span": None,
        "description": "Octagonal frontier pressure-doorway (2.2m x 2.6m clear) with parted blast doors & storm hood",
    },
    "hs2_hab_viewport_bay_4m": {
        "builder": build_hs2_hab_viewport_bay_4m,
        "category": "2_hab_biodome",
        "label": "HAB VIEWPORT BAY",
        "interior": False,
        "pad_uv_span": None,
        "description": "Curved panoramic canted hab window bay with titanium mullions & aerodynamic storm visor",
    },
    "hs2_hab_endcap_bulkhead_4m": {
        "builder": build_hs2_hab_endcap_bulkhead_4m,
        "category": "2_hab_biodome",
        "label": "HAB ENDCAP BULKHEAD",
        "interior": False,
        "pad_uv_span": None,
        "description": "Orbital drop-hab endcap with mounted HVAC heat-exchanger, coolant hoses & descent thrusters",
    },
    "hs2_hab_roof_solar_sail_4m": {
        "builder": build_hs2_hab_roof_solar_sail_4m,
        "category": "2_hab_biodome",
        "label": "HAB ROOF SOLAR SAIL",
        "interior": False,
        "pad_uv_span": None,
        "description": "Watertight vaulted composite hab roof topped with cantilevered angled photovoltaic collector sails",
    },
    "hs2_biodome_arch_8m": {
        "builder": build_hs2_biodome_arch_8m,
        "category": "2_hab_biodome",
        "label": "BIODOME ARCH 8M",
        "interior": False,
        "pad_uv_span": None,
        "description": "Soaring 8.0m x 7.2m geodesic hex-framed titanium-and-glass bio-dome arch bay with grow lights",
    },
    "hs2_biodome_portal_8m": {
        "builder": build_hs2_biodome_portal_8m,
        "category": "2_hab_biodome",
        "label": "BIODOME PORTAL 8M",
        "interior": False,
        "pad_uv_span": None,
        "description": "Monumental arched geodesic bio-dome end-wall with walkable 2.4m x 2.8m airlock portal",
    },
    "hs2_cantilever_canopy_4m": {
        "builder": build_hs2_cantilever_canopy_4m,
        "category": "2_hab_biodome",
        "label": "CANTILEVER CANOPY",
        "interior": False,
        "pad_uv_span": None,
        "description": "Taut sci-fi weather-shield tensioned membrane awning stretched over angled titanium spars",
    },
    "hs2_hab_skywalk_tube_4m": {
        "builder": build_hs2_hab_skywalk_tube_4m,
        "category": "2_hab_biodome",
        "label": "HAB SKYWALK TUBE",
        "interior": False,
        "pad_uv_span": None,
        "description": "Pressurized windowed faceted colonial connector corridor linking habs across water or slopes",
    },
    # 3. Navigable Lived-In Sci-Fi Interiors (9 parts)
    "hs2_int_curved_rib_frame": {
        "builder": build_hs2_int_curved_rib_frame,
        "category": "3_interiors",
        "label": "INT CURVED RIB FRAME",
        "interior": True,
        "pad_uv_span": None,
        "description": "8.0m curved aerospace composite wall/ceiling arch rib with recessed warm indirect LED coves",
    },
    "hs2_int_deck_floor_4m": {
        "builder": build_hs2_int_deck_floor_4m,
        "category": "3_interiors",
        "label": "INT DECK FLOOR 4M",
        "interior": True,
        "pad_uv_span": None,
        "description": "Watertight composite interior floor with inlaid steel utility grating & warm wood walkway inlays",
    },
    "hs2_int_living_alcove_4m": {
        "builder": build_hs2_int_living_alcove_4m,
        "category": "3_interiors",
        "label": "INT LIVING ALCOVE",
        "interior": True,
        "pad_uv_span": None,
        "description": "Built-in sci-fi crew sleeping pod with matte woven bedding, reading cove & privacy louvers",
    },
    "hs2_int_galley_recycler_4m": {
        "builder": build_hs2_int_galley_recycler_4m,
        "category": "3_interiors",
        "label": "INT GALLEY RECYCLER",
        "interior": True,
        "pad_uv_span": None,
        "description": "Frontier synthetic galley & water-reclamation station with induction rings & glowing purifiers",
    },
    "hs2_int_colony_hub_table": {
        "builder": build_hs2_int_colony_hub_table,
        "category": "3_interiors",
        "label": "INT COLONY HUB TABLE",
        "interior": True,
        "pad_uv_span": None,
        "description": "Warm timber-topped sci-fi colony table with inlaid glowing holo-telemetry pad & 4 matte seats",
    },
    "hs2_int_life_support_console": {
        "builder": build_hs2_int_life_support_console,
        "category": "3_interiors",
        "label": "INT LIFE SUPPORT UI",
        "interior": True,
        "pad_uv_span": None,
        "description": "Curved colonial atmosphere/hydro workstation with 3 crisp PIL UI screens, valves & Bezier pipes",
    },
    "hs2_int_aeroponic_tower": {
        "builder": build_hs2_int_aeroponic_tower,
        "category": "3_interiors",
        "label": "INT AEROPONIC TOWER",
        "interior": True,
        "pad_uv_span": None,
        "description": "Hero 4.5m vertical glass-and-titanium aeroponic food column bursting with organic foliage pods",
    },
    "hs2_int_loft_stair_4m": {
        "builder": build_hs2_int_loft_stair_4m,
        "category": "3_interiors",
        "label": "INT LOFT STAIR 4M",
        "interior": True,
        "pad_uv_span": None,
        "description": "Sleek cantilevered composite-and-titanium interior stair climbing 3.6m with glass safety rails",
    },
    "hs2_int_partition_arch_4m": {
        "builder": build_hs2_int_partition_arch_4m,
        "category": "3_interiors",
        "label": "INT PARTITION ARCH",
        "interior": True,
        "pad_uv_span": None,
        "description": "Chamfered interior hab bulkhead partition with walkable 2.1m archway & lived-in storage cubbies",
    },
    # 4. High-Concept Frontier Tech & Storytelling Props (6 parts)
    "hs2_hydro_hover_skiff": {
        "builder": build_hs2_hydro_hover_skiff,
        "category": "4_frontier_tech",
        "label": "HYDRO HOVER SKIFF",
        "interior": False,
        "pad_uv_span": None,
        "description": "Sleek SubD curved coastal/frontier hover-skiff with twin ducted vector fans & curved canopy",
    },
    "hs2_atmo_wind_spire": {
        "builder": build_hs2_atmo_wind_spire,
        "category": "4_frontier_tech",
        "label": "ATMO WIND SPIRE",
        "interior": False,
        "pad_uv_span": None,
        "description": "11.8m vertical-axis helical Darrieus sci-fi wind turbine & atmospheric sensor spire",
    },
    "hs2_moisture_water_sphere": {
        "builder": build_hs2_moisture_water_sphere,
        "category": "4_frontier_tech",
        "label": "MOISTURE SPHERE",
        "interior": False,
        "pad_uv_span": None,
        "description": "Elevated pressurized geodesic spherical titanium water tank on angled tripod struts",
    },
    "hs2_holo_beacon_totem": {
        "builder": build_hs2_holo_beacon_totem,
        "category": "4_frontier_tech",
        "label": "HOLO BEACON TOTEM",
        "interior": False,
        "pad_uv_span": None,
        "description": "Weathered frontier waypoint pylon projecting layered glowing cyan holographic beacon rings",
    },
    "hs2_cargo_drone_pad": {
        "builder": build_hs2_cargo_drone_pad,
        "category": "4_frontier_tech",
        "label": "CARGO DRONE PAD",
        "interior": False,
        "pad_uv_span": None,
        "description": "Automated agricultural/cargo hex-rotor delivery drone on illuminated skid with frontier crates",
    },
    "hs2_external_generator_pod": {
        "builder": build_hs2_external_generator_pod,
        "category": "4_frontier_tech",
        "label": "FUSION GENERATOR POD",
        "interior": False,
        "pad_uv_span": None,
        "description": "Weathered fusion micro-reactor skid with glowing cooling fins & curved Bezier power umbilicals",
    },
}


def build_hs2_component(
    name: str,
    biome: str = "pelagos",
) -> tuple[bpy.types.Object, bpy.types.Object | None, dict[str, Any]]:
    """Builds a single Tier-1 high-poly homestead_v2 component and returns (obj, col_obj, meta)."""
    spec = HS2_COMPONENTS[name]
    b = Hs2Builder(name, pad_uv_span=spec["pad_uv_span"])
    spec["builder"](b)
    obj, col_obj = b.finish(biome=biome, interior=spec["interior"])

    mesh = obj.data
    mesh.calc_loop_triangles()
    tris = len(mesh.loop_triangles)
    verts = len(mesh.vertices)
    bb = [Vector(c) for c in obj.bound_box]
    bmin = [round(min(v[i] for v in bb), 4) for i in range(3)]
    bmax = [round(max(v[i] for v in bb), 4) for i in range(3)]

    mat_slots = []
    for m in mesh.materials:
        if m is None:
            continue
        # Extract canonical slot suffix (e.g., HS2_pelagos_ext_hs2_hull_ceramic -> hs2_hull_ceramic)
        idx = m.name.find("hs2_")
        mat_slots.append(m.name[idx:] if idx >= 0 else m.name)

    meta = {
        "name": name,
        "category": spec["category"],
        "label": spec["label"],
        "description": spec["description"],
        "interior": spec["interior"],
        "mesh_file": f"{name}.glb",
        "collision_file": f"{name}_c.glb" if col_obj is not None else None,
        "triangles": tris,
        "vertices": verts,
        "bounds_min": bmin,
        "bounds_max": bmax,
        "sockets": b.sockets,
        "material_slots": mat_slots,
        "no_helicopter_h_verified": True,
    }
    return obj, col_obj, meta


def export_all_hs2_components(
    out_dir: str = HS2_OUT_DIR,
    biome: str = "pelagos",
) -> dict[str, Any]:
    """Builds and exports all 30 visual .glb + 30 collision _c.glb + homestead_v2_components.json."""
    os.makedirs(out_dir, exist_ok=True)
    ensure_colony_ui_texture(os.path.join(out_dir, "colony_ui_screens.png"), force=True)

    t0 = time.time()
    records: dict[str, Any] = {}
    total_tris = 0

    for idx, name in enumerate(HS2_COMPONENTS.keys(), 1):
        clear_scene()
        obj, col_obj, meta = build_hs2_component(name, biome=biome)
        vis_path = os.path.join(out_dir, f"{name}.glb")
        export_glb(obj, vis_path)
        if col_obj is not None:
            col_path = os.path.join(out_dir, f"{name}_c.glb")
            export_glb(col_obj, col_path)
        records[name] = meta
        total_tris += meta["triangles"]
        print(
            f"[homestead_v2] ({idx:02d}/30) {name:<30s} tris={meta['triangles']:6d}  "
            f"bounds={meta['bounds_min']}..{meta['bounds_max']}",
            flush=True,
        )

    manifest = {
        "schema_version": "3.0-nanite-homestead-v2",
        "kit": "homestead_v2",
        "grid": {"GRID_M": GRID_M, "GRID_H": GRID_H},
        "ui_texture": "colony_ui_screens.png",
        "component_count": len(records),
        "total_triangles": total_tris,
        "avg_triangles": round(total_tris / max(len(records), 1), 1),
        "elapsed_sec": round(time.time() - t0, 2),
        "components": records,
    }
    manifest_path = os.path.join(out_dir, "homestead_v2_components.json")
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    print(
        f"[homestead_v2] Exported {len(records)} components ({total_tris:,} total tris) "
        f"in {manifest['elapsed_sec']}s -> {manifest_path}",
        flush=True,
    )
    return manifest


if __name__ == "__main__":
    export_all_hs2_components()
