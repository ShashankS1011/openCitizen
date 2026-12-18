#!/usr/bin/env python3
"""Builds the "Vanguard" (VGD-01) 65m Multi-Deck Angular Stealth Corvette &
"Pathfinder" (VGD-09) Deep-Space Science & Exploration Corvette.

Third SpaceGame ship manufacturer architecture (RSI Perseus / Carrack / Mass Effect
Normandy high-concept stealth-aerospace design language — razor-sharp compound-angled
faceted wedge hull, low-slung stealth dorsal spine, recessed side thruster intakes,
elevated aft command bridge overlooking a 35m bow prow, ZERO boxy barge proportions).

Master Dimensions (Forward = +Y, Starboard = +X, Up = +Z, Ground = 0.0 m):
  - Length : 65.0 m  (Y = -26.0 m stern thrusters to +39.0 m split dagger prow)
  - Width  : 32.0 m  (X = -16.0 m to +16.0 m swept faceted stealth wings)
  - Height : 14.0 m  (Z =   0.0 m landing gear feet to +14.0 m dorsal sensor fin)
  - Target : 220k - 300k tris (BEVEL + WEIGHTED_NORMAL crisp stealth faceting)

100% Navigable Watertight TWO-DECK Interiors (>= 0.50 m solid exterior armor walls):
  Deck 2 (Upper Command Deck — Floor Z = +5.20 m / Bridge Z = +5.80 m):
    1. Elevated Armored Command Bridge (Y = -1.8..+8.2 m, 10.0m L x 7.5m W x 3.2m H)
       — Wraparound faceted armored canopy framing 31–37 m of bow prow & dorsal turret
       — Elevated Captain's chair on central dais, flanking Helm & Tactical stations
       — 6 crisp UV-mapped MFD monitors (2048x1024 PIL military tactical/orbital UI)
       — Matte dark fabric ergonomic chairs (ZERO diamond plate!), recessed cove lights
    2. Aft Tactical CIC / War Room (Y = -9.8..-1.8 m, 8.0m L x 7.5m W x 3.2m H)
       — Connected straight aft of Bridge via open octagonal armored bulkhead doorway
       — Glowing 3D holographic orbital star-system table, flanking tactical wall displays
       — Dark anodized brushed-titanium seam-covering bulkhead ribs & recessed armor bays
  Deck 1 (Lower Hangar & Engineering Deck — Floor Z = +1.60 m, 3.60 m stair rise):
    3. Two-Deck Main Engineering, Fusion Core & Stairwell Atrium (Y = -16.8..-9.8 m
       double-height 6.8 m hall + Deck 1 forward EVA Armory Y = -9.8..-3.5 m)
       — Two-storey glowing cobalt-cyan magnetic-confinement fusion core visible from BOTH
         decks through upper glass balcony railings
       — Wide 18-step interior staircase descending 3.60 m from Deck 2 CIC to Deck 1
       — Glass personnel lift shaft, heavy curved Bezier coolant pipes, consoles & EVA bay
    4. Stern Vehicle & Rover Cargo Hangar Bay (Y = -25.8..-16.8 m, 9.0m L x 8.2m W x 3.55m H)
       — Wide lowered hydraulic stern boarding ramp opening between the 4 massive thrusters
       — Detailed parked 6-wheel sci-fi reconnaissance rover, strapped supply crates & hoist

Modular Variant (`--variant explorer` — PATHFINDER // VGD-09):
  - Swaps dorsal twin-railgun capital turret for a rotating long-range quantum sensor /
    deep-space telescope observatory dome + dual articulated magnetometer booms
  - Swaps ventral point-defense turret for an articulated ventral survey probe bay
  - Swaps flank VLS missile hatches for cryogenic sample storage & deep-space comms array
  - Applies crisp Satin Expedition White / Deep Cobalt Blue / Expedition Amber livery

Usage (exclusively on AWS 96-core worker):
  python3 Tools/cloud_blender.py blender Tools/blender/make_vanguard_corvette.py \
      --sync-out SourceAssets/generated/ship_vanguard \
      -- --out-dir SourceAssets/generated/ship_vanguard --variant both
"""

from __future__ import annotations

import argparse
import json
import math
import os
import subprocess
import sys
import time
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from loc_kit.pbr_materials import (  # noqa: E402
    _load_image_cached,
    get_emissive_material,
    get_glass_material,
    get_layered_material,
)


# ---------------------------------------------------------------------------
# 1. Crisp 2K PIL Texture Generator (Bridge/CIC MFD Atlas + Hull Stencils)
# ---------------------------------------------------------------------------

_PIL_GEN_SCRIPT = r'''
import math
import os
import sys
from PIL import Image, ImageDraw, ImageFont

out_dir = sys.argv[1]
os.makedirs(out_dir, exist_ok=True)

def _load_ttf(size):
    for p in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
    ):
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return None

FONT_5X7 = {
    "A": ["01110","10001","10001","11111","10001","10001","10001"],
    "B": ["11110","10001","10001","11110","10001","10001","11110"],
    "C": ["01111","10000","10000","10000","10000","10000","01111"],
    "D": ["11110","10001","10001","10001","10001","10001","11110"],
    "E": ["11111","10000","10000","11110","10000","10000","11111"],
    "F": ["11111","10000","10000","11110","10000","10000","10000"],
    "G": ["01111","10000","10000","10111","10001","10001","01111"],
    "H": ["10001","10001","10001","11111","10001","10001","10001"],
    "I": ["11111","00100","00100","00100","00100","00100","11111"],
    "J": ["00111","00010","00010","00010","10010","10010","01100"],
    "K": ["10001","10010","10100","11000","10100","10010","10001"],
    "L": ["10000","10000","10000","10000","10000","10000","11111"],
    "M": ["10001","11011","10101","10101","10001","10001","10001"],
    "N": ["10001","11001","10101","10011","10001","10001","10001"],
    "O": ["01110","10001","10001","10001","10001","10001","01110"],
    "P": ["11110","10001","10001","11110","10000","10000","00000"],
    "Q": ["01110","10001","10001","10001","10101","10010","01101"],
    "R": ["11110","10001","10001","11110","10100","10010","10001"],
    "S": ["01111","10000","10000","01110","00001","00001","11110"],
    "T": ["11111","00100","00100","00100","00100","00100","00100"],
    "U": ["10001","10001","10001","10001","10001","10001","01110"],
    "V": ["10001","10001","10001","10001","10001","01010","00100"],
    "W": ["10001","10001","10001","10101","10101","11011","10001"],
    "X": ["10001","10001","01010","00100","01010","10001","10001"],
    "Y": ["10001","10001","01010","00100","00100","00100","00100"],
    "Z": ["11111","00001","00010","00100","01000","10000","11111"],
    "0": ["01110","10011","10101","10101","11001","10001","01110"],
    "1": ["00100","01100","00100","00100","00100","00100","01110"],
    "2": ["01110","10001","00001","00110","01000","10000","11111"],
    "3": ["11110","00001","00001","01110","00001","00001","11110"],
    "4": ["00010","00110","01010","10010","11111","00010","00010"],
    "5": ["11111","10000","11110","00001","00001","10001","01110"],
    "6": ["01110","10000","11110","10001","10001","10001","01110"],
    "7": ["11111","00001","00010","00100","01000","01000","01000"],
    "8": ["01110","10001","10001","01110","10001","10001","01110"],
    "9": ["01110","10001","10001","01111","00001","00001","01110"],
    "-": ["00000","00000","00000","11111","00000","00000","00000"],
    "/": ["00001","00010","00010","00100","01000","01000","10000"],
    ":": ["00000","00100","00100","00000","00100","00100","00000"],
    ".": ["00000","00000","00000","00000","00000","00100","00100"],
    "%": ["11001","11010","00100","00100","01011","10011","00000"],
    "+": ["00000","00100","00100","11111","00100","00100","00000"],
    " ": ["00000","00000","00000","00000","00000","00000","00000"],
}

def draw_text(dr, x, y, text, scale=3, color=(64, 218, 255), bold=True):
    cx = x
    for ch in text.upper():
        g = FONT_5X7.get(ch, FONT_5X7[" "])
        for r, row in enumerate(g):
            for c, bit in enumerate(row):
                if bit == "1":
                    px = cx + c * scale
                    py = y + r * scale
                    pad = 1 if (bold and scale >= 4) else 0
                    dr.rectangle([px, py, px + scale - 1 + pad, py + scale - 1 + pad], fill=color)
        cx += 6 * scale

# ===========================================================================
# A. 2048x1024 VANGUARD BRIDGE & CIC MILITARY TACTICAL / ORBITAL MFD ATLAS
#    4 ultra-crisp 1024x512 dark military screens (ZERO blank white boxes!)
#      Top-Left     (U 0..0.5, V 0.5..1.0): ORBITAL TACTICAL RADAR & VECTOR PLOT
#      Top-Right    (U 0.5..1, V 0.5..1.0): RAILGUN FIRE CONTROL & SHIELD MATRIX
#      Bottom-Left  (U 0..0.5, V 0.0..0.5): FUSION CORE & QUAD THRUSTER TELEMETRY
#      Bottom-Right (U 0.5..1, V 0.0..0.5): STEALTH EMCON / ARTIFICIAL HORIZON NAV
# ===========================================================================
W, H = 2048, 1024
im = Image.new("RGB", (W, H), (5, 11, 18))
dr = ImageDraw.Draw(im)

BG = (6, 13, 21)
GRID = (14, 34, 52)
CYAN = (46, 206, 255)
CYAN_DIM = (20, 96, 132)
AMBER = (255, 152, 34)
AMBER_DIM = (138, 76, 18)
RED = (242, 62, 54)
GREEN = (62, 224, 132)
ICE = (196, 232, 248)

def panel_base(ox, oy, pw, ph, title, sub, accent=CYAN):
    dr.rectangle([ox, oy, ox + pw - 1, oy + ph - 1], fill=BG)
    for gx in range(ox + 32, ox + pw, 48):
        dr.line([(gx, oy + 58), (gx, oy + ph - 16)], fill=GRID, width=1)
    for gy in range(oy + 64, oy + ph, 48):
        dr.line([(ox + 16, gy), (ox + pw - 16, gy)], fill=GRID, width=1)
    for sy in range(oy, oy + ph, 6):
        dr.line([(ox, sy), (ox + pw, sy)], fill=(4, 9, 15), width=1)
    # Header bar
    dr.rectangle([ox + 8, oy + 8, ox + pw - 9, oy + 54], fill=(10, 24, 38), outline=accent, width=2)
    dr.rectangle([ox + 14, oy + 14, ox + 26, oy + 48], fill=accent)
    draw_text(dr, ox + 36, oy + 20, title, scale=3, color=accent)
    draw_text(dr, ox + pw - 230, oy + 24, sub, scale=2, color=ICE, bold=False)
    dr.rectangle([ox + 8, oy + 8, ox + pw - 9, oy + ph - 9], outline=CYAN_DIM, width=3)

# --- PANEL 1: TOP-LEFT (Orbital Tactical Radar & Fleet Vector Plot) ---
panel_base(0, 0, 1024, 512, "ORBITAL TACTICAL // VGD-01", "SEC-09 LIVE", CYAN)
cx, cy = 310, 290
for rad in (48, 96, 148, 198):
    dr.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], outline=CYAN_DIM, width=2)
for ang_deg in range(0, 360, 30):
    a = math.radians(ang_deg)
    dr.line([(cx, cy), (cx + int(math.cos(a) * 198), cy + int(math.sin(a) * 198))], fill=GRID, width=1)
# Swept orbital ellipse & contact blips
dr.ellipse([cx - 175, cy - 82, cx + 175, cy + 82], outline=CYAN, width=2)
dr.ellipse([cx - 18, cy - 18, cx + 18, cy + 18], fill=(24, 90, 130), outline=CYAN, width=2)
# Sweep wedge
dr.polygon([(cx, cy), (cx + 150, cy - 125), (cx + 190, cy - 55)], fill=(14, 58, 86))
contacts = [
    (cx + 112, cy - 68, RED, "HOSTILE-A 14.2KM"),
    (cx - 126, cy - 42, AMBER, "ESCORT-02 8.4KM"),
    (cx + 64, cy + 110, GREEN, "WYVERN-04 3.1KM"),
    (cx - 72, cy + 88, CYAN, "BEACON-09 21.0KM"),
]
for bx, by, col, lbl in contacts:
    dr.rectangle([bx - 7, by - 7, bx + 7, by + 7], outline=col, width=2)
    dr.line([(bx - 13, by), (bx + 13, by)], fill=col, width=1)
    dr.line([(bx, by - 13), (bx, by + 13)], fill=col, width=1)
    dr.line([(bx + 9, by - 9), (bx + 26, by - 18)], fill=col, width=1)
    draw_text(dr, bx + 28, by - 24, lbl[:9], scale=2, color=col, bold=False)
# Right contact telemetry table
dr.rectangle([555, 76, 998, 488], fill=(8, 18, 28), outline=CYAN_DIM, width=2)
draw_text(dr, 575, 92, "LONG-RANGE SENSORS", scale=3, color=AMBER)
rows = [
    ("THREAT INDEX", "ELEVATED", RED),
    ("ACTIVE TRACKS", "04 LOCKED", CYAN),
    ("ORBITAL ALT", "412.6 KM", ICE),
    ("INCLINATION", "28.4 DEG", ICE),
    ("QUANTUM LINK", "NOMINAL", GREEN),
    ("IFF TRANSPOND", "VGD-01 MIL", CYAN),
    ("STEALTH MODE", "PASSIVE LO", AMBER),
]
for idx, (k, v, vc) in enumerate(rows):
    ry = 142 + idx * 46
    dr.line([(570, ry + 34), (982, ry + 34)], fill=GRID, width=1)
    draw_text(dr, 574, ry + 6, k, scale=2, color=ICE, bold=False)
    draw_text(dr, 780, ry + 6, v, scale=2, color=vc, bold=True)

# --- PANEL 2: TOP-RIGHT (Dorsal Railgun Fire Control & Hull Armor Matrix) ---
ox = 1024
panel_base(ox, 0, 1024, 512, "WEAPONS // TWIN RAILGUN", "ARMED READY", AMBER)
# Stylized top-down Vanguard stealth wedge wireframe hull schematic!
sx, sy = ox + 270, 290
hull_pts = [
    (sx, sy - 185), (sx + 48, sy - 60), (sx + 132, sy + 50),
    (sx + 115, sy + 145), (sx + 56, sy + 158), (sx + 40, sy + 132),
    (sx - 40, sy + 132), (sx - 56, sy + 158), (sx - 115, sy + 145),
    (sx - 132, sy + 50), (sx - 48, sy - 60),
]
dr.polygon(hull_pts, fill=(14, 34, 48), outline=CYAN, width=3)
# Shield ellipses
dr.ellipse([sx - 156, sy - 204, sx + 156, sy + 184], outline=(42, 168, 224), width=2)
# Highlight dorsal turret & ventral turret & 4 thrusters
dr.ellipse([sx - 24, sy - 92, sx + 24, sy - 44], fill=AMBER_DIM, outline=AMBER, width=3)
dr.line([(sx - 8, sy - 80), (sx - 8, sy - 152)], fill=AMBER, width=4)
dr.line([(sx + 8, sy - 80), (sx + 8, sy - 152)], fill=AMBER, width=4)
for tx in (-78, -42, 42, 78):
    dr.rectangle([sx + tx - 10, sy + 136, sx + tx + 10, sy + 156], fill=CYAN)
# Weapon bars right side
dr.rectangle([ox + 485, 76, ox + 998, 488], fill=(8, 18, 28), outline=AMBER_DIM, width=2)
draw_text(dr, ox + 506, 92, "ORDNANCE & CAPACITORS", scale=3, color=AMBER)
bars = [
    ("DORSAL RAIL-A", 0.96, CYAN, "96% CHG"),
    ("DORSAL RAIL-B", 0.94, CYAN, "94% CHG"),
    ("VENTRAL PD-01", 1.00, GREEN, "ONLINE"),
    ("VLS SALVO POD", 0.88, AMBER, "14 / 16"),
    ("FWD SHIELD",    0.92, CYAN, "92% CAP"),
    ("AFT SHIELD",    0.85, CYAN, "85% CAP"),
    ("THERMAL SINK",  0.34, GREEN, "34% NOM"),
]
for idx, (lbl, frac, col, val) in enumerate(bars):
    by = 144 + idx * 46
    draw_text(dr, ox + 506, by, lbl, scale=2, color=ICE, bold=False)
    bx0, bx1 = ox + 710, ox + 876
    dr.rectangle([bx0, by - 2, bx1, by + 18], fill=(12, 22, 32), outline=CYAN_DIM, width=1)
    dr.rectangle([bx0 + 2, by, bx0 + 2 + int((bx1 - bx0 - 4) * frac), by + 16], fill=col)
    draw_text(dr, ox + 888, by, val, scale=2, color=col, bold=False)

# --- PANEL 3: BOTTOM-LEFT (Fusion Core & Quad Thruster Telemetry) ---
oy = 512
panel_base(0, oy, 1024, 512, "FUSION CORE // MAGNETIC", "OUTPUT 4.8GW", CYAN)
# Circular confinement gauge
gx, gy = 225, oy + 286
dr.ellipse([gx - 154, gy - 154, gx + 154, gy + 154], outline=CYAN_DIM, width=4)
dr.arc([gx - 134, gy - 134, gx + 134, gy + 134], 130, 395, fill=CYAN, width=14)
dr.arc([gx - 102, gy - 102, gx + 102, gy + 102], 145, 340, fill=AMBER, width=9)
dr.ellipse([gx - 62, gy - 62, gx + 62, gy + 62], fill=(10, 32, 48), outline=CYAN, width=2)
draw_text(dr, gx - 42, gy - 20, "98.4%", scale=3, color=CYAN)
draw_text(dr, gx - 46, gy + 14, "STABLE", scale=2, color=GREEN)
# Sine wave plasma containment monitor
dr.rectangle([420, oy + 76, 996, oy + 258], fill=(7, 16, 26), outline=CYAN_DIM, width=2)
draw_text(dr, 438, oy + 88, "MAGNETIC FIELD HARMONICS", scale=2, color=CYAN)
pts1, pts2 = [], []
for x in range(436, 982, 6):
    t = (x - 436) / 42.0
    y1 = oy + 178 + int(math.sin(t) * 44 * math.cos(t * 0.23))
    y2 = oy + 178 + int(math.cos(t * 1.45) * 28)
    pts1.append((x, y1))
    pts2.append((x, y2))
dr.line(pts1, fill=CYAN, width=3)
dr.line(pts2, fill=AMBER, width=2)
# 4 Quad Thruster output bars
dr.rectangle([420, oy + 276, 996, oy + 488], fill=(7, 16, 26), outline=CYAN_DIM, width=2)
draw_text(dr, 438, oy + 288, "QUAD VECTOR THRUSTERS", scale=2, color=AMBER)
for idx, (tn, pct, col) in enumerate([
    ("ENG-1 PORT OUT", 0.84, CYAN),
    ("ENG-2 PORT IN",  0.88, CYAN),
    ("ENG-3 STBD IN",  0.88, CYAN),
    ("ENG-4 STBD OUT", 0.85, CYAN),
]):
    ty = oy + 324 + idx * 38
    draw_text(dr, 438, ty + 2, tn, scale=2, color=ICE, bold=False)
    dr.rectangle([668, ty, 892, ty + 20], fill=(12, 24, 36), outline=CYAN_DIM, width=1)
    dr.rectangle([670, ty + 2, 670 + int(220 * pct), ty + 18], fill=col)
    draw_text(dr, 906, ty + 2, f"{int(pct*100)}%", scale=2, color=col)

# --- PANEL 4: BOTTOM-RIGHT (Artificial Horizon & Stealth EMCON Nav) ---
panel_base(1024, oy, 1024, 512, "FLIGHT NAV // ATTITUDE", "AUTO-TRIM ON", GREEN)
hx, hy = 1024 + 340, oy + 286
dr.rectangle([1024 + 36, oy + 76, 1024 + 644, oy + 488], fill=(8, 22, 34), outline=CYAN_DIM, width=2)
# Pitch ladder
dr.line([(1024 + 54, hy), (1024 + 626, hy)], fill=CYAN, width=3)
for dp in (-120, -80, -40, 40, 80, 120):
    w_bar = 140 if abs(dp) == 80 else 90
    dr.line([(hx - w_bar, hy + dp), (hx - 28, hy + dp)], fill=CYAN_DIM, width=2)
    dr.line([(hx + 28, hy + dp), (hx + w_bar, hy + dp)], fill=CYAN_DIM, width=2)
# Center flight path reticle
dr.ellipse([hx - 24, hy - 24, hx + 24, hy + 24], outline=AMBER, width=3)
dr.line([(hx - 54, hy), (hx - 24, hy)], fill=AMBER, width=3)
dr.line([(hx + 24, hy), (hx + 54, hy)], fill=AMBER, width=3)
dr.line([(hx, hy - 44), (hx, hy - 24)], fill=AMBER, width=3)
# Heading tape top
dr.rectangle([1024 + 100, oy + 86, 1024 + 580, oy + 120], fill=(10, 26, 40), outline=CYAN, width=1)
draw_text(dr, 1024 + 132, oy + 96, "270   300   330   000   030   060", scale=2, color=CYAN, bold=False)
# Right column EMCON status
dr.rectangle([1024 + 668, oy + 76, 1024 + 998, oy + 488], fill=(8, 18, 28), outline=CYAN_DIM, width=2)
draw_text(dr, 1024 + 686, oy + 92, "STEALTH EMCON", scale=3, color=GREEN)
for idx, (k, v, c) in enumerate([
    ("IR SIG",   "LOW 18%", GREEN),
    ("EM SIG",   "MIN 12%", GREEN),
    ("RCS",      "0.08 M2", CYAN),
    ("GEAR",     "LOCKED",  AMBER),
    ("RAMP",     "OPEN",    AMBER),
    ("ATMO",     "101 KPA", ICE),
    ("DECK 1/2", "SEALED",  CYAN),
]):
    ny = oy + 144 + idx * 46
    draw_text(dr, 1024 + 686, ny, k, scale=2, color=ICE, bold=False)
    draw_text(dr, 1024 + 840, ny, v, scale=2, color=c, bold=True)

im.save(os.path.join(out_dir, "vanguard_bridge_ui.png"))

# ===========================================================================
# B. 2048x2048 HULL STENCIL & SQUADRON LIVERY ATLAS
#    4 Horizontal Bands (each 2048x512) for crisp UV quad mapping:
#      Band 0 (V 0.75..1.00, y 0..512):    CORVETTE MAIN ("VANGUARD // VGD-01" + burnt orange/white stripe)
#      Band 1 (V 0.50..0.75, y 512..1024): EXPLORER MAIN ("PATHFINDER // VGD-09" + cobalt/amber stripe)
#      Band 2 (V 0.25..0.50, y 1024..1536): Left="01" / Right="09" big wing tactical numerals
#      Band 3 (V 0.00..0.25, y 1536..2048): Left="DANGER THRUST" / Right="AIRLOCK // DECK 1"
# ===========================================================================
SW, SH = 2048, 2048
st = Image.new("RGB", (SW, SH), (28, 34, 42))
sd = ImageDraw.Draw(st)

# Band 0: Corvette Navy-Slate with crisp Burnt-Orange & Off-White squadron bars + VANGUARD // VGD-01
def draw_stencil_text(dr, x, y, text, px_size, fallback_scale, color):
    fnt = _load_ttf(px_size)
    if fnt is not None:
        dr.text((x, y), text, fill=color, font=fnt)
    else:
        draw_text(dr, x, y, text, scale=fallback_scale, color=color, bold=True)

sd.rectangle([0, 0, SW, 512], fill=(22, 31, 44))
sd.rectangle([0, 34, SW, 80], fill=(218, 86, 20))
sd.rectangle([0, 90, SW, 112], fill=(226, 232, 238))
sd.rectangle([0, 408, SW, 430], fill=(226, 232, 238))
sd.rectangle([0, 440, SW, 480], fill=(218, 86, 20))
draw_stencil_text(sd, 92, 146, "VANGUARD // VGD-01", 156, 18, (236, 240, 244))
draw_stencil_text(sd, 98, 326, "DEEP-SPACE ESCORT CORVETTE   //   FLEET UNIT 01", 52, 6, (232, 118, 38))

# Band 1: Explorer Satin-White with Cobalt Blue & Expedition Amber bars + PATHFINDER // VGD-09
sd.rectangle([0, 512, SW, 1024], fill=(224, 228, 232))
sd.rectangle([0, 546, SW, 594], fill=(20, 68, 148))
sd.rectangle([0, 604, SW, 628], fill=(234, 148, 18))
sd.rectangle([0, 916, SW, 940], fill=(234, 148, 18))
sd.rectangle([0, 950, SW, 994], fill=(20, 68, 148))
draw_stencil_text(sd, 78, 658, "PATHFINDER // VGD-09", 148, 16, (18, 32, 54))
draw_stencil_text(sd, 86, 836, "DEEP-SPACE SCIENCE CORVETTE   //   EXPEDITION 09", 50, 6, (20, 68, 148))

# Band 2: Left half "01" (Corvette wing numeral), Right half "09" (Explorer wing numeral)
sd.rectangle([0, 1024, 1024, 1536], fill=(22, 31, 44))
sd.rectangle([48, 1072, 976, 1112], fill=(218, 86, 20))
sd.rectangle([48, 1456, 976, 1492], fill=(226, 232, 238))
draw_stencil_text(sd, 290, 1110, "01", 310, 38, (238, 242, 246))

sd.rectangle([1024, 1024, 2048, 1536], fill=(224, 228, 232))
sd.rectangle([1072, 1072, 2000, 1112], fill=(20, 68, 148))
sd.rectangle([1072, 1456, 2000, 1492], fill=(234, 148, 18))
draw_stencil_text(sd, 1314, 1110, "09", 310, 38, (18, 36, 66))

# Band 3: Left half "DANGER THRUST" with caution chevrons, Right half "AIRLOCK"
sd.rectangle([0, 1536, 1024, 2048], fill=(20, 26, 34))
for i in range(-6, 24):
    x0 = i * 64
    sd.polygon([(x0, 1536), (x0 + 32, 1536), (x0 - 20, 1626), (x0 - 52, 1626)], fill=(226, 106, 20))
    sd.polygon([(x0, 1958), (x0 + 32, 1958), (x0 - 20, 2048), (x0 - 52, 2048)], fill=(226, 106, 20))
sd.rectangle([0, 1626, 1024, 1958], fill=(20, 26, 34))
draw_stencil_text(sd, 76, 1678, "DANGER THRUST", 98, 11, (242, 118, 26))
draw_stencil_text(sd, 118, 1824, "STAND CLEAR // FUSION EXHAUST", 46, 6, (226, 232, 238))

sd.rectangle([1024, 1536, 2048, 2048], fill=(22, 30, 40))
sd.rectangle([1056, 1568, 2016, 2016], outline=(226, 106, 20), width=12)
draw_stencil_text(sd, 1188, 1646, "AIRLOCK", 156, 17, (236, 240, 244))
draw_stencil_text(sd, 1170, 1844, "DECK 1 // ROVER HANGAR BAY", 48, 6, (232, 118, 38))

st.save(os.path.join(out_dir, "vanguard_stencils.png"))
print("[pil] generated vanguard_bridge_ui.png & vanguard_stencils.png", flush=True)
'''


