#!/usr/bin/env python3
"""Builds the "Ironclad" Heavy Industrial Cargo Hauler (HVY-07) & Deep-Core Mining Tug (MIN-04).

Second distinct SpaceGame ship manufacturer architecture (Drake / Nostromo / Firefly
brutalist heavy-industry design language — chunky, utilitarian, exposed hydraulics &
trusses, completely distinct from the sleek white Wyvern military gunship).

Key Features:
  - True High-Poly Nanite-Tier geometry (~200k-250k tris) with BEVEL + WEIGHTED_NORMAL
    modifiers, real Bezier hydraulic pipe bundles, riveted armor plates, recessed panel
    grooves, articulated 4-foot landing gear, and multi-petal vectoring thruster nozzles.
  - Real 2K scanned PBR materials via `loc_kit.pbr_materials` (weathered ochre/yellow &
    slate `painted_steel`, `brushed_titanium`, `dark_metal`, `corrugated_rust` accents,
    `rusty_grate` strictly on floor grates/ramps, `interior_plaster`, matte `canvas_tarp`
    on seats & bunks; zero glossy plastic, Coat Weight = 0.0).
  - 100% Navigable Watertight Multi-Room Interiors (>= 0.45 m hull walls, >= 2.5 m
    headroom throughout):
      1. Cavernous Aft Cargo Hold (14.0 m x 7.6 m x 4.25 m) with lowered hydraulic ramp,
         ribbed armored walls, overhead yellow gantry hoist crane, strapped ISO containers,
         catwalk mezzanine, floor tie-down tracks, and illuminated cargo manifest terminal.
      2. Midship Crew Airlock, Engineering & Mess Corridor (6.0 m x 6.4 m x 2.85 m) with
         exposed fusion power conduits, spoked valve bank, galley counter, fold-down mess
         table, double crew bunks, and EVA suit locker.
      3. Forward Panoramic Industrial Bridge (4.4 m x 5.4 m x 2.70 m) with dual matte-fabric
         pilot seats + 5-point harnesses, flight yokes/throttles, 4 crisp patterned MFD
         telemetry screens, overhead toggle breaker panels, and strutted armored viewport.
  - Modular Role Variant (`--variant miner`): swaps forward winch booms for twin rotary
    plasma mining laser booms, mounts dorsal ore-refinery hopper pod, swaps cargo pods to
    ore silos, and applies high-vis Hazard Yellow / Deep Charcoal mining livery.

Exports (into `--out-dir`, default `SourceAssets/generated/ship_ironclad`):
  - ironclad_mfd_ui.png      (2048x1024 industrial cockpit & cargo MFD UI atlas)
  - ironclad_stencils.png    (2048x2048 hull stencils & hazard chevron atlas)
  - ironclad_hauler.glb      (high-poly visual mesh)
  - ironclad_hauler_c.glb    (clean low-poly collision mesh)
  - ironclad_hauler.blend    (saved scene with full Cycles PBR node graphs)
  - ironclad_miner.glb       (high-poly mining tug variant)
  - ironclad_miner.blend     (saved mining variant scene)
  - ironclad_manifest.json   (tri counts, dimensions, room clearances, hardpoints)

Usage (via AWS 96-core worker):
  python3 Tools/cloud_blender.py blender Tools/blender/make_ironclad_hauler.py \
      --sync-out SourceAssets/generated/ship_ironclad \
      -- --out-dir SourceAssets/generated/ship_ironclad --variant both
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
# 1. Crisp 2K PIL Texture Generator (MFD Telemetry UI + Hull Stencil Atlas)
# ---------------------------------------------------------------------------

_PIL_GEN_SCRIPT = r'''
import math
import os
import sys
from PIL import Image, ImageDraw

out_dir = sys.argv[1]
os.makedirs(out_dir, exist_ok=True)

# Clean crisp 5x7 industrial geometric block font for guaranteed razor-sharp text
# on headless Linux machines even with zero installed system TTF fonts.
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
    "P": ["11110","10001","10001","11110","10000","10000","10000"],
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

def draw_block_text(dr, x, y, text, scale=4, color=(255, 190, 48), bold=True):
    cx = x
    for ch in text.upper():
        grid = FONT_5X7.get(ch, FONT_5X7[" "])
        for r, row in enumerate(grid):
            for c, bit in enumerate(row):
                if bit == "1":
                    px = cx + c * scale
                    py = y + r * scale
                    pad = 1 if (bold and scale >= 4) else 0
                    dr.rectangle([px, py, px + scale - 1 + pad, py + scale - 1 + pad], fill=color)
        cx += 6 * scale


# ---------------------------------------------------------------------------
# A. 2048x1024 Industrial MFD Telemetry Screen Atlas (4 distinct 1024x512 panels)
#   UV Quadrants:
#     Top-Left     (U 0..0.5, V 0.5..1.0): REACTOR & THRUSTER VECTOR TELEMETRY
#     Top-Right    (U 0.5..1, V 0.5..1.0): NAV ATTITUDE / ARTIFICIAL HORIZON & LIDAR
#     Bottom-Left  (U 0..0.5, V 0.0..0.5): CARGO BAY MANIFEST & MASS BALANCE
#     Bottom-Right (U 0.5..1, V 0.0..0.5): COMMS / DEEP-CORE ORE SCANNER & HULL STATUS
# ---------------------------------------------------------------------------

W, H = 2048, 1024
im = Image.new("RGB", (W, H), (8, 15, 19))
dr = ImageDraw.Draw(im)

BG_DARK = (9, 17, 21)
GRID_COL = (18, 42, 48)
AMBER = (255, 176, 36)
AMBER_DIM = (145, 92, 20)
CYAN = (56, 224, 238)
CYAN_DIM = (24, 112, 128)
GREEN = (72, 232, 118)
RED = (245, 68, 52)
WHITE = (224, 236, 238)

def draw_panel_frame(ox, oy, pw, ph, title, accent=AMBER):
    dr.rectangle([ox, oy, ox + pw - 1, oy + ph - 1], fill=BG_DARK)
    # Subtle CRT scanline & tactical grid
    for gx in range(ox + 32, ox + pw, 48):
        dr.line([(gx, oy + 58), (gx, oy + ph - 16)], fill=GRID_COL, width=1)
    for gy in range(oy + 64, oy + ph, 48):
        dr.line([(ox + 16, gy), (ox + pw - 16, gy)], fill=GRID_COL, width=1)
    for sy in range(oy, oy + ph, 6):
        dr.line([(ox, sy), (ox + pw, sy)], fill=(6, 12, 15), width=1)
    # Outer bezel border & header bar
    dr.rectangle([ox + 8, oy + 8, ox + pw - 9, oy + ph - 9], outline=accent, width=4)
    dr.rectangle([ox + 12, oy + 12, ox + pw - 13, oy + 58], fill=(18, 30, 34))
    dr.line([(ox + 12, oy + 58), (ox + pw - 12, oy + 58)], fill=accent, width=3)
    draw_block_text(dr, ox + 26, oy + 22, title, scale=3, color=accent)
    # Status indicator pills top-right
    dr.rectangle([ox + pw - 120, oy + 20, ox + pw - 26, oy + 48], outline=GREEN, width=2)
    draw_block_text(dr, ox + pw - 108, oy + 26, "NOM", scale=2, color=GREEN)

# ---- PANEL 1 (Top-Left: 0,0 -> 1024,512): REACTOR & THRUSTER VECTOR ----
draw_panel_frame(0, 0, 1024, 512, "IRONCLAD // REACTOR + THRUSTERS", AMBER)
# Left side: Twin vertical thruster vector gauges
for idx, (label, pct, col) in enumerate([
    ("PORT NAC", 0.86, AMBER),
    ("STBD NAC", 0.84, AMBER),
    ("VTOL FWD", 0.62, CYAN),
    ("VTOL AFT", 0.68, CYAN),
    ("CORE MW",  0.91, GREEN),
]):
    bx = 42 + idx * 105
    by_top, by_bot = 110, 410
    dr.rectangle([bx, by_top, bx + 64, by_bot], outline=CYAN_DIM, width=3)
    # Segmented LED bars
    segs = 14
    lit = int(segs * pct)
    for s in range(segs):
        sy2 = by_bot - 6 - s * 20
        sy1 = sy2 - 14
        scol = col if s < lit else (16, 30, 34)
        if s >= 12 and s < lit:
            scol = RED
        dr.rectangle([bx + 8, sy1, bx + 56, sy2], fill=scol)
    draw_block_text(dr, bx - 4, 424, label[:4], scale=2, color=WHITE)
    draw_block_text(dr, bx + 4, 448, f"{int(pct*100)}%", scale=2, color=col)

# Right side: Circular Fusion Reactor Core Oscilloscope + thermal readout
cx, cy = 770, 235
for r in (135, 102, 68, 34):
    dr.ellipse([cx - r, cy - r, cx + r, cy + r], outline=AMBER_DIM if r > 70 else AMBER, width=3)
dr.line([(cx - 148, cy), (cx + 148, cy)], fill=AMBER_DIM, width=2)
dr.line([(cx, cy - 148), (cx, cy + 148)], fill=AMBER_DIM, width=2)
# Reactor plasma sine wave across circle
pts = []
for i in range(0, 240, 4):
    px = cx - 120 + i
    py = cy + int(math.sin(i * 0.085) * 42 + math.cos(i * 0.21) * 18)
    pts.append((px, py))
dr.line(pts, fill=CYAN, width=4)
draw_block_text(dr, 610, 405, "CORE TEMP 684K // NOMINAL", scale=2, color=GREEN)
draw_block_text(dr, 610, 438, "FUEL MASS 48.2T // HYD 240BAR", scale=2, color=AMBER)

# ---- PANEL 2 (Top-Right: 1024,0 -> 2048,512): NAV ATTITUDE & HORIZON ----
draw_panel_frame(1024, 0, 1024, 512, "NAV // ATTITUDE + FLIGHT PATH", CYAN)
hcx, hcy = 1024 + 512, 275
# Heading tape top
dr.rectangle([1024 + 160, 74, 1024 + 864, 114], outline=CYAN_DIM, width=2)
for tick_x in range(1024 + 180, 1024 + 850, 40):
    th = 16 if ((tick_x - 1024) % 80 == 20) else 8
    dr.line([(tick_x, 114 - th), (tick_x, 114)], fill=CYAN, width=2)
draw_block_text(dr, hcx - 68, 80, "HDG 214", scale=3, color=AMBER)
# Artificial horizon wings & pitch ladder
dr.line([(hcx - 260, hcy), (hcx - 68, hcy)], fill=CYAN, width=5)
dr.line([(hcx + 68, hcy), (hcx + 260, hcy)], fill=CYAN, width=5)
for dy in (-100, -50, 50, 100):
    lw = 95 if abs(dy) == 50 else 55
    c_p = CYAN if dy < 0 else AMBER
    dr.line([(hcx - 68 - lw, hcy + dy), (hcx - 68, hcy + dy)], fill=c_p, width=3)
    dr.line([(hcx + 68, hcy + dy), (hcx + 68 + lw, hcy + dy)], fill=c_p, width=3)
# Center flight path vector reticle
dr.ellipse([hcx - 32, hcy - 32, hcx + 32, hcy + 32], outline=GREEN, width=4)
dr.line([(hcx - 58, hcy), (hcx - 32, hcy)], fill=GREEN, width=4)
dr.line([(hcx + 32, hcy), (hcx + 58, hcy)], fill=GREEN, width=4)
dr.line([(hcx, hcy - 54), (hcx, hcy - 32)], fill=GREEN, width=4)
# Left speed tape & Right altitude tape
dr.rectangle([1024 + 42, 130, 1024 + 178, 440], outline=CYAN_DIM, width=3)
draw_block_text(dr, 1024 + 56, 146, "SPD", scale=3, color=CYAN)
draw_block_text(dr, 1024 + 54, 254, "000", scale=4, color=GREEN)
draw_block_text(dr, 1024 + 56, 396, "M/S", scale=2, color=CYAN_DIM)

dr.rectangle([2048 - 178, 130, 2048 - 42, 440], outline=CYAN_DIM, width=3)
draw_block_text(dr, 2048 - 164, 146, "ALT", scale=3, color=CYAN)
draw_block_text(dr, 2048 - 164, 254, "0.0", scale=4, color=AMBER)
draw_block_text(dr, 2048 - 166, 396, "GEAR DN", scale=2, color=GREEN)
draw_block_text(dr, 1024 + 275, 456, "VTOL LOCKED // PAD-01 ALIGNED", scale=2, color=AMBER)

# ---- PANEL 3 (Bottom-Left: 0,512 -> 1024,1024): CARGO BAY MANIFEST ----
draw_panel_frame(0, 512, 1024, 512, "CARGO BAY // MANIFEST + MASS", AMBER)
# Top-down hold schematic on left
hx1, hy1, hx2, hy2 = 52, 594, 460, 972
dr.rectangle([hx1, hy1, hx2, hy2], outline=CYAN, width=4)
# Ramp indicator at bottom
dr.rectangle([hx1 + 52, hy2 - 14, hx2 - 52, hy2 + 12], fill=AMBER)
draw_block_text(dr, hx1 + 98, hy2 - 40, "RAMP OPEN", scale=2, color=AMBER)
# 3 Strapped ISO Containers
pods = [
    (hx1 + 26, hy1 + 110, hx1 + 168, hy1 + 275, "ISO-01", "18.4T", GREEN),
    (hx2 - 168, hy1 + 110, hx2 - 26, hy1 + 275, "ISO-02", "22.1T", GREEN),
    (hx2 - 168, hy1 + 20, hx2 - 26, hy1 + 96, "ISO-03", "11.5T", AMBER),
]
for px1, py1, px2, py2, pid, wt, col in pods:
    dr.rectangle([px1, py1, px2, py2], fill=(22, 46, 40), outline=col, width=4)
    draw_block_text(dr, px1 + 14, py1 + 16, pid, scale=2, color=col)
    draw_block_text(dr, px1 + 14, py1 + 42, wt, scale=2, color=WHITE)
# Center walkway dashed lines
for wy in range(hy1 + 24, hy2 - 48, 28):
    dr.line([(256, wy), (256, wy + 14)], fill=AMBER_DIM, width=3)

# Right side: Manifest readout table & Mass balance bars
rows = [
    ("BAY LOCKS", "MAG-SEALED", GREEN),
    ("GANTRY",    "STOWED FWD", CYAN),
    ("POD 01",    "REFINED TI", WHITE),
    ("POD 02",    "IND PARTS",  WHITE),
    ("POD 03",    "HYD CELLS",  AMBER),
    ("TOTAL",     "52.0 / 90T", AMBER),
]
for i, (k, v, c) in enumerate(rows):
    ry = 602 + i * 52
    dr.rectangle([500, ry, 980, ry + 40], fill=(14, 26, 30), outline=GRID_COL, width=2)
    draw_block_text(dr, 514, ry + 11, k, scale=2, color=CYAN)
    draw_block_text(dr, 725, ry + 11, v, scale=2, color=c)
# Trim balance gauge bottom right
dr.rectangle([500, 926, 980, 968], outline=AMBER, width=3)
dr.rectangle([506, 932, 785, 962], fill=GREEN)
draw_block_text(dr, 804, 939, "CG OK", scale=2, color=GREEN)

# ---- PANEL 4 (Bottom-Right: 1024,512 -> 2048,1024): SCANNER & HULL SCHEMATIC ----
draw_panel_frame(1024, 512, 1024, 512, "SENSORS // SONAR + HULL INTEGRITY", CYAN)
# Left: Polar radar / asteroid sonar sweep
rcx, rcy = 1024 + 250, 512 + 286
for r in (165, 122, 80, 40):
    dr.ellipse([rcx - r, rcy - r, rcx + r, rcy + r], outline=CYAN_DIM, width=2)
dr.line([(rcx - 175, rcy), (rcx + 175, rcy)], fill=CYAN_DIM, width=2)
dr.line([(rcx, rcy - 175), (rcx, rcy + 175)], fill=CYAN_DIM, width=2)
# Sweep wedge line & blips
dr.line([(rcx, rcy), (rcx + 122, rcy - 110)], fill=GREEN, width=4)
for bx, by, bc in [(rcx + 68, rcy - 54, AMBER), (rcx - 95, rcy - 42, CYAN), (rcx + 32, rcy + 92, RED)]:
    dr.ellipse([bx - 8, by - 8, bx + 8, by + 8], fill=bc)
    dr.ellipse([bx - 16, by - 16, bx + 16, by + 16], outline=bc, width=2)

# Right: Top-down Ironclad heavy hauler hull schematic + health bars
scx, scy = 1024 + 740, 512 + 245
# Main fuselage box + twin nacelles silhouette
dr.rectangle([scx - 56, scy - 125, scx + 56, scy + 115], outline=GREEN, width=4, fill=(14, 42, 34))
dr.rectangle([scx - 145, scy - 45, scx - 86, scy + 95], outline=GREEN, width=4, fill=(14, 42, 34))
dr.rectangle([scx + 86, scy - 45, scx + 145, scy + 95], outline=GREEN, width=4, fill=(14, 42, 34))
dr.line([(scx - 86, scy + 22), (scx - 56, scy + 22)], fill=CYAN, width=6)
dr.line([(scx + 56, scy + 22), (scx + 86, scy + 22)], fill=CYAN, width=6)
# Forward booms
dr.rectangle([scx - 42, scy - 165, scx - 24, scy - 125], outline=AMBER, width=3)
dr.rectangle([scx + 24, scy - 165, scx + 42, scy - 125], outline=AMBER, width=3)
draw_block_text(dr, 1024 + 540, 512 + 412, "ARMOR 100% // AIRLOCK SEALED", scale=2, color=GREEN)
draw_block_text(dr, 1024 + 540, 512 + 448, "COMMS LINK // ORBITAL RELAY OK", scale=2, color=CYAN)

mfd_path = os.path.join(out_dir, "ironclad_mfd_ui.png")
im.save(mfd_path, "PNG")
print(f"[pil_gen] wrote {mfd_path} ({W}x{H})", flush=True)


# ---------------------------------------------------------------------------
# B. 2048x2048 Hull Stencils & Hazard Chevron Atlas
#   Layout (in Blender UV: V=1 is top of image, V=0 is bottom of image):
#     Row 0 (y=0..512,    V=0.75..1.00): "IRONCLAD // HVY-07" (dark slate backing, yellow/white stencil)
#     Row 1 (y=512..1024, V=0.50..0.75): "IRONCLAD // MIN-04" (charcoal backing, hazard yellow stencil)
#     Row 2 (y=1024..1536,V=0.25..0.50): Left: "CARGO BAY 01" | Right: "DANGER THRUST"
#     Row 3 (y=1536..2048,V=0.00..0.25): Left (U 0..0.5): High-contrast Diagonal Hazard Chevrons
#                                        Right (U 0.5..1.0): ISO Container Stencils "01" / "02" / "03"
# ---------------------------------------------------------------------------

S = 2048
st = Image.new("RGB", (S, S), (46, 52, 58))
sdr = ImageDraw.Draw(st)

def draw_hazard_band(d, x1, y1, x2, y2, stripe_w=46, y_col=(224, 158, 22), b_col=(26, 28, 30)):
    d.rectangle([x1, y1, x2, y2], fill=y_col)
    h = y2 - y1
    for sx in range(x1 - h, x2 + h, stripe_w * 2):
        poly = [(sx, y2), (sx + stripe_w, y2), (sx + stripe_w + h, y1), (sx + h, y1)]
        d.polygon(poly, fill=b_col)
    # Clip clean border
    d.rectangle([x1, y1, x2, y2], outline=(24, 26, 28), width=6)

# Row 0: IRONCLAD // HVY-07 (Freighter Hauler Hull Stencil)
sdr.rectangle([0, 0, 2048, 512], fill=(42, 48, 55))
draw_hazard_band(sdr, 24, 24, 2024, 92, stripe_w=38)
draw_hazard_band(sdr, 24, 420, 2024, 488, stripe_w=38)
sdr.rectangle([24, 108, 2024, 404], fill=(38, 44, 50), outline=(218, 152, 26), width=8)
draw_block_text(sdr, 95, 148, "IRONCLAD // HVY-07", scale=17, color=(236, 232, 220))
draw_block_text(sdr, 105, 315, "HEAVY INDUSTRIAL CARGO HAULER // MAX LOAD 90T", scale=6, color=(224, 160, 28))

# Row 1: IRONCLAD // MIN-04 (Deep-Core Mining Tug Hull Stencil)
sdr.rectangle([0, 512, 2048, 1024], fill=(30, 32, 36))
draw_hazard_band(sdr, 24, 536, 2024, 604, stripe_w=38, y_col=(240, 174, 18))
draw_hazard_band(sdr, 24, 932, 2024, 1000, stripe_w=38, y_col=(240, 174, 18))
sdr.rectangle([24, 620, 2024, 916], fill=(28, 30, 34), outline=(240, 174, 18), width=8)
draw_block_text(sdr, 95, 660, "IRONCLAD // MIN-04", scale=17, color=(244, 178, 22))
draw_block_text(sdr, 105, 826, "DEEP-CORE ASTEROID MINING TUG // PLASMA DRILL", scale=6, color=(232, 232, 226))

# Row 2 Left: CARGO BAY / SEC-01
sdr.rectangle([0, 1024, 1024, 1536], fill=(46, 52, 58))
sdr.rectangle([24, 1048, 1000, 1512], fill=(40, 46, 52), outline=(224, 160, 28), width=10)
draw_block_text(sdr, 72, 1120, "CARGO BAY", scale=16, color=(234, 168, 28))
draw_block_text(sdr, 84, 1300, "HOLD 01 // MAG-LOCK", scale=7, color=(226, 224, 214))

# Row 2 Right: DANGER THRUST
sdr.rectangle([1024, 1024, 2048, 1536], fill=(182, 52, 28))
draw_hazard_band(sdr, 1044, 1044, 2028, 1116, stripe_w=36)
draw_hazard_band(sdr, 1044, 1444, 2028, 1516, stripe_w=36)
sdr.rectangle([1044, 1130, 2028, 1430], fill=(32, 34, 38), outline=(232, 82, 42), width=8)
draw_block_text(sdr, 1098, 1175, "DANGER THRUST", scale=11, color=(244, 184, 28))
draw_block_text(sdr, 1132, 1315, "STAND CLEAR // EXHAUST", scale=6, color=(236, 230, 220))

# Row 3 Left (U 0..0.5, V 0..0.25): Pure seamless-ish diagonal hazard chevron strip
draw_hazard_band(sdr, 0, 1536, 1024, 2048, stripe_w=56, y_col=(232, 162, 20), b_col=(28, 30, 32))

# Row 3 Right (U 0.5..1.0, V 0..0.25): Container numbers 01 / 02 / 03
sdr.rectangle([1024, 1536, 2048, 2048], fill=(42, 48, 54))
for idx, (num, sub, bg) in enumerate([
    ("01", "ORE", (56, 76, 92)),
    ("02", "IND", (128, 62, 38)),
    ("03", "HYD", (62, 78, 56)),
]):
    x1 = 1036 + idx * 334
    x2 = x1 + 318
    sdr.rectangle([x1, 1560, x2, 2024], fill=bg, outline=(228, 166, 28), width=8)
    draw_block_text(sdr, x1 + 48, 1645, num, scale=18, color=(238, 234, 224))
    draw_block_text(sdr, x1 + 58, 1855, sub, scale=10, color=(234, 174, 32))

stencil_path = os.path.join(out_dir, "ironclad_stencils.png")
st.save(stencil_path, "PNG")
print(f"[pil_gen] wrote {stencil_path} ({S}x{S})", flush=True)
'''


def ensure_pil_textures(out_dir: Path) -> tuple[Path, Path]:
    """Generates crisp 2K PIL MFD UI & Hull Stencil PNGs via system python3 (or local PIL)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    mfd_path = out_dir / "ironclad_mfd_ui.png"
    stencil_path = out_dir / "ironclad_stencils.png"
    # Always regenerate so script edits stay in sync cleanly
    try:
        import PIL  # noqa: F401
        ns: dict = {}
        old_argv = sys.argv
        sys.argv = ["pil_gen", str(out_dir)]
        try:
            exec(_PIL_GEN_SCRIPT, ns)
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
    assert mfd_path.exists() and stencil_path.exists(), "Failed to generate PIL textures!"
    return mfd_path, stencil_path


# ---------------------------------------------------------------------------
# 2. Material Palette (100% Real 2K Scanned PBR + Crisp UV Stencils & MFDs)
# ---------------------------------------------------------------------------

def _make_mfd_material(name: str, mfd_path: Path):
    """Creates a crisp self-illuminated matte-glass CRT/LCD MFD telemetry material."""
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (520, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (180, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.location = (-260, 40)
    tex.image = _load_image_cached(mfd_path, colorspace="sRGB", pack=True)
    tex.extension = "CLIP"

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-520, 40)
    nt.links.new(tc.outputs["UV"], tex.inputs["Vector"])

    # Dark screen surface + crisp emissive telemetry graphics (NEVER blown-out white!)
    bsdf.inputs["Base Color"].default_value = (0.015, 0.024, 0.028, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.24
    bsdf.inputs["Metallic"].default_value = 0.0
    if bsdf.inputs.get("Specular IOR Level"):
        bsdf.inputs["Specular IOR Level"].default_value = 0.45
    if bsdf.inputs.get("Coat Weight"):
        bsdf.inputs["Coat Weight"].default_value = 0.0
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 2.6
    return mat


def _make_stencil_material(name: str, stencil_path: Path, wear: float = 0.42):
    """Creates a weathered satin-matte hull stencil material driven by our 2K stencil atlas."""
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
    tc.location = (-580, 120)
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.location = (-260, 180)
    tex.image = _load_image_cached(stencil_path, colorspace="sRGB", pack=True)
    nt.links.new(tc.outputs["UV"], tex.inputs["Vector"])

    # Subtle grime/wear breakup so stencils feel painted on real weathered steel
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    geom.location = (-580, -140)
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-320, -140)
    noise.inputs["Scale"].default_value = 6.5
    noise.inputs["Detail"].default_value = 6.0
    noise.inputs["Roughness"].default_value = 0.7
    nt.links.new(geom.outputs["Position"], noise.inputs["Vector"])

    mix_c = nt.nodes.new("ShaderNodeMix")
    mix_c.data_type = "RGBA"
    mix_c.blend_type = "MULTIPLY"
    mix_c.location = (40, 160)
    mix_c.inputs[0].default_value = 0.30 * wear
    nt.links.new(tex.outputs["Color"], mix_c.inputs[6])
    mix_c.inputs[7].default_value = (0.62, 0.58, 0.52, 1.0)
    nt.links.new(mix_c.outputs[2], bsdf.inputs["Base Color"])

    # Satin-matte roughness (0.56-0.68), zero glossy coat
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.location = (40, -80)
    mr.inputs["From Min"].default_value = 0.2
    mr.inputs["From Max"].default_value = 0.8
    mr.inputs["To Min"].default_value = 0.54
    mr.inputs["To Max"].default_value = 0.72
    nt.links.new(noise.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])

    bsdf.inputs["Metallic"].default_value = 0.14
    if bsdf.inputs.get("Specular IOR Level"):
        bsdf.inputs["Specular IOR Level"].default_value = 0.40
    if bsdf.inputs.get("Coat Weight"):
        bsdf.inputs["Coat Weight"].default_value = 0.0

    # Micro bump
    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (60, -280)
    bump.inputs["Strength"].default_value = 0.16
    bump.inputs["Distance"].default_value = 0.008
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def build_materials(variant: str, mfd_path: Path, stencil_path: Path) -> dict[str, bpy.types.Material]:
    """Builds the full real-scanned 2K PBR material library for Hauler or Mining Tug."""
    is_miner = (variant == "miner")
    climate = "arid"
    clim_amt = 0.09 if is_miner else 0.05
    wear_ext = 0.56 if is_miner else 0.44

    # Rich weathered industrial Caterpillar yellow & deep gunmetal slate (ZERO pale pastel or brown!)
    y_tint = (1.00, 0.82, 0.008) if is_miner else (0.94, 0.68, 0.014)
    s_tint = (0.040, 0.044, 0.052) if is_miner else (0.072, 0.088, 0.112)
    s_wealth = 0.74 if is_miner else 0.76

    mats: dict[str, bpy.types.Material] = {
        "hull_yellow": get_layered_material(
            f"ic_hull_yellow_{variant}",
            "painted_steel",
            tint=y_tint,
            climate=climate,
            climate_amount=clim_amt,
            wealth=0.86,
            wear=wear_ext,
            uv_scale=0.55,
            rough_bias=0.08,
            metallic_override=0.10,
            bump_strength=0.65,
        ),
        "hull_slate": get_layered_material(
            f"ic_hull_slate_{variant}",
            "painted_steel",
            tint=s_tint,
            climate=climate,
            climate_amount=clim_amt,
            wealth=s_wealth,
            wear=wear_ext,
            uv_scale=0.52,
            rough_bias=0.06,
            metallic_override=0.22,
            bump_strength=0.78,
        ),
        "hull_dark": get_layered_material(
            f"ic_hull_dark_{variant}",
            "dark_metal",
            tint=(0.12, 0.135, 0.155),
            climate=climate,
            climate_amount=clim_amt * 0.6,
            wealth=0.66,
            wear=wear_ext,
            uv_scale=0.95,
            rough_bias=0.04,
            metallic_override=0.72,
            bump_strength=0.85,
        ),
        "titanium": get_layered_material(
            f"ic_titanium_{variant}",
            "brushed_titanium",
            tint=(0.76, 0.80, 0.86),
            climate="none",
            climate_amount=0.0,
            wealth=0.80,
            wear=0.25,
            uv_scale=1.15,
            rough_bias=0.02,
            bump_strength=0.70,
        ),
        "exhaust_blue": get_layered_material(
            f"ic_exhaust_blue_{variant}",
            "brushed_titanium",
            tint=(0.24, 0.34, 0.64),
            climate="volcanic",
            climate_amount=0.18,
            wealth=0.62,
            wear=0.52,
            uv_scale=1.35,
            rough_bias=0.02,
            bump_strength=0.85,
        ),
        "rust_accent": get_layered_material(
            f"ic_rust_accent_{variant}",
            "corrugated_rust",
            tint=(0.56, 0.42, 0.34),
            climate=climate,
            climate_amount=clim_amt,
            wealth=0.42,
            wear=0.62,
            uv_scale=1.10,
            rough_bias=0.06,
            bump_strength=0.92,
        ),
        "pipe_copper": get_layered_material(
            f"ic_pipe_copper_{variant}",
            "brushed_titanium",
            tint=(0.72, 0.38, 0.14),
            climate="none",
            climate_amount=0.0,
            wealth=0.72,
            wear=0.30,
            uv_scale=1.40,
            rough_bias=0.06,
            bump_strength=0.60,
        ),
        "hose_rubber": get_layered_material(
            f"ic_hose_rubber_{variant}",
            "canvas_tarp",
            tint=(0.06, 0.065, 0.072),
            climate="none",
            climate_amount=0.0,
            wealth=0.68,
            wear=0.28,
            uv_scale=1.8,
            rough_bias=0.08,
            metallic_override=0.0,
            bump_strength=0.55,
        ),
        # STRICTLY ONLY on walkable floor grates, ramp treads & catwalks (NEVER on seats!)
        "floor_grate": get_layered_material(
            f"ic_floor_grate_{variant}",
            "rusty_grate",
            tint=(0.18, 0.20, 0.22),
            climate="none",
            climate_amount=0.0,
            wealth=0.65,
            wear=0.45,
            uv_scale=1.35,
            rough_bias=0.04,
            bump_strength=1.0,
        ),
        # Clean industrial matte interior lining & bulkheads
        "int_wall": get_layered_material(
            f"ic_int_wall_{variant}",
            "interior_plaster",
            tint=(0.36, 0.39, 0.40),
            climate="none",
            climate_amount=0.0,
            wealth=0.78,
            wear=0.26,
            uv_scale=0.85,
            rough_bias=0.04,
            metallic_override=0.0,
            bump_strength=0.52,
        ),
        "int_panel": get_layered_material(
            f"ic_int_panel_{variant}",
            "painted_steel",
            tint=(0.14, 0.17, 0.20),
            climate="none",
            climate_amount=0.0,
            wealth=0.76,
            wear=0.30,
            uv_scale=0.85,
            rough_bias=0.08,
            metallic_override=0.18,
            bump_strength=0.65,
        ),
        "int_yellow": get_layered_material(
            f"ic_int_yellow_{variant}",
            "painted_steel",
            tint=(0.82, 0.44, 0.015),
            climate="none",
            climate_amount=0.0,
            wealth=0.80,
            wear=0.28,
            uv_scale=0.85,
            rough_bias=0.08,
            metallic_override=0.10,
            bump_strength=0.60,
        ),
        # Matte fabric strictly for pilot seats, benches, harnesses & crew bunks!
        "seat_fabric": get_layered_material(
            f"ic_seat_fabric_{variant}",
            "canvas_tarp",
            tint=(0.10, 0.12, 0.10),
            climate="none",
            climate_amount=0.0,
            wealth=0.74,
            wear=0.22,
            uv_scale=2.4,
            rough_bias=0.12,
            metallic_override=0.0,
            bump_strength=0.80,
        ),
        "harness_strap": get_layered_material(
            f"ic_harness_strap_{variant}",
            "canvas_tarp",
            tint=(0.84, 0.24, 0.018),
            climate="none",
            climate_amount=0.0,
            wealth=0.82,
            wear=0.18,
            uv_scale=2.8,
            rough_bias=0.10,
            metallic_override=0.0,
            bump_strength=0.68,
        ),
        "bunk_blanket": get_layered_material(
            f"ic_bunk_blanket_{variant}",
            "canvas_tarp",
            tint=(0.44, 0.20, 0.11),
            climate="none",
            climate_amount=0.0,
            wealth=0.74,
            wear=0.24,
            uv_scale=2.0,
            rough_bias=0.12,
            metallic_override=0.0,
            bump_strength=0.85,
        ),
        # Cargo ISO freight containers (distinct weathered industrial freight liveries)
        "cargo_blue": get_layered_material(
            f"ic_cargo_blue_{variant}",
            "painted_steel",
            tint=(0.08, 0.20, 0.34),
            climate="none",
            climate_amount=0.0,
            wealth=0.74,
            wear=0.48,
            uv_scale=0.8,
            rough_bias=0.08,
            metallic_override=0.16,
            bump_strength=0.78,
        ),
        "cargo_rust_red": get_layered_material(
            f"ic_cargo_red_{variant}",
            "painted_steel",
            tint=(0.44, 0.11, 0.055),
            climate="none",
            climate_amount=0.0,
            wealth=0.72,
            wear=0.52,
            uv_scale=0.8,
            rough_bias=0.08,
            metallic_override=0.16,
            bump_strength=0.78,
        ),
        "cargo_olive": get_layered_material(
            f"ic_cargo_olive_{variant}",
            "painted_steel",
            tint=(0.14, 0.24, 0.12),
            climate="none",
            climate_amount=0.0,
            wealth=0.74,
            wear=0.46,
            uv_scale=0.8,
            rough_bias=0.08,
            metallic_override=0.16,
            bump_strength=0.78,
        ),
        "valve_red": get_layered_material(
            f"ic_valve_red_{variant}",
            "painted_steel",
            tint=(0.72, 0.07, 0.04),
            climate="none",
            climate_amount=0.0,
            wealth=0.78,
            wear=0.28,
            uv_scale=1.5,
            rough_bias=0.06,
            metallic_override=0.12,
            bump_strength=0.55,
        ),
        # Thin architectural armored glass (IOR=1.04 + flat shading -> ZERO fisheye distortion!)
        "canopy_glass": get_glass_material(
            f"ic_canopy_glass_{variant}",
            tint=(0.78, 0.89, 0.92),
            roughness=0.04,
            ior=1.04,
        ),
        "mfd_screen": _make_mfd_material(f"ic_mfd_screen_{variant}", mfd_path),
        "stencil_mat": _make_stencil_material(f"ic_stencil_{variant}", stencil_path, wear=wear_ext),
        "thruster_glow": get_emissive_material(f"ic_thruster_glow_{variant}", (1.0, 0.42, 0.08), strength=18.0),
        "mining_glow": get_emissive_material(f"ic_mining_glow_{variant}", (1.0, 0.34, 0.04), strength=28.0),
        "work_light": get_emissive_material(f"ic_work_light_{variant}", (1.0, 0.88, 0.66), strength=9.5),
        "cool_light": get_emissive_material(f"ic_cool_light_{variant}", (0.76, 0.92, 1.0), strength=8.5),
        "reactor_glow": get_emissive_material(f"ic_reactor_glow_{variant}", (0.18, 0.88, 0.98), strength=11.0),
        "nav_red": get_emissive_material(f"ic_nav_red_{variant}", (1.0, 0.08, 0.04), strength=15.0),
        "nav_green": get_emissive_material(f"ic_nav_green_{variant}", (0.12, 1.0, 0.28), strength=15.0),
        "beacon_amber": get_emissive_material(f"ic_beacon_amber_{variant}", (1.0, 0.56, 0.04), strength=14.0),
    }
    return mats


# ---------------------------------------------------------------------------
# 3. High-Poly Hard-Surface Geometry Builder Utilities
# ---------------------------------------------------------------------------