def ensure_pil_textures(out_dir: Path) -> tuple[Path, Path]:
    ui_path = out_dir / "vanguard_bridge_ui.png"
    st_path = out_dir / "vanguard_stencils.png"
    try:
        import PIL  # noqa: F401
        old_argv = sys.argv
        sys.argv = ["pil_gen", str(out_dir)]
        try:
            exec(_PIL_GEN_SCRIPT, {})
        finally:
            sys.argv = old_argv
    except ImportError:
        proc = subprocess.run(
            ["python3", "-c", _PIL_GEN_SCRIPT, str(out_dir)],
            capture_output=True,
            text=True,
            check=True,
        )
        if proc.stdout.strip():
            print(proc.stdout.strip(), flush=True)
    assert ui_path.exists() and st_path.exists(), "Failed to generate PIL textures!"
    return ui_path, st_path


# ---------------------------------------------------------------------------
# 2. Satin-Matte Realistic PBR Materials (Zero Clearcoat, Zero Diamond-Plate Bleed!)
# ---------------------------------------------------------------------------

def _make_mfd_material(name: str, ui_path: Path):
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (560, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (240, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-440, 0)
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.location = (-160, 0)
    tex.image = _load_image_cached(ui_path, colorspace="sRGB", pack=True)
    nt.links.new(tc.outputs["UV"], tex.inputs["Vector"])

    bsdf.inputs["Base Color"].default_value = (0.015, 0.025, 0.035, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.22
    bsdf.inputs["Metallic"].default_value = 0.05
    if bsdf.inputs.get("Coat Weight"):
        bsdf.inputs["Coat Weight"].default_value = 0.0
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 2.4
    return mat


def _make_stencil_material(name: str, stencil_path: Path, wear: float = 0.30):
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (640, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (320, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-560, 120)
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.location = (-260, 160)
    tex.image = _load_image_cached(stencil_path, colorspace="sRGB", pack=True)
    nt.links.new(tc.outputs["UV"], tex.inputs["Vector"])

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    geom.location = (-560, -140)
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-300, -140)
    noise.inputs["Scale"].default_value = 4.5
    noise.inputs["Detail"].default_value = 5.0
    noise.inputs["Roughness"].default_value = 0.65
    nt.links.new(geom.outputs["Position"], noise.inputs["Vector"])

    mix_c = nt.nodes.new("ShaderNodeMix")
    mix_c.data_type = "RGBA"
    mix_c.blend_type = "MULTIPLY"
    mix_c.location = (40, 140)
    mix_c.inputs[0].default_value = 0.22 * wear
    nt.links.new(tex.outputs["Color"], mix_c.inputs[6])
    mix_c.inputs[7].default_value = (0.72, 0.74, 0.78, 1.0)
    nt.links.new(mix_c.outputs[2], bsdf.inputs["Base Color"])

    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.location = (40, -80)
    mr.inputs["From Min"].default_value = 0.2
    mr.inputs["From Max"].default_value = 0.8
    mr.inputs["To Min"].default_value = 0.50
    mr.inputs["To Max"].default_value = 0.64
    nt.links.new(noise.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])

    bsdf.inputs["Metallic"].default_value = 0.16
    if bsdf.inputs.get("Specular IOR Level"):
        bsdf.inputs["Specular IOR Level"].default_value = 0.40
    if bsdf.inputs.get("Coat Weight"):
        bsdf.inputs["Coat Weight"].default_value = 0.0

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (60, -260)
    bump.inputs["Strength"].default_value = 0.12
    bump.inputs["Distance"].default_value = 0.006
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _make_holo_material(name: str, color=(0.14, 0.84, 1.0), strength: float = 5.5, alpha: float = 0.55):
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix = nt.nodes.new("ShaderNodeMixShader")
    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (color[0], color[1], color[2], 1.0)
    em.inputs["Strength"].default_value = strength
    mix.inputs["Fac"].default_value = alpha
    nt.links.new(trans.outputs["BSDF"], mix.inputs[1])
    nt.links.new(em.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return mat


def _make_stealth_composite_material(
    name: str,
    base_rgb: tuple[float, float, float],
    *,
    metallic: float = 0.24,
    rough_lo: float = 0.50,
    rough_hi: float = 0.64,
    wear: float = 0.28,
    bump_strength: float = 0.14,
):
    """Crisp Satin-Matte Aerospace Stealth Composite Armor Shader (roughness 0.50-0.64,
    ZERO clearcoat, ZERO vertical rust drip streaks, ZERO diamond-plate!).
    Combines clean aerospace albedo with real Cycles AO cavity grime, subtle edge wear,
    multi-scale micro-grain breakup, and crisp panel normal detail.
    """
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.diffuse_color = (base_rgb[0], base_rgb[1], base_rgb[2], 1.0)
    mat.metallic = metallic
    mat.roughness = 0.5 * (rough_lo + rough_hi)

    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (960, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (640, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    geom.location = (-780, -120)

    # Multi-scale isotropic aerospace composite grain (ZERO directional vertical streaks!)
    n_macro = nt.nodes.new("ShaderNodeTexNoise")
    n_macro.location = (-460, 260)
    n_macro.inputs["Scale"].default_value = 0.28
    n_macro.inputs["Detail"].default_value = 5.0
    n_macro.inputs["Roughness"].default_value = 0.58
    nt.links.new(geom.outputs["Position"], n_macro.inputs["Vector"])

    n_micro = nt.nodes.new("ShaderNodeTexNoise")
    n_micro.location = (-460, -140)
    n_micro.inputs["Scale"].default_value = 9.5
    n_micro.inputs["Detail"].default_value = 6.0
    n_micro.inputs["Roughness"].default_value = 0.65
    nt.links.new(geom.outputs["Position"], n_micro.inputs["Vector"])

    # Macro subtle tonal panel weathering (keeps navy-slate / satin-white super crisp!)
    m_var = nt.nodes.new("ShaderNodeMix")
    m_var.data_type = "RGBA"
    m_var.location = (-160, 280)
    m_var.inputs[0].default_value = 0.24 * wear
    m_var.inputs[6].default_value = (base_rgb[0], base_rgb[1], base_rgb[2], 1.0)
    m_var.inputs[7].default_value = (base_rgb[0] * 0.78, base_rgb[1] * 0.80, base_rgb[2] * 0.84, 1.0)
    nt.links.new(n_macro.outputs["Fac"], m_var.inputs[0])

    # Cycles Ambient Occlusion panel seam / cavity grime darkening!
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (-180, 460)
    ao.samples = 8
    ao.inputs["Distance"].default_value = 0.65
    nt.links.new(m_var.outputs[2], ao.inputs["Color"])

    m_ao = nt.nodes.new("ShaderNodeMix")
    m_ao.data_type = "RGBA"
    m_ao.blend_type = "MULTIPLY"
    m_ao.location = (120, 320)
    m_ao.inputs[0].default_value = 0.42
    nt.links.new(m_var.outputs[2], m_ao.inputs[6])
    nt.links.new(ao.outputs["AO"], m_ao.inputs[7])

    # Subtle metallic chamfer edge highlight via Pointiness
    mr_pt = nt.nodes.new("ShaderNodeMapRange")
    mr_pt.location = (-140, 80)
    mr_pt.inputs["From Min"].default_value = 0.515
    mr_pt.inputs["From Max"].default_value = 0.575
    mr_pt.inputs["To Min"].default_value = 0.0
    mr_pt.inputs["To Max"].default_value = 0.26 * wear
    mr_pt.clamp = True
    nt.links.new(geom.outputs["Pointiness"], mr_pt.inputs["Value"])

    m_edge = nt.nodes.new("ShaderNodeMix")
    m_edge.data_type = "RGBA"
    m_edge.location = (360, 240)
    nt.links.new(mr_pt.outputs["Result"], m_edge.inputs[0])
    nt.links.new(m_ao.outputs[2], m_edge.inputs[6])
    m_edge.inputs[7].default_value = (
        min(1.0, base_rgb[0] * 1.45 + 0.14),
        min(1.0, base_rgb[1] * 1.45 + 0.16),
        min(1.0, base_rgb[2] * 1.45 + 0.19),
        1.0,
    )
    nt.links.new(m_edge.outputs[2], bsdf.inputs["Base Color"])

    # Strictly satin-matte roughness (0.50-0.64), ZERO glossy plastic clearcoat!
    mr_r = nt.nodes.new("ShaderNodeMapRange")
    mr_r.location = (200, -80)
    mr_r.inputs["From Min"].default_value = 0.25
    mr_r.inputs["From Max"].default_value = 0.78
    mr_r.inputs["To Min"].default_value = rough_lo
    mr_r.inputs["To Max"].default_value = rough_hi
    mr_r.clamp = True
    nt.links.new(n_macro.outputs["Fac"], mr_r.inputs["Value"])
    nt.links.new(mr_r.outputs["Result"], bsdf.inputs["Roughness"])

    bsdf.inputs["Metallic"].default_value = metallic
    if bsdf.inputs.get("Specular IOR Level"):
        bsdf.inputs["Specular IOR Level"].default_value = 0.42
    if bsdf.inputs.get("Coat Weight"):
        bsdf.inputs["Coat Weight"].default_value = 0.0

    # Fine micro-grain bump (isotropic aerospace composite texture)
    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (340, -280)
    bump.inputs["Strength"].default_value = bump_strength
    bump.inputs["Distance"].default_value = 0.005
    nt.links.new(n_micro.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def build_materials(variant: str, ui_path: Path, stencil_path: Path) -> dict[str, bpy.types.Material]:
    """Builds satin-matte realistic PBR materials (roughness 0.48-0.65, ZERO clearcoat, ZERO streaks!)."""
    is_exp = (variant == "explorer")

    # Primary & Secondary Hull Armor Palettes:
    #   Corvette (VGD-01): Tactical Navy-Slate + Gunmetal-Grey + Burnt-Orange & Crisp White stripes
    #   Explorer (VGD-09): Crisp Satin Expedition White + Deep Cobalt Blue + Expedition Amber-Gold
    pri_rgb = (0.64, 0.67, 0.71) if is_exp else (0.058, 0.086, 0.132)
    sec_rgb = (0.042, 0.155, 0.390) if is_exp else (0.115, 0.132, 0.156)
    acc_rgb = (0.86, 0.46, 0.020) if is_exp else (0.82, 0.21, 0.022)
    str_rgb = (0.075, 0.195, 0.440) if is_exp else (0.72, 0.75, 0.78)
    wear_ext = 0.24 if is_exp else 0.34

    mats: dict[str, bpy.types.Material] = {
        # Primary Hull Armor — crisp satin-matte aerospace stealth composite (roughness 0.50-0.62)
        "hull_primary": _make_stealth_composite_material(
            f"vgd_hull_primary_{variant}", pri_rgb,
            metallic=0.14 if is_exp else 0.26, rough_lo=0.50, rough_hi=0.62, wear=wear_ext, bump_strength=0.12,
        ),
        # Secondary Armor Chines & Superstructure
        "hull_secondary": _make_stealth_composite_material(
            f"vgd_hull_secondary_{variant}", sec_rgb,
            metallic=0.26, rough_lo=0.49, rough_hi=0.61, wear=wear_ext, bump_strength=0.14,
        ),
        # Tactical Squadron Stripe Accent (Burnt-Orange on Corvette, Expedition Amber on Explorer)
        "hull_accent": _make_stealth_composite_material(
            f"vgd_hull_accent_{variant}", acc_rgb,
            metallic=0.10, rough_lo=0.52, rough_hi=0.63, wear=0.20, bump_strength=0.10,
        ),
        # Crisp Secondary Stripe (Off-White on Corvette, Cobalt on Explorer)
        "hull_stripe": _make_stealth_composite_material(
            f"vgd_hull_stripe_{variant}", str_rgb,
            metallic=0.12, rough_lo=0.52, rough_hi=0.63, wear=0.20, bump_strength=0.10,
        ),
        # Dark Mechanical Substructure, Panel Trenches, Intake Interiors, Turret Barrels
        "hull_dark": _make_stealth_composite_material(
            f"vgd_hull_dark_{variant}", (0.042, 0.048, 0.058),
            metallic=0.64, rough_lo=0.46, rough_hi=0.58, wear=0.32, bump_strength=0.16,
        ),
        # Anodized Brushed Titanium (landing gear pistons, intake louvers, rails)
        "titanium": get_layered_material(
            f"vgd_titanium_{variant}",
            "brushed_titanium",
            tint=(0.64, 0.70, 0.78),
            climate="none",
            climate_amount=0.0,
            wealth=0.86,
            wear=0.20,
            uv_scale=1.60,
            rough_bias=0.10,
            bump_strength=0.35,
        ),
        # Sleek Dark Anodized Brushed Titanium for Interior Bulkhead Seam-Covering Ribs
        "int_rib_dark": _make_stealth_composite_material(
            f"vgd_int_rib_{variant}", (0.088, 0.104, 0.126),
            metallic=0.58, rough_lo=0.44, rough_hi=0.54, wear=0.22, bump_strength=0.10,
        ),
        # Heat-Blued Outer Thruster Vectoring Collars
        "exhaust_blue": get_layered_material(
            f"vgd_exhaust_blue_{variant}",
            "brushed_titanium",
            tint=(0.16, 0.28, 0.68),
            climate="volcanic",
            climate_amount=0.10,
            wealth=0.74,
            wear=0.38,
            uv_scale=1.40,
            rough_bias=0.04,
            bump_strength=0.45,
        ),
        # Coolant & Hydraulic Pipes (copper-bronze + cyan coolant)
        "pipe_copper": _make_stealth_composite_material(
            f"vgd_pipe_copper_{variant}", (0.64, 0.34, 0.12),
            metallic=0.78, rough_lo=0.38, rough_hi=0.48, wear=0.20, bump_strength=0.10,
        ),
        "pipe_cyan": _make_stealth_composite_material(
            f"vgd_pipe_cyan_{variant}", (0.06, 0.26, 0.38),
            metallic=0.32, rough_lo=0.48, rough_hi=0.58, wear=0.18, bump_strength=0.10,
        ),
        # Interior Recessed Armor Wall Bays (smooth satin-matte, ZERO diamond-plate!)
        "int_wall": _make_stealth_composite_material(
            f"vgd_int_wall_{variant}", (0.115, 0.138, 0.168),
            metallic=0.18, rough_lo=0.54, rough_hi=0.64, wear=0.18, bump_strength=0.10,
        ),
        # Interior Light Architectural Panels (Bridge / CIC upper acoustic panels)
        "int_panel_light": get_layered_material(
            f"vgd_int_panel_light_{variant}",
            "interior_plaster",
            tint=(0.36, 0.40, 0.45),
            climate="none",
            climate_amount=0.0,
            wealth=0.88,
            wear=0.12,
            uv_scale=0.95,
            rough_bias=0.06,
            metallic_override=0.0,
            bump_strength=0.20,
        ),
        # Smooth Matte Non-Slip Deck Floor (Bridge / CIC / Hangar — ZERO diamond plate!)
        "int_floor": _make_stealth_composite_material(
            f"vgd_int_floor_{variant}", (0.068, 0.080, 0.098),
            metallic=0.16, rough_lo=0.54, rough_hi=0.65, wear=0.24, bump_strength=0.14,
        ),
        # Floor Grate STRICTLY ONLY on Engineering catwalk grates & ramp grip strips!
        "floor_grate": get_layered_material(
            f"vgd_floor_grate_{variant}",
            "rusty_grate",
            tint=(0.14, 0.16, 0.19),
            climate="none",
            climate_amount=0.0,
            wealth=0.74,
            wear=0.32,
            uv_scale=1.55,
            rough_bias=0.06,
            bump_strength=0.80,
        ),
        # Matte Dark Ergonomic Fabric strictly for Bridge & CIC Chairs (ZERO diamond plate!)
        "seat_fabric": get_layered_material(
            f"vgd_seat_fabric_{variant}",
            "canvas_tarp",
            tint=(0.055, 0.064, 0.078),
            climate="none",
            climate_amount=0.0,
            wealth=0.84,
            wear=0.14,
            uv_scale=2.8,
            rough_bias=0.14,
            metallic_override=0.0,
            bump_strength=0.50,
        ),
        # Rover & Gear Rubber Tires (matte charcoal)
        "tire_rubber": get_layered_material(
            f"vgd_tire_rubber_{variant}",
            "canvas_tarp",
            tint=(0.040, 0.044, 0.048),
            climate="none",
            climate_amount=0.0,
            wealth=0.76,
            wear=0.24,
            uv_scale=2.2,
            rough_bias=0.12,
            metallic_override=0.0,
            bump_strength=0.60,
        ),
        # Rover Body Armor (Tactical Olive / Expedition White)
        "rover_body": _make_stealth_composite_material(
            f"vgd_rover_body_{variant}",
            (0.68, 0.72, 0.75) if is_exp else (0.24, 0.28, 0.22),
            metallic=0.16, rough_lo=0.52, rough_hi=0.62, wear=0.26, bump_strength=0.12,
        ),
        # Supply Crates
        "crate_olive": _make_stealth_composite_material(
            f"vgd_crate_olive_{variant}", (0.14, 0.20, 0.12),
            metallic=0.12, rough_lo=0.54, rough_hi=0.64, wear=0.30, bump_strength=0.12,
        ),
        "crate_amber": _make_stealth_composite_material(
            f"vgd_crate_amber_{variant}", (0.76, 0.40, 0.025),
            metallic=0.10, rough_lo=0.52, rough_hi=0.62, wear=0.25, bump_strength=0.12,
        ),
        # Architectural Clear Armored Glass (flat-shaded, IOR=1.04 -> ZERO fisheye distortion!)
        "canopy_glass": get_glass_material(
            f"vgd_canopy_glass_{variant}",
            tint=(0.86, 0.93, 0.97),
            roughness=0.025,
            ior=1.03,
        ),
        "balcony_glass": get_glass_material(
            f"vgd_balcony_glass_{variant}",
            tint=(0.64, 0.86, 0.98),
            roughness=0.04,
            ior=1.03,
        ),
        "optic_lens": get_glass_material(
            f"vgd_optic_lens_{variant}",
            tint=(0.12, 0.34, 0.68),
            roughness=0.02,
            ior=1.48,
        ),
        # Custom PIL Textures
        "mfd_screen": _make_mfd_material(f"vgd_mfd_screen_{variant}", ui_path),
        "stencil_mat": _make_stencil_material(f"vgd_stencil_{variant}", stencil_path, wear=wear_ext),
        # Hologram Materials (CIC Orbital Star-Table — crisp rich cyan & warm amber!)
        "holo_cyan": _make_holo_material(f"vgd_holo_cyan_{variant}", (0.04, 0.68, 1.0), strength=4.2, alpha=0.58),
        "holo_amber": _make_holo_material(f"vgd_holo_amber_{variant}", (1.0, 0.48, 0.06), strength=5.5, alpha=0.72),
        # Emissive Lighting & Thruster Plasma (rich cobalt-blue thrusters & core!)
        "thruster_cobalt": get_emissive_material(f"vgd_thruster_cobalt_{variant}", (0.04, 0.36, 1.0), strength=24.0),
        "thruster_core_hot": get_emissive_material(f"vgd_thruster_hot_{variant}", (0.28, 0.72, 1.0), strength=32.0),
        "fusion_cyan": get_emissive_material(f"vgd_fusion_cyan_{variant}", (0.06, 0.62, 1.0), strength=9.5),
        "light_warm": get_emissive_material(f"vgd_light_warm_{variant}", (1.0, 0.74, 0.40), strength=5.2),
        "light_cool": get_emissive_material(f"vgd_light_cool_{variant}", (0.58, 0.84, 1.0), strength=5.0),
        "light_amber": get_emissive_material(f"vgd_light_amber_{variant}", (1.0, 0.46, 0.04), strength=9.5),
        "nav_red": get_emissive_material(f"vgd_nav_red_{variant}", (1.0, 0.08, 0.04), strength=16.0),
        "nav_green": get_emissive_material(f"vgd_nav_green_{variant}", (0.10, 1.0, 0.30), strength=16.0),
    }
    return mats


# ---------------------------------------------------------------------------
# 3. High-Poly Hard-Surface Aerospace ShipBuilder (Lofting + Bevel + Pipes)
# ---------------------------------------------------------------------------

class ShipBuilder:
    """High-poly hard-surface stealth-aerospace geometry builder with bevel tiers."""

    def __init__(self, mats: dict[str, bpy.types.Material], root_name: str = "VanguardRoot"):
        self.mats = mats
        self.root = bpy.data.objects.new(root_name, None)
        bpy.context.scene.collection.objects.link(self.root)
        self.buckets: dict[tuple[str, str], bmesh.types.BMesh] = {}
        self.uv_objs: list[bpy.types.Object] = []
        self.pipe_objs: list[bpy.types.Object] = []
        self.collision_bm = bmesh.new()

    def bm(self, mat_key: str, tier: str = "medium") -> bmesh.types.BMesh:
        key = (tier, mat_key)
        if key not in self.buckets:
            self.buckets[key] = bmesh.new()
        return self.buckets[key]

    def box(
        self,
        mat_key: str,
        center: tuple[float, float, float],
        size: tuple[float, float, float],
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        tier: str = "medium",
        mirror_x: bool = False,
        add_collision: bool = False,
    ):
        for sx in ((1.0, -1.0) if mirror_x else (1.0,)):
            c = (center[0] * sx, center[1], center[2])
            r = (rot[0], rot[1] * sx, rot[2] * sx)
            bm = self.bm(mat_key, tier)
            res = bmesh.ops.create_cube(bm, size=1.0)
            m = (
                Matrix.Translation(Vector(c))
                @ Euler(r, "XYZ").to_matrix().to_4x4()
                @ Matrix.Diagonal((size[0], size[1], size[2], 1.0))
            )
            bmesh.ops.transform(bm, matrix=m, verts=res["verts"])
            if add_collision:
                cres = bmesh.ops.create_cube(self.collision_bm, size=1.0)
                bmesh.ops.transform(self.collision_bm, matrix=m, verts=cres["verts"])

    def loft_y(
        self,
        mat_key: str,
        sections: list[tuple[float, list[tuple[float, float]]]],
        *,
        cap_start: bool = True,
        cap_end: bool = True,
        tier: str = "heavy",
        mirror_x: bool = False,
        add_collision: bool = False,
    ):
        """Lofts a crisp compound-faceted stealth hull solid across Y stations.
        Each section is (y_pos, [(x0, z0), (x1, z1), ...]) ordered CCW around +Y.
        """
        for sx in ((1.0, -1.0) if mirror_x else (1.0,)):
            bm = self.bm(mat_key, tier)
            rings = []
            for y, pts in sections:
                ordered = [(px * sx, pz) for (px, pz) in (reversed(pts) if sx < 0 else pts)]
                rings.append([bm.verts.new((px, y, pz)) for (px, pz) in ordered])
            n_pts = len(rings[0])
            created_faces = []
            for s in range(len(rings) - 1):
                r0, r1 = rings[s], rings[s + 1]
                for i in range(n_pts):
                    j = (i + 1) % n_pts
                    created_faces.append(bm.faces.new([r0[i], r0[j], r1[j], r1[i]]))
            if cap_start:
                created_faces.append(bm.faces.new(list(reversed(rings[0]))))
            if cap_end:
                created_faces.append(bm.faces.new(rings[-1]))
            bmesh.ops.recalc_face_normals(bm, faces=created_faces)

            if add_collision:
                cbm = self.collision_bm
                crings = []
                for y, pts in (sections[0], sections[-1]):
                    ordered = [(px * sx, pz) for (px, pz) in (reversed(pts) if sx < 0 else pts)]
                    crings.append([cbm.verts.new((px, y, pz)) for (px, pz) in ordered])
                cfaces = []
                for i in range(n_pts):
                    j = (i + 1) % n_pts
                    cfaces.append(cbm.faces.new([crings[0][i], crings[0][j], crings[1][j], crings[1][i]]))
                cfaces.append(cbm.faces.new(list(reversed(crings[0]))))
                cfaces.append(cbm.faces.new(crings[1]))
                bmesh.ops.recalc_face_normals(cbm, faces=cfaces)

    def loft_x(
        self,
        mat_key: str,
        sections: list[tuple[float, list[tuple[float, float]]]],
        *,
        cap_start: bool = True,
        cap_end: bool = True,
        tier: str = "heavy",
        mirror_x: bool = False,
        add_collision: bool = False,
    ):
        """Lofts a crisp compound-faceted swept wing/sponson across X stations.
        Each section is (x_pos, [(y0, z0), (y1, z1), ...]).
        """
        for sx in ((1.0, -1.0) if mirror_x else (1.0,)):
            bm = self.bm(mat_key, tier)
            rings = []
            for x, pts in sections:
                ordered = list(reversed(pts)) if sx < 0 else pts
                rings.append([bm.verts.new((x * sx, py, pz)) for (py, pz) in ordered])
            n_pts = len(rings[0])
            created_faces = []
            for s in range(len(rings) - 1):
                r0, r1 = rings[s], rings[s + 1]
                for i in range(n_pts):
                    j = (i + 1) % n_pts
                    created_faces.append(bm.faces.new([r0[i], r0[j], r1[j], r1[i]]))
            if cap_start:
                created_faces.append(bm.faces.new(list(reversed(rings[0]))))
            if cap_end:
                created_faces.append(bm.faces.new(rings[-1]))
            bmesh.ops.recalc_face_normals(bm, faces=created_faces)

            if add_collision:
                cbm = self.collision_bm
                crings = []
                for x, pts in (sections[0], sections[-1]):
                    ordered = list(reversed(pts)) if sx < 0 else pts
                    crings.append([cbm.verts.new((x * sx, py, pz)) for (py, pz) in ordered])
                cfaces = []
                for i in range(n_pts):
                    j = (i + 1) % n_pts
                    cfaces.append(cbm.faces.new([crings[0][i], crings[0][j], crings[1][j], crings[1][i]]))
                cfaces.append(cbm.faces.new(list(reversed(crings[0]))))
                cfaces.append(cbm.faces.new(crings[1]))
                bmesh.ops.recalc_face_normals(cbm, faces=cfaces)

    def quad_plate(
        self,
        mat_key: str,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        p2: tuple[float, float, float],
        p3: tuple[float, float, float],
        thickness: float = 0.06,
        tier: str = "raw",
        mirror_x: bool = False,
    ):
        """Creates a solid thin quad plate (ideal for flat armored canopy glass & armor strakes)."""
        for sx in ((1.0, -1.0) if mirror_x else (1.0,)):
            pts = [Vector((p[0] * sx, p[1], p[2])) for p in (p0, p1, p2, p3)]
            if sx < 0:
                pts = list(reversed(pts))
            n = (pts[1] - pts[0]).cross(pts[3] - pts[0]).normalized()
            bm = self.bm(mat_key, tier)
            b = [bm.verts.new(q - n * (thickness * 0.5)) for q in pts]
            f = [bm.verts.new(q + n * (thickness * 0.5)) for q in pts]
            faces = [
                bm.faces.new(f),
                bm.faces.new(list(reversed(b))),
                bm.faces.new([b[0], b[1], f[1], f[0]]),
                bm.faces.new([b[1], b[2], f[2], f[1]]),
                bm.faces.new([b[2], b[3], f[3], f[2]]),
                bm.faces.new([b[3], b[0], f[0], f[3]]),
            ]
            bmesh.ops.recalc_face_normals(bm, faces=faces)

    def cyl(
        self,
        mat_key: str,
        center: tuple[float, float, float],
        r1: float,
        r2: float,
        depth: float,
        segs: int = 24,
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        tier: str = "raw",
        mirror_x: bool = False,
        cap_ends: bool = True,
    ):
        for sx in ((1.0, -1.0) if mirror_x else (1.0,)):
            c = (center[0] * sx, center[1], center[2])
            r = (rot[0], rot[1] * sx, rot[2] * sx)
            bm = self.bm(mat_key, tier)
            res = bmesh.ops.create_cone(
                bm, cap_ends=cap_ends, cap_tris=False, segments=segs,
                radius1=r1, radius2=r2, depth=depth,
            )
            m = Matrix.Translation(Vector(c)) @ Euler(r, "XYZ").to_matrix().to_4x4()
            bmesh.ops.transform(bm, matrix=m, verts=res["verts"])

    def sphere(
        self,
        mat_key: str,
        center: tuple[float, float, float],
        radius: float,
        segs: int = 24,
        rings: int = 16,
        scale: tuple[float, float, float] = (1.0, 1.0, 1.0),
        tier: str = "raw",
        mirror_x: bool = False,
    ):
        for sx in ((1.0, -1.0) if mirror_x else (1.0,)):
            bm = self.bm(mat_key, tier)
            res = bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=radius)
            m = (
                Matrix.Translation(Vector((center[0] * sx, center[1], center[2])))
                @ Matrix.Diagonal((scale[0], scale[1], scale[2], 1.0))
            )
            bmesh.ops.transform(bm, matrix=m, verts=res["verts"])

    def cyl_between(
        self,
        mat_key: str,
        p1: tuple[float, float, float],
        p2: tuple[float, float, float],
        radius: float,
        r2: float | None = None,
        segs: int = 16,
        tier: str = "raw",
        mirror_x: bool = False,
    ):
        for sx in ((1.0, -1.0) if mirror_x else (1.0,)):
            v1 = Vector((p1[0] * sx, p1[1], p1[2]))
            v2 = Vector((p2[0] * sx, p2[1], p2[2]))
            dv = v2 - v1
            length = dv.length
            if length < 1e-4:
                continue
            mid = (v1 + v2) * 0.5
            q = Vector((0, 0, 1)).rotation_difference(dv.normalized())
            bm = self.bm(mat_key, tier)
            res = bmesh.ops.create_cone(
                bm, cap_ends=True, cap_tris=False, segments=segs,
                radius1=radius, radius2=r2 if r2 is not None else radius, depth=length,
            )
            m = Matrix.Translation(mid) @ q.to_matrix().to_4x4()
            bmesh.ops.transform(bm, matrix=m, verts=res["verts"])

    def beam_between(
        self,
        mat_key: str,
        p1: tuple[float, float, float],
        p2: tuple[float, float, float],
        wx: float,
        wy: float,
        tier: str = "medium",
        mirror_x: bool = False,
    ):
        for sx in ((1.0, -1.0) if mirror_x else (1.0,)):
            v1 = Vector((p1[0] * sx, p1[1], p1[2]))
            v2 = Vector((p2[0] * sx, p2[1], p2[2]))
            dv = v2 - v1
            length = dv.length
            if length < 1e-4:
                continue
            mid = (v1 + v2) * 0.5
            q = Vector((0, 0, 1)).rotation_difference(dv.normalized())
            bm = self.bm(mat_key, tier)
            res = bmesh.ops.create_cube(bm, size=1.0)
            m = Matrix.Translation(mid) @ q.to_matrix().to_4x4() @ Matrix.Diagonal((wx, wy, length, 1.0))
            bmesh.ops.transform(bm, matrix=m, verts=res["verts"])

    def torus_ring(
        self,
        mat_key: str,
        center: tuple[float, float, float],
        major_r: float,
        minor_r: float,
        segs: int = 36,
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        tier: str = "raw",
    ):
        c = Vector(center)
        m_base = Matrix.Translation(c) @ Euler(rot, "XYZ").to_matrix().to_4x4()
        for i in range(segs):
            a0 = 2.0 * math.pi * i / segs
            a1 = 2.0 * math.pi * (i + 1) / segs
            p0 = m_base @ Vector((math.cos(a0) * major_r, math.sin(a0) * major_r, 0.0))
            p1 = m_base @ Vector((math.cos(a1) * major_r, math.sin(a1) * major_r, 0.0))
            self.cyl_between(mat_key, tuple(p0), tuple(p1), minor_r, segs=8, tier=tier)

    def louver_bank(
        self,
        frame_mat: str,
        slat_mat: str,
        center: tuple[float, float, float],
        width: float,
        height: float,
        depth: float,
        slats: int = 10,
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        mirror_x: bool = False,
    ):
        for sx in ((1.0, -1.0) if mirror_x else (1.0,)):
            c = Vector((center[0] * sx, center[1], center[2]))
            r = Euler((rot[0], rot[1] * sx, rot[2] * sx), "XYZ").to_matrix().to_4x4()
            m_base = Matrix.Translation(c) @ r
            bm_f = self.bm(frame_mat, "medium")
            t = 0.08
            for off, sz in (
                ((0, 0, -depth * 0.44), (width, height, depth * 0.12)),
                ((0, height * 0.5 - t * 0.5, 0), (width, t, depth)),
                ((0, -height * 0.5 + t * 0.5, 0), (width, t, depth)),
                ((-width * 0.5 + t * 0.5, 0, 0), (t, height, depth)),
                ((width * 0.5 - t * 0.5, 0, 0), (t, height, depth)),
            ):
                res = bmesh.ops.create_cube(bm_f, size=1.0)
                m = m_base @ Matrix.Translation(Vector(off)) @ Matrix.Diagonal((sz[0], sz[1], sz[2], 1.0))
                bmesh.ops.transform(bm_f, matrix=m, verts=res["verts"])
            bm_s = self.bm(slat_mat, "fine")
            span = height - 2.0 * t
            for i in range(slats):
                ly = -span * 0.5 + (i + 0.5) * (span / slats)
                res = bmesh.ops.create_cube(bm_s, size=1.0)
                m = (
                    m_base
                    @ Matrix.Translation(Vector((0.0, ly, 0.0)))
                    @ Euler((math.radians(34.0), 0.0, 0.0), "XYZ").to_matrix().to_4x4()
                    @ Matrix.Diagonal((width - 2.0 * t, 0.032, depth * 0.84, 1.0))
                )
                bmesh.ops.transform(bm_s, matrix=m, verts=res["verts"])

    def add_pipe(
        self,
        mat_key: str,
        points: list[tuple[float, float, float]],
        radius: float = 0.06,
        res_u: int = 14,
        bevel_res: int = 6,
        mirror_x: bool = False,
        clamps: bool = True,
    ):
        for sx in ((1.0, -1.0) if mirror_x else (1.0,)):
            pts = [Vector((p[0] * sx, p[1], p[2])) for p in points]
            cd = bpy.data.curves.new(f"vgd_pipe_{len(self.pipe_objs)}", type="CURVE")
            cd.dimensions = "3D"
            cd.resolution_u = res_u
            cd.bevel_depth = radius
            cd.bevel_resolution = bevel_res
            cd.use_fill_caps = True
            sp = cd.splines.new("BEZIER")
            sp.bezier_points.add(len(pts) - 1)
            for i, p in enumerate(pts):
                bp = sp.bezier_points[i]
                bp.co = p
                bp.handle_left_type = "AUTO"
                bp.handle_right_type = "AUTO"
            obj = bpy.data.objects.new(cd.name, cd)
            obj.data.materials.append(self.mats[mat_key])
            bpy.context.scene.collection.objects.link(obj)
            obj.parent = self.root
            self.pipe_objs.append(obj)
            if clamps and len(pts) >= 3:
                for i in range(1, len(pts) - 1):
                    tan = (pts[i + 1] - pts[i - 1]).normalized()
                    q = Vector((0, 0, 1)).rotation_difference(tan)
                    bm = self.bm("hull_dark", "fine")
                    res = bmesh.ops.create_cone(
                        bm, cap_ends=True, cap_tris=False, segments=12,
                        radius1=radius * 1.44, radius2=radius * 1.44, depth=radius * 1.7,
                    )
                    m = Matrix.Translation(pts[i]) @ q.to_matrix().to_4x4()
                    bmesh.ops.transform(bm, matrix=m, verts=res["verts"])

    def add_uv_quad(
        self,
        name: str,
        mat_key: str,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        p2: tuple[float, float, float],
        p3: tuple[float, float, float],
        uv_rect: tuple[float, float, float, float] = (0.0, 0.0, 1.0, 1.0),
        thickness: float = 0.018,
    ):
        """Non-overlapping solid UV-mapped quad. Vertices CCW facing viewer: p0=BL, p1=BR, p2=TR, p3=TL."""
        bm = bmesh.new()
        uv_layer = bm.loops.layers.uv.new("UVMap")
        q0, q1, q2, q3 = Vector(p0), Vector(p1), Vector(p2), Vector(p3)
        n = (q1 - q0).cross(q3 - q0).normalized()
        u0, vv0, u1, vv1 = uv_rect
        uvs = [(u0, vv0), (u1, vv0), (u1, vv1), (u0, vv1)]

        if thickness > 1e-4:
            b0, b1, b2, b3 = [bm.verts.new(q) for q in (q0, q1, q2, q3)]
            f0, f1, f2, f3 = [bm.verts.new(q + n * thickness) for q in (q0, q1, q2, q3)]
            front_face = bm.faces.new([f0, f1, f2, f3])
            bm.faces.new([b3, b2, b1, b0])
            bm.faces.new([b0, b1, f1, f0])
            bm.faces.new([b1, b2, f2, f1])
            bm.faces.new([b2, b3, f3, f2])
            bm.faces.new([b3, b0, f0, f3])
            for loop, uv in zip(front_face.loops, uvs):
                loop[uv_layer].uv = uv
        else:
            f0, f1, f2, f3 = [bm.verts.new(q) for q in (q0, q1, q2, q3)]
            front_face = bm.faces.new([f0, f1, f2, f3])
            for loop, uv in zip(front_face.loops, uvs):
                loop[uv_layer].uv = uv

        bm.normal_update()
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        me.materials.append(self.mats[mat_key])
        obj = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(obj)
        obj.parent = self.root
        self.uv_objs.append(obj)
        return obj

    def finalize_meshes(self) -> tuple[list[bpy.types.Object], int]:
        created: list[bpy.types.Object] = []
        bevel_cfg = {
            "heavy":  (0.065, 2),
            "medium": (0.028, 2),
            "fine":   (0.010, 2),
        }
        flat_mats = {"canopy_glass", "balcony_glass"}

        for (tier, mat_key), bm in self.buckets.items():
            if len(bm.verts) == 0:
                bm.free()
                continue
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            use_smooth = (mat_key not in flat_mats)
            for f in bm.faces:
                f.smooth = use_smooth
            me = bpy.data.meshes.new(f"vgd_{tier}_{mat_key}")
            bm.to_mesh(me)
            bm.free()
            me.materials.append(self.mats[mat_key])
            obj = bpy.data.objects.new(me.name, me)
            bpy.context.scene.collection.objects.link(obj)
            obj.parent = self.root

            if tier in bevel_cfg:
                bw, bseg = bevel_cfg[tier]
                mod_b = obj.modifiers.new("Bevel", "BEVEL")
                mod_b.width = bw
                mod_b.segments = bseg
                mod_b.limit_method = "ANGLE"
                mod_b.angle_limit = math.radians(28.0)
                mod_b.use_clamp_overlap = True
                mod_b.miter_outer = "MITER_ARC"

                mod_wn = obj.modifiers.new("WeightedNormal", "WEIGHTED_NORMAL")
                mod_wn.keep_sharp = True
                mod_wn.weight = 50
            created.append(obj)

        deps = bpy.context.evaluated_depsgraph_get()
        for pobj in list(self.pipe_objs):
            eval_obj = pobj.evaluated_get(deps)
            new_me = bpy.data.meshes.new_from_object(eval_obj, depsgraph=deps)
            for poly in new_me.polygons:
                poly.use_smooth = True
            mesh_obj = bpy.data.objects.new(f"{pobj.name}_mesh", new_me)
            mesh_obj.matrix_world = pobj.matrix_world.copy()
            bpy.context.scene.collection.objects.link(mesh_obj)
            mesh_obj.parent = self.root
            bpy.data.objects.remove(pobj, do_unlink=True)
            created.append(mesh_obj)
        self.pipe_objs.clear()
        created.extend(self.uv_objs)

        deps = bpy.context.evaluated_depsgraph_get()
        total_tris = 0
        for obj in created:
            if obj.type != "MESH":
                continue
            eo = obj.evaluated_get(deps)
            tm = eo.to_mesh()
            tm.calc_loop_triangles()
            total_tris += len(tm.loop_triangles)
            eo.to_mesh_clear()
        return created, total_tris


# ---------------------------------------------------------------------------
# 4. Exterior Razor-Sharp Stealth Corvette Architecture (65m L x 32m W x 14m H)
# ---------------------------------------------------------------------------

def build_forward_wedge_bow(sb: ShipBuilder, variant: str):
    """Builds the 31m razor-sharp compound-angled swept dagger prow (Y = +8.0..+39.0 m)."""
    # A. Central Armored Structural Wedge Core (tapers down sleekly toward split dagger nose)
    core_sections = [
        (7.8,  [(-4.6, 1.35), (4.6, 1.35), (6.6, 3.00), (6.0, 4.95), (3.6, 5.75), (-3.6, 5.75), (-6.0, 4.95), (-6.6, 3.00)]),
        (14.5, [(-3.8, 1.75), (3.8, 1.75), (5.8, 3.25), (5.0, 4.85), (2.9, 5.45), (-2.9, 5.45), (-5.0, 4.85), (-5.8, 3.25)]),
        (23.5, [(-2.6, 2.30), (2.6, 2.30), (4.2, 3.55), (3.5, 4.70), (1.9, 5.05), (-1.9, 5.05), (-3.5, 4.70), (-4.2, 3.55)]),
        (31.5, [(-1.4, 2.85), (1.4, 2.85), (2.4, 3.72), (1.9, 4.45), (0.9, 4.65), (-0.9, 4.65), (-1.9, 4.45), (-2.4, 3.72)]),
        (36.2, [(-0.7, 3.22), (0.7, 3.22), (1.2, 3.85), (0.9, 4.24), (0.4, 4.34), (-0.4, 4.34), (-0.9, 4.24), (-1.2, 3.85)]),
    ]
    sb.loft_y("hull_secondary", core_sections, tier="heavy", add_collision=True)

    # B. Iconic Twin Split-Prow Stealth Armor Cheeks (mirrored X: razor-sharp forward dagger mandibles!)
    #    Creates a recessed centerline weapon/sensor canyon running all the way to Y = +39.0 m!
    cheek_sections = [
        (6.8,  [(3.5, 5.65), (7.6, 4.80), (9.8, 3.55), (8.6, 2.30), (5.2, 1.65), (3.6, 2.75)]),
        (13.5, [(2.8, 5.52), (6.5, 4.72), (8.4, 3.60), (7.2, 2.55), (4.4, 2.00), (2.8, 2.95)]),
        (21.5, [(1.9, 5.20), (4.9, 4.58), (6.4, 3.68), (5.4, 2.82), (3.2, 2.38), (1.9, 3.20)]),
        (29.5, [(1.1, 4.82), (3.2, 4.38), (4.3, 3.74), (3.5, 3.12), (2.0, 2.80), (1.1, 3.44)]),
        (35.8, [(0.45, 4.42), (1.65, 4.16), (2.25, 3.80), (1.75, 3.44), (0.95, 3.26), (0.45, 3.64)]),
        (39.0, [(0.22, 4.18), (0.72, 4.08), (0.98, 3.88), (0.72, 3.70), (0.35, 3.64), (0.22, 3.82)]),
    ]
    sb.loft_y("hull_primary", cheek_sections, tier="heavy", mirror_x=True, add_collision=True)

    # C. Sculpted Raised Stealth Armor Rib Strakes & Tactical Squadron Stripes along Bow Cheeks
    for i in range(4):
        y0 = 10.5 + i * 6.2
        y1 = y0 + 5.2
        t0 = (y0 - 6.8) / 32.2
        t1 = (y1 - 6.8) / 32.2
        x_in0, x_out0 = 3.2 * (1 - t0) + 0.55 * t0, 6.2 * (1 - t0) + 1.45 * t0
        x_in1, x_out1 = 3.2 * (1 - t1) + 0.55 * t1, 6.2 * (1 - t1) + 1.45 * t1
        z_in0, z_out0 = 5.66 * (1 - t0) + 4.30 * t0, 4.92 * (1 - t0) + 4.12 * t0
        z_in1, z_out1 = 5.66 * (1 - t1) + 4.30 * t1, 4.92 * (1 - t1) + 4.12 * t1
        mat_k = "hull_accent" if i == 1 else ("hull_stripe" if i == 2 else "hull_secondary")
        plate_secs = [
            (y0, [(x_in0, z_in0 + 0.02), (x_out0, z_out0 + 0.02), (x_out0, z_out0 + 0.16), (x_in0, z_in0 + 0.16)]),
            (y1, [(x_in1, z_in1 + 0.02), (x_out1, z_out1 + 0.02), (x_out1, z_out1 + 0.16), (x_in1, z_in1 + 0.16)]),
        ]
        sb.loft_y(mat_k, plate_secs, tier="medium", mirror_x=True)

    # D. Recessed Centerline Bow Trench Floor & Optical Sensor Nose Array (Y = +35.5..+38.4 m)
    sb.box("hull_dark", (0.0, 35.8, 3.82), (0.65, 3.8, 0.42), tier="medium")
    sb.box("light_cool", (0.0, 37.75, 3.84), (0.36, 0.08, 0.14), tier="raw")
    sb.cyl("optic_lens", (0.0, 37.65, 3.68), 0.11, 0.11, 0.20, segs=16, rot=(math.radians(90), 0, 0), tier="raw")

    # E. Forward Flank Mechanical Greeble Trenches (recessed piping, radiators & maneuvering RCS quads)
    for y_rcs, x_rcs, z_rcs in ((31.0, 3.62, 3.74), (22.5, 5.95, 3.66), (13.0, 8.15, 3.55)):
        sb.box("hull_dark", (x_rcs, y_rcs, z_rcs), (0.48, 1.35, 0.56), tier="medium", mirror_x=True)
        for dy in (-0.36, 0.36):
            sb.cyl("titanium", (x_rcs + 0.24, y_rcs + dy, z_rcs), 0.11, 0.16, 0.22, segs=12, rot=(0, math.radians(90), 0), tier="raw", mirror_x=True)
            sb.cyl("hull_dark", (x_rcs + 0.27, y_rcs + dy, z_rcs), 0.075, 0.11, 0.16, segs=12, rot=(0, math.radians(90), 0), tier="raw", mirror_x=True)

    # Recessed bow dorsal cooling radiator louver banks flanking centerline
    sb.louver_bank("hull_dark", "titanium", (2.65, 11.4, 5.56), 1.35, 2.85, 0.24, slats=11, rot=(math.radians(-4), math.radians(10), 0), mirror_x=True)
    sb.louver_bank("hull_dark", "titanium", (1.85, 27.6, 4.92), 0.95, 2.40, 0.22, slats=9, rot=(math.radians(-5), math.radians(8), 0), mirror_x=True)

    # Recessed VLS Missile Cells (Corvette) OR Cryogenic Science Sensor Pods (Explorer)
    if variant == "corvette":
        for row_y in (11.2, 12.6, 14.0):
            sb.box("hull_dark", (4.55, row_y, 5.26), (1.30, 1.15, 0.28), rot=(0, math.radians(14), 0), tier="medium", mirror_x=True)
            for cx_off in (-0.32, 0.32):
                sb.box("hull_secondary", (4.55 + cx_off, row_y, 5.36), (0.48, 0.88, 0.14), rot=(0, math.radians(14), 0), tier="fine", mirror_x=True)
                sb.box("hull_accent", (4.55 + cx_off, row_y, 5.43), (0.36, 0.14, 0.04), rot=(0, math.radians(14), 0), tier="raw", mirror_x=True)
    else:
        # Explorer Cryo-Sample Storage Banks + Atmospheric Collector Scoops
        for row_y in (11.5, 13.6):
            sb.cyl("hull_stripe", (4.55, row_y, 5.38), 0.44, 0.44, 1.75, segs=18, rot=(math.radians(90), 0, 0), tier="raw", mirror_x=True)
            sb.cyl("hull_accent", (4.55, row_y, 5.38), 0.47, 0.47, 0.22, segs=18, rot=(math.radians(90), 0, 0), tier="raw", mirror_x=True)
            sb.box("hull_dark", (4.55, row_y - 0.72, 5.20), (1.05, 0.24, 0.48), tier="medium", mirror_x=True)
            sb.box("hull_dark", (4.55, row_y + 0.72, 5.20), (1.05, 0.24, 0.48), tier="medium", mirror_x=True)


def build_central_watertight_hull_and_wings(sb: ShipBuilder, variant: str):
    """Builds the watertight 2-deck central hull shell (Y = -26.0..+8.2 m) + 32m swept stealth wings!"""
    # -----------------------------------------------------------------------
    # 1. WATERTIGHT LOWER BELLY KEEL SLAB (Deck 1 floor Z = +1.60 m, keel Z = +1.00..+1.60 m)
    # -----------------------------------------------------------------------
    keel_secs = [
        (-25.8, [(-4.8, 1.60), (4.8, 1.60), (5.5, 1.25), (3.8, 1.00), (-3.8, 1.00), (-5.5, 1.25)]),
        (-16.5, [(-5.0, 1.60), (5.0, 1.60), (5.8, 1.25), (4.0, 1.00), (-4.0, 1.00), (-5.8, 1.25)]),
        (-3.0,  [(-5.0, 1.60), (5.0, 1.60), (5.8, 1.25), (4.0, 1.00), (-4.0, 1.00), (-5.8, 1.25)]),
        (8.2,   [(-4.6, 1.60), (4.6, 1.60), (5.2, 1.32), (3.6, 1.15), (-3.6, 1.15), (-5.2, 1.32)]),
    ]
    sb.loft_y("hull_dark", keel_secs, tier="heavy", add_collision=True)

    # -----------------------------------------------------------------------
    # 2. WATERTIGHT PORT & STARBOARD ARMORED SIDE HULL WALLS (X = +/-4.10..+/-7.80 m!)
    #    Clear interior width is X = -4.10..+4.10 (8.2m in Hangar/Eng) & -3.75..+3.75 (7.5m in CIC/Bridge)
    #    Minimum solid exterior armor thickness = 0.65 m -> 100% WATERTIGHT!
    # -----------------------------------------------------------------------
    side_hull_secs = [
        (-25.8, [(4.10, 1.55), (6.40, 1.55), (7.60, 3.10), (7.20, 5.55), (5.40, 6.20), (4.10, 5.45)]),
        (-16.8, [(4.10, 1.55), (6.90, 1.55), (8.40, 3.30), (7.80, 5.95), (5.20, 8.35), (3.75, 8.45), (3.75, 5.20), (4.10, 5.20)]),
        (-9.8,  [(4.10, 1.55), (7.20, 1.55), (8.80, 3.40), (8.10, 6.10), (5.30, 8.45), (3.75, 8.55), (3.75, 5.20), (4.10, 5.20)]),
        (-1.8,  [(4.10, 1.55), (7.10, 1.55), (8.90, 3.45), (8.00, 6.00), (5.20, 8.60), (3.75, 9.05), (3.75, 5.20), (4.10, 5.20)]),
        (8.2,   [(4.10, 1.55), (6.50, 1.55), (8.40, 3.40), (7.30, 5.55), (4.90, 6.30), (3.75, 6.30), (3.75, 5.20), (4.10, 5.20)]),
    ]
    # Note: keep uniform 6-point cross section for clean lofting! Split Lower & Upper side walls cleanly:
    lower_side_secs = [
        (-25.8, [(4.10, 1.55), (6.50, 1.55), (7.70, 3.15), (7.20, 5.35), (4.10, 5.35)]),
        (-16.8, [(4.10, 1.55), (7.00, 1.55), (8.50, 3.35), (7.80, 5.50), (4.10, 5.50)]),
        (-2.0,  [(4.10, 1.55), (7.20, 1.55), (9.00, 3.45), (8.10, 5.60), (4.10, 5.60)]),
        (8.2,   [(4.10, 1.55), (6.50, 1.55), (8.50, 3.40), (7.30, 5.55), (4.10, 5.55)]),
    ]
    sb.loft_y("hull_primary", lower_side_secs, tier="heavy", mirror_x=True, add_collision=True)

    # Upper Deck 2 Side Armor Walls (Y = -17.0..+6.4 m, sloping stealth tumblehome up to Bridge/CIC roof!)
    upper_side_secs = [
        (-17.0, [(3.75, 5.15), (7.10, 5.15), (6.40, 6.90), (4.95, 8.55), (3.75, 8.55)]),
        (-9.8,  [(3.75, 5.15), (7.35, 5.15), (6.65, 7.10), (5.05, 8.75), (3.75, 8.75)]),
        (-1.8,  [(3.75, 5.15), (7.25, 5.15), (6.55, 7.25), (5.05, 9.20), (3.75, 9.20)]),
        (4.8,   [(3.75, 5.40), (6.60, 5.40), (5.85, 7.15), (4.70, 9.15), (3.75, 9.15)]),
        (6.4,   [(3.75, 5.55), (5.80, 5.55), (5.15, 6.75), (4.45, 7.05), (3.75, 7.05)]),
    ]
    sb.loft_y("hull_secondary", upper_side_secs, tier="heavy", mirror_x=True, add_collision=True)

    # Aft Hangar Roof Deck (sloping stealth rear deck over Stern Rover Hangar Y = -25.8..-16.8 m)
    aft_deck_secs = [
        (-25.8, [(-5.4, 5.15), (5.4, 5.15), (4.8, 5.75), (-4.8, 5.75)]),
        (-17.0, [(-5.8, 5.15), (5.8, 5.15), (5.1, 6.10), (-5.1, 6.10)]),
    ]
    sb.loft_y("hull_primary", aft_deck_secs, tier="heavy", add_collision=True)

    # Aft Upper Bulkhead Wall closing the back of Two-Deck Engineering Atrium at Y = -16.8 m (Z = +5.15..+8.60 m)
    sb.box("hull_secondary", (0.0, -17.05, 6.95), (8.8, 0.58, 3.55), tier="heavy", add_collision=True)
    # Recessed stealth armored vents on the rear face of the Engineering tower
    sb.louver_bank("hull_dark", "titanium", (0.0, -17.38, 6.95), 5.4, 1.55, 0.30, slats=8, rot=(math.radians(90), 0, 0))

    # Forward Bulkhead closing Deck 1 front at Y = -3.4 m (below CIC/Bridge — watertight solid bulkhead!)
    sb.box("hull_dark", (0.0, -3.20, 3.35), (8.4, 0.60, 3.60), tier="heavy", add_collision=True)

    # -----------------------------------------------------------------------
    # 3. INTER-DECK FLOOR SLAB (Z = +4.75..+5.20 m) WITH CLEAN ATRIUM CUTOUT!
    #    Solid under CIC (Y = -9.8..-1.8 m) and under Bridge (Y = -1.8..+8.2 m, Bridge raised to Z=+5.80 m)
    #    Open double-height Engineering Atrium at Y = -16.8..-9.8 m (only upper balcony walkway ring!)
    # -----------------------------------------------------------------------
    sb.box("int_floor", (0.0, -5.8, 4.98), (7.9, 8.2, 0.45), tier="medium", add_collision=True)
    sb.box("int_floor", (0.0, 3.2, 5.40), (7.9, 10.2, 0.80), tier="medium", add_collision=True)
    # Hangar Deck 1 smooth floor plate (Z = +1.52..+1.60 m)
    sb.box("int_floor", (0.0, -14.6, 1.56), (8.3, 22.6, 0.08), tier="medium")

    # -----------------------------------------------------------------------
    # 4. ELEVATED ARMORED STEALTH COMMAND BRIDGE ROOF, STEPPED CHEEKS & SENSOR FIN (Z up to 14.0 m!)
    # -----------------------------------------------------------------------
    # Raked Forward Stealth Glacis Armor Collar smoothly blending Bridge base into Bow Deck!
    glacis_secs = [
        (5.4,  [(-4.5, 5.45), (4.5, 5.45), (3.8, 6.45), (-3.8, 6.45)]),
        (8.6,  [(-4.2, 5.35), (4.2, 5.35), (3.4, 6.38), (-3.4, 6.38)]),
        (12.2, [(-3.6, 5.20), (3.6, 5.20), (2.7, 5.72), (-2.7, 5.72)]),
    ]
    sb.loft_y("hull_primary", glacis_secs, tier="heavy")

    # Sculpted Stepped Stealth Armor Shoulder Fairings & Shadow-Gap Ribs flanking Bridge/CIC Superstructure!
    cheek_fairing_secs = [
        (-16.5, [(6.15, 5.25), (7.55, 5.25), (7.15, 6.45), (5.85, 6.95)]),
        (-8.5,  [(6.35, 5.25), (7.85, 5.25), (7.45, 6.60), (6.05, 7.15)]),
        (-1.5,  [(6.30, 5.25), (7.75, 5.25), (7.30, 6.65), (5.95, 7.20)]),
        (4.8,   [(5.75, 5.35), (6.95, 5.35), (6.45, 6.50), (5.45, 6.85)]),
    ]
    sb.loft_y("hull_primary", cheek_fairing_secs, tier="heavy", mirror_x=True)
    # Recessed horizontal dark mechanical trench + burnt-orange tactical stripe along superstructure flank!
    sb.box("hull_dark", (6.52, -6.2, 7.15), (0.55, 19.2, 0.24), rot=(0, math.radians(-22), 0), tier="medium", mirror_x=True)
    sb.box("hull_accent", (6.36, -6.2, 7.42), (0.32, 17.8, 0.22), rot=(0, math.radians(-22), 0), tier="fine", mirror_x=True)
    sb.box("hull_stripe", (6.16, -6.2, 7.72), (0.28, 16.4, 0.14), rot=(0, math.radians(-22), 0), tier="fine", mirror_x=True)
    # Stepped armored structural buttress ribs along superstructure flanks
    for ry_b in (-15.0, -11.8, -8.6, -5.4, -2.2, 1.0, 3.8):
        sb.box("hull_dark", (6.40, ry_b, 6.85), (1.35, 0.28, 3.10), rot=(0, math.radians(-24), 0), tier="medium", mirror_x=True)

    bridge_roof_secs = [
        (-17.0, [(-4.85, 8.40), (4.85, 8.40), (3.55, 9.55), (-3.55, 9.55)]),
        (-9.8,  [(-5.05, 8.45), (5.05, 8.45), (3.70, 9.80), (-3.70, 9.80)]),
        (-1.8,  [(-5.05, 9.00), (5.05, 9.00), (3.75, 10.15), (-3.75, 10.15)]),
        (5.4,   [(-4.65, 9.00), (4.65, 9.00), (3.35, 9.95), (-3.35, 9.95)]),
        (7.4,   [(-3.60, 8.75), (3.60, 8.75), (2.40, 9.40), (-2.40, 9.40)]),
    ]
    sb.loft_y("hull_primary", bridge_roof_secs, tier="heavy", add_collision=True)

    # Low-slung Faceted Stealth Dorsal Armor Spine Ridge + Swept Twin Phased-Array Stabilizer Fins (Z = 14.0 m!)
    spine_secs = [
        (-16.4, [(-1.85, 9.50), (1.85, 9.50), (1.10, 10.55), (-1.10, 10.55)]),
        (-8.5,  [(-2.05, 9.75), (2.05, 9.75), (1.20, 10.95), (-1.20, 10.95)]),
        (0.5,   [(-1.90, 10.10), (1.90, 10.10), (1.05, 11.15), (-1.05, 11.15)]),
        (5.6,   [(-1.25, 9.90), (1.25, 9.90), (0.62, 10.45), (-0.62, 10.45)]),
    ]
    sb.loft_y("hull_secondary", spine_secs, tier="heavy")

    # Sculpted Swept-Back Stealth Dorsal Sensor Fin (reaches Z = 13.95 m!)
    fin_secs = [
        (-15.5, [(-0.26, 10.40), (0.26, 10.40), (0.12, 13.95), (-0.12, 13.95)]),
        (-11.5, [(-0.34, 10.65), (0.34, 10.65), (0.14, 13.65), (-0.14, 13.65)]),
        (-5.5,  [(-0.42, 10.85), (0.42, 10.85), (0.16, 11.95), (-0.16, 11.95)]),
    ]
    sb.loft_y("hull_secondary", fin_secs, tier="medium")
    # Tactical accent band & glowing strobe beacon atop dorsal stealth fin
    sb.box("hull_accent", (0.0, -13.6, 13.25), (0.34, 3.2, 0.36), rot=(math.radians(-6), 0, 0), tier="fine")
    sb.cyl("nav_red", (0.0, -15.1, 13.98), 0.09, 0.07, 0.14, segs=12, tier="raw")

    # Flanking Swept Communications / EW Antenna Blades on Bridge Roof
    for sx_a in (-1.0, 1.0):
        sb.beam_between("titanium", (sx_a * 2.15, -3.5, 10.1), (sx_a * 2.65, -7.8, 12.6), 0.10, 0.22, tier="fine")
        sb.beam_between("hull_dark", (sx_a * 1.65, -8.5, 10.0), (sx_a * 1.95, -11.4, 11.9), 0.08, 0.18, tier="fine")

    # -----------------------------------------------------------------------
    # 5. SWEPT FACETED STEALTH WING-SHOULDERS & ANHEDRAL WINGTIPS (X = +/-6.8..+/-16.0 m -> 32.0m SPAN!)
    # -----------------------------------------------------------------------
    wing_sections = [
        (6.8,  [(-24.8, 2.25), (-24.8, 5.40), (-15.0, 5.85), (-2.0, 5.65), (10.5, 4.45), (12.0, 3.65), (9.5, 2.65), (-6.0, 2.10)]),
        (10.8, [(-24.4, 2.55), (-24.4, 5.10), (-15.5, 5.40), (-4.0, 5.15), (4.8, 4.20), (6.0, 3.60), (3.8, 2.85), (-9.0, 2.35)]),
        (14.2, [(-23.2, 2.60), (-23.2, 4.35), (-16.5, 4.55), (-8.5, 4.35), (-2.5, 3.70), (-1.4, 3.30), (-3.2, 2.75), (-12.5, 2.50)]),
        (15.6, [(-22.2, 2.20), (-22.2, 3.30), (-17.2, 3.45), (-11.5, 3.35), (-7.2, 2.95), (-6.4, 2.72), (-7.8, 2.35), (-14.5, 2.20)]),
        (16.0, [(-21.6, 1.85), (-21.6, 2.55), (-17.6, 2.65), (-12.8, 2.60), (-9.2, 2.38), (-8.6, 2.22), (-9.8, 1.95), (-15.2, 1.85)]),
    ]
    sb.loft_x("hull_primary", wing_sections, tier="heavy", mirror_x=True, add_collision=True)

    # Raised Faceted Stealth Wing Armor Chines & Squadron Stripes
    wing_chine_secs = [
        (7.4,  [(-21.5, 5.55), (-12.0, 5.95), (-3.5, 5.75), (-3.5, 5.35), (-21.5, 5.15)]),
        (11.4, [(-21.2, 5.20), (-13.0, 5.50), (-6.0, 5.25), (-6.0, 4.90), (-21.2, 4.85)]),
        (13.8, [(-20.4, 4.50), (-14.5, 4.70), (-9.5, 4.48), (-9.5, 4.20), (-20.4, 4.20)]),
    ]
    sb.loft_x("hull_secondary", wing_chine_secs, tier="heavy", mirror_x=True)

    # Crisp Squadron Accent & White Stripes swept across Wing Upper Deck
    sb.box("hull_accent", (10.4, -12.8, 5.42), (4.6, 1.15, 0.14), rot=(0, math.radians(-10), math.radians(-26)), tier="fine", mirror_x=True)
    sb.box("hull_stripe", (10.6, -14.1, 5.38), (4.6, 0.48, 0.14), rot=(0, math.radians(-10), math.radians(-26)), tier="fine", mirror_x=True)

    # Wingtip Navigation Strobes (Port Red, Starboard Green)
    sb.box("nav_red", (-16.02, -11.5, 2.38), (0.12, 1.45, 0.20), tier="raw")
    sb.box("nav_green", (16.02, -11.5, 2.38), (0.12, 1.45, 0.20), tier="raw")

    # -----------------------------------------------------------------------
    # 6. RECESSED SIDE THRUSTER INTAKES WITH INTERNAL LOUVER VANES (X = +/-7.8..+/-12.4 m, Y = +1.5..+7.5 m)
    # -----------------------------------------------------------------------
    for sx in (-1.0, 1.0):
        # Armored sculpted intake shroud framing a deep dark recessed intake throat
        sb.box("hull_secondary", (sx * 9.5, 4.0, 4.75), (3.8, 5.2, 0.32), rot=(0, sx * math.radians(-9), sx * math.radians(-28)), tier="medium")
        sb.box("hull_secondary", (sx * 9.5, 4.0, 2.85), (3.8, 5.2, 0.30), rot=(0, sx * math.radians(-6), sx * math.radians(-28)), tier="medium")
        sb.box("hull_secondary", (sx * 11.4, 3.0, 3.80), (0.34, 4.8, 1.85), rot=(0, 0, sx * math.radians(-28)), tier="medium")
        # Deep dark intake throat backing box
        sb.box("hull_dark", (sx * 9.2, 2.2, 3.82), (3.2, 2.6, 1.55), rot=(0, 0, sx * math.radians(-28)), tier="medium")
        # 7 Razor-sharp angled matte-titanium internal intake louver vanes!
        for vi in range(7):
            vz = 3.15 + vi * 0.215
            vy = 4.65 - vi * 0.08
            sb.box("titanium", (sx * 9.55, vy, vz), (3.05, 0.62, 0.048), rot=(math.radians(22), sx * math.radians(-7), sx * math.radians(-28)), tier="fine")
        # Subtle glowing cyan intake diagnostic strip deep inside throat
        sb.box("fusion_cyan", (sx * 9.1, 2.95, 3.82), (2.4, 0.08, 0.14), rot=(0, 0, sx * math.radians(-28)), tier="raw")

    # -----------------------------------------------------------------------
    # 7. RECESSED DORSAL & FLANK MECHANICAL GREEBLE BAYS (Piping, Radiators, Sensors)
    # -----------------------------------------------------------------------
    # Midship recessed dorsal radiator louvers & hydraulic pipe runs flanking the Bridge superstructure
    sb.louver_bank("hull_dark", "titanium", (5.85, -11.5, 5.75), 1.95, 5.6, 0.32, slats=16, rot=(0, math.radians(12), 0), mirror_x=True)
    sb.louver_bank("hull_dark", "titanium", (8.85, -18.5, 5.45), 2.20, 4.2, 0.30, slats=12, rot=(0, math.radians(10), 0), mirror_x=True)

    # External Bezier coolant & fuel conduit bundles along recessed dorsal wing-root trenches
    for k, (x_off, z_off, mat_p) in enumerate(((6.9, 5.48, "pipe_copper"), (7.25, 5.42, "titanium"), (7.55, 5.36, "pipe_cyan"))):
        sb.add_pipe(
            mat_p,
            [(x_off, -22.8, z_off - 0.15), (x_off, -17.0, z_off), (x_off + 0.15, -10.5, z_off + 0.05), (x_off - 0.10, -3.5, z_off - 0.05)],
            radius=0.075,
            mirror_x=True,
        )

    # Wing-root recessed mechanical service bays with manifold valves & sensor pods
    for wy in (-6.5, -14.8, -21.0):
        sb.box("hull_dark", (12.2, wy, 4.55), (1.45, 2.20, 0.36), rot=(0, math.radians(14), 0), tier="medium", mirror_x=True)
        for dy in (-0.65, 0.0, 0.65):
            sb.cyl("titanium", (12.2, wy + dy, 4.68), 0.18, 0.18, 0.34, segs=12, rot=(0, math.radians(14), 0), tier="raw", mirror_x=True)

    # Aft Twin Cantilevered Vertical Stealth Stabilizer Rudder Fins flanking rear hull!
    for sx in (-1.0, 1.0):
        rudder_secs = [
            (-25.8, [(sx * 7.6, 5.15), (sx * 8.1, 5.15), (sx * 9.5, 8.65), (sx * 9.2, 8.65)]),
            (-21.2, [(sx * 7.5, 5.25), (sx * 8.1, 5.25), (sx * 9.1, 7.65), (sx * 8.7, 7.65)]),
            (-16.8, [(sx * 7.4, 5.35), (sx * 8.0, 5.35), (sx * 8.2, 5.95), (sx * 7.7, 5.95)]),
        ]
        # Clean symmetric loft using mirror_x=False with proper CCW ordering
        pts_base = [
            (-25.8, [(7.55, 5.15), (8.05, 5.15), (9.55, 8.75), (9.22, 8.75)]),
            (-21.4, [(7.45, 5.25), (8.05, 5.25), (9.12, 7.75), (8.72, 7.75)]),
            (-16.8, [(7.35, 5.35), (7.95, 5.35), (8.18, 6.00), (7.68, 6.00)]),
        ]
        if sx > 0:
            sb.loft_y("hull_secondary", pts_base, tier="heavy", mirror_x=True)
            sb.box("hull_accent", (9.12, -23.4, 8.12), (0.34, 3.6, 0.34), rot=(math.radians(-14), math.radians(-22), 0), tier="fine", mirror_x=True)


def build_quad_fusion_thrusters(sb: ShipBuilder):
    """Builds 4 massive recessed angular vectoring main fusion thrusters at stern (Y = -26.2 m)
    with blazing cobalt-blue inner plasma baffles & heat-blued outer vectoring collars!
    Positioned strictly aft of lower_side_secs (-25.8) and wing_sections (-24.8) so ALL 4
    thruster throats stay 100% open and glow dramatically!
    """
    thruster_specs = [
        (5.95, -26.35, 3.65, 3.45, 2.55),   # Inner bank (flanking stern hangar ramp!)
        (10.35, -25.65, 3.85, 3.25, 2.30),  # Outer wing-root bank
    ]
    for tx, ty, tz, tw, th in thruster_specs:
        hw, hh = tw * 0.5, th * 0.5
        ch = 0.42
        prof_outer = [
            (-hw + ch, -hh), (hw - ch, -hh), (hw, -hh + ch), (hw, hh - ch),
            (hw - ch, hh), (-hw + ch, hh), (-hw, hh - ch), (-hw, -hh + ch),
        ]
        # 1. Outer Armored Stealth Cowling (open rear mouth at ty - 0.85, merges cleanly forward into hull!)
        cowl_secs = [
            (ty - 0.85, [(tx + px * 1.02, tz + pz * 1.02) for (px, pz) in prof_outer]),
            (ty + 0.35, [(tx + px * 1.12, tz + pz * 1.12) for (px, pz) in prof_outer]),
            (ty + 2.40, [(tx + px * 1.18, tz + pz * 1.18) for (px, pz) in prof_outer]),
        ]
        sb.loft_y("hull_secondary", cowl_secs, cap_start=False, cap_end=True, tier="heavy", mirror_x=True)

        # 2. Inner Recessed Dark Chamber Liner Walls (top/bot/left/right)
        sb.box("hull_dark", (tx, ty + 0.38, tz), (tw * 0.88, 0.20, th * 0.86), tier="medium", mirror_x=True)

        # 3. Heat-Blued Articulated Outer Vectoring Collar Petals (top, bottom, left, right + corners!)
        sb.box("exhaust_blue", (tx, ty - 0.62, tz + hh * 0.88), (tw * 0.72, 1.30, 0.18), rot=(math.radians(-7), 0, 0), tier="medium", mirror_x=True)
        sb.box("exhaust_blue", (tx, ty - 0.62, tz - hh * 0.88), (tw * 0.72, 1.30, 0.18), rot=(math.radians(7), 0, 0), tier="medium", mirror_x=True)
        sb.box("exhaust_blue", (tx + hw * 0.90, ty - 0.58, tz), (0.18, 1.22, th * 0.68), rot=(0, 0, math.radians(-6)), tier="medium", mirror_x=True)
        sb.box("exhaust_blue", (tx - hw * 0.90, ty - 0.58, tz), (0.18, 1.22, th * 0.68), rot=(0, 0, math.radians(6)), tier="medium", mirror_x=True)
        for cx_s in (-1.0, 1.0):
            for cz_s in (-1.0, 1.0):
                sb.box("exhaust_blue", (tx + cx_s * (hw - 0.25), ty - 0.44, tz + cz_s * (hh - 0.25)), (0.56, 1.06, 0.16), rot=(0, cx_s * cz_s * math.radians(45), 0), tier="fine", mirror_x=True)

        # 4. Blazing Cobalt-Blue Recessed Fusion Plasma Core + Concentric Glowing Inner Diffuser Rings!
        #    Positioned cleanly at ty + 0.22..ty - 0.08 (100% unobstructed by hull walls!)
        sb.box("thruster_cobalt", (tx, ty + 0.18, tz), (tw * 0.80, 0.14, th * 0.76), tier="raw", mirror_x=True)
        sb.box("thruster_core_hot", (tx, ty + 0.02, tz), (tw * 0.54, 0.12, th * 0.46), tier="raw", mirror_x=True)
        # Glowing cobalt perimeter diffuser liners inside nozzle walls
        sb.box("thruster_cobalt", (tx, ty - 0.28, tz + hh * 0.74), (tw * 0.68, 0.56, 0.06), tier="raw", mirror_x=True)
        sb.box("thruster_cobalt", (tx, ty - 0.28, tz - hh * 0.74), (tw * 0.68, 0.56, 0.06), tier="raw", mirror_x=True)
        sb.box("thruster_cobalt", (tx + hw * 0.76, ty - 0.28, tz), (0.06, 0.56, th * 0.60), tier="raw", mirror_x=True)
        sb.box("thruster_cobalt", (tx - hw * 0.76, ty - 0.28, tz), (0.06, 0.56, th * 0.60), tier="raw", mirror_x=True)
        # Sleek open aerodynamic inner baffle vanes (thin so cobalt glow shines brightly right between them!)
        for bi in (-1, 0, 1):
            bx = tx + bi * (tw * 0.22)
            sb.box("hull_dark", (bx, ty - 0.22, tz), (0.06, 0.62, th * 0.72), tier="fine", mirror_x=True)
        sb.box("titanium", (tx, ty - 0.30, tz), (tw * 0.76, 0.52, 0.07), tier="fine", mirror_x=True)
        # Central sculpted cobalt-lit exhaust cone spike
        sb.cyl("hull_dark", (tx, ty - 0.18, tz), 0.28, 0.07, 0.68, segs=12, rot=(math.radians(-90), 0, 0), tier="medium", mirror_x=True)
        sb.cyl("thruster_core_hot", (tx, ty + 0.06, tz), 0.38, 0.28, 0.22, segs=18, rot=(math.radians(-90), 0, 0), tier="raw", mirror_x=True)


def build_modular_hardpoints(sb: ShipBuilder, variant: str):
    """Builds the swappable Dorsal Bow & Ventral Belly capital hardpoints:
      - Corvette (VGD-01): Recessed Dorsal Twin-Railgun Capital Turret + Ventral Twin PD Turret
      - Explorer (VGD-09): Rotating Long-Range Quantum Sensor / Telescope Dome + Ventral Survey Probe Bay
    """
    if variant == "corvette":
        # =====================================================================
        # DORSAL TWIN-RAILGUN CAPITAL TURRET (Y = +19.5 m, Z = +5.35 m)
        # Framed dead-center through the Command Bridge panoramic canopy!
        # =====================================================================
        ty, tz = 19.5, 5.25
        # Armored recessed barbette ring
        sb.cyl("hull_dark", (0.0, ty, tz), 2.55, 2.38, 0.55, segs=12, tier="medium")
        sb.cyl("titanium", (0.0, ty, tz + 0.28), 2.22, 2.18, 0.14, segs=24, tier="raw")
        # Low-profile faceted stealth armored turret house (chamfered wedge!)
        turret_secs = [
            (ty - 2.35, [(-1.85, tz + 0.34), (1.85, tz + 0.34), (1.55, tz + 1.55), (-1.55, tz + 1.55)]),
            (ty + 0.65, [(-2.05, tz + 0.34), (2.05, tz + 0.34), (1.45, tz + 1.72), (-1.45, tz + 1.72)]),
            (ty + 2.45, [(-1.45, tz + 0.42), (1.45, tz + 0.42), (1.05, tz + 1.32), (-1.05, tz + 1.32)]),
        ]
        sb.loft_y("hull_primary", turret_secs, tier="heavy")
        # Turret side armor cheek shields + burnt-orange squadron stripes
        sb.box("hull_secondary", (1.92, ty - 0.35, tz + 1.05), (0.38, 3.4, 0.96), rot=(0, math.radians(-16), 0), tier="medium", mirror_x=True)
        sb.box("hull_accent", (1.98, ty - 0.15, tz + 1.12), (0.10, 2.2, 0.24), rot=(0, math.radians(-16), 0), tier="fine", mirror_x=True)
        # Optical targeting sensor box atop turret
        sb.box("hull_dark", (0.0, ty - 0.2, tz + 1.88), (0.85, 1.35, 0.42), tier="medium")
        sb.cyl("optic_lens", (0.0, ty + 0.48, tz + 1.90), 0.14, 0.14, 0.12, segs=14, rot=(math.radians(90), 0, 0), tier="raw")
        # TWIN 9.8m SLEEK STEALTH ELECTROMAGNETIC RAILGUN BARRELS (elevated +2 deg pointing forward!)
        for bx in (-0.68, 0.68):
            # Heavy faceted armored recoil cradle & sleek tapered magnetic jacket
            sb.box("hull_secondary", (bx, ty + 3.4, tz + 1.06), (0.50, 4.2, 0.52), rot=(math.radians(2.0), 0, 0), tier="medium")
            sb.box("hull_dark", (bx, ty + 6.4, tz + 1.18), (0.34, 8.2, 0.38), rot=(math.radians(2.0), 0, 0), tier="medium")
            # Twin upper/lower parallel matte-titanium electromagnetic accelerator rails + glowing cyan capacitor slot!
            sb.box("hull_primary", (bx, ty + 6.8, tz + 1.38), (0.38, 7.4, 0.14), rot=(math.radians(2.0), 0, 0), tier="medium")
            sb.box("hull_primary", (bx, ty + 6.8, tz + 1.02), (0.38, 7.4, 0.14), rot=(math.radians(2.0), 0, 0), tier="medium")
            sb.box("fusion_cyan", (bx, ty + 6.6, tz + 1.20), (0.38, 6.4, 0.048), rot=(math.radians(2.0), 0, 0), tier="raw")
            # Flush recessed muzzle brake collar & low-profile magnetic sleeve bands (ZERO spiky blocks!)
            for r_off in (5.2, 7.0, 8.8, 10.2):
                sb.box("titanium", (bx, ty + r_off, tz + 1.16 + r_off * 0.035), (0.43, 0.36, 0.44), rot=(math.radians(2.0), 0, 0), tier="fine")
            # Recoil hydraulic piston along turret cheek
            sb.cyl_between("titanium", (bx * 1.45, ty + 0.8, tz + 0.98), (bx * 1.32, ty + 4.4, tz + 1.08), 0.065, segs=12)

        # =====================================================================
        # VENTRAL BELLY TWIN-BARREL POINT-DEFENSE TURRET (Y = +18.0 m, Z = +1.90 m)
        # =====================================================================
        vy, vz = 18.0, 1.95
        sb.cyl("hull_dark", (0.0, vy, vz), 1.45, 1.25, 0.42, segs=12, tier="medium")
        sb.box("hull_secondary", (0.0, vy, vz - 0.42), (1.75, 2.20, 0.72), tier="medium")
        for bx in (-0.36, 0.36):
            sb.cyl("hull_dark", (bx, vy + 2.35, vz - 0.46), 0.11, 0.09, 3.6, segs=12, rot=(math.radians(90), 0, 0), tier="raw")
            sb.cyl("titanium", (bx, vy + 4.10, vz - 0.46), 0.14, 0.12, 0.35, segs=12, rot=(math.radians(90), 0, 0), tier="raw")

    else:
        # =====================================================================
        # EXPLORER (VGD-09 // PATHFINDER): DORSAL ROTATING QUANTUM SENSOR / TELESCOPE DOME
        # =====================================================================
        ty, tz = 19.5, 5.25
        # Heavy Rotating Observatory Turntable Ring
        sb.cyl("hull_secondary", (0.0, ty, tz + 0.10), 2.85, 2.68, 0.65, segs=24, tier="medium")
        sb.cyl("hull_accent", (0.0, ty, tz + 0.46), 2.58, 2.52, 0.18, segs=24, tier="raw")
        # Faceted Geodesic White/Cobalt Observatory Dome (radius 2.25 m!)
        sb.sphere("hull_primary", (0.0, ty, tz + 1.15), 2.25, segs=20, rings=12, scale=(1.0, 1.08, 0.88), tier="raw")
        # Cobalt Armored Dome Slit Shutters & Ribs
        sb.box("hull_secondary", (0.0, ty - 0.20, tz + 2.15), (0.85, 3.8, 1.45), tier="medium")
        sb.box("hull_accent", (0.0, ty - 0.20, tz + 2.90), (0.32, 3.2, 0.18), tier="fine")
        # Recessed Deep-Space Optical Telescope Aperture facing forward (+Y)
        sb.cyl("hull_dark", (0.0, ty + 1.85, tz + 1.68), 0.92, 0.82, 1.15, segs=20, rot=(math.radians(78), 0, 0), tier="medium")
        sb.cyl("optic_lens", (0.0, ty + 2.28, tz + 1.78), 0.76, 0.76, 0.14, segs=20, rot=(math.radians(78), 0, 0), tier="raw")
        sb.torus_ring("fusion_cyan", (0.0, ty + 2.34, tz + 1.80), 0.82, 0.045, segs=28, rot=(math.radians(78), 0, 0))
        # Dual Articulated Magnetometer & Quantum Lidar Sensor Booms sweeping forward!
        for sx in (-1.0, 1.0):
            sb.beam_between("titanium", (sx * 2.15, ty + 0.4, tz + 1.15), (sx * 2.55, ty + 6.8, tz + 1.55), 0.14, 0.14, tier="fine")
            sb.cyl("hull_accent", (sx * 2.58, ty + 7.0, tz + 1.58), 0.24, 0.12, 0.72, segs=14, rot=(math.radians(90), 0, 0), tier="raw")
            sb.sphere("fusion_cyan", (sx * 2.58, ty + 7.42, tz + 1.58), 0.16, segs=12, rings=8, tier="raw")
        # Aft Rotating High-Gain Deep-Space Parabolic Telemetry Dish on Dorsal Spine
        sb.cyl("titanium", (0.0, -7.2, 11.2), 0.22, 0.18, 1.2, segs=14, tier="raw")
        sb.cyl("hull_primary", (0.0, -7.2, 12.15), 1.45, 0.35, 0.55, segs=20, rot=(math.radians(42), 0, 0), tier="raw")
        sb.cyl("hull_accent", (0.0, -6.75, 12.55), 0.12, 0.06, 1.15, segs=12, rot=(math.radians(42), 0, 0), tier="raw")

        # =====================================================================
        # VENTRAL ARTICULATED SURVEY PROBE DEPLOYMENT BAY (Y = +18.0 m, Z = +1.95 m)
        # =====================================================================
        vy, vz = 18.0, 1.95
        sb.box("hull_dark", (0.0, vy, vz - 0.18), (2.4, 3.2, 0.70), tier="medium")
        # Open twin bay doors flanking survey probes
        sb.box("hull_secondary", (1.35, vy, vz - 0.58), (0.14, 2.8, 0.85), rot=(0, math.radians(-22), 0), tier="fine", mirror_x=True)
        # 3 Vertically-Racked Atmospheric/Orbital Survey Probes
        for py in (vy - 0.85, vy, vy + 0.85):
            sb.cyl("hull_primary", (0.0, py, vz - 0.58), 0.22, 0.16, 0.95, segs=14, tier="raw")
            sb.cyl("hull_accent", (0.0, py, vz - 0.92), 0.24, 0.20, 0.24, segs=14, tier="raw")
            sb.sphere("fusion_cyan", (0.0, py, vz - 1.08), 0.14, segs=10, rings=8, tier="raw")


def build_articulated_landing_gear(sb: ShipBuilder):
    """Builds 4 massive articulated heavy twin-strut landing gear legs planted DEAD FLAT at Z = 0.00 m!"""
    # 2 Forward Bow-Root Legs (X = +/-5.6 m, Y = +14.2 m) & 2 Aft Wing-Root Legs (X = +/-9.2 m, Y = -18.2 m)
    gear_sites = [
        ("fwd", 5.65, 14.2, 2.35, 1.0),
        ("aft", 9.15, -18.2, 2.55, -1.0),
    ]
    for tag, gx, gy, well_z, dir_y in gear_sites:
        # 1. Recessed Armored Gear Well Housing
        sb.box("hull_dark", (gx, gy, well_z + 0.25), (2.20, 3.20, 0.65), tier="medium", mirror_x=True)
        # Open clam-shell gear well bay doors
        sb.box("hull_secondary", (gx + 1.18, gy, well_z - 0.32), (0.14, 2.85, 0.95), rot=(0, math.radians(16), 0), tier="fine", mirror_x=True)

        # 2. Heavy Twin Parallel Oleo Shock Struts (upper dark sleeve + lower brushed-titanium piston!)
        for dx in (-0.38, 0.38):
            sb.cyl_between("hull_dark", (gx + dx, gy, well_z + 0.20), (gx + dx, gy, 1.12), 0.21, 0.19, segs=14, mirror_x=True)
            sb.cyl_between("titanium", (gx + dx, gy, 1.25), (gx + dx, gy, 0.32), 0.135, 0.135, segs=14, mirror_x=True)
            # Hydraulic collar clamp
            sb.cyl("hull_accent", (gx + dx, gy, 1.18), 0.24, 0.24, 0.18, segs=14, tier="raw", mirror_x=True)

        # 3. Diagonal A-Frame Structural Drag Braces + Scissor Torque Links
        sb.beam_between("hull_dark", (gx - 0.38, gy + dir_y * 1.45, well_z + 0.10), (gx - 0.38, gy, 0.85), 0.18, 0.18, tier="medium", mirror_x=True)
        sb.beam_between("hull_dark", (gx + 0.38, gy + dir_y * 1.45, well_z + 0.10), (gx + 0.38, gy, 0.85), 0.18, 0.18, tier="medium", mirror_x=True)
        sb.beam_between("hull_secondary", (gx - 0.95, gy - dir_y * 0.65, well_z + 0.15), (gx - 0.38, gy, 1.05), 0.16, 0.16, tier="medium", mirror_x=True)
        # Scissor torque link at knee
        sb.beam_between("titanium", (gx, gy, 1.32), (gx, gy - dir_y * 0.45, 0.92), 0.10, 0.08, tier="fine", mirror_x=True)
        sb.beam_between("titanium", (gx, gy - dir_y * 0.45, 0.92), (gx, gy, 0.48), 0.10, 0.08, tier="fine", mirror_x=True)

        # Hydraulic flexible Bezier hose looping around knee knuckle
        sb.add_pipe(
            "tire_rubber",
            [(gx + 0.56, gy + dir_y * 0.25, well_z), (gx + 0.66, gy - dir_y * 0.30, 1.35), (gx + 0.52, gy - dir_y * 0.22, 0.52)],
            radius=0.042, clamps=False, mirror_x=True,
        )

        # 4. Wide Articulated Armored Dual-Pad Foot Bogie planted DEAD FLAT at Z = 0.00 m!
        sb.box("hull_dark", (gx, gy, 0.36), (1.42, 1.15, 0.36), tier="medium", mirror_x=True)
        # Twin broad articulated skid/pad feet (bottom Z = 0.000 m!)
        for py_off in (-0.76, 0.76):
            pad_secs = [
                (gy + py_off - 0.62, [(gx - 0.95, 0.00), (gx + 0.95, 0.00), (gx + 0.78, 0.26), (gx - 0.78, 0.26)]),
                (gy + py_off + 0.62, [(gx - 0.95, 0.00), (gx + 0.95, 0.00), (gx + 0.78, 0.26), (gx - 0.78, 0.26)]),
            ]
            sb.loft_y("hull_secondary", pad_secs, tier="medium", mirror_x=True, add_collision=True)
            sb.box("hull_dark", (gx, gy + py_off, 0.26), (1.15, 0.85, 0.10), tier="fine", mirror_x=True)
        # Gear bay landing floodlight
        sb.box("light_warm", (gx, gy + dir_y * 0.55, 1.55), (0.34, 0.10, 0.16), tier="raw", mirror_x=True)


# ---------------------------------------------------------------------------
# 5. Watertight Two-Deck Interiors (Bridge -> CIC -> Two-Deck Eng -> Rover Hangar)
# ---------------------------------------------------------------------------

def _build_ergonomic_chair(sb: ShipBuilder, pos: tuple[float, float, float], yaw_deg: float = 0.0, is_captain: bool = False):
    """Builds a sleek matte-fabric ergonomic bridge/CIC chair (ZERO diamond plate!)."""
    cx, cy, cz = pos
    sc = 1.15 if is_captain else 1.0
    m = Matrix.Translation(Vector((cx, cy, cz))) @ Euler((0.0, 0.0, math.radians(yaw_deg)), "XYZ").to_matrix().to_4x4()

    def loc(x, y, z):
        p = m @ Vector((x * sc, y * sc, z * sc))
        return (p.x, p.y, p.z)

    # Pedestal & swivel column
    sb.cyl("hull_dark", loc(0, 0, 0.05), 0.32 * sc, 0.26 * sc, 0.10 * sc, segs=16, tier="raw")
    sb.cyl("titanium", loc(0, 0, 0.24), 0.075 * sc, 0.075 * sc, 0.34 * sc, segs=12, tier="raw")
    # Sleek sculpted dark titanium outer shell cradle
    sb.box("int_rib_dark", loc(0, 0.02, 0.42), (0.60 * sc, 0.56 * sc, 0.09 * sc), rot=(0, 0, math.radians(yaw_deg)), tier="medium")
    sb.box("int_rib_dark", loc(0, -0.26, 0.78), (0.56 * sc, 0.09 * sc, 0.68 * sc), rot=(math.radians(-12), 0, math.radians(yaw_deg)), tier="medium")
    # Matte dark ergonomic fabric cushions (seat pan, lumbar backrest, compact headrest!)
    sb.box("seat_fabric", loc(0, 0.05, 0.49), (0.54 * sc, 0.52 * sc, 0.10 * sc), rot=(0, 0, math.radians(yaw_deg)), tier="fine")
    sb.box("seat_fabric", loc(0, -0.21, 0.78), (0.48 * sc, 0.10 * sc, 0.58 * sc), rot=(math.radians(-12), 0, math.radians(yaw_deg)), tier="fine")
    sb.box("seat_fabric", loc(0, -0.28, 1.14), (0.30 * sc, 0.10 * sc, 0.17 * sc), rot=(math.radians(-6), 0, math.radians(yaw_deg)), tier="fine")
    # Armrests (with captain mini-touchpad on captain's chair!)
    for sx in (-1.0, 1.0):
        sb.box("int_rib_dark", loc(sx * 0.33, -0.02, 0.68), (0.09 * sc, 0.50 * sc, 0.08 * sc), rot=(0, 0, math.radians(yaw_deg)), tier="fine")
        sb.box("seat_fabric", loc(sx * 0.33, 0.00, 0.73), (0.08 * sc, 0.42 * sc, 0.04 * sc), rot=(0, 0, math.radians(yaw_deg)), tier="fine")
        sb.box("hull_dark", loc(sx * 0.33, -0.18, 0.56), (0.06 * sc, 0.10 * sc, 0.22 * sc), rot=(0, 0, math.radians(yaw_deg)), tier="fine")
    if is_captain:
        sb.box("fusion_cyan", loc(0.33, 0.14, 0.76), (0.07 * sc, 0.14 * sc, 0.02 * sc), rot=(0, 0, math.radians(yaw_deg)), tier="raw")


def build_deck2_command_bridge(sb: ShipBuilder):
    """Builds the Elevated Armored Command Bridge (Y = -1.8..+8.2 m, 10m L x 7.5m W x 3.2m H).
    Floor Z = +5.80 m, Ceiling Z = +9.00 m. Faceted wraparound armored canopy framing
    the 31-37 m angular bow prow & dorsal railgun turret stretching straight ahead!
    """
    fl = 5.80
    cl = 9.00

    # 1. Faceted Wraparound Armored Canopy Frame & Flat Architectural Clear Glass (Y = +5.8..+8.2 m)
    #    5 panoramic faceted bays: Center Front + Port/Stbd Diagonal + Port/Stbd Side Cheek!
    # Lower armored coaming sill around canopy base (Z = 5.80..6.85 m)
    sill_pts_lo = [(-3.75, 5.45), (-3.15, 7.25), (-1.45, 8.20), (1.45, 8.20), (3.15, 7.25), (3.75, 5.45)]
    sill_pts_hi = [(-3.75, 5.45), (-2.85, 6.75), (-1.28, 7.55), (1.28, 7.55), (2.85, 6.75), (3.75, 5.45)]
    # Build solid coaming wall under windows (lowered to Z = 6.52 m for sweeping view over 35m bow & turret!)
    for i in range(len(sill_pts_lo) - 1):
        p0, p1 = sill_pts_lo[i], sill_pts_lo[i + 1]
        sb.quad_plate("hull_secondary", (p0[0], p0[1], 5.65), (p1[0], p1[1], 5.65), (p1[0], p1[1], 6.52), (p0[0], p0[1], 6.52), thickness=0.30, tier="heavy")
        # Upper canopy header brow (Z = 8.70..9.12 m)
        q0, q1 = sill_pts_hi[i], sill_pts_hi[i + 1]
        sb.quad_plate("hull_secondary", (q0[0], q0[1], 8.70), (q1[0], q1[1], 8.70), (q1[0], q1[1], 9.12), (q0[0], q0[1], 9.12), thickness=0.30, tier="heavy")
        # Flat clear armored canopy glass pane (IOR = 1.03, flat-shaded -> ZERO lens warp!)
        sb.quad_plate("canopy_glass", (p0[0], p0[1], 6.50), (p1[0], p1[1], 6.50), (q1[0], q1[1], 8.72), (q0[0], q0[1], 8.72), thickness=0.04, tier="raw")

    # Heavy Faceted Matte-Titanium Window Mullion Pillars between the 5 canopy glass bays
    for (x0, y0), (x1, y1) in zip(sill_pts_lo, sill_pts_hi):
        sb.beam_between("int_rib_dark", (x0, y0, 6.46), (x1, y1, 8.78), 0.20, 0.22, tier="medium")
    # Horizontal subtle armored mid-canopy eyebrow strut
    for i in range(len(sill_pts_lo) - 1):
        p0, p1 = Vector((sill_pts_lo[i][0], sill_pts_lo[i][1], 6.50)), Vector((sill_pts_lo[i + 1][0], sill_pts_lo[i + 1][1], 6.50))
        q0, q1 = Vector((sill_pts_hi[i][0], sill_pts_hi[i][1], 8.72)), Vector((sill_pts_hi[i + 1][0], sill_pts_hi[i + 1][1], 8.72))
        m0 = p0.lerp(q0, 0.86)
        m1 = p1.lerp(q1, 0.86)
        sb.beam_between("int_rib_dark", tuple(m0), tuple(m1), 0.09, 0.12, tier="medium")

    # 2. Angled Dark Anodized Brushed-Titanium Bulkhead Ribs & Recessed Armor Bays (Y = -1.6..+5.4 m)
    for ry in (-1.2, 0.6, 2.4, 4.2, 5.4):
        # Side pillar ribs + angled ceiling arch beams
        sb.box("int_rib_dark", (3.64, ry, fl + 1.55), (0.28, 0.30, 3.10), tier="medium", mirror_x=True)
        sb.beam_between("int_rib_dark", (3.62, ry, cl - 0.55), (2.25, ry, cl - 0.08), 0.28, 0.24, tier="medium", mirror_x=True)
        sb.box("int_rib_dark", (0.0, ry, cl - 0.08), (4.70, 0.28, 0.22), tier="medium")
        # Recessed sleek overhead architectural light coves (narrow linear strips, zero blown-out white blocks!)
        if ry < 5.0:
            sb.box("light_cool", (2.65, ry + 0.90, cl - 0.24), (0.12, 1.35, 0.05), rot=(0, math.radians(-22), 0), tier="raw", mirror_x=True)
            sb.box("light_warm", (0.72, ry + 0.90, cl - 0.04), (0.16, 1.25, 0.04), tier="raw", mirror_x=True)

    # Smooth recessed wall armor bays (ZERO diamond-plate!) + subtle amber floor edge guide strips
    sb.box("int_wall", (3.76, 1.9, fl + 1.50), (0.14, 7.4, 3.05), tier="medium", mirror_x=True)
    sb.box("int_panel_light", (3.68, 1.9, fl + 2.30), (0.08, 6.8, 0.72), tier="fine", mirror_x=True)
    sb.box("light_amber", (3.56, 2.0, fl + 0.08), (0.06, 7.0, 0.05), tier="raw", mirror_x=True)

    # 3. Elevated Central Captain's Command Dais & Chair (Y = +1.45 m, Dais Z = +5.80..+6.14 m)
    sb.box("int_rib_dark", (0.0, 1.55, fl + 0.16), (2.45, 2.65, 0.32), tier="medium")
    sb.box("int_floor", (0.0, 1.55, fl + 0.33), (2.25, 2.45, 0.04), tier="fine")
    # Glowing cyan edge trim around Captain's dais
    sb.box("fusion_cyan", (0.0, 2.86, fl + 0.14), (2.30, 0.05, 0.05), tier="raw")
    sb.box("fusion_cyan", (1.22, 1.55, fl + 0.14), (0.05, 2.55, 0.05), tier="raw", mirror_x=True)
    # Rear step up onto Captain's dais
    sb.box("int_rib_dark", (0.0, 0.05, fl + 0.09), (1.80, 0.45, 0.18), tier="fine")
    _build_ergonomic_chair(sb, (0.0, 1.35, fl + 0.35), yaw_deg=0.0, is_captain=True)
    # Compact Captain's Tactical Pedestal Console right in front of Captain's chair!
    sb.box("int_rib_dark", (0.0, 2.42, fl + 0.72), (1.25, 0.48, 0.74), tier="medium")
    sb.box("hull_dark", (0.0, 2.42, fl + 1.12), (1.18, 0.56, 0.10), rot=(math.radians(-24), 0, 0), tier="fine")
    sb.add_uv_quad(
        "bridge_captain_mfd", "mfd_screen",
        (-0.52, 2.26, fl + 1.07), (0.52, 2.26, fl + 1.07),
        (0.52, 2.54, fl + 1.22), (-0.52, 2.54, fl + 1.22),
        uv_rect=(0.0, 0.5, 0.5, 1.0), thickness=0.014,
    )

    # 4. Flanking Forward Helm (Port X = -1.78 m) & Tactical/Weapons (Stbd X = +1.78 m) Officer Stations!
    #    Positioned at Y = +4.0..+5.9 m so Captain & viewer look right past them out the panoramic canopy!
    for sx, tag, uv_main, uv_aux in (
        (-1.0, "helm", (0.5, 0.0, 1.0, 0.5), (0.0, 0.0, 0.5, 0.5)),
        (1.0, "tact", (0.5, 0.5, 1.0, 1.0), (0.0, 0.5, 0.5, 1.0)),
    ):
        yaw = -12.0 * sx
        _build_ergonomic_chair(sb, (sx * 1.72, 4.18, fl), yaw_deg=yaw, is_captain=False)
        # Sculpted wraparound forward console desk (low profile so canopy sightline stays 100% open!)
        sb.box("int_rib_dark", (sx * 1.85, 5.45, fl + 0.46), (2.20, 0.92, 0.92), rot=(0, 0, math.radians(yaw)), tier="medium")
        sb.box("hull_dark", (sx * 1.85, 5.42, fl + 0.94), (2.15, 0.88, 0.10), rot=(math.radians(-18), 0, math.radians(yaw)), tier="fine")
        # Flight control joystick & throttle quad on console
        sb.cyl("titanium", (sx * 1.52, 5.15, fl + 1.04), 0.032, 0.025, 0.24, segs=10, tier="raw")
        sb.box("hull_dark", (sx * 2.02, 5.12, fl + 1.02), (0.18, 0.12, 0.14), tier="fine")
        # Primary Large Crisp Patterned MFD Monitor facing aft/inward toward officer & camera!
        # Vertices ordered CCW facing viewer (-Y): BL = -X, BR = +X!
        cx_m = sx * 1.62
        sb.box("hull_dark", (cx_m, 5.66, fl + 1.24), (1.16, 0.08, 0.62), rot=(math.radians(16), 0, math.radians(yaw)), tier="fine")
        # Compute oriented UV quad corners cleanly!
        m_mon = Matrix.Translation(Vector((cx_m, 5.60, fl + 1.24))) @ Euler((math.radians(16), 0, math.radians(yaw)), "XYZ").to_matrix().to_4x4()
        q0 = tuple(m_mon @ Vector((-0.52, 0.0, -0.26)))
        q1 = tuple(m_mon @ Vector((+0.52, 0.0, -0.26)))
        q2 = tuple(m_mon @ Vector((+0.52, 0.0, +0.26)))
        q3 = tuple(m_mon @ Vector((-0.52, 0.0, +0.26)))
        sb.add_uv_quad(f"bridge_mfd_main_{tag}", "mfd_screen", q0, q1, q2, q3, uv_rect=uv_main, thickness=0.015)

        # Secondary Angled Outboard MFD Screen
        cx_a = sx * 2.58
        m_aux = Matrix.Translation(Vector((cx_a, 5.20, fl + 1.22))) @ Euler((math.radians(14), 0, math.radians(-38 * sx)), "XYZ").to_matrix().to_4x4()
        sb.box("hull_dark", (cx_a, 5.24, fl + 1.22), (0.86, 0.08, 0.52), rot=(math.radians(14), 0, math.radians(-38 * sx)), tier="fine")
        a0 = tuple(m_aux @ Vector((-0.38, 0.0, -0.22)))
        a1 = tuple(m_aux @ Vector((+0.38, 0.0, -0.22)))
        a2 = tuple(m_aux @ Vector((+0.38, 0.0, +0.22)))
        a3 = tuple(m_aux @ Vector((-0.38, 0.0, +0.22)))
        sb.add_uv_quad(f"bridge_mfd_aux_{tag}", "mfd_screen", a0, a1, a2, a3, uv_rect=uv_aux, thickness=0.015)

    # 5. Side Comms / Engineering Oversight Consoles (Port & Starboard walls Y = +0.5..+2.8 m)
    for sx, tag, uv_r in ((-1.0, "port", (0.0, 0.0, 0.5, 0.5)), (1.0, "stbd", (0.5, 0.5, 1.0, 1.0))):
        sb.box("int_rib_dark", (sx * 3.30, 1.65, fl + 0.52), (0.68, 2.25, 1.04), tier="medium")
        sb.box("hull_dark", (sx * 3.45, 1.65, fl + 1.48), (0.12, 1.85, 0.84), tier="fine")
        # Facing inward (+/-X -> toward centerline X=0: Port X=-3.38 wants +X normal, Stbd X=+3.38 wants -X normal!)
        if sx < 0:
            sb.add_uv_quad(f"bridge_side_{tag}", "mfd_screen", (-3.38, 0.80, fl + 1.12), (-3.38, 2.50, fl + 1.12), (-3.38, 2.50, fl + 1.84), (-3.38, 0.80, fl + 1.84), uv_rect=uv_r, thickness=0.015)
        else:
            sb.add_uv_quad(f"bridge_side_{tag}", "mfd_screen", (3.38, 2.50, fl + 1.12), (3.38, 0.80, fl + 1.12), (3.38, 0.80, fl + 1.84), (3.38, 2.50, fl + 1.84), uv_rect=uv_r, thickness=0.015)

    # 6. Aft Armored Octagonal Bulkhead Doorway connecting Bridge (Y=-1.8) straight to CIC!
    #    Clear opening: X = -1.65..+1.65 (3.30 m wide!), Z = 5.20..8.10 m
    sb.box("int_rib_dark", (2.75, -1.80, fl + 1.50), (2.15, 0.54, 3.30), tier="heavy", mirror_x=True)
    sb.box("int_rib_dark", (0.0, -1.80, cl - 0.35), (3.60, 0.54, 0.85), tier="heavy")
    # Octagonal chamfered corner gussets on doorway
    sb.box("hull_dark", (1.42, -1.80, fl + 2.35), (0.65, 0.58, 0.65), rot=(0, math.radians(45), 0), tier="medium", mirror_x=True)
    # 3 Illuminated armored steps descending from Bridge (Z=5.80) down into CIC (Z=5.20)
    for si in range(3):
        sz = 5.20 + (si + 0.5) * 0.20
        sy = -2.40 + si * 0.32
        sb.box("int_rib_dark", (0.0, sy, sz), (3.20, 0.34, 0.18), tier="fine")
        sb.box("light_amber", (0.0, sy - 0.17, sz + 0.06), (2.90, 0.03, 0.03), tier="raw")


def build_deck2_tactical_cic(sb: ShipBuilder):
    """Builds the Aft Tactical CIC / War Room (Y = -9.8..-1.8 m, 8.0m L x 7.5m W x 3.2m H).
    Floor Z = +5.20 m, Ceiling Z = +8.40 m. Centerpiece: Glowing 3D Holographic Orbital
    Star-System Table, flanking tactical wall displays, brushed-titanium seam-covering ribs!
    """
    fl = 5.20
    cl = 8.40

    # 1. Recessed Armor Wall Bays & Sleek Dark Anodized Brushed-Titanium Seam-Covering Ribs
    sb.box("int_wall", (3.74, -5.80, fl + 1.60), (0.16, 8.20, 3.25), tier="medium", mirror_x=True)
    sb.box("int_panel_light", (3.66, -5.80, fl + 2.38), (0.08, 7.60, 0.68), tier="fine", mirror_x=True)
    for ry in (-9.6, -7.7, -5.8, -3.9, -2.0):
        sb.box("int_rib_dark", (3.60, ry, fl + 1.60), (0.30, 0.32, 3.20), tier="medium", mirror_x=True)
        sb.beam_between("int_rib_dark", (3.58, ry, cl - 0.55), (2.15, ry, cl - 0.08), 0.28, 0.24, tier="medium", mirror_x=True)
        sb.box("int_rib_dark", (0.0, ry, cl - 0.08), (4.50, 0.28, 0.22), tier="medium")
        if ry < -2.5:
            # Alternating moody cyan-vs-amber overhead architectural light coves!
            sb.box("light_cool", (2.55, ry + 0.95, cl - 0.22), (0.14, 1.45, 0.06), rot=(0, math.radians(-20), 0), tier="raw", mirror_x=True)
            sb.box("light_warm", (0.0, ry + 0.95, cl - 0.04), (1.70, 1.25, 0.05), tier="raw")
    sb.box("light_amber", (3.50, -5.80, fl + 0.06), (0.05, 7.80, 0.04), tier="raw", mirror_x=True)

    # 2. CENTERPIECE: GLOWING 3D HOLOGRAPHIC ORBITAL STAR-SYSTEM TABLE at (0.0, -5.80, fl)!
    ty = -5.80
    # Sculpted octagonal dark brushed-titanium projector pedestal
    sb.cyl("int_rib_dark", (0.0, ty, fl + 0.14), 1.62, 1.48, 0.28, segs=8, tier="medium")
    sb.cyl("hull_dark", (0.0, ty, fl + 0.58), 1.24, 1.38, 0.68, segs=8, tier="medium")
    sb.cyl("int_rib_dark", (0.0, ty, fl + 0.98), 1.56, 1.62, 0.18, segs=8, tier="medium")
    # Glowing holographic emitter glass surface & perimeter cyan ring
    sb.cyl("holo_cyan", (0.0, ty, fl + 1.08), 1.36, 1.36, 0.03, segs=24, tier="raw")
    sb.torus_ring("fusion_cyan", (0.0, ty, fl + 1.09), 1.42, 0.03, segs=32)
    # 3D Floating Holographic Orbital Star System (Z = fl + 1.20 .. fl + 2.35 m!)
    hz = fl + 1.72
    # Central glowing golden-amber star core + corona ring
    sb.sphere("holo_amber", (0.0, ty, hz), 0.24, segs=20, rings=14, tier="raw")
    sb.torus_ring("holo_amber", (0.0, ty, hz), 0.34, 0.015, segs=28, rot=(math.radians(18), math.radians(12), 0))
    # 3 Tilted Concentric Cyan Orbital Rings + 4 Holographic Planets + Moons + Tactical Vector Cones!
    orbit_specs = [
        (0.56, 8.0, -6.0, 35.0, 0.065, "holo_cyan"),
        (0.88, -10.0, 12.0, 148.0, 0.095, "holo_cyan"),
        (1.18, 6.0, 9.0, 265.0, 0.115, "holo_amber"),
    ]
    for orad, rx, ry_d, ang_d, prad, pmat in orbit_specs:
        rot_e = (math.radians(rx), math.radians(ry_d), 0.0)
        sb.torus_ring("holo_cyan", (0.0, ty, hz), orad, 0.014, segs=40, rot=rot_e)
        m_orb = Matrix.Translation(Vector((0.0, ty, hz))) @ Euler(rot_e, "XYZ").to_matrix().to_4x4()
        p_pos = m_orb @ Vector((math.cos(math.radians(ang_d)) * orad, math.sin(math.radians(ang_d)) * orad, 0.0))
        sb.sphere(pmat, tuple(p_pos), prad, segs=16, rings=10, tier="raw")
        # Vertical projection drop-line to table emitter
        sb.cyl_between("holo_cyan", (p_pos.x, p_pos.y, fl + 1.08), (p_pos.x, p_pos.y, p_pos.z - prad), 0.008, segs=6, tier="raw")
    # Overhead holographic projector ceiling halo right above the table
    sb.cyl("hull_dark", (0.0, ty, cl - 0.16), 0.95, 0.72, 0.22, segs=12, tier="medium")
    sb.torus_ring("fusion_cyan", (0.0, ty, cl - 0.28), 0.78, 0.032, segs=24)

    # 3. Flanking Tactical Wall Displays & Analyst Workstations (Port & Starboard recessed bays!)
    for sx, tag in ((-1.0, "port"), (1.0, "stbd")):
        for idx, (wy, uv_r) in enumerate((
            (-3.85, (0.0, 0.5, 0.5, 1.0) if sx < 0 else (0.5, 0.5, 1.0, 1.0)),
            (-6.75, (0.0, 0.0, 0.5, 0.5) if sx < 0 else (0.5, 0.0, 1.0, 0.5)),
        )):
            # Desk console & ergonomic matte-fabric analyst chair
            sb.box("int_rib_dark", (sx * 3.16, wy, fl + 0.44), (0.76, 2.20, 0.88), tier="medium")
            sb.box("hull_dark", (sx * 3.44, wy, fl + 1.62), (0.14, 2.15, 1.15), tier="fine")
            _build_ergonomic_chair(sb, (sx * 2.38, wy, fl), yaw_deg=(90.0 if sx < 0 else -90.0), is_captain=False)
            # Crisp UV-mapped Tactical Wall Screen facing centerline!
            if sx < 0:
                sb.add_uv_quad(
                    f"cic_wall_{tag}_{idx}", "mfd_screen",
                    (-3.36, wy + 1.00, fl + 1.10), (-3.36, wy - 1.00, fl + 1.10),
                    (-3.36, wy - 1.00, fl + 2.14), (-3.36, wy + 1.00, fl + 2.14),
                    uv_rect=uv_r, thickness=0.015,
                )
            else:
                sb.add_uv_quad(
                    f"cic_wall_{tag}_{idx}", "mfd_screen",
                    (3.36, wy - 1.00, fl + 1.10), (3.36, wy + 1.00, fl + 1.10),
                    (3.36, wy + 1.00, fl + 2.14), (3.36, wy - 1.00, fl + 2.14),
                    uv_rect=uv_r, thickness=0.015,
                )

    # 4. Aft Open Armored Archway & Glass Balcony Framing Deck 2 -> Two-Deck Engineering Atrium (Y = -9.8 m)
    sb.box("int_rib_dark", (3.25, -9.80, fl + 1.60), (1.15, 0.42, 3.25), tier="heavy", mirror_x=True)
    sb.box("int_rib_dark", (0.0, -9.80, cl - 0.25), (7.40, 0.42, 0.55), tier="heavy")


def build_two_deck_engineering_and_stairwell(sb: ShipBuilder):
    """Builds the Double-Height Main Engineering & Fusion Core Hall + Wide Stairwell Atrium!
    Spans BOTH Deck 1 (Z = +1.60 m) AND Deck 2 (Z = +5.20 m -> +8.40 m, total 6.80 m tall!)
    at Y = -16.8..-9.8 m, plus Deck 1 forward EVA Armory & Coolant Bay (Y = -9.8..-3.5 m).
    """
    d1 = 1.60
    d2 = 5.20
    cl = 8.40

    # 1. Double-Height Engineering Atrium Walls, Seam-Covering Ribs & Upper Light Coves
    #    Aligned cleanly inside Deck 2 upper hull (X = +/-3.72) and Deck 1 lower hull (X = +/-3.95)
    sb.box("int_wall", (3.72, -13.30, (d1 + cl) * 0.5), (0.14, 7.20, cl - d1 + 0.1), tier="medium", mirror_x=True)
    sb.box("int_wall", (0.0, -16.72, (d2 + cl) * 0.5), (7.50, 0.18, cl - d2 + 0.1), tier="medium")
    for ry in (-16.4, -14.3, -12.1, -10.0):
        sb.box("int_rib_dark", (3.62, ry, (d1 + cl) * 0.5), (0.30, 0.34, cl - d1), tier="medium", mirror_x=True)
        sb.box("int_rib_dark", (0.0, ry, cl - 0.12), (7.30, 0.32, 0.26), tier="medium")
        if ry < -10.5:
            sb.box("light_warm", (2.1, ry + 1.05, cl - 0.05), (1.3, 1.5, 0.06), tier="raw", mirror_x=True)
            sb.box("light_cool", (0.0, ry + 1.05, cl - 0.05), (1.7, 1.5, 0.06), tier="raw")

    # 2. UPPER DECK 2 MEZZANINE WALKWAY & CLEAR GLASS BALCONY RAILINGS overlooking Fusion Core!
    #    U-shaped Deck 2 balcony around the double-height fusion core well!
    #    - Forward CIC balcony edge at Y = -9.8..-11.2 m (with stairwell cutout on Port side X = -3.7..-1.8!)
    sb.box("int_floor", (1.05, -10.45, d2 - 0.12), (5.60, 1.35, 0.24), tier="medium")
    #    - Starboard mezzanine catwalk walkway (X = +2.35..+3.75 m, Y = -16.6..-10.0 m)
    sb.box("floor_grate", (3.05, -13.30, d2 - 0.10), (1.40, 6.60, 0.18), tier="medium")
    sb.box("int_rib_dark", (2.35, -13.30, d2 - 0.16), (0.14, 6.60, 0.28), tier="medium")
    #    - Aft balcony bridge catwalk behind the core (Y = -15.6..-16.65 m, X = -2.2..+3.7 m)
    sb.box("floor_grate", (0.75, -16.12, d2 - 0.10), (5.90, 1.05, 0.18), tier="medium")
    sb.box("int_rib_dark", (0.75, -15.58, d2 - 0.16), (5.90, 0.14, 0.28), tier="medium")

    # Glass Balcony Railings (brushed titanium posts + top rail + clear cyan-tinted tempered glass!)
    # Forward edge railing facing the fusion core (X = -1.70..+2.35, Y = -11.10)
    sb.quad_plate("balcony_glass", (-1.70, -11.10, d2 + 0.12), (2.35, -11.10, d2 + 0.12), (2.35, -11.10, d2 + 1.02), (-1.70, -11.10, d2 + 1.02), thickness=0.032, tier="raw")
    sb.cyl_between("titanium", (-1.75, -11.10, d2 + 1.05), (2.40, -11.10, d2 + 1.05), 0.038, segs=10)
    for rx in (-1.70, -0.35, 1.00, 2.35):
        sb.cyl_between("titanium", (rx, -11.10, d2), (rx, -11.10, d2 + 1.06), 0.032, segs=10)
    # Starboard mezzanine glass railing (X = +2.35, Y = -15.58..-11.10)
    sb.quad_plate("balcony_glass", (2.35, -15.58, d2 + 0.12), (2.35, -11.10, d2 + 0.12), (2.35, -11.10, d2 + 1.02), (2.35, -15.58, d2 + 1.02), thickness=0.032, tier="raw")
    sb.cyl_between("titanium", (2.35, -15.60, d2 + 1.05), (2.35, -11.10, d2 + 1.05), 0.038, segs=10)
    for ry in (-15.58, -14.08, -12.58):
        sb.cyl_between("titanium", (2.35, ry, d2), (2.35, ry, d2 + 1.06), 0.032, segs=10)
    # Aft balcony glass railing (Y = -15.58, X = -1.90..+2.35)
    sb.quad_plate("balcony_glass", (-1.90, -15.58, d2 + 0.12), (2.35, -15.58, d2 + 0.12), (2.35, -15.58, d2 + 1.02), (-1.90, -15.58, d2 + 1.02), thickness=0.032, tier="raw")
    sb.cyl_between("titanium", (-1.95, -15.58, d2 + 1.05), (2.40, -15.58, d2 + 1.05), 0.038, segs=10)

    # 3. HERO TWO-STOREY GLOWING COBALT-CYAN MAGNETIC-CONFINEMENT FUSION CORE at (0.25, -13.35, d1..cl)!
    fx, fy = 0.25, -13.35
    # Heavy Lower Base Pedestal (Deck 1 Z = 1.60..2.35 m) & Upper Ceiling Anchor Crown (Z = 7.65..8.40 m)
    sb.cyl("hull_dark", (fx, fy, d1 + 0.36), 1.68, 1.44, 0.72, segs=16, tier="medium")
    sb.cyl("int_rib_dark", (fx, fy, d1 + 0.80), 1.38, 1.28, 0.24, segs=16, tier="medium")
    sb.cyl("hull_dark", (fx, fy, cl - 0.36), 1.44, 1.68, 0.72, segs=16, tier="medium")
    sb.cyl("int_rib_dark", (fx, fy, cl - 0.80), 1.28, 1.38, 0.24, segs=16, tier="medium")
    # Glowing Cobalt-Cyan Central Plasma Containment Column spanning BOTH decks (Z = 2.30..7.70 m!)
    sb.cyl("fusion_cyan", (fx, fy, (d1 + cl) * 0.5), 0.58, 0.58, 5.40, segs=24, tier="raw")
    sb.cyl("thruster_core_hot", (fx, fy, (d1 + cl) * 0.5), 0.34, 0.34, 5.50, segs=20, tier="raw")
    # Transparent cylindrical containment glass shroud
    sb.cyl("balcony_glass", (fx, fy, (d1 + cl) * 0.5), 0.92, 0.92, 5.20, segs=24, cap_ends=False, tier="raw")
    # 7 Heavy Magnetic-Confinement Toroidal Field Coils stacked vertically up the 2-storey core!
    for ci in range(7):
        cz = 2.65 + ci * 0.78
        sb.torus_ring("int_rib_dark", (fx, fy, cz), 1.18, 0.11, segs=28)
        sb.torus_ring("pipe_copper", (fx, fy, cz), 1.04, 0.055, segs=28)
        if ci in (1, 3, 5):
            sb.torus_ring("fusion_cyan", (fx, fy, cz + 0.14), 1.12, 0.025, segs=28)
    # 4 Vertical Heavy Containment Structural Struts framing the 2-storey reactor core
    for ang_d in (45, 135, 225, 315):
        a = math.radians(ang_d)
        px, py = fx + math.cos(a) * 1.28, fy + math.sin(a) * 1.28
        sb.beam_between("titanium", (px, py, d1 + 0.65), (px, py, cl - 0.65), 0.16, 0.16, tier="medium")

    # 4. WIDE INTERIOR STAIRCASE (Descending 3.60 m cleanly from Deck 2 Z=+5.20 to Deck 1 Z=+1.60!)
    #    Runs along Port Wall (X = -3.65..-1.95 m, 1.70 m wide!) from Y = -10.30 (Deck 2 top)
    #    down to Y = -15.70 (Deck 1 bottom) — 18 crisp architectural steps with illuminated risers & handrails!
    n_steps = 18
    y_top, y_bot = -10.30, -15.70
    sx_c = -2.78
    sw = 1.64
    for si in range(n_steps):
        t = (si + 0.5) / n_steps
        sz = d2 - t * (d2 - d1)
        sy = y_top + t * (y_bot - y_top)
        sb.box("int_rib_dark", (sx_c, sy, sz), (sw, 0.34, 0.09), tier="fine")
        sb.box("floor_grate", (sx_c, sy, sz + 0.05), (sw - 0.18, 0.26, 0.025), tier="fine")
        # Warm amber illuminated step nose strip for dramatic architectural clarity!
        sb.box("light_amber", (sx_c, sy - 0.16, sz + 0.03), (sw - 0.24, 0.025, 0.025), tier="raw")
    # Twin Angled Steel Stair Stringers & Brushed-Titanium Handrails
    for dx_s in (-0.82, 0.82):
        sb.beam_between("hull_dark", (sx_c + dx_s, y_top + 0.15, d2 - 0.12), (sx_c + dx_s, y_bot - 0.15, d1 - 0.08), 0.12, 0.26, tier="medium")
        sb.cyl_between("titanium", (sx_c + dx_s, y_top + 0.10, d2 + 0.98), (sx_c + dx_s, y_bot - 0.10, d1 + 0.98), 0.038, segs=10)
        for pi in range(5):
            pt = pi / 4.0
            py_p = y_top + pt * (y_bot - y_top)
            pz_p = d2 - pt * (d2 - d1)
            sb.cyl_between("titanium", (sx_c + dx_s, py_p, pz_p), (sx_c + dx_s, py_p, pz_p + 0.98), 0.028, segs=8)

    # 5. STARBOARD GLASS PERSONNEL LIFT SHAFT (X = +3.25 m, Y = -10.6 m, Z = d1..cl)
    sb.beam_between("int_rib_dark", (2.68, -11.05, d1), (2.68, -11.05, cl), 0.12, 0.12, tier="medium")
    sb.beam_between("int_rib_dark", (2.68, -10.05, d1), (2.68, -10.05, cl), 0.12, 0.12, tier="medium")
    sb.quad_plate("balcony_glass", (2.68, -11.02, d1 + 0.2), (2.68, -10.08, d1 + 0.2), (2.68, -10.08, cl - 0.2), (2.68, -11.02, cl - 0.2), thickness=0.028, tier="raw")
    sb.box("light_cool", (3.58, -10.55, d1 + 2.35), (0.12, 0.72, 0.08), tier="raw")

    # 6. HEAVY CURVED BEZIER COOLANT PIPES, DIAGNOSTIC CONSOLES & FORWARD EVA ARMORY BAY!
    # Sweeping curved coolant manifold pipes feeding the 2-storey fusion core from starboard & port walls!
    for pz_off, mat_p, rad_p in ((2.65, "pipe_copper", 0.10), (3.35, "pipe_cyan", 0.11), (6.15, "pipe_copper", 0.09), (6.85, "titanium", 0.08)):
        sb.add_pipe(
            mat_p,
            [(fx + 1.15, fy, pz_off), (2.15, fy - 0.85, pz_off + 0.15), (3.45, fy - 1.40, pz_off + 0.35), (3.72, -16.20, pz_off + 0.20)],
            radius=rad_p,
        )
    for pz_off, mat_p in ((2.50, "pipe_cyan"), (3.15, "pipe_copper")):
        sb.add_pipe(
            mat_p,
            [(fx - 1.15, fy + 0.35, pz_off), (-1.45, -11.60, pz_off + 0.25), (-1.65, -9.80, pz_off + 0.45), (-3.55, -8.80, pz_off + 0.35)],
            radius=0.095,
        )

    # Deck 1 Engineering Diagnostic Console Bank (Starboard wall X = +3.25, Y = -13.4 m)
    sb.box("int_rib_dark", (3.25, -13.40, d1 + 0.52), (0.76, 2.40, 1.04), tier="medium")
    sb.box("hull_dark", (3.42, -13.40, d1 + 1.54), (0.12, 2.15, 0.96), tier="fine")
    sb.add_uv_quad(
        "eng_diag_mfd", "mfd_screen",
        (3.34, -14.40, d1 + 1.10), (3.34, -12.40, d1 + 1.10),
        (3.34, -12.40, d1 + 1.98), (3.34, -14.40, d1 + 1.98),
        uv_rect=(0.0, 0.0, 0.5, 0.5), thickness=0.015,
    )

    # Deck 1 Forward EVA Armory & Suit Locker Bay (Y = -9.6..-3.8 m, under CIC!)
    sb.box("int_wall", (3.92, -6.70, d1 + 1.60), (0.16, 6.20, 3.20), tier="medium", mirror_x=True)
    for sx in (-1.0, 1.0):
        for ly in (-8.4, -7.1, -5.8, -4.5):
            # EVA Armored Suit Locker Alcove with backlit amber/cyan bay
            sb.box("int_rib_dark", (sx * 3.45, ly, d1 + 1.18), (0.82, 1.06, 2.36), tier="medium")
            sb.box("hull_dark", (sx * 3.22, ly, d1 + 1.18), (0.48, 0.86, 2.02), tier="fine")
            sb.box("light_warm", (sx * 3.30, ly, d1 + 2.16), (0.32, 0.68, 0.05), tier="raw")
            # Stylized stored EVA armored torso & visor helmet inside locker!
            sb.box("hull_secondary", (sx * 3.34, ly, d1 + 1.15), (0.34, 0.46, 0.68), tier="fine")
            sb.sphere("hull_primary", (sx * 3.34, ly, d1 + 1.72), 0.17, segs=12, rings=8, tier="raw")
            sb.box("optic_lens", (sx * 3.18, ly, d1 + 1.74), (0.08, 0.22, 0.12), tier="raw")

    # Open Armored Bulkhead Doorway connecting Deck 1 Engineering -> Stern Rover Hangar (Y = -16.8 m)
    sb.box("int_rib_dark", (3.00, -16.80, d1 + 1.75), (2.20, 0.52, 3.55), tier="heavy", mirror_x=True)
    sb.box("int_rib_dark", (0.0, -16.80, d2 - 0.35), (4.20, 0.52, 0.72), tier="heavy")


def build_stern_rover_hangar_and_ramp(sb: ShipBuilder, variant: str):
    """Builds the Stern Vehicle & Rover Cargo Hangar Bay (Y = -25.8..-16.8 m, 9m L x 8.2m W x 3.55m H),
    wide lowered hydraulic stern boarding ramp (Y = -25.8..-30.5 m -> Z = 0.00 m),
    detailed parked 6-wheel sci-fi reconnaissance rover, strapped crates & overhead hoist rail!
    """
    fl = 1.60
    cl = 5.15

    # 1. Ribbed Armored Hangar Bay Walls, Overhead Hoist Rail & Work Floodlights
    sb.box("int_wall", (4.05, -21.30, (fl + cl) * 0.5), (0.16, 9.20, cl - fl), tier="medium", mirror_x=True)
    for ry in (-25.2, -23.0, -20.8, -18.6):
        sb.box("int_rib_dark", (3.90, ry, (fl + cl) * 0.5), (0.34, 0.36, cl - fl), tier="medium", mirror_x=True)
        sb.box("int_rib_dark", (0.0, ry, cl - 0.14), (8.00, 0.34, 0.28), tier="medium")
        if ry > -25.0:
            sb.box("light_warm", (2.25, ry + 1.10, cl - 0.05), (1.35, 1.65, 0.06), tier="raw", mirror_x=True)
            sb.box("light_cool", (0.0, ry + 1.10, cl - 0.05), (1.20, 1.65, 0.06), tier="raw")
    # Overhead Gantry Hoist Twin I-Beam Rail & Trolley Crane
    for rx in (-1.25, 1.25):
        sb.box("hull_accent", (rx, -21.30, cl - 0.36), (0.16, 8.60, 0.24), tier="medium")
    sb.box("hull_dark", (0.0, -21.00, cl - 0.52), (2.75, 0.65, 0.26), tier="medium")
    sb.cyl("titanium", (0.0, -21.00, cl - 0.78), 0.16, 0.16, 0.36, segs=12, rot=(0, math.radians(90), 0), tier="raw")
    # Hangar Deck Guide Lines
    sb.box("hull_accent", (2.15, -21.40, fl + 0.015), (0.14, 8.20, 0.03), tier="raw", mirror_x=True)

    # 2. WIDE LOWERED HYDRAULIC STERN BOARDING RAMP (Hinged Y = -25.8, Z = 1.60 -> Ground Y = -30.4, Z = 0.00 m!)
    #    Ramp length = sqrt(4.6^2 + 1.6^2) = 4.87 m, slope angle = 19.2 deg!
    ramp_len = math.hypot(4.60, 1.60)
    ramp_ang = math.atan2(1.60, 4.60)  # +19.2 deg pitch up toward +Y
    ramp_mid = (0.0, -28.10, 0.74)
    # Main solid armored ramp deck slab + bevelled ground lip resting cleanly at Z = 0.00 m
    sb.box("hull_secondary", ramp_mid, (6.00, ramp_len, 0.22), rot=(ramp_ang, 0, 0), tier="heavy", add_collision=True)
    # Floor grate traction treads strictly on the ramp deck!
    sb.box("floor_grate", (0.0, -28.10, 0.86), (5.10, ramp_len - 0.45, 0.04), rot=(ramp_ang, 0, 0), tier="fine")
    # Ground toe-wedge touching Z = 0.00 m
    sb.box("hull_dark", (0.0, -30.52, 0.055), (6.00, 0.62, 0.11), rot=(math.radians(8), 0, 0), tier="medium")
    # Side safety curbs & amber ramp-edge guide lights
    sb.box("hull_accent", (2.82, -28.10, 0.94), (0.28, ramp_len - 0.2, 0.22), rot=(ramp_ang, 0, 0), tier="medium", mirror_x=True)
    for gi in range(4):
        gt = 0.18 + gi * 0.22
        gy = -25.80 - gt * 4.60
        gz = 1.60 - gt * 1.60 + 0.24
        sb.box("light_amber", (2.82, gy, gz), (0.10, 0.22, 0.06), rot=(ramp_ang, 0, 0), tier="raw", mirror_x=True)
    # Twin Heavy Hydraulic Ramp Actuator Struts anchoring ramp flanks to stern doorway frame!
    sb.cyl_between("hull_dark", (3.20, -25.65, 3.85), (2.95, -27.20, 2.20), 0.13, 0.13, segs=12, mirror_x=True)
    sb.cyl_between("titanium", (2.95, -27.20, 2.20), (2.85, -28.60, 0.85), 0.085, 0.085, segs=12, mirror_x=True)

    # Stern Doorway Armored Frame Pillars (between ramp X=+/-3.1 and inner thrusters X=+/-4.2!)
    sb.box("hull_secondary", (3.55, -25.75, 3.35), (1.15, 0.68, 3.65), tier="heavy", mirror_x=True)
    sb.box("hull_secondary", (0.0, -25.75, 5.02), (8.20, 0.72, 0.56), tier="heavy")

    # 3. PARKED 6-WHEEL SCI-FI RECONNAISSANCE ROVER inside Hangar Bay at (0.0, -21.8, fl)!
    #    Facing -Y (ready to roll straight down the lowered stern ramp — clearly visible in Shot 3!)
    rx, ry_c, rz = -0.25, -22.10, fl
    # 6 Rugged Wheels with dark tires, titanium hubs & independent suspension wishbone arms!
    for wx in (-1.08, 1.08):
        for wy_off in (-1.45, 0.0, 1.45):
            wy = ry_c + wy_off
            sb.cyl("tire_rubber", (rx + wx, wy, rz + 0.48), 0.48, 0.48, 0.36, segs=20, rot=(0, math.radians(90), 0), tier="raw")
            sb.cyl("titanium", (rx + wx * 1.06, wy, rz + 0.48), 0.24, 0.24, 0.32, segs=14, rot=(0, math.radians(90), 0), tier="raw")
            sb.beam_between("hull_dark", (rx + wx * 0.45, wy, rz + 0.68), (rx + wx * 0.88, wy, rz + 0.48), 0.10, 0.12, tier="fine")
    # Faceted Armored Rover Chassis & Forward Raked Cab Canopy (facing -Y toward open ramp!)
    rover_secs = [
        (ry_c - 2.15, [(rx - 0.78, rz + 0.55), (rx + 0.78, rz + 0.55), (rx + 0.86, rz + 1.05), (rx + 0.62, rz + 1.45), (rx - 0.62, rz + 1.45), (rx - 0.86, rz + 1.05)]),
        (ry_c - 0.85, [(rx - 0.88, rz + 0.55), (rx + 0.88, rz + 0.55), (rx + 0.96, rz + 1.25), (rx + 0.76, rz + 1.98), (rx - 0.76, rz + 1.98), (rx - 0.96, rz + 1.25)]),
        (ry_c + 1.65, [(rx - 0.88, rz + 0.55), (rx + 0.88, rz + 0.55), (rx + 0.96, rz + 1.25), (rx + 0.78, rz + 1.95), (rx - 0.78, rz + 1.95), (rx - 0.96, rz + 1.25)]),
        (ry_c + 2.15, [(rx - 0.82, rz + 0.62), (rx + 0.82, rz + 0.62), (rx + 0.86, rz + 1.20), (rx + 0.70, rz + 1.68), (rx - 0.70, rz + 1.68), (rx - 0.86, rz + 1.20)]),
    ]
    sb.loft_y("rover_body", rover_secs, tier="medium")
    # Rover Windshield Glass & Twin LED Headlamps (facing -Y toward stern ramp!)
    sb.quad_plate("canopy_glass", (rx - 0.60, ry_c - 1.92, rz + 1.38), (rx + 0.60, ry_c - 1.92, rz + 1.38), (rx + 0.68, ry_c - 0.95, rz + 1.92), (rx - 0.68, ry_c - 0.95, rz + 1.92), thickness=0.04, tier="raw")
    sb.box("light_warm", (rx - 0.58, ry_c - 2.16, rz + 1.02), (0.34, 0.06, 0.14), tier="raw")
    sb.box("light_warm", (rx + 0.58, ry_c - 2.16, rz + 1.02), (0.34, 0.06, 0.14), tier="raw")
    sb.box("hull_accent", (rx, ry_c + 0.25, rz + 1.32), (1.96, 2.20, 0.18), tier="fine")
    # Rover Roof Sensor / Recon Turret Pod
    sb.cyl("hull_dark", (rx, ry_c + 0.35, rz + 2.12), 0.38, 0.32, 0.32, segs=12, tier="medium")
    sb.cyl("titanium", (rx, ry_c - 0.20, rz + 2.18), 0.07, 0.06, 0.85, segs=10, rot=(math.radians(90), 0, 0), tier="raw")

    # 4. Strapped Military / Science Supply Crates along Starboard & Port Hangar Bays
    crates = [
        (2.85, -23.5, 1.15, 1.55, 1.05, "crate_olive"),
        (2.85, -21.4, 1.15, 1.45, 0.92, "crate_amber"),
        (2.85, -19.2, 1.25, 1.65, 1.18, "crate_olive"),
        (-3.00, -19.5, 1.10, 1.60, 1.05, "crate_amber"),
        (-3.00, -22.2, 1.05, 1.40, 0.88, "crate_olive"),
    ]
    for cx, cy, cw, cd, ch, cmat in crates:
        sb.box(cmat, (cx, cy, fl + ch * 0.5), (cw, cd, ch), tier="medium")
        sb.box("hull_dark", (cx, cy, fl + ch + 0.03), (cw + 0.04, 0.14, 0.06), tier="fine")
        sb.box("hull_dark", (cx, cy - cd * 0.32, fl + ch * 0.5), (cw + 0.06, 0.08, ch + 0.04), tier="fine")
        sb.box("hull_dark", (cx, cy + cd * 0.32, fl + ch * 0.5), (cw + 0.06, 0.08, ch + 0.04), tier="fine")


def build_hull_stencils(sb: ShipBuilder, variant: str):
    """Places crisp UV-mapped hull stencils (VANGUARD // VGD-01 or PATHFINDER // VGD-09,
    tactical wing numerals 01 / 09, DANGER THRUST & AIRLOCK markings) with zero Z-fighting!
    """
    is_exp = (variant == "explorer")
    main_uv = (0.0, 0.50, 1.0, 0.75) if is_exp else (0.0, 0.75, 1.0, 1.00)
    num_uv = (0.50, 0.25, 1.0, 0.50) if is_exp else (0.0, 0.25, 0.50, 0.50)
    danger_uv = (0.0, 0.0, 0.50, 0.25)
    airlock_uv = (0.50, 0.0, 1.0, 0.25)

    # 1. Port & Starboard Forward Flank Designation Plates (Y = +13.5..+22.5 m, resting cleanly outside cheek armor!)
    #    Starboard cheek surface runs from (X=6.5, Y=13.5, Z=4.72) -> (X=4.9, Y=21.5, Z=4.58)
    #    Let's place proud angled armor designation placards on Upper Bridge Side Armor (X = +/-6.88, Y = -10.5..-1.5)
    #    where surfaces are broad, clean, and prominently visible in Profile & Front 3/4 shots!
    #    Starboard facing +X: BL = -Y, BR = +Y!
    sb.add_uv_quad(
        "stencil_main_stbd", "stencil_mat",
        (6.82, -10.8, 5.75), (6.82, -2.2, 5.75),
        (6.16, -2.2, 7.65), (6.16, -10.8, 7.65),
        uv_rect=main_uv, thickness=0.04,
    )
    # Port facing -X: BL = +Y, BR = -Y!
    sb.add_uv_quad(
        "stencil_main_port", "stencil_mat",
        (-6.82, -2.2, 5.75), (-6.82, -10.8, 5.75),
        (-6.16, -10.8, 7.65), (-6.16, -2.2, 7.65),
        uv_rect=main_uv, thickness=0.04,
    )

    # 2. Forward Bow Upper Armor Tactical Designation Banner (visible in Front 3/4 shot!)
    #    Sloped bow cheek starboard (X=3.2..5.5, Y=21..28) -> facing up/outward
    sb.add_uv_quad(
        "stencil_bow_stbd", "stencil_mat",
        (6.02, 13.8, 4.92), (4.65, 20.8, 4.74),
        (2.85, 20.8, 5.18), (3.85, 13.8, 5.44),
        uv_rect=main_uv, thickness=0.035,
    )
    sb.add_uv_quad(
        "stencil_bow_port", "stencil_mat",
        (-4.65, 20.8, 4.74), (-6.02, 13.8, 4.92),
        (-3.85, 13.8, 5.44), (-2.85, 20.8, 5.18),
        uv_rect=main_uv, thickness=0.035,
    )

    # 3. Bold Wing Upper Tactical Numerals ("01" / "09") on both swept wings
    sb.add_uv_quad(
        "stencil_wing_num_stbd", "stencil_mat",
        (8.6, -19.5, 5.45), (12.4, -19.5, 4.98),
        (12.4, -15.5, 5.12), (8.6, -15.5, 5.58),
        uv_rect=num_uv, thickness=0.03,
    )
    sb.add_uv_quad(
        "stencil_wing_num_port", "stencil_mat",
        (-12.4, -19.5, 4.98), (-8.6, -19.5, 5.45),
        (-8.6, -15.5, 5.58), (-12.4, -15.5, 5.12),
        uv_rect=num_uv, thickness=0.03,
    )

    # 4. Stern Thruster Cowling `DANGER THRUST` Warning Stencils & Stern `AIRLOCK` Header
    sb.add_uv_quad(
        "stencil_danger_stbd", "stencil_mat",
        (12.45, -24.2, 3.15), (12.45, -20.8, 3.15),
        (12.45, -20.8, 4.55), (12.45, -24.2, 4.55),
        uv_rect=danger_uv, thickness=0.035,
    )
    sb.add_uv_quad(
        "stencil_danger_port", "stencil_mat",
        (-12.45, -20.8, 3.15), (-12.45, -24.2, 3.15),
        (-12.45, -24.2, 4.55), (-12.45, -20.8, 4.55),
        uv_rect=danger_uv, thickness=0.035,
    )
    # Stern Hangar Airlock Header above rear ramp (facing -Y: BL = -X, BR = +X!)
    sb.add_uv_quad(
        "stencil_airlock_aft", "stencil_mat",
        (-2.25, -26.14, 4.82), (2.25, -26.14, 4.82),
        (2.25, -26.14, 5.64), (-2.25, -26.14, 5.64),
        uv_rect=airlock_uv, thickness=0.03,
    )


# ---------------------------------------------------------------------------
# 6. Full Build, GLB/Collision Export & Manifest Verification Pipeline
# ---------------------------------------------------------------------------

def build_variant(variant: str, out_dir: Path, ui_path: Path, stencil_path: Path) -> dict:
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene

    mats = build_materials(variant, ui_path, stencil_path)
    sb = ShipBuilder(mats, root_name=f"Vanguard_{variant}")

    build_forward_wedge_bow(sb, variant)
    build_central_watertight_hull_and_wings(sb, variant)
    build_quad_fusion_thrusters(sb)
    build_modular_hardpoints(sb, variant)
    build_articulated_landing_gear(sb)
    build_deck2_command_bridge(sb)
    build_deck2_tactical_cic(sb)
    build_two_deck_engineering_and_stairwell(sb)
    build_stern_rover_hangar_and_ramp(sb, variant)
    build_hull_stencils(sb, variant)

    visual_objs, total_tris = sb.finalize_meshes()

    min_co = Vector((1e9, 1e9, 1e9))
    max_co = Vector((-1e9, -1e9, -1e9))
    for obj in visual_objs:
        if obj.type != "MESH":
            continue
        for corner in obj.bound_box:
            wc = obj.matrix_world @ Vector(corner)
            min_co.x = min(min_co.x, wc.x)
            min_co.y = min(min_co.y, wc.y)
            min_co.z = min(min_co.z, wc.z)
            max_co.x = max(max_co.x, wc.x)
            max_co.y = max(max_co.y, wc.y)
            max_co.z = max(max_co.z, wc.z)
    dims = max_co - min_co

    blend_path = out_dir / f"vanguard_{variant}.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))

    glb_path = out_dir / f"vanguard_{variant}.glb"
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.export_scene.gltf(
        filepath=str(glb_path),
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
    )

    col_tris = 0
    col_path = None
    if variant == "corvette":
        col_me = bpy.data.meshes.new("vanguard_corvette_collision")
        bmesh.ops.recalc_face_normals(sb.collision_bm, faces=sb.collision_bm.faces)
        sb.collision_bm.to_mesh(col_me)
        col_me.calc_loop_triangles()
        col_tris = len(col_me.loop_triangles)
        col_obj = bpy.data.objects.new("UCX_vanguard_corvette", col_me)
        scene.collection.objects.link(col_obj)
        bpy.ops.object.select_all(action="DESELECT")
        col_obj.select_set(True)
        bpy.context.view_layer.objects.active = col_obj
        col_path = out_dir / "vanguard_corvette_c.glb"
        bpy.ops.export_scene.gltf(
            filepath=str(col_path),
            export_format="GLB",
            use_selection=True,
            export_materials="NONE",
        )
        bpy.data.objects.remove(col_obj, do_unlink=True)
    sb.collision_bm.free()

    elapsed = time.time() - t0
    print(
        f"[vanguard] Built variant={variant!r}: {total_tris:,} tris | "
        f"dims L={dims.y:.2f}m x W={dims.x:.2f}m x H={dims.z:.2f}m | "
        f"Z=[{min_co.z:.2f}, {max_co.z:.2f}] | {elapsed:.1f}s -> {glb_path.name}",
        flush=True,
    )
    return {
        "variant": variant,
        "designation": "PATHFINDER // VGD-09" if variant == "explorer" else "VANGUARD // VGD-01",
        "glb": glb_path.name,
        "collision_glb": col_path.name if col_path else None,
        "blend": blend_path.name,
        "triangles": total_tris,
        "collision_triangles": col_tris,
        "mesh_objects": len(visual_objs),
        "dimensions_m": {
            "length_y": round(dims.y, 2),
            "width_x": round(dims.x, 2),
            "height_z": round(dims.z, 2),
        },
        "bounds_m": {
            "min": [round(min_co.x, 2), round(min_co.y, 2), round(min_co.z, 2)],
            "max": [round(max_co.x, 2), round(max_co.y, 2), round(max_co.z, 2)],
        },
    }


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Build Vanguard 65m Stealth Corvette & Pathfinder Explorer.")
    parser.add_argument("--out-dir", default="SourceAssets/generated/ship_vanguard")
    parser.add_argument("--variant", default="both", choices=("corvette", "explorer", "both"))
    args = parser.parse_args(argv)

    out_dir = (PROJECT / args.out_dir).resolve() if not os.path.isabs(args.out_dir) else Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    ui_path, stencil_path = ensure_pil_textures(out_dir)
    variants = ["corvette", "explorer"] if args.variant == "both" else [args.variant]
    results = {}
    for v in variants:
        results[v] = build_variant(v, out_dir, ui_path, stencil_path)

    manifest = {
        "ship_class": "Vanguard 65m Multi-Deck Angular Stealth Corvette & Deep-Space Escort",
        "manufacturer": "Vanguard Aerospace Systems (High-Concept Stealth Wedge Design Language)",
        "coordinate_system": {"forward": "+Y", "starboard": "+X", "up": "+Z", "ground_z_m": 0.0},
        "variants": results,
        "walkable_interiors": {
            "watertight_min_wall_thickness_m": 0.65,
            "deck_2_command_bridge": {
                "y_range_m": [-1.80, 8.20],
                "length_m": 10.00,
                "clear_width_m": 7.50,
                "floor_z_m": 5.80,
                "ceiling_z_m": 9.00,
                "headroom_m": 3.20,
                "bow_prow_ahead_m": 30.80,
                "features": [
                    "wraparound_faceted_armored_canopy",
                    "elevated_captain_command_chair_dais",
                    "flanking_helm_and_tactical_stations",
                    "6_patterned_mfd_screens",
                    "recessed_cove_lighting_and_bulkhead_ribs",
                ],
            },
            "deck_2_tactical_cic": {
                "y_range_m": [-9.80, -1.80],
                "length_m": 8.00,
                "clear_width_m": 7.50,
                "floor_z_m": 5.20,
                "ceiling_z_m": 8.40,
                "headroom_m": 3.20,
                "features": [
                    "3d_holographic_orbital_star_system_table",
                    "4_flanking_tactical_wall_displays",
                    "dark_brushed_titanium_seam_ribs",
                    "open_balcony_overlook_to_engineering",
                ],
            },
            "two_deck_engineering_and_stairwell": {
                "y_range_m": [-16.80, -9.80],
                "forward_eva_armory_y_range_m": [-9.80, -3.50],
                "floor_deck1_z_m": 1.60,
                "floor_deck2_z_m": 5.20,
                "ceiling_z_m": 8.40,
                "double_height_m": 6.80,
                "stair_rise_m": 3.60,
                "stair_steps": 18,
                "features": [
                    "two_storey_cobalt_cyan_fusion_core",
                    "upper_glass_balcony_railings",
                    "wide_18_step_interior_staircase",
                    "glass_personnel_lift_shaft",
                    "bezier_coolant_pipe_manifolds",
                    "eva_suit_armory_lockers",
                ],
            },
            "deck_1_stern_rover_hangar": {
                "y_range_m": [-25.80, -16.80],
                "length_m": 9.00,
                "clear_width_m": 8.10,
                "floor_z_m": 1.60,
                "ceiling_z_m": 5.15,
                "headroom_m": 3.55,
                "lowered_stern_ramp_y_range_m": [-30.50, -25.80],
                "features": [
                    "wide_lowered_hydraulic_stern_ramp",
                    "parked_6_wheel_recon_rover",
                    "overhead_hoist_rail",
                    "strapped_supply_crates",
                ],
            },
        },
        "modular_hardpoints": {
            "dorsal_bow": {
                "corvette": "recessed_twin_railgun_capital_turret",
                "explorer": "rotating_quantum_sensor_telescope_observatory_dome",
            },
            "ventral_belly": {
                "corvette": "recessed_twin_barrel_point_defense_turret",
                "explorer": "articulated_ventral_survey_probe_deployment_bay",
            },
            "flank_bays": {
                "corvette": "recessed_vls_missile_cells",
                "explorer": "cryogenic_sample_tanks_and_deep_space_comms_dish",
            },
        },
        "textures": {
            "bridge_ui_atlas": ui_path.name,
            "hull_stencil_atlas": stencil_path.name,
        },
    }
    manifest_path = out_dir / "vanguard_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"[vanguard] Wrote manifest -> {manifest_path}", flush=True)


if __name__ == "__main__":
    main()