class ShipBuilder:
    """Organizes meshes into material-grouped high-poly hard-surface buckets + pipes + UV decals."""

    def __init__(self, mats: dict[str, bpy.types.Material], root_name: str = "IroncladRoot"):
        self.mats = mats
        self.root = bpy.data.objects.new(root_name, None)
        bpy.context.scene.collection.objects.link(self.root)
        # BMesh buckets split by (bevel_tier, mat_key) for clean BEVEL + WEIGHTED_NORMAL modifiers!
        # bevel_tier:
        #   "heavy":  width=0.042, segments=2 (main hull armor, ribs, nacelles, bulkheads)
        #   "medium": width=0.022, segments=2 (containers, gear struts, bridge consoles, cranes)
        #   "fine":   width=0.008, segments=2 (switches, bolts, valves, railings, trim)
        #   "raw":    no bevel modifier (already high-segment curved/smooth parts, glass, emissives)
        self.buckets: dict[tuple[str, str], bmesh.types.BMesh] = {}
        self.uv_objs: list[bpy.types.Object] = []
        self.pipe_objs: list[bpy.types.Object] = []
        self.collision_bm = bmesh.new()

    def bm(self, mat_key: str, tier: str = "medium") -> bmesh.types.BMesh:
        key = (tier, mat_key)
        if key not in self.buckets:
            self.buckets[key] = bmesh.new()
        return self.buckets[key]

    def _xform_verts(self, verts, center=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
        m = (
            Matrix.Translation(Vector(center))
            @ Euler(rot, "XYZ").to_matrix().to_4x4()
            @ Matrix.Diagonal((scale[0], scale[1], scale[2], 1.0))
        )
        bmesh.ops.transform(verts[0].link_faces[0].calc_center_median and None or None, matrix=m, verts=verts) if False else None
        for v in verts:
            v.co = m @ v.co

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

    def prism_chamfer(
        self,
        mat_key: str,
        center: tuple[float, float, float],
        size: tuple[float, float, float],
        chamfer: float = 0.25,
        axis: str = "Y",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        tier: str = "heavy",
        mirror_x: bool = False,
        add_collision: bool = False,
    ):
        """Creates an octagonal chamfered prism extruded along `axis` (classic heavy-industrial hull block)."""
        for sx in ((1.0, -1.0) if mirror_x else (1.0,)):
            c = (center[0] * sx, center[1], center[2])
            r = (rot[0], rot[1] * sx, rot[2] * sx)
            bm = self.bm(mat_key, tier)
            w, d, h = size
            # Build 2D octagonal profile in X-Z extruded along Y by default
            if axis == "Y":
                hw, hh, hd = w * 0.5, h * 0.5, d * 0.5
                ch = min(chamfer, hw * 0.48, hh * 0.48)
                prof = [
                    (-hw + ch, -hh), (hw - ch, -hh),
                    (hw, -hh + ch), (hw, hh - ch),
                    (hw - ch, hh), (-hw + ch, hh),
                    (-hw, hh - ch), (-hw, -hh + ch),
                ]
                v_a = [bm.verts.new((px, -hd, pz)) for (px, pz) in prof]
                v_b = [bm.verts.new((px, +hd, pz)) for (px, pz) in prof]
            elif axis == "X":
                hd2, hh, hw = d * 0.5, h * 0.5, w * 0.5
                ch = min(chamfer, hd2 * 0.48, hh * 0.48)
                prof = [
                    (-hd2 + ch, -hh), (hd2 - ch, -hh),
                    (hd2, -hh + ch), (hd2, hh - ch),
                    (hd2 - ch, hh), (-hd2 + ch, hh),
                    (-hd2, hh - ch), (-hd2, -hh + ch),
                ]
                v_a = [bm.verts.new((-hw, py, pz)) for (py, pz) in prof]
                v_b = [bm.verts.new((+hw, py, pz)) for (py, pz) in prof]
            else:
                hw, hd2, hh = w * 0.5, d * 0.5, h * 0.5
                ch = min(chamfer, hw * 0.48, hd2 * 0.48)
                prof = [
                    (-hw + ch, -hd2), (hw - ch, -hd2),
                    (hw, -hd2 + ch), (hw, hd2 - ch),
                    (hw - ch, hd2), (-hw + ch, hd2),
                    (-hw, hd2 - ch), (-hw, -hd2 + ch),
                ]
                v_a = [bm.verts.new((px, py, -hh)) for (px, py) in prof]
                v_b = [bm.verts.new((px, py, +hh)) for (px, py) in prof]

            bm.faces.new(list(reversed(v_a)))
            bm.faces.new(v_b)
            n = len(v_a)
            for i in range(n):
                j = (i + 1) % n
                bm.faces.new([v_a[i], v_a[j], v_b[j], v_b[i]])
            all_v = v_a + v_b
            m = Matrix.Translation(Vector(c)) @ Euler(r, "XYZ").to_matrix().to_4x4()
            bmesh.ops.transform(bm, matrix=m, verts=all_v)
            bmesh.ops.recalc_face_normals(bm, faces=list({f for v in all_v for f in v.link_faces}))
            if add_collision:
                cres = bmesh.ops.create_cube(self.collision_bm, size=1.0)
                mc = m @ Matrix.Diagonal((w, d, h, 1.0))
                bmesh.ops.transform(self.collision_bm, matrix=mc, verts=cres["verts"])

    def cyl(
        self,
        mat_key: str,
        center: tuple[float, float, float],
        r1: float,
        r2: float,
        depth: float,
        segs: int = 20,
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
                bm,
                cap_ends=cap_ends,
                cap_tris=False,
                segments=segs,
                radius1=r1,
                radius2=r2,
                depth=depth,
            )
            m = Matrix.Translation(Vector(c)) @ Euler(r, "XYZ").to_matrix().to_4x4()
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
                bm,
                cap_ends=True,
                cap_tris=False,
                segments=segs,
                radius1=radius,
                radius2=r2 if r2 is not None else radius,
                depth=length,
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

    def bolt_row(
        self,
        mat_key: str,
        p1: tuple[float, float, float],
        p2: tuple[float, float, float],
        count: int,
        normal: tuple[float, float, float],
        radius: float = 0.032,
        height: float = 0.024,
        mirror_x: bool = False,
    ):
        """Places crisp hex-head industrial bolts along a seam line."""
        v1, v2 = Vector(p1), Vector(p2)
        nrm = Vector(normal).normalized()
        for i in range(count):
            t = i / max(1, count - 1) if count > 1 else 0.5
            pos = v1.lerp(v2, t)
            for sx in ((1.0, -1.0) if mirror_x else (1.0,)):
                p = Vector((pos.x * sx, pos.y, pos.z))
                nv = Vector((nrm.x * sx, nrm.y, nrm.z)).normalized()
                q = Vector((0, 0, 1)).rotation_difference(nv)
                bm = self.bm(mat_key, "fine")
                res = bmesh.ops.create_cone(
                    bm, cap_ends=True, cap_tris=False, segments=6,
                    radius1=radius, radius2=radius * 0.92, depth=height,
                )
                m = Matrix.Translation(p + nv * (height * 0.45)) @ q.to_matrix().to_4x4()
                bmesh.ops.transform(bm, matrix=m, verts=res["verts"])

    def louver_bank(
        self,
        frame_mat: str,
        slat_mat: str,
        center: tuple[float, float, float],
        width: float,
        height: float,
        depth: float,
        slats: int = 8,
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        mirror_x: bool = False,
    ):
        """Builds a recessed armored industrial cooling louver vent with angled blades."""
        for sx in ((1.0, -1.0) if mirror_x else (1.0,)):
            c = Vector((center[0] * sx, center[1], center[2]))
            r = Euler((rot[0], rot[1] * sx, rot[2] * sx), "XYZ").to_matrix().to_4x4()
            m_base = Matrix.Translation(c) @ r
            # Backing shadow plate + outer frame
            bm_f = self.bm(frame_mat, "medium")
            t = 0.06
            parts = [
                ((0, 0, -depth * 0.45), (width, height, depth * 0.12)),  # back
                ((0, height * 0.5 - t * 0.5, 0), (width, t, depth)),     # top
                ((0, -height * 0.5 + t * 0.5, 0), (width, t, depth)),    # bottom
                ((-width * 0.5 + t * 0.5, 0, 0), (t, height, depth)),    # left
                ((width * 0.5 - t * 0.5, 0, 0), (t, height, depth)),     # right
            ]
            for off, sz in parts:
                res = bmesh.ops.create_cube(bm_f, size=1.0)
                m = m_base @ Matrix.Translation(Vector(off)) @ Matrix.Diagonal((sz[0], sz[1], sz[2], 1.0))
                bmesh.ops.transform(bm_f, matrix=m, verts=res["verts"])
            # Angled louver blades
            bm_s = self.bm(slat_mat, "fine")
            span = height - 2 * t
            for i in range(slats):
                ly = -span * 0.5 + (i + 0.5) * (span / slats)
                res = bmesh.ops.create_cube(bm_s, size=1.0)
                m = (
                    m_base
                    @ Matrix.Translation(Vector((0.0, ly, 0.0)))
                    @ Euler((math.radians(32.0), 0.0, 0.0), "XYZ").to_matrix().to_4x4()
                    @ Matrix.Diagonal((width - 2 * t, 0.025, depth * 0.85, 1.0))
                )
                bmesh.ops.transform(bm_s, matrix=m, verts=res["verts"])

    def add_pipe(
        self,
        mat_key: str,
        points: list[tuple[float, float, float]],
        radius: float = 0.045,
        res_u: int = 14,
        bevel_res: int = 6,
        mirror_x: bool = False,
        clamps: bool = True,
    ):
        """Creates real smooth Bezier hydraulic/coolant pipe curves converted cleanly to mesh."""
        for sx in ((1.0, -1.0) if mirror_x else (1.0,)):
            pts = [Vector((p[0] * sx, p[1], p[2])) for p in points]
            cd = bpy.data.curves.new(f"pipe_{len(self.pipe_objs)}", type="CURVE")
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

            # Pipe clamp collar rings at intermediate waypoints for industrial realism
            if clamps and len(pts) >= 3:
                for i in range(1, len(pts) - 1):
                    tan = (pts[i + 1] - pts[i - 1]).normalized()
                    q = Vector((0, 0, 1)).rotation_difference(tan)
                    bm = self.bm("hull_dark", "fine")
                    res = bmesh.ops.create_cone(
                        bm, cap_ends=True, cap_tris=False, segments=12,
                        radius1=radius * 1.42, radius2=radius * 1.42, depth=radius * 1.6,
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
        thickness: float = 0.015,
    ):
        """Creates a solid, non-overlapping UV-mapped panel (MFD screens, hull stencils, hazard strips).
        Vertices ordered CCW facing viewer: p0=BL, p1=BR, p2=TR, p3=TL.
        Explicit geometric normal prevents zero-thickness Z-fighting!
        """
        bm = bmesh.new()
        uv_layer = bm.loops.layers.uv.new("UVMap")
        q0, q1, q2, q3 = Vector(p0), Vector(p1), Vector(p2), Vector(p3)
        n = (q1 - q0).cross(q3 - q0).normalized()
        u0, vv0, u1, vv1 = uv_rect
        uvs = [(u0, vv0), (u1, vv0), (u1, vv1), (u0, vv1)]

        if thickness > 1e-4:
            # Back vertices at p0..p3, Front vertices proudly offset by +n * thickness!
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

    def add_valve_handwheel(
        self,
        center: tuple[float, float, float],
        normal: tuple[float, float, float],
        radius: float = 0.16,
        mat_key: str = "valve_red",
    ):
        """Builds a detailed industrial spoked valve handwheel + stem."""
        c = Vector(center)
        nrm = Vector(normal).normalized()
        q = Vector((0, 0, 1)).rotation_difference(nrm)
        m_base = Matrix.Translation(c) @ q.to_matrix().to_4x4()
        # Stem
        self.cyl_between("titanium", tuple(c - nrm * 0.14), tuple(c + nrm * 0.02), 0.028, segs=10)
        # Rim torus approximated with 16 segments
        segs = 16
        for i in range(segs):
            a0 = 2 * math.pi * i / segs
            a1 = 2 * math.pi * (i + 1) / segs
            p0 = m_base @ Vector((math.cos(a0) * radius, math.sin(a0) * radius, 0.0))
            p1 = m_base @ Vector((math.cos(a1) * radius, math.sin(a1) * radius, 0.0))
            self.cyl_between(mat_key, tuple(p0), tuple(p1), 0.018, segs=8)
        # 4 spokes
        for i in range(4):
            ang = math.pi * 0.5 * i
            p_end = m_base @ Vector((math.cos(ang) * radius, math.sin(ang) * radius, 0.0))
            self.cyl_between(mat_key, tuple(c), tuple(p_end), 0.015, segs=8)

    def finalize_meshes(self) -> tuple[list[bpy.types.Object], int]:
        """Converts all BMesh buckets & Bezier pipes to evaluated high-poly hard-surface meshes."""
        created: list[bpy.types.Object] = []
        bevel_cfg = {
            "heavy":  (0.042, 2),
            "medium": (0.020, 2),
            "fine":   (0.007, 2),
        }

        for (tier, mat_key), bm in self.buckets.items():
            if len(bm.verts) == 0:
                bm.free()
                continue
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            # Keep flat glass panes strictly flat-shaded so flat windows NEVER distort like curved lenses!
            use_smooth = (mat_key != "canopy_glass")
            for f in bm.faces:
                f.smooth = use_smooth
            me = bpy.data.meshes.new(f"ic_{tier}_{mat_key}")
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
                mod_b.angle_limit = math.radians(32.0)
                mod_b.use_clamp_overlap = True
                mod_b.miter_outer = "MITER_ARC"

                mod_wn = obj.modifiers.new("WeightedNormal", "WEIGHTED_NORMAL")
                mod_wn.keep_sharp = True
                mod_wn.weight = 50
            created.append(obj)

        # Convert Bezier pipes to clean meshes for GLB export & exact tri accounting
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

        # Evaluate exact total triangle count across all visual meshes
        deps = bpy.context.evaluated_depsgraph_get()
        total_tris = 0
        for obj in created:
            if obj.type != "MESH":
                continue
            eo = obj.evaluated_get(deps)
            tme = eo.to_mesh()
            tme.calc_loop_triangles()
            total_tris += len(tme.loop_triangles)
            eo.to_mesh_clear()
        return created, total_tris


# ---------------------------------------------------------------------------
# 4. Ironclad Architecture Builders
# ---------------------------------------------------------------------------

def build_watertight_hull_and_shell(sb: ShipBuilder, variant: str):
    """Builds the thick watertight >= 0.50 m angular Star Citizen / Alien heavy-industrial hull."""
    # === 1. CONTINUOUS ARMORED FLOOR DECK & FACETED BELLY KEEL (Z = 1.48 .. 2.00 m) ===
    # Main Cargo + Crew walkable floor deck (0.50 m solid thickness, zero holes!)
    sb.box("hull_slate", (0.0, -0.80, 1.75), (8.60, 20.80, 0.50), tier="heavy", add_collision=True)
    # Recessed lower keel armor spine & angled belly armor skirts (Z = 1.18 .. 1.48)
    sb.prism_chamfer("hull_dark", (0.0, -0.80, 1.33), (6.60, 20.20, 0.30), chamfer=0.22, axis="Y", tier="heavy")
    sb.box("hull_slate", (3.85, -3.85, 1.62), (1.15, 14.20, 0.38), rot=(0, math.radians(-26), 0), tier="heavy", mirror_x=True)
    # Belly cross-stiffener ribs under keel
    for yy in range(-10, 10, 2):
        sb.box("hull_dark", (0.0, float(yy), 1.15), (6.00, 0.28, 0.14), tier="medium")
    # Forward Bridge raised floor slab (Z = 1.50 .. 2.25 m, Y = 9.65 .. 14.65 — zero overlap with main floor!)
    sb.box("hull_slate", (0.0, 12.15, 1.875), (6.10, 5.00, 0.75), tier="heavy", add_collision=True)
    # Chin armored nose glacis sloping upward at bow
    sb.box("hull_dark", (0.0, 14.88, 2.04), (4.70, 1.25, 0.52), rot=(math.radians(24), 0, 0), tier="heavy")

    # === 2. CARGO HOLD WATERTIGHT WALLS & ROOF (Y = -11.2 .. +3.0, clear X = ±3.8, Z = 2.00 .. 6.25) ===
    # Strictly non-overlapping Z bounds (Walls Z = 2.00..6.25, Roof Z = 6.25..6.85) -> ZERO Z-fighting!
    sb.box("hull_slate", (4.125, -4.10, 4.125), (0.65, 14.20, 4.25), tier="heavy", mirror_x=True, add_collision=True)
    sb.box("hull_slate", (0.0, -4.10, 6.55), (8.90, 14.20, 0.60), tier="heavy", add_collision=True)

    # BOLD ANGULAR FACETED SCI-FI ARMOR PLATING (Drake Caterpillar / Nostromo heavy glacis silhouette!)
    # Recessed dark mechanical rib bay frame along flanks
    sb.box("hull_dark", (4.54, -4.10, 4.125), (0.20, 13.60, 3.90), tier="medium", mirror_x=True)
    # Heavy vertical structural exterior frame ribs separating deep recessed armor bays
    for ry in (-10.2, -7.2, -4.2, -1.2, 1.8):
        sb.box("hull_dark", (4.76, ry, 4.125), (0.58, 0.42, 4.35), tier="heavy", mirror_x=True)
        sb.box("hull_yellow", (5.04, ry, 4.80), (0.14, 0.34, 1.35), tier="medium", mirror_x=True)

    # Bold 45°-canted upper shoulder armor glacis plates spanning roof-to-flank chine!
    for seg_y in (-8.7, -5.7, -2.7, 0.3):
        sb.prism_chamfer(
            "hull_yellow", (4.12, seg_y, 6.62), (1.75, 2.55, 0.52),
            chamfer=0.14, axis="Y", rot=(0.0, math.radians(34.0), 0.0), tier="heavy", mirror_x=True,
        )
        # Upper flank horizontal armored carapace plate (breaks verticality — true starship armor!)
        sb.prism_chamfer(
            "hull_yellow", (4.74, seg_y, 5.20), (0.48, 2.52, 1.48),
            chamfer=0.18, axis="Y", tier="heavy", mirror_x=True,
        )
        # Lower angled ballast/cargo-belt armor sponson
        sb.prism_chamfer(
            "hull_slate", (4.82, seg_y, 2.75), (0.64, 2.58, 1.55),
            chamfer=0.22, axis="Y", tier="heavy", mirror_x=True,
        )
        # Recessed cooling louver & amber marker beacon strip inside armor seam groove
        sb.box("beacon_amber", (4.98, seg_y, 4.32), (0.06, 0.55, 0.06), tier="raw", mirror_x=True)
        sb.bolt_row("titanium", (4.99, seg_y - 1.05, 5.82), (4.99, seg_y + 1.05, 5.82), 5, (1, 0, 0), mirror_x=True)
        sb.bolt_row("titanium", (4.99, seg_y - 1.05, 4.58), (4.99, seg_y + 1.05, 4.58), 5, (1, 0, 0), mirror_x=True)

    # Continuous heavy industrial fender rub-rail beam along lower flank
    sb.box("hull_dark", (5.18, -4.10, 3.68), (0.24, 13.4, 0.24), tier="medium", mirror_x=True)

    # Aft Cargo Doorway Structural Frame (Y = -11.22 .. -10.72, non-overlapping Z bounds!)
    sb.box("hull_slate", (3.80, -10.97, 3.725), (1.30, 0.50, 3.45), tier="heavy", mirror_x=True)
    sb.box("hull_yellow", (0.0, -10.97, 6.15), (8.90, 0.54, 1.40), tier="heavy")
    # Heavy chamfered rear door portal bumper collar
    sb.box("hull_dark", (3.20, -11.26, 3.725), (0.26, 0.24, 3.48), tier="medium", mirror_x=True)
    sb.box("hull_dark", (0.0, -11.26, 5.48), (6.66, 0.28, 0.26), tier="medium")
    # Rear work floodlights flanking the cargo doorway
    sb.box("hull_dark", (3.55, -11.30, 5.25), (0.42, 0.22, 0.22), tier="medium", mirror_x=True)
    sb.box("work_light", (3.55, -11.42, 5.25), (0.34, 0.04, 0.14), tier="raw", mirror_x=True)
    # Aft navigation red/green strobes on dorsal corners
    sb.box("nav_red", (-4.38, -11.18, 6.68), (0.26, 0.22, 0.16), tier="raw")
    sb.box("nav_green", (4.38, -11.18, 6.68), (0.26, 0.22, 0.16), tier="raw")

    # === 3. MIDSHIP BULKHEAD (Y = +3.00 .. +3.50, open octagonal doorway X=±1.15, Z=2.00..4.55) ===
    # Strictly non-overlapping piers (Z = 2.00..4.55) & header (Z = 4.55..6.25) -> ZERO black faces!
    sb.box("int_panel", (2.80, 3.25, 3.275), (3.30, 0.50, 2.55), tier="heavy", mirror_x=True, add_collision=True)
    sb.box("int_panel", (0.0, 3.25, 5.40), (8.90, 0.50, 1.70), tier="heavy", add_collision=True)
    # Upper exterior bulkhead cap (Z = 6.25..6.85, Y = 3.00..3.50)
    sb.box("hull_slate", (0.0, 3.25, 6.55), (8.90, 0.50, 0.60), tier="heavy")
    # Octagonal doorway chamfer gussets (45° industrial blast-door corners)
    sb.box("hull_yellow", (1.02, 3.25, 4.38), (0.44, 0.58, 0.44), rot=(0, math.radians(45), 0), tier="medium", mirror_x=True)
    # Heavy doorframe surround + visible retracted sliding blast door leaves in pockets!
    sb.box("hull_dark", (1.22, 3.25, 3.28), (0.16, 0.62, 2.56), tier="medium", mirror_x=True)
    sb.box("hull_dark", (0.0, 3.25, 4.62), (2.56, 0.62, 0.18), tier="medium")
    sb.box("hull_yellow", (1.42, 3.25, 3.28), (0.22, 0.18, 2.48), tier="medium", mirror_x=True)
    # Exterior sloped armored glacis transitioning Cargo roof (Z=6.85) down to Crew roof (Z=5.45)
    sb.box("hull_yellow", (0.0, 3.92, 6.12), (7.60, 1.45, 0.42), rot=(math.radians(-42), 0, 0), tier="heavy")
    sb.louver_bank("hull_dark", "titanium", (2.15, 3.96, 6.18), 2.1, 0.72, 0.18, slats=6,
                   rot=(math.radians(48), 0, 0), mirror_x=True)

    # === 4. MIDSHIP CREW DECK WATERTIGHT WALLS & ROOF (Y = +3.50 .. +9.60, clear X = ±3.2, Z = 2.00 .. 4.85) ===
    # Strictly non-overlapping Z bounds (Walls Z = 2.00..4.85, Roof Z = 4.85..5.45) -> ZERO Z-fighting!
    sb.box("hull_slate", (3.525, 6.55, 3.425), (0.65, 6.10, 2.85), tier="heavy", mirror_x=True, add_collision=True)
    sb.box("hull_slate", (0.0, 6.55, 5.15), (7.70, 6.10, 0.60), tier="heavy", add_collision=True)
    # Angular faceted exterior crew cheek armor + sloped upper shoulder chine (true sci-fi starship bevel!)
    sb.prism_chamfer("hull_yellow", (3.52, 6.55, 5.26), (1.10, 5.65, 0.44), chamfer=0.12, axis="Y",
                     rot=(0, math.radians(32), 0), tier="heavy", mirror_x=True)
    for yy in (4.55, 6.55, 8.55):
        sb.prism_chamfer("hull_slate", (4.02, yy, 3.42), (0.48, 1.65, 2.55), chamfer=0.22, axis="Y", tier="heavy", mirror_x=True)
        sb.box("hull_yellow", (4.26, yy, 4.10), (0.14, 1.38, 0.55), tier="medium", mirror_x=True)
    sb.louver_bank("hull_dark", "titanium", (4.30, 6.55, 3.05), 1.25, 1.05, 0.16, slats=7,
                   rot=(math.radians(90), 0, math.radians(90)), mirror_x=True)
    # Armored recessed side viewport frame on crew hull
    sb.box("hull_dark", (4.22, 4.55, 3.45), (0.28, 0.92, 0.48), tier="medium", mirror_x=True)
    sb.box("canopy_glass", (4.34, 4.55, 3.45), (0.04, 0.72, 0.30), tier="raw", mirror_x=True)

    # === 5. BRIDGE BULKHEAD (Y = +9.60 .. +10.05, open doorway X=±1.05, Z=2.00..4.50) ===
    # Strictly non-overlapping piers (Z = 2.00..4.50) & header (Z = 4.50..5.45)
    sb.box("int_panel", (2.45, 9.825, 3.25), (2.80, 0.45, 2.50), tier="heavy", mirror_x=True, add_collision=True)
    sb.box("int_panel", (0.0, 9.825, 4.975), (7.70, 0.45, 0.95), tier="heavy", add_collision=True)
    sb.box("hull_dark", (1.10, 9.825, 3.25), (0.14, 0.54, 2.50), tier="medium", mirror_x=True)
    sb.box("hull_dark", (0.0, 9.825, 4.55), (2.34, 0.54, 0.16), tier="medium")
    # Two grated deck steps up from Z=2.00 to Bridge deck Z=2.25
    sb.box("floor_grate", (0.0, 9.85, 2.06), (2.05, 0.38, 0.12), tier="medium")
    sb.box("floor_grate", (0.0, 10.18, 2.18), (2.05, 0.34, 0.14), tier="medium")

    # === 6. FORWARD PANORAMIC INDUSTRIAL BRIDGE SHELL (Y = +10.05 .. +14.6, Z = 2.25 .. 4.95) ===
    # Lower armored hull walls up to panoramic window sill (Z = 2.25 .. 3.24) — 100% sealed, zero overlap!
    sb.box("hull_slate", (2.98, 11.30, 2.745), (0.56, 2.50, 0.99), tier="heavy", mirror_x=True, add_collision=True)
    sb.prism_chamfer("hull_yellow", (3.30, 11.30, 2.75), (0.34, 2.25, 0.88), chamfer=0.12, axis="Y", tier="heavy", mirror_x=True)
    # Angled forward-corner bridge cheek walls (Y = 12.5 .. 14.3, tapering X from ±2.95 to ±1.95)
    sb.box(
        "hull_slate", (2.42, 13.42, 2.745), (0.52, 2.15, 0.99),
        rot=(0.0, 0.0, math.radians(-28.0)), tier="heavy", mirror_x=True, add_collision=True,
    )
    sb.box(
        "hull_yellow", (2.68, 13.46, 2.75), (0.24, 1.85, 0.84),
        rot=(0.0, 0.0, math.radians(-28.0)), tier="heavy", mirror_x=True,
    )
    # Solid Forward Nose Dashboard Bulkhead Wall (below windshield sill, Y = 14.15..14.68, Z = 2.25..3.24)
    sb.box("hull_slate", (0.0, 14.40, 2.745), (4.06, 0.54, 0.99), tier="heavy", add_collision=True)
    sb.prism_chamfer("hull_yellow", (0.0, 14.74, 2.74), (3.76, 0.30, 0.88), chamfer=0.10, axis="X", tier="heavy")

    # Bridge Armored Roof Cap + Forward-Swept Faceted Armored Brow Visor (Z = 4.90 .. 5.42)
    sb.prism_chamfer("hull_slate", (0.0, 12.35, 5.16), (6.30, 4.85, 0.52), chamfer=0.48, axis="Z", tier="heavy", add_collision=True)
    sb.prism_chamfer("hull_yellow", (0.0, 12.30, 5.44), (4.60, 3.60, 0.24), chamfer=0.32, axis="Z", tier="heavy")
    sb.box("hull_yellow", (0.0, 14.84, 5.14), (4.55, 0.95, 0.34), rot=(math.radians(-18), 0, 0), tier="heavy")
    # Forehead armored work-light bar embedded in brow visor
    sb.box("hull_dark", (0.0, 15.20, 4.98), (2.50, 0.24, 0.24), tier="medium")
    for lx in (-0.88, -0.32, 0.32, 0.88):
        sb.box("work_light", (lx, 15.33, 4.98), (0.38, 0.04, 0.14), tier="raw")

    # Bridge Rear-Side Solid Pillars sealing Bridge Bulkhead to Side Windows
    sb.box("hull_slate", (2.98, 10.22, 4.08), (0.58, 0.42, 1.68), tier="heavy", mirror_x=True)

    # Heavy Industrial Panoramic Canopy Mullions (raked outward at top — rugged industrial bridge look!)
    sb.box("hull_dark", (0.0, 14.42, 3.24), (4.10, 0.38, 0.16), tier="medium")
    sb.box("hull_dark", (0.0, 14.56, 4.88), (4.30, 0.38, 0.18), tier="medium")
    sb.box("hull_dark", (2.44, 13.45, 3.24), (0.36, 2.25, 0.16), rot=(0, 0, math.radians(-28)), tier="medium", mirror_x=True)
    sb.box("hull_dark", (2.54, 13.52, 4.88), (0.36, 2.35, 0.18), rot=(0, 0, math.radians(-28)), tier="medium", mirror_x=True)
    sb.box("hull_dark", (2.98, 11.45, 3.24), (0.38, 2.50, 0.16), tier="medium", mirror_x=True)
    sb.box("hull_dark", (3.04, 11.45, 4.88), (0.38, 2.55, 0.18), tier="medium", mirror_x=True)

    mullions = [
        ((0.0, 14.44, 3.22), (0.0, 14.60, 4.92), 0.14, 0.22, False),       # Center nose divider
        ((1.88, 14.34, 3.22), (1.96, 14.52, 4.92), 0.20, 0.24, True),      # Front corner A-pillars
        ((2.92, 12.50, 3.22), (3.02, 12.58, 4.92), 0.22, 0.26, True),      # Side corner B-pillars
    ]
    for p1, p2, wx, wy, mx in mullions:
        sb.beam_between("hull_dark", p1, p2, wx, wy, tier="medium", mirror_x=mx)
    sb.box("hull_dark", (0.0, 14.54, 4.48), (4.05, 0.14, 0.10), tier="fine")

    # 6 Crystal-Clear Flat-Shaded Armored Panoramic Glass Panes (ZERO lens distortion!)
    sb.box("canopy_glass", (-0.94, 14.50, 4.06), (1.88, 0.03, 1.66), rot=(math.radians(-5.5), 0, 0), tier="raw")
    sb.box("canopy_glass", (+0.94, 14.50, 4.06), (1.88, 0.03, 1.66), rot=(math.radians(-5.5), 0, 0), tier="raw")
    sb.box(
        "canopy_glass", (2.46, 13.48, 4.06), (0.03, 2.12, 1.66),
        rot=(0.0, math.radians(-3.5), math.radians(-28.0)), tier="raw", mirror_x=True,
    )
    sb.box(
        "canopy_glass", (3.00, 11.45, 4.06), (0.03, 2.28, 1.66),
        rot=(0.0, math.radians(-2.5), 0.0), tier="raw", mirror_x=True,
    )

    # Asymmetric Starboard Sensor / Lidar Pod mounted beside bridge (breaks symmetry!)
    sb.prism_chamfer("hull_slate", (3.62, 12.10, 3.82), (0.72, 1.95, 0.88), chamfer=0.14, axis="Y", tier="medium")
    sb.box("hull_yellow", (3.96, 12.10, 3.92), (0.10, 1.45, 0.36), tier="fine")
    sb.cyl("hull_dark", (3.64, 13.18, 3.85), 0.24, 0.22, 0.34, segs=18, rot=(math.radians(90), 0, 0))
    sb.cyl("cool_light", (3.64, 13.36, 3.85), 0.14, 0.14, 0.04, segs=16, rot=(math.radians(90), 0, 0))
    sb.cyl_between("titanium", (3.80, 11.55, 4.26), (3.86, 11.20, 6.25), 0.022, 0.008, segs=8)
    sb.cyl_between("titanium", (3.54, 11.80, 4.26), (3.56, 11.65, 5.55), 0.018, 0.008, segs=8)


def build_aft_hydraulic_ramp(sb: ShipBuilder):
    """Builds the wide lowered hydraulic rear cargo loading ramp (hinged at Z=1.92 down to tarmac Z=0.04)."""
    # Hinge at (0, -11.00, 1.92), Tip resting cleanly on landing pad tarmac at (0, -16.55, 0.05)
    # In right-handed Blender coords, +X rotation sends +Y -> +Z and -Y -> -Z!
    # Therefore positive pitch (+18.6 deg) cleanly slopes the aft (-Y) end DOWN to the tarmac!
    hinge = Vector((0.0, -11.00, 1.92))
    tip = Vector((0.0, -16.55, 0.05))
    dv = hinge - tip  # vector pointing forward (+Y) and up (+Z)
    ramp_len = dv.length
    pitch = math.atan2(dv.z, dv.y)  # +18.62 deg!
    mid = (hinge + tip) * 0.5
    ramp_rot = (pitch, 0.0, 0.0)
    up_n = Vector((0.0, -math.sin(pitch), math.cos(pitch)))  # surface normal pointing up & slightly aft

    # Heavy outer armored ramp bed + non-slip grated tread surface
    sb.box("hull_slate", tuple(mid), (6.10, ramp_len, 0.24), rot=ramp_rot, tier="heavy", add_collision=True)
    sb.box("floor_grate", tuple(mid + up_n * 0.135), (5.20, ramp_len - 0.28, 0.04), rot=ramp_rot, tier="medium")
    # Structural side curb rails (yellow safety edges aligned flush on ramp!)
    sb.box("hull_yellow", tuple(mid + Vector((2.88, 0, 0)) + up_n * 0.16), (0.34, ramp_len, 0.28), rot=ramp_rot, tier="medium", mirror_x=True)
    # Glowing amber ramp edge guide markers
    for i in range(4):
        t = (i + 0.5) / 4.0
        p = hinge.lerp(tip, t) + up_n * 0.31
        sb.box("beacon_amber", (2.88, p.y, p.z), (0.08, 0.36, 0.04), rot=ramp_rot, tier="raw", mirror_x=True)
    # Anti-slip cross cleats seated flush on top of grated tread!
    for i in range(10):
        t = (i + 0.5) / 10.0
        p = hinge.lerp(tip, t) + up_n * 0.165
        sb.box("hull_dark", tuple(p), (5.05, 0.08, 0.032), rot=ramp_rot, tier="fine")
    # Hinged folding wedge lip plate meeting ground flush at Z = 0.025
    sb.box("hull_dark", (0.0, -16.75, 0.035), (5.90, 0.55, 0.06), rot=(math.radians(8), 0, 0), tier="medium")

    # Twin Heavy Hydraulic Actuator Rams connecting upper rear frame to ramp sides
    for sx in (-1.0, 1.0):
        p_top = (3.20 * sx, -11.05, 4.95)
        p_bot_v = hinge.lerp(tip, 0.56) + up_n * 0.24
        p_bot = (2.94 * sx, p_bot_v.y, p_bot_v.z)
        p_mid = tuple(Vector(p_top).lerp(Vector(p_bot), 0.54))
        sb.cyl_between("hull_yellow", p_top, p_mid, 0.125, segs=14)
        sb.cyl_between("titanium", p_mid, p_bot, 0.075, segs=14)
        sb.cyl("hull_dark", p_top, 0.18, 0.18, 0.28, segs=12, rot=(0, math.radians(90), 0))
        sb.cyl("hull_dark", p_bot, 0.16, 0.16, 0.26, segs=12, rot=(0, math.radians(90), 0))
        sb.add_pipe("hose_rubber", [
            (3.38 * sx, -10.95, 4.80),
            (3.46 * sx, -11.80, 3.60),
            (3.26 * sx, -12.80, 2.35),
            (3.04 * sx, p_bot_v.y + 0.15, p_bot_v.z + 0.15),
        ], radius=0.028, res_u=10, bevel_res=5, clamps=False)


def build_twin_thruster_nacelles(sb: ShipBuilder, variant: str):
    """Builds massive twin side-slung heavy gimballed VTOL / Main Thruster Nacelles (span 20.0 m!)."""
    nac_x = 7.90  # Outer nacelle edge reaches ~9.85 m -> total ship width ~19.7 - 20.2 m!

    # === 1. ARTICULATED STRUCTURAL TRUSS PYLONS (X = 4.35 .. 6.25, Y = -6.2 .. +0.4) ===
    # Main upper & lower box-girder arms
    sb.prism_chamfer("hull_slate", (5.35, -3.20, 4.55), (2.20, 5.40, 0.88), chamfer=0.16, axis="X", tier="heavy", mirror_x=True)
    sb.box("hull_dark", (5.35, -3.20, 3.05), (2.15, 4.20, 0.42), tier="heavy", mirror_x=True)
    # Exposed heavy diagonal X-truss struts inside pylon bay
    truss_pairs = [
        ((4.40, -5.2, 4.30), (6.30, -3.2, 3.15)),
        ((4.40, -3.2, 3.15), (6.30, -5.2, 4.30)),
        ((4.40, -3.2, 4.30), (6.30, -1.2, 3.15)),
        ((4.40, -1.2, 3.15), (6.30, -3.2, 4.30)),
        # Heavy upper sway-brace diagonal from hull shoulder down to nacelle gimbal drum
        ((4.45, -2.8, 6.20), (6.35, -2.8, 4.90)),
        ((4.45, -4.6, 6.20), (6.35, -4.6, 4.90)),
    ]
    for p1, p2 in truss_pairs:
        sb.beam_between("hull_dark", p1, p2, 0.22, 0.22, tier="medium", mirror_x=True)

    # Massive Gimbal Pivot Drums & Exposed Hydraulic Sway Struts!
    sb.cyl("hull_yellow", (6.20, -3.20, 4.35), 0.78, 0.78, 0.85, segs=24, rot=(0, math.radians(90), 0), mirror_x=True)
    sb.cyl("titanium", (6.20, -3.20, 4.35), 0.46, 0.46, 1.12, segs=20, rot=(0, math.radians(90), 0), mirror_x=True)
    # Exposed dual hydraulic pitch-actuators under pylon
    for yy in (-4.8, -1.6):
        p_hull = (4.42, yy, 2.35)
        p_nac = (6.38, yy, 3.55)
        p_mid = tuple(Vector(p_hull).lerp(Vector(p_nac), 0.52))
        sb.cyl_between("hull_yellow", p_hull, p_mid, 0.14, segs=14, mirror_x=True)
        sb.cyl_between("titanium", p_mid, p_nac, 0.088, segs=14, mirror_x=True)

    # Bundled Bezier Fuel / Coolant Hoses bridging Hull -> Nacelles (real industrial detail!)
    for idx, (yo, zo, mat_k) in enumerate([
        (-4.0, 4.82, "pipe_copper"),
        (-3.5, 4.94, "hose_rubber"),
        (-2.9, 4.94, "titanium"),
        (-2.3, 4.82, "hose_rubber"),
    ]):
        sb.add_pipe(mat_k, [
            (4.15, yo, zo + 0.15),
            (4.90, yo, zo + 0.42),
            (5.75, yo, zo + 0.36),
            (6.48, yo, zo + 0.08),
        ], radius=0.055 if idx % 2 == 0 else 0.042, mirror_x=True)

    # === 2. MAIN SQUARED-OFF INDUSTRIAL THRUSTER NACELLE PODS (X = ±7.90, Y = -9.6 .. +2.4) ===
    # Main armored nacelle core housing (3.4 m W x 11.4 m L x 3.2 m H)
    sb.prism_chamfer("hull_slate", (nac_x, -3.60, 4.35), (3.40, 11.20, 3.20), chamfer=0.48, axis="Y", tier="heavy", mirror_x=True, add_collision=True)
    # Segmented yellow armored side/top cowlings with deep panel grooves
    for seg_y in (-7.2, -3.8, -0.4):
        sb.prism_chamfer("hull_yellow", (nac_x, seg_y, 5.75), (2.95, 3.05, 0.72), chamfer=0.26, axis="Y", tier="heavy", mirror_x=True)
        sb.box("hull_yellow", (nac_x + 1.68, seg_y, 4.55), (0.32, 2.95, 1.75), tier="heavy", mirror_x=True)
        sb.bolt_row("titanium", (nac_x + 1.85, seg_y - 1.25, 5.28), (nac_x + 1.85, seg_y + 1.25, 5.28), 6, (1, 0, 0), mirror_x=True)

    # Forward Armored Air/Coolant Scoop Intake (Y = +2.0 .. +3.2) with slanted louver blades
    sb.prism_chamfer("hull_dark", (nac_x, 2.35, 4.35), (3.10, 1.40, 2.85), chamfer=0.42, axis="Y", tier="heavy", mirror_x=True)
    sb.box("hull_yellow", (nac_x, 2.85, 5.65), (2.75, 0.90, 0.32), rot=(math.radians(-12), 0, 0), tier="heavy", mirror_x=True)
    # Intake recessed grille louvers
    for iz in range(7):
        lz = 3.28 + iz * 0.34
        sb.box("titanium", (nac_x, 2.92, lz), (2.42, 0.36, 0.055), rot=(math.radians(-24), 0, 0), tier="medium", mirror_x=True)
    # Vertical intake splitter struts
    for ix in (-0.75, 0.0, 0.75):
        sb.box("hull_dark", (nac_x + ix, 2.90, 4.35), (0.10, 0.42, 2.30), tier="medium", mirror_x=True)

    # External Side-Mounted Fuel & Coolant Drum Manifolds (Outboard flank of each nacelle!)
    for idx, drum_y in enumerate((-5.6, -2.0)):
        # Cylindrical ribbed pressure tank
        sb.cyl("rust_accent" if idx == 0 else "hull_slate", (nac_x + 1.98, drum_y, 3.65), 0.46, 0.46, 2.75,
               segs=20, rot=(math.radians(90), 0, 0), mirror_x=True)
        # Domed tank endcaps + 3 steel cradle straps
        for ey in (-1.38, 1.38):
            sb.cyl("hull_dark", (nac_x + 1.98, drum_y + ey, 3.65), 0.44, 0.28, 0.22,
                   segs=18, rot=(math.radians(90 if ey > 0 else -90), 0, 0), mirror_x=True)
        for sy in (-0.95, 0.0, 0.95):
            sb.cyl("hull_yellow", (nac_x + 1.98, drum_y + sy, 3.65), 0.50, 0.50, 0.14,
                   segs=20, rot=(math.radians(90), 0, 0), mirror_x=True)
        # Pipe manifold feeding tank back into nacelle
        sb.add_pipe("pipe_copper", [
            (nac_x + 1.98, drum_y + 1.48, 3.65),
            (nac_x + 2.02, drum_y + 1.65, 4.15),
            (nac_x + 1.55, drum_y + 1.65, 4.25),
        ], radius=0.048, res_u=10, bevel_res=5, mirror_x=True, clamps=False)

    # Dorsal Nacelle Radiator Heat-Sink Fin Banks
    for fx in range(9):
        rx = nac_x - 1.12 + fx * 0.28
        sb.box("hull_dark", (rx, -6.4, 6.24), (0.045, 3.40, 0.34), tier="fine", mirror_x=True)
    # Outboard wingtip navigation beacon pods
    sb.box("hull_dark", (nac_x + 1.92, 1.40, 4.85), (0.38, 0.95, 0.32), tier="medium", mirror_x=True)
    sb.box("nav_red", (-(nac_x + 2.12), 1.45, 4.85), (0.08, 0.42, 0.14), tier="raw")
    sb.box("nav_green", (+(nac_x + 2.12), 1.45, 4.85), (0.08, 0.42, 0.14), tier="raw")

    # === 3. MASSIVE HEAT-BLUED MULTI-PETAL VECTORING EXHAUST NOZZLES (Aft Y = -9.4 .. -11.4) ===
    # Main Aft Nozzle Ring per nacelle
    sb.cyl("hull_dark", (nac_x, -9.45, 4.35), 1.42, 1.52, 0.75, segs=28, rot=(math.radians(90), 0, 0), mirror_x=True)
    sb.cyl("exhaust_blue", (nac_x, -10.35, 4.35), 1.18, 1.38, 1.45, segs=28, rot=(math.radians(90), 0, 0), mirror_x=True, cap_ends=False)
    # Recessed turbine backplate & glowing plasma core ring
    sb.cyl("hull_dark", (nac_x, -9.65, 4.35), 1.24, 1.24, 0.18, segs=24, rot=(math.radians(90), 0, 0), mirror_x=True)
    sb.cyl("thruster_glow", (nac_x, -9.82, 4.35), 0.92, 0.72, 0.22, segs=24, rot=(math.radians(90), 0, 0), mirror_x=True)
    # Inner radial stator vanes inside nozzle
    for v_i in range(12):
        ang = 2 * math.pi * v_i / 12
        for sx in (-1.0, 1.0):
            vx = nac_x * sx + math.cos(ang) * 0.62
            vz = 4.35 + math.sin(ang) * 0.62
            sb.box("exhaust_blue", (vx, -9.98, vz), (0.95, 0.34, 0.05), rot=(0, -ang, 0), tier="fine")
    # 16 Articulated Outer Mechanical Thrust-Vectoring Petals + Hydraulic Actuator Rods!
    n_petals = 16
    for p_i in range(n_petals):
        ang = 2 * math.pi * p_i / n_petals
        for sx in (-1.0, 1.0):
            cx = nac_x * sx + math.cos(ang) * 1.32
            cz = 4.35 + math.sin(ang) * 1.32
            # Petal angled slightly inward toward exhaust tip
            q_rad = Euler((0.0, -ang, 0.0), "XYZ").to_matrix().to_4x4()
            bm = sb.bm("exhaust_blue" if p_i % 2 == 0 else "hull_dark", "fine")
            res = bmesh.ops.create_cube(bm, size=1.0)
            m = (
                Matrix.Translation(Vector((cx, -10.42, cz)))
                @ q_rad
                @ Euler((0.0, 0.0, math.radians(-8.0)), "XYZ").to_matrix().to_4x4()
                @ Matrix.Diagonal((0.10, 1.55, 0.38, 1.0))
            )
            bmesh.ops.transform(bm, matrix=m, verts=res["verts"])
            # Mini hydraulic actuator rod every 2nd petal
            if p_i % 2 == 0:
                p_a = (nac_x * sx + math.cos(ang) * 1.54, -9.15, 4.35 + math.sin(ang) * 1.54)
                p_b = (nac_x * sx + math.cos(ang) * 1.40, -10.35, 4.35 + math.sin(ang) * 1.40)
                sb.cyl_between("titanium", p_a, p_b, 0.036, segs=8)

    # Under-Belly Gimballed VTOL Lift Thrusters (2 per nacelle, pointing downward)
    for vy in (-6.8, -0.6):
        sb.cyl("hull_dark", (nac_x, vy, 2.58), 0.72, 0.88, 0.55, segs=20, mirror_x=True)
        sb.cyl("exhaust_blue", (nac_x, vy, 2.24), 0.56, 0.68, 0.42, segs=20, mirror_x=True, cap_ends=False)
        sb.cyl("thruster_glow", (nac_x, vy, 2.48), 0.48, 0.48, 0.08, segs=18, mirror_x=True)


def build_dorsal_mechanical_spine(sb: ShipBuilder, variant: str):
    """Builds the dorsal recessed mechanical spine, Bezier pipes, EVA docking collar, radiators & comms mast."""
    # Central recessed mechanical spine frame along Cargo Roof (Z = 6.85 .. 7.55, Y = -10.2 .. +2.8)
    sb.box("hull_dark", (1.65, -3.70, 7.12), (0.48, 12.60, 0.58), tier="heavy", mirror_x=True)
    # Cross bridge arches spanning the dorsal mechanical trench
    for yy in (-9.2, -6.4, -3.6, -0.8, 2.0):
        sb.box("hull_slate", (0.0, yy, 7.36), (3.60, 0.46, 0.28), tier="medium")
        sb.box("hull_yellow", (1.55, yy, 7.42), (0.45, 0.52, 0.36), tier="medium", mirror_x=True)

    # Heavy Forged Lifting Lugs at 4 Roof Corners
    for lx, ly in ((3.25, -9.8), (3.25, 2.2), (2.75, 8.8)):
        lz = 7.10 if ly < 3.0 else 5.58
        sb.box("hull_yellow", (lx, ly, lz), (0.24, 0.65, 0.52), tier="medium", mirror_x=True)
        sb.cyl("titanium", (lx, ly, lz + 0.14), 0.14, 0.14, 0.32, segs=12, rot=(0, math.radians(90), 0), mirror_x=True)

    # Real Bezier Hydraulic & Cryo Pipe Bundles running the entire dorsal trench!
    pipe_specs = [
        (-1.12, 7.05, 0.075, "pipe_copper"),
        (-0.82, 7.12, 0.062, "titanium"),
        (-0.52, 7.02, 0.055, "hose_rubber"),
        (+0.52, 7.02, 0.055, "hose_rubber"),
        (+0.82, 7.12, 0.062, "titanium"),
        (+1.12, 7.05, 0.075, "pipe_copper"),
    ]
    for px, pz, rad, mk in pipe_specs:
        sb.add_pipe(mk, [
            (px, -9.8, pz - 0.15),
            (px, -8.5, pz + 0.08),
            (px, -5.0, pz + 0.10),
            (px, -1.5, pz + 0.08),
            (px, +2.4, pz - 0.12),
            (px * 0.85, +3.6, 5.75),
            (px * 0.85, +6.2, 5.62),
        ], radius=rad, res_u=16, bevel_res=6)

    # Dorsal EVA Docking Collar on Midship Crew Roof (Y = +6.4, Z = 5.45 .. 6.25)
    sb.cyl("hull_slate", (0.0, 6.40, 5.72), 1.38, 1.24, 0.56, segs=24)
    sb.cyl("hull_yellow", (0.0, 6.40, 6.06), 1.12, 1.06, 0.18, segs=24)
    sb.cyl("hull_dark", (0.0, 6.40, 6.16), 0.86, 0.86, 0.10, segs=20)
    # 4 Docking alignment guide fins
    for i in range(4):
        ang = math.radians(45 + 90 * i)
        gx, gy = math.cos(ang) * 1.18, 6.40 + math.sin(ang) * 1.18
        sb.box("titanium", (gx, gy, 6.12), (0.12, 0.36, 0.42), rot=(0, 0, ang), tier="fine")
    # Amber dorsal strobe beacon
    sb.cyl("beacon_amber", (0.0, 8.65, 5.62), 0.14, 0.10, 0.22, segs=12)

    if variant == "hauler":
        # Hauler-specific Dorsal Radiator Fin Array + Cryo Tanks + Comms Dish Mast (reaches Z = 9.5 m!)
        for tank_x in (-0.28, 0.28):
            sb.cyl("hull_slate", (tank_x, -6.5, 7.12), 0.24, 0.24, 4.6, segs=16, rot=(math.radians(90), 0, 0))
            sb.cyl("rust_accent", (tank_x, -1.4, 7.12), 0.24, 0.24, 3.8, segs=16, rot=(math.radians(90), 0, 0))
        # Twin angled radiator louver wings on rear dorsal spine
        for rx in (-2.55, 2.55):
            sb.louver_bank("hull_dark", "titanium", (rx, -5.8, 7.18), 1.35, 4.80, 0.22, slats=14,
                           rot=(0, math.radians(-14 if rx < 0 else 14), 0))
        # Asymmetric Port Industrial Comms Dish & Radar Mast (X = -1.85, Y = +1.4, Z = 6.85 .. 9.55 m!)
        sb.prism_chamfer("hull_slate", (-1.95, 1.35, 7.65), (0.95, 1.35, 1.65), chamfer=0.14, axis="Z", tier="medium")
        sb.cyl("hull_dark", (-1.95, 1.35, 8.75), 0.22, 0.16, 0.85, segs=16)
        # Parabolic industrial comms dish (faceted octagonal dish + feed horn)
        dish_c = Vector((-1.95, 1.75, 9.05))
        sb.cyl("hull_yellow", tuple(dish_c), 0.88, 0.26, 0.28, segs=16, rot=(math.radians(68), 0, math.radians(-18)))
        sb.cyl("titanium", tuple(dish_c + Vector((-0.10, 0.32, 0.14))), 0.08, 0.04, 0.48, segs=10, rot=(math.radians(68), 0, math.radians(-18)))
        # Tall starboard-aft whip comms mast reaching Z = 9.5 m
        sb.cyl_between("titanium", (2.25, -9.2, 6.85), (2.25, -9.5, 9.52), 0.06, 0.02, segs=10)
        sb.box("beacon_amber", (2.25, -9.5, 9.56), (0.14, 0.14, 0.14), tier="raw")
    else:
        # === MINING TUG VARIANT: MASSIVE DORSAL ORE-REFINERY HOPPER & CRUSHER POD! ===
        # Giant trapezoidal armored ore hopper (Y = -8.8 .. +1.8, Z = 6.85 .. 9.65 m)
        sb.prism_chamfer("hull_dark", (0.0, -3.5, 8.20), (5.20, 9.60, 2.45), chamfer=0.55, axis="Y", tier="heavy")
        sb.prism_chamfer("hull_yellow", (0.0, -3.5, 8.55), (5.55, 8.60, 1.35), chamfer=0.42, axis="Y", tier="heavy")
        # Twin angled hopper intake chutes on top
        for hy in (-6.0, -1.2):
            sb.prism_chamfer("hull_slate", (0.0, hy, 9.52), (4.20, 3.60, 0.72), chamfer=0.32, axis="Z", tier="heavy")
            sb.box("hull_dark", (0.0, hy, 9.75), (3.40, 2.80, 0.26), tier="medium")
            # Crusher grinder rollers visible inside top hopper chute
            for gx in (-0.85, 0.0, 0.85):
                sb.cyl("rust_accent", (gx, hy, 9.72), 0.28, 0.28, 2.55, segs=14, rot=(math.radians(90), 0, 0))
        # Twin Rotary Ore Separator Drums flanking hopper
        for sx in (-1.0, 1.0):
            sb.cyl("rust_accent", (2.85 * sx, -3.5, 7.65), 0.65, 0.65, 6.80, segs=18, rot=(math.radians(90), 0, 0))
            for sy in (-6.2, -3.5, -0.8):
                sb.cyl("hull_yellow", (2.85 * sx, sy, 7.65), 0.72, 0.72, 0.24, segs=18, rot=(math.radians(90), 0, 0))
        # Twin Industrial Dust-Extractor Exhaust Stacks at rear of hopper
        for sx in (-1.65, 1.65):
            sb.cyl("hull_dark", (sx, -8.55, 8.85), 0.34, 0.28, 2.10, segs=16, rot=(math.radians(-12), 0, 0))
            sb.cyl("exhaust_blue", (sx, -8.80, 9.85), 0.32, 0.36, 0.45, segs=16, rot=(math.radians(-12), 0, 0))
        # High-pressure hydraulic ore-conveyor & plasma cooling pipe manifolds flanking hopper (adds crisp industrial detail!)
        for py_off, mk in ((-6.8, "pipe_copper"), (-4.6, "titanium"), (-2.4, "hose_rubber"), (-0.2, "pipe_copper")):
            sb.add_pipe(mk, [
                (2.45, py_off, 9.15),
                (3.35, py_off, 8.65),
                (3.55, py_off, 7.60),
                (2.85, py_off, 6.82),
            ], radius=0.068, res_u=14, bevel_res=6, mirror_x=True)
        # High-visibility amber mining hazard strobe mast
        sb.cyl("titanium", (-2.10, 1.45, 9.45), 0.09, 0.07, 1.15, segs=10)
        sb.cyl("beacon_amber", (-2.10, 1.45, 10.05), 0.18, 0.18, 0.26, segs=12)


def build_forward_booms_and_nose(sb: ShipBuilder, variant: str):
    """Builds either Hauler Cargo-Winch Booms + Tow Hitches OR Mining Tug Twin Rotary Plasma Lasers."""
    # Common External Tubular Sensor Bumper / Bull-Bar Cage wrapping forward chin
    sb.add_pipe("hull_yellow", [
        (-2.65, 13.80, 2.15),
        (-2.35, 15.15, 2.15),
        (-1.20, 15.35, 2.15),
        (+1.20, 15.35, 2.15),
        (+2.35, 15.15, 2.15),
        (+2.65, 13.80, 2.15),
    ], radius=0.085, res_u=12, bevel_res=6, clamps=False)
    sb.add_pipe("hull_dark", [
        (-2.55, 13.90, 2.85),
        (-2.20, 15.10, 2.85),
        (-1.10, 15.25, 2.85),
        (+1.10, 15.25, 2.85),
        (+2.20, 15.10, 2.85),
        (+2.55, 13.90, 2.85),
    ], radius=0.068, res_u=12, bevel_res=6, clamps=False)
    # Vertical bull-bar stanchions
    for bx in (-2.15, -1.05, 1.05, 2.15):
        sb.cyl_between("hull_dark", (bx, 15.12, 2.10), (bx, 15.08, 2.90), 0.062, segs=10)

    # Bolted Heavy Nose Tow-Hitches (Center lower chin)
    for tx in (-0.65, 0.65):
        sb.box("hull_dark", (tx, 15.20, 2.48), (0.36, 0.65, 0.42), tier="medium")
        sb.cyl("titanium", (tx, 15.52, 2.48), 0.14, 0.14, 0.44, segs=14, rot=(0, math.radians(90), 0))

    if variant == "hauler":
        # === HAULER: DUAL FORWARD CARGO-WINCH FLOODLIGHT BOOMS (X = ±2.45, Y = 12.6 .. 16.4) ===
        bx = 2.48
        # Heavy girder truss boom arms projecting ahead of bridge viewport
        sb.prism_chamfer("hull_slate", (bx, 14.35, 2.45), (0.82, 3.65, 0.88), chamfer=0.16, axis="Y", tier="heavy", mirror_x=True)
        sb.box("hull_yellow", (bx, 14.55, 2.92), (0.92, 3.10, 0.24), tier="medium", mirror_x=True)
        # Truss diagonal webbing on boom flanks
        for yy in (13.3, 14.4, 15.5):
            sb.beam_between("hull_dark", (bx + 0.42, yy - 0.5, 2.08), (bx + 0.42, yy + 0.5, 2.82), 0.08, 0.08, tier="fine", mirror_x=True)
        # Coiled Industrial Steel Winch Drum mounted on top of each boom
        sb.cyl("hull_dark", (bx, 14.85, 3.22), 0.34, 0.34, 0.62, segs=18, rot=(0, math.radians(90), 0), mirror_x=True)
        sb.cyl("rust_accent", (bx, 14.85, 3.22), 0.28, 0.28, 0.50, segs=18, rot=(0, math.radians(90), 0), mirror_x=True)
        sb.box("hull_yellow", (bx + 0.34, 14.85, 3.16), (0.10, 0.58, 0.48), tier="medium", mirror_x=True)
        sb.box("hull_yellow", (bx - 0.34, 14.85, 3.16), (0.10, 0.58, 0.48), tier="medium", mirror_x=True)
        # Twin Forward High-Power Cargo Floodlight Arrays + Push-Bumper Pads
        sb.box("hull_yellow", (bx, 16.25, 2.45), (0.96, 0.36, 0.96), tier="medium", mirror_x=True)
        sb.box("work_light", (bx, 16.44, 2.66), (0.68, 0.05, 0.32), tier="raw", mirror_x=True)
        sb.box("hull_dark", (bx, 16.44, 2.18), (0.76, 0.14, 0.28), tier="medium", mirror_x=True)
        # Red/Green forward boom marker beacons
        sb.box("nav_red", (-bx - 0.48, 16.10, 2.75), (0.08, 0.24, 0.16), tier="raw")
        sb.box("nav_green", (+bx + 0.48, 16.10, 2.75), (0.08, 0.24, 0.16), tier="raw")
    else:
        # === MINING TUG: TWIN MASSIVE FORWARD ROTARY PLASMA MINING LASER BOOMS (Y = 12.6 .. 18.6!) ===
        bx = 2.68
        # Heavy articulated turret mount & armored boom arm
        sb.prism_chamfer("hull_dark", (bx, 14.40, 2.55), (1.18, 3.80, 1.15), chamfer=0.22, axis="Y", tier="heavy", mirror_x=True)
        sb.box("hull_yellow", (bx, 14.40, 3.18), (1.26, 3.20, 0.30), tier="heavy", mirror_x=True)
        # Hydraulic recoil dampers on each boom
        sb.cyl_between("hull_yellow", (bx, 13.0, 2.95), (bx, 15.2, 2.95), 0.14, segs=12, mirror_x=True)
        sb.cyl_between("titanium", (bx, 15.2, 2.95), (bx, 16.4, 2.95), 0.09, segs=12, mirror_x=True)
        # Rotating Triple-Barrel Plasma Emitter Head (Y = 16.0 .. 18.5!)
        sb.cyl("hull_dark", (bx, 16.25, 2.55), 0.56, 0.52, 0.65, segs=18, rot=(math.radians(90), 0, 0), mirror_x=True)
        for bi in range(3):
            ang = math.radians(90 + 120 * bi)
            for sx in (-1.0, 1.0):
                rx = bx * sx + math.cos(ang) * 0.28
                rz = 2.55 + math.sin(ang) * 0.28
                sb.cyl("titanium", (rx, 17.45, rz), 0.12, 0.10, 2.15, segs=14, rot=(math.radians(90), 0, 0))
                sb.cyl("mining_glow", (rx, 18.52, rz), 0.08, 0.08, 0.08, segs=12, rot=(math.radians(90), 0, 0))
        # Circular Magnetic Focusing Coils around the plasma laser barrels!
        for cy_ring in (16.95, 17.65, 18.25):
            sb.cyl("hull_yellow", (bx, cy_ring, 2.55), 0.54, 0.54, 0.16, segs=20, rot=(math.radians(90), 0, 0), mirror_x=True, cap_ends=False)
            sb.cyl("mining_glow", (bx, cy_ring, 2.55), 0.45, 0.45, 0.06, segs=20, rot=(math.radians(90), 0, 0), mirror_x=True, cap_ends=False)
        # Heavy Rock-Crusher Claw Bumper Prongs under mining booms
        sb.box("hull_yellow", (bx, 16.45, 1.72), (0.36, 1.85, 0.34), rot=(math.radians(16), 0, 0), tier="heavy", mirror_x=True)
        sb.box("titanium", (bx, 17.42, 1.98), (0.28, 0.55, 0.24), rot=(math.radians(32), 0, 0), tier="medium", mirror_x=True)
        # Power feed Bezier cable from hull into mining laser turret
        sb.add_pipe("pipe_copper", [
            (2.85, 12.2, 2.40),
            (3.45, 13.8, 2.65),
            (3.38, 15.6, 2.65),
            (2.95, 16.2, 2.55),
        ], radius=0.068, res_u=12, bevel_res=6, mirror_x=True)


def build_articulated_landing_gear(sb: ShipBuilder):
    """Builds 4 massive articulated heavy industrial landing gear legs resting squarely at Z = 0.00 m."""
    # Front pair (X = ±3.80, Y = +8.20), Rear pair (X = ±4.85, Y = -8.40)
    legs = [
        ("fwd", 3.55, 8.20, 4.10, 8.40),
        ("aft", 4.30, -8.35, 5.15, -8.55),
    ]
    for tag, top_x, top_y, foot_x, foot_y in legs:
        # Recessed wheel/skid bay housing well + open armored gear doors
        sb.box("hull_dark", (top_x, top_y, 1.75), (1.35, 2.10, 0.58), tier="heavy", mirror_x=True)
        sb.box("hull_yellow", (top_x + 0.72, top_y, 1.48), (0.14, 1.95, 0.85),
               rot=(0, math.radians(-22), 0), tier="medium", mirror_x=True)

        # Main Telescoping Hydraulic Shock Strut (Upper dark barrel + Lower bright titanium piston)
        p_top = Vector((top_x, top_y, 1.82))
        p_mid = Vector((top_x + (foot_x - top_x) * 0.52, top_y + (foot_y - top_y) * 0.52, 0.98))
        p_bot = Vector((foot_x, foot_y, 0.26))
        sb.cyl_between("hull_yellow", tuple(p_top), tuple(p_mid), 0.24, 0.22, segs=16, mirror_x=True)
        sb.cyl_between("titanium", tuple(p_mid), tuple(p_bot), 0.145, 0.145, segs=16, mirror_x=True)
        # Hydraulic seal collar ring
        sb.cyl("hull_dark", tuple(p_mid), 0.27, 0.27, 0.16, segs=16, mirror_x=True)

        # Twin Diagonal A-Frame Drag Braces anchored to main hull keel
        sb.beam_between("hull_dark", (top_x - 0.95, top_y + 1.15, 1.62), (foot_x - 0.15, foot_y, 0.65), 0.15, 0.15, tier="medium", mirror_x=True)
        sb.beam_between("hull_dark", (top_x - 0.95, top_y - 1.15, 1.62), (foot_x - 0.15, foot_y, 0.65), 0.15, 0.15, tier="medium", mirror_x=True)
        # Secondary stabilizer shock piston
        sb.cyl_between("hull_slate", (top_x + 0.45, top_y, 1.68), (foot_x + 0.22, foot_y, 0.42), 0.095, segs=12, mirror_x=True)

        # Coiled Bezier Hydraulic Brake/Leveling Hose along strut
        sb.add_pipe("hose_rubber", [
            (top_x - 0.25, top_y + 0.30, 1.75),
            (top_x + 0.15, top_y + 0.42, 1.25),
            (foot_x - 0.10, foot_y + 0.35, 0.72),
            (foot_x, foot_y + 0.22, 0.32),
        ], radius=0.032, res_u=10, bevel_res=5, mirror_x=True, clamps=False)

        # Articulated Heavy Snow/Mud Footpad Assembly resting flat at Z = 0.00 m!
        # Ankle gimbal block
        sb.box("hull_dark", (foot_x, foot_y, 0.30), (0.72, 0.88, 0.28), tier="medium", mirror_x=True)
        # Wide articulated ski/mud pad base (1.75 m W x 2.35 m L, bottom at Z = 0.00 m!)
        sb.prism_chamfer("hull_slate", (foot_x, foot_y, 0.11), (1.75, 2.35, 0.22), chamfer=0.22, axis="Z", tier="heavy", mirror_x=True, add_collision=True)
        sb.box("hull_yellow", (foot_x, foot_y, 0.22), (1.42, 1.92, 0.08), tier="medium", mirror_x=True)
        # Articulated front & rear mud-pad toe flaps
        for dy in (-1.22, 1.22):
            sb.box("hull_dark", (foot_x, foot_y + dy, 0.12), (1.48, 0.38, 0.12),
                   rot=(math.radians(14 if dy > 0 else -14), 0, 0), tier="medium", mirror_x=True)
        # Ridged traction cleats underneath
        for ty in (-0.85, -0.30, 0.30, 0.85):
            sb.box("hull_dark", (foot_x, foot_y + ty, 0.015), (1.62, 0.10, 0.03), tier="fine", mirror_x=True)


# ---------------------------------------------------------------------------
# 5. 100% Navigable Multi-Room Walkable Interiors
# ---------------------------------------------------------------------------

def build_cargo_hold_interior(sb: ShipBuilder, variant: str):
    """Room 1: Cavernous Aft Cargo Hold (Y = -11.0 .. +3.0, X = ±3.8, Z = 2.00 .. 6.25)."""
    # Walkable floor: central heavy grated walkway + recessed twin mag-lock cargo rails
    sb.box("floor_grate", (0.0, -4.0, 2.018), (2.40, 13.8, 0.036), tier="medium")
    # Recessed twin titanium mag-lock cargo tie-down tracks on port & starboard bays
    for tx in (-2.95, -1.55, 1.55, 2.95):
        sb.box("titanium", (tx, -4.0, 2.022), (0.16, 13.4, 0.044), tier="medium")
        for ty in range(-10, 3, 1):
            sb.box("hull_dark", (tx, float(ty) + 0.5, 2.048), (0.20, 0.16, 0.02), tier="fine")
    # Painted yellow walkway boundary stripes + glowing recessed sci-fi mag-lock guide strips!
    sb.box("int_yellow", (1.28, -4.0, 2.012), (0.12, 13.6, 0.024), tier="fine", mirror_x=True)
    for my in range(-10, 3, 2):
        sb.box("reactor_glow", (1.16, float(my) + 0.5, 2.038), (0.045, 0.85, 0.014), tier="raw", mirror_x=True)
        sb.box("beacon_amber", (0.0, float(my), 2.038), (0.38, 0.055, 0.012), tier="raw")

    # Interior Wall Liner Panels (matte industrial composite `int_wall` between ribs)
    sb.box("int_wall", (3.76, -4.0, 4.12), (0.08, 13.9, 4.20), tier="medium", mirror_x=True)
    # Recessed lower wainscot kick-plate armor
    sb.box("int_panel", (3.70, -4.0, 2.55), (0.12, 13.8, 1.10), tier="medium", mirror_x=True)
    # Ceiling liner ribs & recessed overhead light troughs
    sb.box("int_panel", (0.0, -4.0, 6.21), (7.50, 13.9, 0.08), tier="medium")

    # Heavy Chamfered Structural Bulkhead Ribs every 2.0 m (Y = -10, -8, -6, -4, -2, 0, +2)
    for ry in (-10.0, -8.0, -6.0, -4.0, -2.0, 0.0, 2.0):
        # Vertical side wall columns
        sb.box("hull_slate", (3.56, ry, 4.12), (0.44, 0.36, 4.25), tier="heavy", mirror_x=True)
        # Diagonal ceiling knee gussets
        sb.box("hull_yellow", (3.12, ry, 5.72), (0.95, 0.30, 0.36),
               rot=(0, math.radians(-38), 0), tier="medium", mirror_x=True)
        # Ceiling cross-beam rib
        sb.box("hull_slate", (0.0, ry, 6.08), (7.30, 0.34, 0.32), tier="heavy")
        # Overhead warm industrial cage work-light fixtures between ribs!
        if ry < 1.5:
            ly = ry + 1.0
            for lx in (-1.65, 1.65):
                sb.box("hull_dark", (lx, ly, 6.14), (0.58, 1.15, 0.14), tier="medium")
                sb.box("work_light", (lx, ly, 6.06), (0.44, 0.98, 0.04), tier="raw")
            # Yellow safety highlight chevron bracket on lower column
            sb.box("int_yellow", (3.34, ry, 2.95), (0.08, 0.38, 0.55), tier="fine", mirror_x=True)

    # Exposed Conduit Pipe Bundles running along upper cargo hold walls!
    for pz, mk in ((5.32, "pipe_copper"), (5.12, "titanium"), (4.94, "hose_rubber")):
        sb.add_pipe(mk, [
            (3.42, -10.5, pz),
            (3.42, -5.0, pz),
            (3.42, +0.5, pz),
            (3.42, +2.8, pz),
        ], radius=0.048, res_u=12, bevel_res=5, mirror_x=True)

    # === OVERHEAD GANTRY HOIST CRANE RAIL (Z = 5.65 m, spanning Y = -10.4 .. +2.2) ===
    for gx in (-2.55, 2.55):
        sb.box("int_yellow", (gx, -4.1, 5.62), (0.18, 12.6, 0.24), tier="medium")
        sb.box("hull_dark", (gx, -4.1, 5.82), (0.28, 12.6, 0.08), tier="fine")
    # Rolling Yellow Gantry Bridge Trolley parked cleanly at Y = -3.8 m (well above 4.8 m headroom!)
    gy = -3.80
    sb.box("int_yellow", (0.0, gy, 5.42), (5.35, 0.42, 0.30), tier="medium")
    sb.box("hull_dark", (2.42, gy, 5.48), (0.36, 0.78, 0.42), tier="medium", mirror_x=True)
    # Electric winch hoist carriage + dual chain drums + forged hook stowed high at Z = 4.65 m
    sb.box("hull_slate", (0.15, gy, 5.14), (0.85, 0.65, 0.38), tier="medium")
    sb.cyl("titanium", (0.15, gy, 5.14), 0.16, 0.16, 0.52, segs=14, rot=(0, math.radians(90), 0))
    sb.cyl_between("titanium", (0.02, gy, 4.98), (0.02, gy, 4.52), 0.022, segs=8)
    sb.cyl_between("titanium", (0.28, gy, 4.98), (0.28, gy, 4.52), 0.022, segs=8)
    sb.box("int_yellow", (0.15, gy, 4.46), (0.38, 0.18, 0.22), tier="fine")
    sb.cyl("hull_dark", (0.15, gy, 4.26), 0.09, 0.06, 0.22, segs=10)

    # === PORT UPPER INSPECTION CATWALK MEZZANINE (X = -3.6..-2.6, Y = -9.5..+1.5, Z = 4.35) ===
    sb.box("floor_grate", (-3.12, -4.0, 4.36), (0.96, 10.6, 0.06), tier="medium")
    sb.box("hull_dark", (-2.64, -4.0, 4.32), (0.08, 10.6, 0.16), tier="fine")
    # Yellow tubular safety railing along catwalk
    sb.cyl_between("int_yellow", (-2.64, -9.2, 5.28), (-2.64, +1.2, 5.28), 0.028, segs=8)
    sb.cyl_between("int_yellow", (-2.64, -9.2, 4.82), (-2.64, +1.2, 4.82), 0.022, segs=8)
    for py in (-9.2, -7.2, -5.2, -3.2, -1.2, 1.2):
        sb.cyl_between("int_yellow", (-2.64, py, 4.38), (-2.64, py, 5.30), 0.026, segs=8)
    # Access vertical steel ladder at Y = +1.35, X = -3.15
    for lx in (-3.35, -2.95):
        sb.cyl_between("int_yellow", (lx, 1.35, 2.02), (lx, 1.35, 5.15), 0.026, segs=8)
    for rz in range(10):
        zz = 2.28 + rz * 0.28
        sb.cyl_between("titanium", (-3.35, 1.35, zz), (-2.95, 1.35, zz), 0.018, segs=8)

    # === MAG-LOCKED REMOVABLE ISO FREIGHT CONTAINERS (Leaving wide 2.6 m central walkable aisle!) ===
    if variant == "hauler":
        # 3 Corrugated ISO Freight Containers: Port Aft (01), Starboard Aft (02), Starboard Fwd (03)
        containers = [
            (-2.35, -6.20, 2.20, 3.60, 2.15, "cargo_blue",     (0.506, 0.01, 0.660, 0.24)),  # 01
            (+2.35, -6.20, 2.20, 3.60, 2.15, "cargo_rust_red", (0.670, 0.01, 0.824, 0.24)),  # 02
            (+2.35, -1.45, 2.10, 3.20, 2.05, "cargo_olive",    (0.834, 0.01, 0.988, 0.24)),  # 03
        ]
        for cx, cy, cw, cl, ch, cmat, uv_r in containers:
            cz = 2.04 + ch * 0.5
            # Main corrugated box body
            sb.box(cmat, (cx, cy, cz), (cw - 0.12, cl - 0.12, ch - 0.12), tier="medium", add_collision=True)
            # Exterior structural corner frame beams & ISO twist-lock corner castings
            for sx in (-1, 1):
                for sy in (-1, 1):
                    sb.box("hull_dark", (cx + sx * (cw * 0.47), cy + sy * (cl * 0.47), cz), (0.14, 0.14, ch), tier="medium")
                    for sz in (-1, 1):
                        sb.box("int_yellow", (cx + sx * (cw * 0.48), cy + sy * (cl * 0.48), cz + sz * (ch * 0.47)),
                               (0.20, 0.20, 0.20), tier="fine")
            for sz in (-1, 1):
                sb.box("hull_dark", (cx, cy - cl * 0.47, cz + sz * (ch * 0.47)), (cw, 0.14, 0.14), tier="medium")
                sb.box("hull_dark", (cx, cy + cl * 0.47, cz + sz * (ch * 0.47)), (cw, 0.14, 0.14), tier="medium")
                sb.box("hull_dark", (cx - cw * 0.47, cy, cz + sz * (ch * 0.47)), (0.14, cl, 0.14), tier="medium")
                sb.box("hull_dark", (cx + cw * 0.47, cy, cz + sz * (ch * 0.47)), (0.14, cl, 0.14), tier="medium")
            # Corrugated vertical stiffening ribs along aisle-facing side
            inward_x = cx + (cw * 0.49 if cx < 0 else -cw * 0.49)
            n_ribs = 10
            for ri in range(n_ribs):
                ry = cy - cl * 0.40 + ri * (cl * 0.80 / (n_ribs - 1))
                sb.box(cmat, (inward_x, ry, cz), (0.06, 0.10, ch - 0.30), tier="fine")
            # Heavy orange ratchet tie-down cargo straps anchored to floor mag-lock tracks!
            for sy_off in (-cl * 0.28, cl * 0.28):
                sy = cy + sy_off
                sb.box("harness_strap", (cx, sy, 2.04 + ch + 0.03), (cw + 0.06, 0.09, 0.04), tier="fine")
                sb.box("harness_strap", (cx - cw * 0.51, sy, cz), (0.04, 0.09, ch + 0.04), tier="fine")
                sb.box("harness_strap", (cx + cw * 0.51, sy, cz), (0.04, 0.09, ch + 0.04), tier="fine")
                # Ratchet buckle on aisle side
                sb.box("titanium", (inward_x + (0.05 if cx < 0 else -0.05), sy, 2.65), (0.08, 0.16, 0.22), tier="fine")
            # Stencil number plaque on aisle-facing side & aft-facing end!
            aisle_x = cx + (cw * 0.505 if cx < 0 else -cw * 0.505)
            if cx < 0:
                # Facing +X
                sb.add_uv_quad(
                    f"pod_num_{cy:.1f}_side", "stencil_mat",
                    (aisle_x, cy - 0.52, cz - 0.48),
                    (aisle_x, cy + 0.52, cz - 0.48),
                    (aisle_x, cy + 0.52, cz + 0.52),
                    (aisle_x, cy - 0.52, cz + 0.52),
                    uv_rect=uv_r, thickness=0.015,
                )
            else:
                # Facing -X
                sb.add_uv_quad(
                    f"pod_num_{cy:.1f}_side", "stencil_mat",
                    (aisle_x, cy + 0.52, cz - 0.48),
                    (aisle_x, cy - 0.52, cz - 0.48),
                    (aisle_x, cy - 0.52, cz + 0.52),
                    (aisle_x, cy + 0.52, cz + 0.52),
                    uv_rect=uv_r, thickness=0.015,
                )
            # Aft-facing end stencil (facing -Y toward lowered ramp -> BL=-X, BR=+X!)
            aft_y = cy - cl * 0.505
            sb.add_uv_quad(
                f"pod_num_{cy:.1f}_aft", "stencil_mat",
                (cx - 0.48, aft_y, cz - 0.48),
                (cx + 0.48, aft_y, cz - 0.48),
                (cx + 0.48, aft_y, cz + 0.52),
                (cx - 0.48, aft_y, cz + 0.52),
                uv_rect=uv_r, thickness=0.015,
            )
    else:
        # Mining Tug Cargo Hold: Heavy cylindrical Ore Collection Silos along flanks!
        for sx in (-2.35, 2.35):
            for sy in (-7.2, -3.6):
                sb.cyl("rust_accent", (sx, sy, 3.15), 0.92, 0.92, 2.20, segs=20)
                sb.cyl("hull_yellow", (sx, sy, 2.30), 1.00, 1.00, 0.18, segs=20)
                sb.cyl("hull_yellow", (sx, sy, 3.95), 1.00, 1.00, 0.18, segs=20)
                sb.box("hull_dark", (sx, sy, 2.12), (2.05, 2.05, 0.18), tier="medium")

    # === ILLUMINATED CARGO MANIFEST TERMINAL (Port Forward X = -2.35, Y = +1.85) ===
    sb.box("hull_slate", (-2.35, 2.10, 2.65), (1.15, 0.72, 1.25), tier="medium")
    sb.box("hull_dark", (-2.35, 1.85, 3.45), (1.05, 0.24, 0.78), rot=(math.radians(16), 0, 0), tier="medium")
    # Crisp UV-mapped Cargo Manifest MFD screen facing -Y into cargo hold (BL=-X, BR=+X!)
    sb.add_uv_quad(
        "cargo_manifest_screen", "mfd_screen",
        (-2.80, 1.72, 3.16),
        (-1.90, 1.72, 3.16),
        (-1.90, 1.84, 3.74),
        (-2.80, 1.84, 3.74),
        uv_rect=(0.0, 0.0, 0.5, 0.5), thickness=0.008,
    )
    # Cargo safety bollards & aft ramp hydraulic control pedestal (X = +3.10, Y = -9.65)
    sb.box("int_yellow", (3.15, -9.65, 2.62), (0.48, 0.54, 1.20), tier="medium")
    sb.box("hull_dark", (3.15, -9.65, 3.28), (0.42, 0.44, 0.16), rot=(math.radians(-28), 0, 0), tier="fine")
    sb.box("beacon_amber", (3.15, -9.50, 3.38), (0.14, 0.10, 0.06), tier="raw")
    # Spare-parts tool rack & red fire-suppression cylinders (Port Aft X = -3.15, Y = -9.60)
    sb.box("hull_dark", (-3.22, -9.55, 3.05), (0.68, 1.55, 2.05), tier="medium")
    for sy in (-10.0, -9.55, -9.10):
        sb.cyl("valve_red", (-3.15, sy, 2.52), 0.11, 0.11, 0.78, segs=12)
        sb.box("hull_yellow", (-3.15, sy, 3.38), (0.48, 0.36, 0.28), tier="fine")
    # Yellow hazard bollards flanking doorway
    for bx in (-1.38, 1.38):
        sb.cyl("int_yellow", (bx, 2.75, 2.48), 0.10, 0.10, 0.92, segs=12)
        sb.cyl("hull_dark", (bx, 2.75, 2.86), 0.105, 0.105, 0.14, segs=12)


def build_crew_corridor_interior(sb: ShipBuilder):
    """Room 2: Midship Crew Airlock, Fusion Engineering & Mess/Bunks Corridor (Y = +3.5 .. +9.6)."""
    # Walkable central floor deck (grated spine + slate flanking floor)
    sb.box("floor_grate", (0.0, 6.55, 2.018), (2.10, 6.05, 0.036), tier="medium")
    sb.box("int_panel", (2.15, 6.55, 2.012), (2.10, 6.05, 0.024), tier="medium", mirror_x=True)
    # Matte interior walls & ceiling liner
    sb.box("int_wall", (3.16, 6.55, 3.42), (0.08, 6.05, 2.85), tier="medium", mirror_x=True)
    sb.box("int_panel", (0.0, 6.55, 4.82), (6.35, 6.05, 0.08), tier="medium")

    # Structural corridor ribs & recessed ceiling light panels
    for ry in (4.5, 6.5, 8.5):
        sb.box("hull_slate", (3.02, ry, 3.42), (0.28, 0.24, 2.84), tier="medium", mirror_x=True)
        sb.box("hull_slate", (0.0, ry, 4.72), (6.20, 0.26, 0.20), tier="medium")
    for ly in (4.0, 5.5, 7.5, 9.0):
        sb.box("hull_dark", (0.0, ly, 4.76), (1.35, 0.65, 0.08), tier="fine")
        sb.box("work_light", (0.0, ly, 4.70), (1.18, 0.48, 0.03), tier="raw")

    # === PORT WALL (X = -3.1 .. -1.45): EXPOSED FUSION POWER CONDUITS, REACTOR BAY & VALVE BANK ===
    # Fusion Reactor Manifold Bay (Y = 4.2 .. 7.4)
    sb.box("hull_dark", (-2.68, 5.80, 3.35), (0.85, 3.10, 2.65), tier="medium")
    # 3 Vertical Glowing Plasma Coolant Columns inside protective titanium cage bars
    for cy in (4.85, 5.80, 6.75):
        sb.cyl("reactor_glow", (-2.42, cy, 3.42), 0.18, 0.18, 1.85, segs=18)
        sb.cyl("hull_dark", (-2.42, cy, 2.42), 0.26, 0.26, 0.28, segs=16)
        sb.cyl("hull_dark", (-2.42, cy, 4.42), 0.26, 0.26, 0.28, segs=16)
        # Protective steel cage rings
        for cz in (2.85, 3.42, 3.98):
            sb.cyl("titanium", (-2.42, cy, cz), 0.23, 0.23, 0.05, segs=16, cap_ends=False)
    # Bezier Power & Coolant Conduit Bundles sweeping out of reactor bank along ceiling & floor!
    for idx, (yo, mk) in enumerate([(4.55, "pipe_copper"), (5.30, "titanium"), (6.25, "pipe_copper"), (7.05, "hose_rubber")]):
        sb.add_pipe(mk, [
            (-2.35, yo, 4.42),
            (-2.15, yo, 4.62),
            (-1.45, yo, 4.66),
            (-1.25, yo + 0.35, 4.66),
        ], radius=0.045, res_u=10, bevel_res=5, clamps=False)
    # Spoked Red Industrial Handwheel Valve Bank (X = -2.22, Y = 4.5..7.2)
    for vy in (4.55, 5.35, 6.25, 7.05):
        sb.add_valve_handwheel((-2.15, vy, 3.15), (1.0, 0.0, 0.0), radius=0.145, mat_key="valve_red")
    # Engineering Diagnostic Terminal (Y = 7.65, X = -2.45)
    sb.box("hull_slate", (-2.55, 7.65, 2.65), (0.85, 0.95, 1.25), tier="medium")
    sb.box("hull_dark", (-2.28, 7.65, 3.42), (0.18, 0.84, 0.62), rot=(0, math.radians(-14), 0), tier="fine")
    sb.add_uv_quad(
        "eng_diag_screen", "mfd_screen",
        (-2.16, 7.28, 3.16),
        (-2.16, 8.02, 3.16),
        (-2.26, 8.02, 3.68),
        (-2.26, 7.28, 3.68),
        uv_rect=(0.0, 0.5, 0.5, 1.0), thickness=0.008,
    )
    # Heavy EVA Suit Locker (Port Forward X = -2.55, Y = 8.85)
    sb.box("int_yellow", (-2.55, 8.85, 3.18), (0.95, 1.15, 2.30), tier="medium")
    sb.box("hull_dark", (-2.08, 8.85, 3.18), (0.08, 0.95, 2.08), tier="fine")
    sb.box("canopy_glass", (-2.04, 8.85, 3.35), (0.03, 0.78, 1.45), tier="raw")
    # Oxygen canisters & EVA helmet silhouette inside locker
    sb.cyl("hull_yellow", (-2.42, 8.65, 2.75), 0.10, 0.10, 0.72, segs=12)
    sb.cyl("hull_yellow", (-2.42, 9.05, 2.75), 0.10, 0.10, 0.72, segs=12)
    sb.cyl("titanium", (-2.38, 8.85, 3.85), 0.19, 0.18, 0.30, segs=16)

    # === STARBOARD WALL (X = +1.45 .. +3.1): COMPACT GALLEY, FOLD-DOWN MESS TABLE & DOUBLE CREW BUNKS ===
    # Aft half (Y = 3.8 .. 6.2): Crew Galley Counter + Fold-Down Mess Table & Matte-Fabric Benches
    sb.box("int_panel", (2.68, 4.95, 2.48), (0.88, 2.30, 0.92), tier="medium")
    sb.box("titanium", (2.66, 4.95, 2.96), (0.92, 2.34, 0.06), tier="fine")  # Countertop
    # Galley recessed sink & ration dispenser + overhead storage cabinets
    sb.box("hull_dark", (2.68, 4.45, 2.98), (0.52, 0.62, 0.06), tier="fine")
    sb.box("hull_slate", (2.78, 5.55, 3.25), (0.45, 0.48, 0.56), tier="fine")
    sb.box("int_panel", (2.72, 4.95, 4.22), (0.76, 2.30, 0.72), tier="medium")
    sb.box("work_light", (2.68, 4.95, 3.84), (0.18, 1.85, 0.03), tier="raw")
    # Bolted Steel Fold-Down Mess Table + Two Matte-Canvas Padded Bench Seats (X = 1.68, Y = 4.95)
    sb.box("titanium", (1.68, 4.95, 2.82), (0.78, 1.28, 0.06), tier="medium")
    sb.cyl_between("hull_dark", (1.68, 4.65, 2.02), (1.68, 4.65, 2.80), 0.045, segs=10)
    sb.cyl_between("hull_dark", (1.68, 5.25, 2.02), (1.68, 5.25, 2.80), 0.045, segs=10)
    for by in (4.12, 5.78):
        sb.box("int_panel", (1.68, by, 2.36), (0.72, 0.42, 0.10), tier="medium")
        sb.box("seat_fabric", (1.68, by, 2.46), (0.68, 0.38, 0.12), tier="medium")  # Matte fabric cushion!
        sb.cyl_between("int_panel", (1.45, by, 2.02), (1.45, by, 2.34), 0.035, segs=8)
        sb.cyl_between("int_panel", (1.92, by, 2.02), (1.92, by, 2.34), 0.035, segs=8)

    # Forward half (Y = 6.6 .. 9.3): Double-Tier Crew Bunk Alcove (Matte Canvas Mattresses & Blankets, ZERO diamond-plate!)
    sb.box("int_panel", (2.52, 7.95, 2.26), (1.22, 2.55, 0.48), tier="medium")  # Under-bunk storage drawers
    for bz in (2.56, 3.72):
        # Smooth painted-steel bunk frame + matte charcoal mattress + terracotta folded blanket + pillow
        sb.box("int_panel", (2.52, 7.95, bz), (1.18, 2.48, 0.10), tier="medium")
        sb.box("seat_fabric", (2.52, 7.95, bz + 0.13), (1.08, 2.34, 0.16), tier="medium")
        sb.box("bunk_blanket", (2.52, 7.55, bz + 0.23), (1.06, 1.48, 0.08), tier="medium")
        sb.box("int_wall", (2.52, 8.85, bz + 0.24), (0.72, 0.42, 0.12), tier="fine")
        # Bunk safety side rail + reading light
        sb.cyl_between("titanium", (1.94, 7.20, bz + 0.28), (1.94, 8.55, bz + 0.28), 0.022, segs=8)
        sb.box("work_light", (3.06, 8.88, bz + 0.62), (0.06, 0.28, 0.08), tier="raw")
    # Vertical smooth steel bunk frame posts
    for by in (6.72, 9.18):
        sb.box("int_panel", (1.94, by, 3.42), (0.10, 0.10, 2.82), tier="medium")


def build_industrial_bridge_interior(sb: ShipBuilder):
    """Room 3: Forward Panoramic Industrial Bridge (Y = +10.0 .. +14.4, Z = 2.25 .. 4.95)."""
    # Walkable flight deck floor (grated center aisle + composite side pads)
    sb.box("floor_grate", (0.0, 12.15, 2.268), (1.30, 4.10, 0.036), tier="medium")
    sb.box("int_panel", (1.80, 12.15, 2.262), (2.30, 4.10, 0.024), tier="medium", mirror_x=True)
    # Interior ceiling liner & side console sills
    sb.box("int_panel", (0.0, 12.25, 4.86), (5.60, 4.40, 0.08), tier="medium")
    sb.box("int_wall", (2.68, 11.30, 2.75), (0.08, 2.50, 1.05), tier="medium", mirror_x=True)

    # === WRAP-AROUND INDUSTRIAL FLIGHT INSTRUMENT CONSOLE & GLARESHIELD ===
    # Main lower console desk (Y = 13.35 .. 14.18, Z = 2.26 .. 3.12) — smooth painted steel, ZERO diamond-plate!
    sb.box("hull_slate", (0.0, 13.78, 2.68), (4.20, 0.88, 0.86), tier="heavy")
    sb.box("int_panel", (0.0, 13.72, 3.14), (4.30, 1.02, 0.10), tier="medium")  # Glare shield brow
    # Side angled switch consoles flanking pilot & co-pilot
    sb.box("hull_slate", (2.15, 12.55, 2.62), (0.68, 1.75, 0.72), rot=(0, 0, math.radians(-14)), tier="medium", mirror_x=True)
    # Center throttle pedestal between Pilot (port) & Co-Pilot (starboard)
    sb.box("hull_slate", (0.0, 12.55, 2.66), (0.62, 1.65, 0.78), tier="medium")
    sb.box("int_panel", (0.0, 12.60, 3.08), (0.54, 1.48, 0.08), tier="fine")

    # Twin Heavy Industrial Throttle Quadrants on Center Pedestal
    for tx in (-0.12, 0.12):
        sb.box("int_panel", (tx, 12.75, 3.16), (0.08, 0.42, 0.12), tier="fine")
        sb.cyl_between("titanium", (tx, 12.72, 3.18), (tx, 12.88, 3.44), 0.022, segs=8)
    sb.cyl("harness_strap", (0.0, 12.88, 3.44), 0.042, 0.042, 0.36, segs=12, rot=(0, math.radians(90), 0))
    # Pedestal toggle switches & warning annunciators
    for si in range(6):
        sy = 12.02 + si * 0.11
        sb.cyl("titanium", (-0.14, sy, 3.14), 0.012, 0.008, 0.05, segs=6)
        sb.cyl("titanium", (+0.14, sy, 3.14), 0.012, 0.008, 0.05, segs=6)
        if si % 2 == 0:
            sb.box("beacon_amber" if si == 0 else "nav_green", (0.0, sy, 3.13), (0.08, 0.05, 0.02), tier="raw")

    # === 4 CRISP PATTERNED INDUSTRIAL MFD TELEMETRY SCREENS ON RAISED DASHBOARD BINNACLE! ===
    # Mounted prominently at Z = 3.18 .. 3.68 m (above console glare lip, tilted 16 deg toward pilots!)
    mfd_specs = [
        ("mfd_pilot_L",   -1.46, 13.42, 0.76, 0.46, (0.0, 0.5, 0.5, 1.0), math.radians(12.0)),
        ("mfd_pilot_C",   -0.56, 13.52, 0.80, 0.48, (0.5, 0.5, 1.0, 1.0), math.radians(3.0)),
        ("mfd_copilot_C", +0.56, 13.52, 0.80, 0.48, (0.0, 0.0, 0.5, 0.5), math.radians(-3.0)),
        ("mfd_copilot_R", +1.46, 13.42, 0.76, 0.46, (0.5, 0.0, 1.0, 0.5), math.radians(-12.0)),
    ]
    for mname, mx, my, mw, mh, uvr, yaw in mfd_specs:
        # Rugged beveled monitor housing bezel + pedestal riser (smooth painted steel)
        sb.box("int_panel", (mx, my + 0.08, 3.42), (mw + 0.08, 0.14, mh + 0.08),
               rot=(math.radians(16.0), 0.0, yaw), tier="fine")
        sb.box("hull_slate", (mx, my + 0.12, 3.18), (mw * 0.65, 0.16, 0.20), rot=(0, 0, yaw), tier="fine")
        # Exact UV-mapped glowing telemetry screen quad facing aft (-Y, tilted upward 16 deg)
        rot_m = Euler((math.radians(16.0), 0.0, yaw), "XYZ").to_matrix()
        c_v = Vector((mx, my - 0.005, 3.42))
        dx = rot_m @ Vector((mw * 0.48, 0.0, 0.0))
        dz = rot_m @ Vector((0.0, 0.0, mh * 0.48))
        p0 = tuple(c_v - dx - dz)
        p1 = tuple(c_v + dx - dz)
        p2 = tuple(c_v + dx + dz)
        p3 = tuple(c_v - dx + dz)
        sb.add_uv_quad(mname, "mfd_screen", p0, p1, p2, p3, uv_rect=uvr, thickness=0.008)

    # === ANGLED OVERHEAD BREAKER & SWITCH PANELS ABOVE WINDSHIELD (Z = 4.55 .. 4.82, Y = 13.1 .. 14.1) ===
    sb.box("hull_slate", (0.0, 13.55, 4.68), (3.40, 0.92, 0.24), rot=(math.radians(-26.0), 0, 0), tier="medium")
    sb.box("int_panel", (0.0, 13.48, 4.60), (3.15, 0.74, 0.06), rot=(math.radians(-26.0), 0, 0), tier="fine")
    # 36 physical 3D toggle switches, red guarded master switches & illuminated status annunciators!
    for row in range(3):
        ry = 13.26 + row * 0.22
        rz = 4.69 - row * 0.105
        for col in range(12):
            rx = -1.32 + col * 0.24
            if col in (5, 6) and row == 1:
                sb.box("valve_red", (rx, ry, rz - 0.03), (0.07, 0.09, 0.05), tier="fine")
            elif row == 0 and col in (1, 4, 7, 10):
                sb.box("beacon_amber" if col in (1, 10) else "reactor_glow", (rx, ry, rz - 0.03), (0.09, 0.06, 0.025), tier="raw")
            else:
                sb.cyl("titanium", (rx, ry, rz - 0.03), 0.011, 0.007, 0.055, segs=6)
    # Overhead warm amber map lights & grab handles
    for gx in (-1.45, 1.45):
        sb.box("work_light", (gx, 13.10, 4.72), (0.36, 0.12, 0.03), tier="raw")
        sb.cyl_between("int_yellow", (gx - 0.22, 12.65, 4.74), (gx + 0.22, 12.65, 4.74), 0.022, segs=8)

    # === DUAL INDUSTRIAL PILOT + CO-PILOT SEATS (MATTE CANVAS FABRIC + 5-POINT HARNESSES, ZERO DIAMOND-PLATE!) ===
    # Pilot (Port X = -1.04) & Co-Pilot / Loadmaster (Starboard X = +1.04) at Y = 12.18
    for sx in (-1.04, 1.04):
        # Heavy hydraulic shock pedestal bolted to floor deck (smooth painted steel + titanium rod)
        sb.box("int_panel", (sx, 12.18, 2.34), (0.54, 0.56, 0.14), tier="medium")
        sb.cyl("titanium", (sx, 12.18, 2.52), 0.09, 0.09, 0.34, segs=12)
        # Sleek dark painted-steel bucket shell frame
        sb.box("hull_slate", (sx, 12.22, 2.72), (0.60, 0.60, 0.11), tier="medium")
        sb.box("hull_slate", (sx, 11.94, 3.20), (0.56, 0.10, 0.92), rot=(math.radians(-10), 0, 0), tier="medium")
        # Rugged MATTE FABRIC (`seat_fabric`, NEVER rusty_grate or diamond-plate!) seat cushion, backrest & bolsters
        sb.box("seat_fabric", (sx, 12.24, 2.81), (0.54, 0.54, 0.14), tier="medium")
        sb.box("seat_fabric", (sx, 12.02, 3.22), (0.50, 0.14, 0.84), rot=(math.radians(-10), 0, 0), tier="medium")
        sb.box("seat_fabric", (sx, 11.94, 3.74), (0.36, 0.14, 0.22), rot=(math.radians(-8), 0, 0), tier="medium")
        # Side thigh & shoulder bolsters + matte padded armrests
        for bx in (-0.28, 0.28):
            sb.box("seat_fabric", (sx + bx, 12.24, 2.88), (0.10, 0.52, 0.14), tier="fine")
            sb.box("seat_fabric", (sx + bx, 12.06, 3.22), (0.10, 0.20, 0.68), rot=(math.radians(-10), 0, 0), tier="fine")
            sb.box("hose_rubber", (sx + bx * 1.12, 12.26, 3.06), (0.09, 0.44, 0.08), tier="fine")
        # 5-Point Safety Harness Webbing Straps (vibrant industrial orange matte fabric + titanium buckle!)
        for hx in (-0.14, 0.14):
            sb.box("harness_strap", (sx + hx, 12.11, 3.30), (0.07, 0.035, 0.72), rot=(math.radians(-10), 0, 0), tier="fine")
            sb.box("harness_strap", (sx + hx, 11.92, 3.64), (0.07, 0.18, 0.04), tier="fine")
        sb.box("harness_strap", (sx, 12.22, 2.94), (0.50, 0.06, 0.04), tier="fine")
        sb.cyl("titanium", (sx, 12.18, 3.02), 0.055, 0.055, 0.03, segs=12, rot=(math.radians(90), 0, 0))

        # Heavy Industrial Flight Yoke Column & Rudder Pedals in front of each seat
        sb.cyl_between("int_panel", (sx, 12.92, 2.26), (sx, 12.90, 3.02), 0.055, segs=12)
        sb.box("int_panel", (sx, 12.88, 3.04), (0.44, 0.10, 0.08), tier="fine")
        for yx in (-0.20, 0.20):
            sb.cyl("hose_rubber", (sx + yx, 12.88, 3.12), 0.028, 0.028, 0.24, segs=10)
        # Rudder pedals on floor
        for rx in (-0.18, 0.18):
            sb.box("titanium", (sx + rx, 13.22, 2.38), (0.12, 0.06, 0.18), rot=(math.radians(22), 0, 0), tier="fine")


def build_hull_stencils_and_hazard_stripes(sb: ShipBuilder, variant: str):
    """Places crisp UV-mapped bolted hull stencil plaques & hazard chevron strips with exact outward normals."""
    # Row 0 (V 0.75..1.00): IRONCLAD // HVY-07  |  Row 1 (V 0.50..0.75): IRONCLAD // MIN-04
    main_uv = (0.0, 0.50, 1.0, 0.75) if variant == "miner" else (0.0, 0.75, 1.0, 1.00)
    cargo_uv = (0.0, 0.25, 0.50, 0.50)
    danger_uv = (0.50, 0.25, 1.0, 0.50)
    hazard_uv = (0.0, 0.0, 0.50, 0.25)

    # 1. Starboard & Port Main Hull Identification Plaques (`IRONCLAD // HVY-07` or `MIN-04`)
    # Mounted proudly at X = ±5.01 on upper hull flank carapace!
    sb.add_uv_quad(
        "stencil_main_stbd", "stencil_mat",
        (5.01, -0.95, 4.72),
        (5.01, +1.55, 4.72),
        (5.01, +1.55, 5.68),
        (5.01, -0.95, 5.68),
        uv_rect=main_uv, thickness=0.025,
    )
    sb.add_uv_quad(
        "stencil_main_port", "stencil_mat",
        (-5.01, +1.55, 4.72),
        (-5.01, -0.95, 4.72),
        (-5.01, -0.95, 5.68),
        (-5.01, +1.55, 5.68),
        uv_rect=main_uv, thickness=0.025,
    )
    # Secondary forward crew-cheek hull ID stencil (super legible in Front 3/4 Hero Shot!)
    sb.add_uv_quad(
        "stencil_fwd_stbd", "stencil_mat",
        (4.28, 7.80, 2.85),
        (4.28, 9.30, 2.85),
        (4.28, 9.30, 3.55),
        (4.28, 7.80, 3.55),
        uv_rect=main_uv, thickness=0.02,
    )

    # 2. Aft Cargo Bay Header Stencil (`CARGO BAY // HOLD 01`) above rear ramp doorway (facing -Y: BL=-X, BR=+X!)
    sb.add_uv_quad(
        "stencil_cargo_aft", "stencil_mat",
        (-1.75, -11.27, 5.72),
        (+1.75, -11.27, 5.72),
        (+1.75, -11.27, 6.58),
        (-1.75, -11.27, 6.58),
        uv_rect=cargo_uv, thickness=0.025,
    )

    # 3. Nacelle Outboard `DANGER THRUST` Warning Stencils on both thruster pods!
    sb.add_uv_quad(
        "stencil_danger_stbd", "stencil_mat",
        (9.76, -8.50, 4.08),
        (9.76, -5.85, 4.08),
        (9.76, -5.85, 5.12),
        (9.76, -8.50, 5.12),
        uv_rect=danger_uv, thickness=0.025,
    )
    sb.add_uv_quad(
        "stencil_danger_port", "stencil_mat",
        (-9.76, -5.85, 4.08),
        (-9.76, -8.50, 4.08),
        (-9.76, -8.50, 5.12),
        (-9.76, -5.85, 5.12),
        uv_rect=danger_uv, thickness=0.025,
    )

    # 4. Crisp Diagonal Hazard Chevron Strips flanking rear cargo doorway, nose & interior bulkhead!
    # Rear doorway side hazard pillars (facing -Y: BL=-X, BR=+X!)
    for sx in (-1.0, 1.0):
        x_lo = -4.25 if sx < 0 else 3.35
        x_hi = -3.35 if sx < 0 else 4.25
        sb.add_uv_quad(
            f"hazard_aft_{'P' if sx < 0 else 'S'}", "stencil_mat",
            (x_lo, -11.26, 2.15),
            (x_hi, -11.26, 2.15),
            (x_hi, -11.26, 2.65),
            (x_lo, -11.26, 2.65),
            uv_rect=hazard_uv, thickness=0.02,
        )
    # Forward nose chin hazard bumper strip (facing +Y: BL=+X, BR=-X!)
    sb.add_uv_quad(
        "hazard_nose_front", "stencil_mat",
        (+1.75, 14.92, 2.38),
        (-1.75, 14.92, 2.38),
        (-1.75, 14.92, 2.80),
        (+1.75, 14.92, 2.80),
        uv_rect=hazard_uv, thickness=0.02,
    )
    # Interior Cargo Hold Bulkhead Header Hazard Bar above midship doorway (facing -Y: BL=-X, BR=+X!)
    sb.add_uv_quad(
        "hazard_bulkhead_int", "stencil_mat",
        (-1.35, 2.98, 4.72),
        (+1.35, 2.98, 4.72),
        (+1.35, 2.98, 5.12),
        (-1.35, 2.98, 5.12),
        uv_rect=hazard_uv, thickness=0.015,
    )
    # Mining Tug extra hazard chevron bands on dorsal ore-refinery hopper flanks!
    if variant == "miner":
        sb.add_uv_quad(
            "hazard_hopper_stbd", "stencil_mat",
            (2.80, -7.20, 8.15),
            (2.80, +0.20, 8.15),
            (2.80, +0.20, 8.90),
            (2.80, -7.20, 8.90),
            uv_rect=main_uv, thickness=0.025,
        )


# ---------------------------------------------------------------------------
# 6. Full Build, Export & Manifest Verification Pipeline
# ---------------------------------------------------------------------------

def build_variant(variant: str, out_dir: Path, mfd_path: Path, stencil_path: Path) -> dict:
    """Builds a complete high-poly Ironclad variant, exports GLB (+ collision for hauler) & .blend."""
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene

    mats = build_materials(variant, mfd_path, stencil_path)
    sb = ShipBuilder(mats, root_name=f"Ironclad_{variant}")

    build_watertight_hull_and_shell(sb, variant)
    build_aft_hydraulic_ramp(sb)
    build_twin_thruster_nacelles(sb, variant)
    build_dorsal_mechanical_spine(sb, variant)
    build_forward_booms_and_nose(sb, variant)
    build_articulated_landing_gear(sb)
    build_cargo_hold_interior(sb, variant)
    build_crew_corridor_interior(sb)
    build_industrial_bridge_interior(sb)
    build_hull_stencils_and_hazard_stripes(sb, variant)

    visual_objs, total_tris = sb.finalize_meshes()

    # Compute exact bounding box across all visual meshes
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

    # Pack generated textures cleanly and save .blend for studio Cycles rendering
    blend_path = out_dir / f"ironclad_{variant}.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))

    # Export visual GLB (with modifiers applied so Nanite-tier bevels & normals bake cleanly!)
    glb_path = out_dir / f"ironclad_{variant}.glb"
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
    if variant == "hauler":
        # Export clean low-poly collision mesh (`ironclad_hauler_c.glb`)
        col_me = bpy.data.meshes.new("ironclad_hauler_collision")
        bmesh.ops.recalc_face_normals(sb.collision_bm, faces=sb.collision_bm.faces)
        sb.collision_bm.to_mesh(col_me)
        col_me.calc_loop_triangles()
        col_tris = len(col_me.loop_triangles)
        col_obj = bpy.data.objects.new("UCX_ironclad_hauler", col_me)
        scene.collection.objects.link(col_obj)
        bpy.ops.object.select_all(action="DESELECT")
        col_obj.select_set(True)
        bpy.context.view_layer.objects.active = col_obj
        col_path = out_dir / "ironclad_hauler_c.glb"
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
        f"[ironclad] Built variant={variant!r}: {total_tris:,} tris | "
        f"dims L={dims.y:.2f}m x W={dims.x:.2f}m x H={dims.z:.2f}m | "
        f"Z=[{min_co.z:.2f}, {max_co.z:.2f}] | {elapsed:.1f}s -> {glb_path.name}",
        flush=True,
    )
    return {
        "variant": variant,
        "designation": "IRONCLAD // MIN-04" if variant == "miner" else "IRONCLAD // HVY-07",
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
    parser = argparse.ArgumentParser(description="Build Ironclad Heavy Industrial Cargo Hauler & Mining Tug.")
    parser.add_argument("--out-dir", default="SourceAssets/generated/ship_ironclad")
    parser.add_argument("--variant", default="both", choices=("hauler", "miner", "both"))
    args = parser.parse_args(argv)

    out_dir = (PROJECT / args.out_dir).resolve() if not os.path.isabs(args.out_dir) else Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    mfd_path, stencil_path = ensure_pil_textures(out_dir)

    variants = ["hauler", "miner"] if args.variant == "both" else [args.variant]
    results = {}
    for v in variants:
        results[v] = build_variant(v, out_dir, mfd_path, stencil_path)

    manifest = {
        "ship_class": "Ironclad Heavy Industrial Freighter / Utility Tug",
        "manufacturer": "Ironclad Heavy Yards (Brutalist Industrial Design Language)",
        "coordinate_system": {"forward": "+Y", "starboard": "+X", "up": "+Z", "ground_z_m": 0.0},
        "variants": results,
        "walkable_interiors": {
            "watertight_min_wall_thickness_m": 0.50,
            "aft_hydraulic_ramp": {"y_range_m": [-16.55, -11.00], "width_m": 6.10, "slope_deg": 19.2},
            "cargo_hold": {
                "y_range_m": [-11.00, 3.00],
                "length_m": 14.00,
                "clear_width_m": 7.60,
                "floor_z_m": 2.00,
                "ceiling_z_m": 6.25,
                "headroom_m": 4.25,
                "central_aisle_width_m": 2.60,
                "features": ["overhead_gantry_crane", "3_strapped_iso_containers", "port_catwalk_mezzanine", "cargo_manifest_terminal"],
            },
            "midship_bulkhead_doorway": {"y_m": 3.25, "clear_width_m": 2.30, "clear_height_m": 2.55},
            "crew_corridor": {
                "y_range_m": [3.50, 9.60],
                "length_m": 6.10,
                "clear_width_m": 6.40,
                "floor_z_m": 2.00,
                "ceiling_z_m": 4.85,
                "headroom_m": 2.85,
                "features": ["fusion_reactor_conduits", "spoked_valve_bank", "crew_galley_mess_table", "double_crew_bunks", "eva_suit_locker"],
            },
            "bridge_bulkhead_doorway": {"y_m": 9.82, "clear_width_m": 2.10, "clear_height_m": 2.50},
            "panoramic_bridge": {
                "y_range_m": [10.00, 14.40],
                "length_m": 4.40,
                "clear_width_m": 5.40,
                "floor_z_m": 2.25,
                "ceiling_z_m": 4.95,
                "headroom_m": 2.70,
                "features": ["dual_matte_fabric_pilot_seats", "5_point_harnesses", "4_patterned_mfd_screens", "overhead_breaker_panels", "panoramic_strutted_viewport"],
            },
        },
        "modular_hardpoints": {
            "forward_booms": {"hauler": "dual_cargo_winch_floodlight_booms", "miner": "twin_rotary_plasma_mining_laser_booms"},
            "dorsal_spine": {"hauler": "radiator_grid_cryo_tanks_comms_dish", "miner": "dorsal_ore_refinery_hopper_crusher_pod"},
            "cargo_hold_payload": {"hauler": "3_iso_freight_containers", "miner": "4_ore_collection_silos"},
        },
        "textures": {
            "mfd_ui_atlas": mfd_path.name,
            "hull_stencil_atlas": stencil_path.name,
        },
    }
    manifest_path = out_dir / "ironclad_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"[ironclad] Wrote manifest -> {manifest_path}", flush=True)


if __name__ == "__main__":
    main()
