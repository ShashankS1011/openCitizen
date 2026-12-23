#!/usr/bin/env python3
"""Generates 6 seamless 2048x2048 AAA aerospace PBR texture sets for SpaceGame ships.

Outputs flat into SourceAssets/generated/ship_textures/ (matching Pillar 2A layout):
  1. ship_hull_composite  (_col, _nor, _orm)
  2. ship_hull_trim       (_col, _nor, _orm, _emi) + trim_bands.json (10 horizontal bands)
  3. ship_interior_wall   (_col, _nor, _orm)
  4. ship_deck_grate      (_col, _nor, _orm)
  5. ship_machinery       (_col, _nor, _orm)
  6. ship_fabric          (_col, _nor, _orm)
  + manifest.json
  + contact_sheet.jpg     (labelled COL | NOR | ORM | EMI contact sheet)

Channel packing:
  - _col.png : sRGB 8-bit Albedo
  - _nor.png : DirectX/Unreal tangent-space normal map (+X right, +Y down, flat = 128,128,255)
  - _orm.png : Linear masks packed as R = Ambient Occlusion, G = Roughness, B = Metallic
  - _emi.png : sRGB 8-bit Emissive mask/color (for ship_hull_trim)

Usage (on AWS worker):
  python3 Tools/cloud_blender.py py Tools/assets/generate_ship_textures.py \\
    --sync-out SourceAssets/generated/ship_textures
"""

import argparse
import json
import math
import os
import struct
import sys
import time
import zlib

import numpy as np

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    Image = None
    ImageDraw = None
    ImageFont = None

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(os.path.dirname(HERE))
DEFAULT_OUT = os.path.join(PROJECT, "SourceAssets", "generated", "ship_textures")


# ----------------------------------------------------------------------------------------------
# Fast PNG & JPEG writers
# ----------------------------------------------------------------------------------------------

def write_png_rgb(path, rgb_u8):
    """Writes an (H, W, 3) uint8 numpy array as an 8-bit RGB PNG."""
    h, w, c = rgb_u8.shape
    assert c == 3 and rgb_u8.dtype == np.uint8
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if Image is not None:
        Image.fromarray(rgb_u8, mode="RGB").save(path, format="PNG", compress_level=4)
        return

    def chunk(kind, data):
        body = kind + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)

    raw_rows = np.empty((h, w * 3 + 1), dtype=np.uint8)
    raw_rows[:, 0] = 0
    raw_rows[:, 1:] = rgb_u8.reshape(h, w * 3)
    compressed = zlib.compress(raw_rows.tobytes(), level=5)
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", compressed) + chunk(b"IEND", b""))


def write_jpeg_rgb(path, rgb_u8, quality=90):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if Image is None:
        raise RuntimeError("Pillow (PIL) is required to write contact_sheet.jpg")
    Image.fromarray(rgb_u8, mode="RGB").save(path, format="JPEG", quality=quality, subsampling=1)


def to_u8(arr):
    return np.clip(arr * 255.0 + 0.5, 0.0, 255.0).astype(np.uint8)


# ----------------------------------------------------------------------------------------------
# Seamless Periodic Procedural Math, Noise, Normal & Geometry Primitives
# ----------------------------------------------------------------------------------------------

def make_uv(size):
    t = np.linspace(0.0, 1.0, size, endpoint=False, dtype=np.float32)
    return np.meshgrid(t, t)


def smoothstep(e0, e1, x):
    span = e1 - e0
    t = np.clip((x - e0) / (span if abs(span) > 1e-7 else 1.0), 0.0, 1.0)
    return (t * t * (3.0 - 2.0 * t)).astype(np.float32)


def tileable_noise(size, freq_x, freq_y, rng):
    """Smooth periodic quintic-interpolated value noise in [0, 1]."""
    grid = rng.random((freq_y, freq_x)).astype(np.float32)
    y = np.linspace(0.0, freq_y, size, endpoint=False, dtype=np.float32)
    x = np.linspace(0.0, freq_x, size, endpoint=False, dtype=np.float32)
    yi = np.floor(y).astype(np.int32)
    xi = np.floor(x).astype(np.int32)
    yf = y - yi
    xf = x - xi
    ty = (yf * yf * yf * (yf * (yf * 6.0 - 15.0) + 10.0))[:, None]
    tx = (xf * xf * xf * (xf * (xf * 6.0 - 15.0) + 10.0))[None, :]
    y0 = yi % freq_y
    y1 = (yi + 1) % freq_y
    x0 = xi % freq_x
    x1 = (xi + 1) % freq_x
    c00 = grid[y0[:, None], x0[None, :]]
    c10 = grid[y0[:, None], x1[None, :]]
    c01 = grid[y1[:, None], x0[None, :]]
    c11 = grid[y1[:, None], x1[None, :]]
    return (c00 * (1.0 - tx) + c10 * tx) * (1.0 - ty) + (c01 * (1.0 - tx) + c11 * tx) * ty


def fbm(size, octaves, rng, aniso=(1.0, 1.0)):
    out = np.zeros((size, size), dtype=np.float32)
    total = 0.0
    for freq, weight in octaves:
        fx = max(1, int(round(freq * aniso[0])))
        fy = max(1, int(round(freq * aniso[1])))
        out += tileable_noise(size, fx, fy, rng) * weight
        total += weight
    return out / max(total, 1e-6)


def fft_blur(img, sigma):
    if sigma <= 0.0:
        return img.copy()
    h, w = img.shape
    fy = np.fft.fftfreq(h)[:, None]
    fx = np.fft.rfftfreq(w)[None, :]
    kernel = np.exp(-2.0 * (np.pi ** 2) * (sigma ** 2) * (fx * fx + fy * fy)).astype(np.float32)
    return np.fft.irfft2(np.fft.rfft2(img) * kernel, s=(h, w)).astype(np.float32)


def height_to_normal_dx(height, strength=4.5):
    """Converts periodic heightfield [0..1] to DirectX/Unreal tangent-space normal map (uint8 RGB)."""
    h = height.astype(np.float32)
    up = np.roll(h, 1, axis=0)
    dn = np.roll(h, -1, axis=0)
    lt = np.roll(h, 1, axis=1)
    rt = np.roll(h, -1, axis=1)
    ul = np.roll(up, 1, axis=1)
    ur = np.roll(up, -1, axis=1)
    dl = np.roll(dn, 1, axis=1)
    dr = np.roll(dn, -1, axis=1)

    gx = (3.0 * (ur + dr) + 10.0 * rt - 3.0 * (ul + dl) - 10.0 * lt) / 32.0
    gy = (3.0 * (dl + dr) + 10.0 * dn - 3.0 * (ul + ur) - 10.0 * up) / 32.0

    nx = -gx * strength
    ny = -gy * strength
    nz = np.ones_like(nx)
    inv_len = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz)
    nx *= inv_len
    ny *= inv_len
    nz *= inv_len

    nor = np.empty((h.shape[0], h.shape[1], 3), dtype=np.uint8)
    nor[:, :, 0] = np.clip((nx * 0.5 + 0.5) * 255.0 + 0.5, 0, 255).astype(np.uint8)
    nor[:, :, 1] = np.clip((ny * 0.5 + 0.5) * 255.0 + 0.5, 0, 255).astype(np.uint8)
    nor[:, :, 2] = np.clip((nz * 0.5 + 0.5) * 255.0 + 0.5, 0, 255).astype(np.uint8)
    return nor


def draw_seam_h(u, v, height, ao, y_pos, x0, x1, half_w, depth):
    dy = np.abs(((v - y_pos + 0.5) % 1.0) - 0.5)
    mask_x = (u >= x0) & (u <= x1) if x0 <= x1 else ((u >= x0) | (u <= x1))
    g = np.clip(1.0 - dy / max(half_w, 1e-6), 0.0, 1.0)
    g = g * g * (3.0 - 2.0 * g) * mask_x.astype(np.float32)
    height -= g * depth
    ao *= (1.0 - g * 0.62)


def draw_seam_v(u, v, height, ao, x_pos, y0, y1, half_w, depth):
    dx = np.abs(((u - x_pos + 0.5) % 1.0) - 0.5)
    mask_y = (v >= y0) & (v <= y1) if y0 <= y1 else ((v >= y0) | (v <= y1))
    g = np.clip(1.0 - dx / max(half_w, 1e-6), 0.0, 1.0)
    g = g * g * (3.0 - 2.0 * g) * mask_y.astype(np.float32)
    height -= g * depth
    ao *= (1.0 - g * 0.62)


def draw_chamfer_rect_seam(u, v, height, ao, x0, x1, y0, y1, chamfer, half_w, depth):
    """Carves a crisp chamfered-corner aerospace access panel seam."""
    cx, cy = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
    hx, hy = 0.5 * (x1 - x0), 0.5 * (y1 - y0)
    dx = np.abs(u - cx)
    dy = np.abs(v - cy)
    # Octagonal chamfered box SDF
    d_box = np.maximum(dx - hx, dy - hy)
    d_diag = (dx + dy - (hx + hy - chamfer)) * 0.70710678
    sdf = np.maximum(d_box, d_diag)
    groove = np.clip(1.0 - np.abs(sdf) / max(half_w, 1e-6), 0.0, 1.0)
    groove = groove * groove * (3.0 - 2.0 * groove)
    height -= groove * depth
    ao *= (1.0 - groove * 0.65)
    return sdf < 0.0


def add_fastener(u, v, height, ao, metal, cx, cy, r_outer):
    dx = ((u - cx + 0.5) % 1.0) - 0.5
    dy = ((v - cy + 0.5) % 1.0) - 0.5
    d = np.sqrt(dx * dx + dy * dy)
    ring = np.clip(1.0 - np.abs(d - r_outer * 0.78) / (r_outer * 0.26), 0.0, 1.0)
    core = np.clip(1.0 - d / (r_outer * 0.36), 0.0, 1.0)
    cap = (d < r_outer * 0.86).astype(np.float32)
    height -= ring * 0.24 + core * 0.30
    ao *= (1.0 - ring * 0.48 - core * 0.42)
    metal[:] = np.maximum(metal, cap * 0.72)


def load_bold_font(px_size):
    if ImageFont is None:
        return None
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
    ]
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, px_size)
            except OSError:
                pass
    return ImageFont.load_default()


# ----------------------------------------------------------------------------------------------
# 1. ship_hull_composite — Large multi-scale aerospace armor panels (NO bathroom tiles!)
# ----------------------------------------------------------------------------------------------

def gen_ship_hull_composite(size, seed=201):
    """Pass 2 satin-matte military/aerospace composite hull plating (roughness 0.50-0.68).

    Reserves lower roughness (0.28-0.38) strictly for bare machined titanium fasteners,
    hatch latches, and fine chamfered edge-chipped wear highlights.
    """
    rng = np.random.default_rng(seed)
    u, v = make_uv(size)

    height = np.full((size, size), 0.86, dtype=np.float32)
    ao = np.ones((size, size), dtype=np.float32)
    panel_lum = np.zeros((size, size), dtype=np.float32)
    panel_rough = np.zeros((size, size), dtype=np.float32)
    metal = np.full((size, size), 0.06, dtype=np.float32)
    bare_mask = np.zeros((size, size), dtype=np.float32)

    # Large asymmetric multi-scale aerospace hull skin plates (5 broad staggered sheets)
    # Stronger panel-to-panel tonal (+/-4.5-6.5%) & roughness variation so plates read distinctly!
    zones = [
        (0.00, 0.58, 0.00, 0.44, +0.034, -0.048),
        (0.58, 1.00, 0.00, 0.44, -0.028, +0.042),
        (0.00, 0.34, 0.44, 0.80, -0.024, +0.036),
        (0.34, 1.00, 0.44, 0.80, +0.026, -0.034),
        (0.00, 1.00, 0.80, 1.00, -0.038, +0.052),
    ]
    for x0, x1, y0, y1, dl, dr in zones:
        m = (u >= x0) & (u < x1) & (v >= y0) & (v < y1)
        panel_lum[m] = dl
        panel_rough[m] = dr
        height[m] += dl * 0.22

    # Crisp deepened chamfered primary & secondary panel seams (~4-5px wide at 2048px)
    sw = 0.0024
    draw_seam_h(u, v, height, ao, 0.00, 0.0, 1.0, sw * 1.22, 0.44)
    draw_seam_h(u, v, height, ao, 0.44, 0.0, 1.0, sw * 1.18, 0.42)
    draw_seam_h(u, v, height, ao, 0.80, 0.0, 1.0, sw * 1.18, 0.42)
    draw_seam_v(u, v, height, ao, 0.00, 0.00, 0.44, sw * 1.08, 0.38)
    draw_seam_v(u, v, height, ao, 0.58, 0.00, 0.44, sw * 1.08, 0.38)
    draw_seam_v(u, v, height, ao, 0.34, 0.44, 0.80, sw * 1.08, 0.38)
    draw_seam_v(u, v, height, ao, 0.74, 0.80, 1.00, sw * 1.05, 0.36)
    # Subtle structural spar cross-scribe lines (finer secondary seams)
    draw_seam_v(u, v, height, ao, 0.28, 0.00, 0.44, sw * 0.65, 0.18)
    draw_seam_h(u, v, height, ao, 0.62, 0.00, 0.34, sw * 0.65, 0.18)

    # Chamfered hexagonal-corner aerospace inspection hatch + recessed avionics port
    hatch_m = draw_chamfer_rect_seam(u, v, height, ao, 0.44, 0.72, 0.50, 0.72, 0.030, sw * 1.02, 0.38)
    height[hatch_m] -= 0.024
    panel_lum[hatch_m] -= 0.036
    panel_rough[hatch_m] += 0.048

    sub_m = draw_chamfer_rect_seam(u, v, height, ao, 0.10, 0.28, 0.14, 0.28, 0.018, sw * 0.92, 0.34)
    height[sub_m] -= 0.018
    panel_lum[sub_m] -= 0.022

    # Flush pull inside the hatch: painted like the rest, read by its shallow edge alone. Bare metal here had nothing
    # to reflect in a dark cabin and showed as a black square on every wall.
    draw_chamfer_rect_seam(u, v, height, ao, 0.648, 0.682, 0.596, 0.624, 0.007, sw * 0.55, 0.16)

    # Countersunk flush aerospace fasteners cleanly placed near panel corners
    rf = 0.0036
    fasteners = [
        (0.022, 0.022), (0.558, 0.022), (0.022, 0.418), (0.558, 0.418),
        (0.602, 0.022), (0.978, 0.022), (0.602, 0.418), (0.978, 0.418),
        (0.022, 0.462), (0.318, 0.462), (0.022, 0.778), (0.318, 0.778),
        (0.362, 0.462), (0.978, 0.462), (0.362, 0.778), (0.978, 0.778),
        (0.022, 0.822), (0.718, 0.822), (0.762, 0.822), (0.978, 0.822),
        (0.022, 0.978), (0.718, 0.978), (0.762, 0.978), (0.978, 0.978),
        # Hatch & sub-panel perimeter bolts
        (0.468, 0.525), (0.692, 0.525), (0.468, 0.695), (0.692, 0.695),
        (0.580, 0.525), (0.580, 0.695),
        (0.122, 0.162), (0.258, 0.162), (0.122, 0.258), (0.258, 0.258),
    ]
    for fx, fy in fasteners:
        add_fastener(u, v, height, ao, metal, fx, fy, rf)

    # Fine aircraft micro-rivet lines running along structural spars (cleanly spaced!)
    rm_riv = 0.0019
    for k in range(16):
        rx = (k + 0.5) / 16.0
        for ry in (0.011, 0.429, 0.451, 0.789, 0.811):
            add_fastener(u, v, height, ao, metal, rx, ry, rm_riv)
    for k in range(8):
        ry_v = 0.04 + k * 0.05
        add_fastener(u, v, height, ao, metal, 0.569, ry_v, rm_riv)
        add_fastener(u, v, height, ao, metal, 0.591, ry_v, rm_riv)
    bare_mask = np.maximum(bare_mask, (metal > 0.55).astype(np.float32))

    # Satin-matte anisotropic composite micro-grain + directional airflow soot streaks
    micro = fbm(size, [(44, 0.45), (128, 0.35), (320, 0.20)], rng)
    aniso_grain = fbm(size, [(16, 0.42), (64, 0.36), (220, 0.22)], rng, aniso=(0.16, 6.0))
    airflow = fbm(size, [(4, 0.48), (14, 0.32), (48, 0.20)], rng, aniso=(0.28, 3.8))
    broad = fbm(size, [(3, 0.60), (9, 0.40)], rng)

    height += (micro - 0.5) * 0.018 + (aniso_grain - 0.5) * 0.015

    # Subtle exhaust/intake carbon soot streaking & hydraulic grease grime bleeding aft of hatches/seams
    seam_raw = np.clip(1.0 - ao, 0.0, 1.0)
    soot_streak = np.clip((airflow - 0.46) * 1.9, 0.0, 1.0) * np.clip(fft_blur(seam_raw, size * 0.014) * 3.2, 0.0, 1.0)
    # Hydraulic grime halo around the inspection hatch & latch
    hatch_grime = np.clip(
        np.exp(-(((u - 0.66) / 0.09) ** 2 + ((v - 0.63) / 0.08) ** 2)) * 0.65
        + np.exp(-(((u - 0.19) / 0.07) ** 2 + ((v - 0.24) / 0.06) ** 2)) * 0.45,
        0.0, 1.0,
    ) * (0.45 + 0.55 * broad)
    grime_total = np.clip(soot_streak * 0.58 + hatch_grime * 0.55, 0.0, 0.75)

    # Crisp edge highlight along chamfered seam lips (only thin bare-metal edge wear!)
    seam_blur = fft_blur(seam_raw, size * 0.0024)
    edge_hi = np.clip((seam_blur - seam_raw * 0.76) * 4.2, 0.0, 1.0) * np.clip((micro - 0.36) * 2.4, 0.0, 1.0)
    metal = np.clip(metal + edge_hi * 0.68, 0.0, 0.94)
    bare_mask = np.clip(np.maximum(bare_mask, edge_hi * 0.85), 0.0, 1.0)

    # Clean aerospace satin-matte composite albedo (~0.73 neutral so liveries stay bright & vivid)
    base_val = (
        0.73 + panel_lum
        + (broad - 0.5) * 0.056
        + (airflow - 0.5) * 0.044
        + (aniso_grain - 0.5) * 0.030
        + (micro - 0.5) * 0.018
    )
    # Deepen recessed panel-seam dark AO grooves + subtle carbon soot & hydraulic grime darkening
    base_val = base_val * (0.36 + 0.64 * ao) * (1.0 - grime_total * 0.24) + edge_hi * 0.055
    base_val = np.clip(base_val, 0.09, 0.95)
    # Slight warm oil/soot hue shift inside grime pockets
    col = np.stack([
        base_val * (0.992 - grime_total * 0.02),
        base_val * (1.000 - grime_total * 0.03),
        base_val * (1.010 - grime_total * 0.05),
    ], axis=-1)

    # AUTHENTIC SATIN-MATTE MILITARY AEROSPACE ROUGHNESS (0.50 - 0.68 on painted composite!)
    # Lower roughness (0.28 - 0.38) reserved STRICTLY for bare fasteners, latches & chipped edges!
    paint_rough = np.clip(
        0.58 + panel_rough
        + (broad - 0.5) * 0.11
        + (airflow - 0.5) * 0.08
        + (aniso_grain - 0.5) * 0.05
        + (1.0 - ao) * 0.26
        + grime_total * 0.14,
        0.48, 0.88,
    )
    bare_rough = np.clip(0.32 + (micro - 0.5) * 0.08, 0.26, 0.39)
    rough = paint_rough * (1.0 - bare_mask) + bare_rough * bare_mask

    orm = np.stack([np.clip(ao, 0.18, 1.0), np.clip(rough, 0.24, 0.92), metal], axis=-1)
    nor = height_to_normal_dx(height, strength=6.4)
    return col, nor, orm, None


# ----------------------------------------------------------------------------------------------
# 2. ship_hull_trim — 10 Horizontal Aerospace Trim Bands + Emissive Map + trim_bands.json
# ----------------------------------------------------------------------------------------------

TRIM_BAND_SPECS = [
    ("chamfered_rib", "Chamfered structural aerospace hull rib with recessed bolt channel & countersunk fasteners", False),
    ("intake_louvers", "Deep angled aerospace intake/radiator louver slats with brushed titanium leading edges", False),
    ("maintenance_hatch", "Flush segmented maintenance hatches with beveled seams, recessed latches & corner bolts", False),
    ("greeble_trench", "Recessed mechanical greeble trench with braided conduits, ribbed piping & clamp brackets", False),
    ("caution_chevrons", "High-contrast diagonal aerospace caution chevrons (left: yellow/black, right: red/white)", False),
    ("livery_stripe", "Precision aerospace racing/livery stripe band (crimson-orange & crisp white pinstripe)", False),
    ("titanium_thruster_ring", "Heat-blued machined titanium thruster collar ring with temper gradients & radial grooves", False),
    ("canopy_seal", "Dark matte ribbed rubber canopy weatherstrip gasket & beveled anodized mullion trim", False),
    ("emissive_nav_strip", "Recessed aerospace emissive nav/accent strip (cyan, warm-white, amber, red/green nav)", True),
    ("aerospace_stencils", "Aerospace hull stencils: WYV-04, NO STEP, RESCUE, DOCK, WARNING THRUST & arrows", False),
]


def _render_stencils_band(size, y0_px, y1_px):
    """Renders crisp aerospace stencils using PIL into a float mask & amber accent mask."""
    bh = y1_px - y0_px
    mask_white = np.zeros((bh, size), dtype=np.float32)
    mask_accent = np.zeros((bh, size), dtype=np.float32)
    if Image is None:
        return mask_white, mask_accent

    img_w = Image.new("L", (size, bh), 0)
    img_a = Image.new("L", (size, bh), 0)
    dw = ImageDraw.Draw(img_w)
    da = ImageDraw.Draw(img_a)

    f_big = load_bold_font(int(bh * 0.40))
    f_med = load_bold_font(int(bh * 0.25))
    f_sm = load_bold_font(int(bh * 0.18))

    cy = int(bh * 0.24)
    # 1. WYV-04 hull designation with border frame
    dw.rectangle([28, int(bh * 0.14), 395, int(bh * 0.86)], outline=235, width=4)
    dw.text((46, cy), "WYV-04", fill=255, font=f_big)
    dw.text((48, int(bh * 0.68)), "GUNSHIP / DROPSHIP", fill=190, font=f_sm)

    # 2. NO STEP with hazard brackets
    da.rectangle([425, int(bh * 0.18), 755, int(bh * 0.82)], outline=240, width=5)
    dw.text((452, int(bh * 0.32)), "NO STEP", fill=245, font=f_med)

    # 3. RESCUE with red/orange arrow triangle
    da.polygon([(790, int(bh * 0.50)), (855, int(bh * 0.22)), (855, int(bh * 0.78))], fill=255)
    dw.text((875, int(bh * 0.28)), "RESCUE", fill=255, font=f_med)
    dw.text((877, int(bh * 0.64)), "CANOPY RELEASE", fill=200, font=f_sm)

    # 4. DOCK collar marker
    dw.rectangle([1175, int(bh * 0.18), 1405, int(bh * 0.82)], outline=220, width=4)
    dw.text((1205, int(bh * 0.28)), "DOCK", fill=255, font=f_med)
    da.rectangle([1200, int(bh * 0.67), 1380, int(bh * 0.74)], fill=230)

    # 5. WARNING THRUST + chevron arrows
    da.rectangle([1440, int(bh * 0.16), 2018, int(bh * 0.29)], fill=255)
    dw.text((1452, int(bh * 0.36)), "WARNING THRUST", fill=255, font=f_med)
    dw.text((1454, int(bh * 0.68)), "EXHAUST HAZARD  >>>", fill=215, font=f_sm)

    mask_white = np.asarray(img_w, dtype=np.float32) / 255.0
    mask_accent = np.asarray(img_a, dtype=np.float32) / 255.0
    return mask_white, mask_accent


def gen_ship_hull_trim(size, seed=202):
    rng = np.random.default_rng(seed)
    u, v = make_uv(size)

    col = np.full((size, size, 3), 0.22, dtype=np.float32)
    height = np.full((size, size), 0.72, dtype=np.float32)
    ao = np.ones((size, size), dtype=np.float32)
    rough = np.full((size, size), 0.38, dtype=np.float32)
    metal = np.full((size, size), 0.60, dtype=np.float32)
    emi = np.zeros((size, size, 3), dtype=np.float32)

    n_bands = len(TRIM_BAND_SPECS)
    edges_px = [int(round(size * i / n_bands)) for i in range(n_bands + 1)]
    bands_meta = []

    brush = fbm(size, [(14, 0.5), (54, 0.3), (180, 0.2)], rng, aniso=(0.25, 4.0))
    micro = fbm(size, [(44, 0.5), (140, 0.5)], rng)

    for idx, (bname, bdesc, is_emi) in enumerate(TRIM_BAND_SPECS):
        r0, r1 = edges_px[idx], edges_px[idx + 1]
        v0, v1 = r0 / size, r1 / size
        pad = 0.006
        bands_meta.append({
            "index": idx,
            "name": bname,
            "description": bdesc,
            "rows_px": [r0, r1],
            "v_dx": [round(v0, 4), round(v1, 4)],
            "v_dx_safe": [round(v0 + pad, 4), round(v1 - pad, 4)],
            "v_blender": [round(1.0 - v1, 4), round(1.0 - v0, 4)],
            "v_blender_safe": [round(1.0 - v1 + pad, 4), round(1.0 - v0 - pad, 4)],
            "emissive": is_emi,
        })

        bm = (v >= v0) & (v < v1)
        lv = np.clip((v - v0) / max(v1 - v0, 1e-6), 0.0, 1.0)
        draw_seam_h(u, v, height, ao, v0, 0.0, 1.0, 0.0024, 0.36)

        if bname == "chamfered_rib":
            # Raised chamfered center flange + top/bottom recessed bolt channels
            rib = bm & (lv > 0.22) & (lv < 0.78)
            bevel_top = smoothstep(0.16, 0.26, lv) * (1.0 - smoothstep(0.74, 0.84, lv))
            height[bm] = 0.58 + bevel_top[bm] * 0.30
            ao[bm] = 0.60 + bevel_top[bm] * 0.38
            col[bm] = np.array([0.52, 0.55, 0.59], dtype=np.float32)
            col[rib] = np.array([0.62, 0.65, 0.69], dtype=np.float32)
            metal[bm] = 0.76
            rough[bm] = 0.32
            for k in range(12):
                add_fastener(u, v, height, ao, metal, (k + 0.5) / 12.0, v0 + (v1 - v0) * 0.50, 0.0075)
                if k % 2 == 0:
                    draw_seam_v(u, v, height, ao, k / 12.0, v0 + 0.004, v1 - 0.004, 0.0018, 0.22)

        elif bname == "intake_louvers":
            # 24 angled aerospace louver slats inside recessed frame
            inner = bm & (lv > 0.14) & (lv < 0.86)
            col[bm] = np.array([0.16, 0.18, 0.21], dtype=np.float32)
            height[bm] = 0.78
            slat_phase = (u * 24.0) % 1.0
            on_slat = inner & (slat_phase > 0.14) & (slat_phase < 0.86)
            gap = inner & (~on_slat)
            ramp = np.clip((slat_phase - 0.14) / 0.72, 0.0, 1.0)
            height[on_slat] = 0.44 + ramp[on_slat] * 0.36
            ao[on_slat] = 0.36 + ramp[on_slat] * 0.60
            col[on_slat, 0] = 0.22 + ramp[on_slat] * 0.24
            col[on_slat, 1] = 0.24 + ramp[on_slat] * 0.26
            col[on_slat, 2] = 0.27 + ramp[on_slat] * 0.28
            metal[on_slat] = 0.82
            rough[on_slat] = 0.30
            height[gap] = 0.16
            ao[gap] = 0.16
            col[gap] = np.array([0.04, 0.045, 0.055], dtype=np.float32)
            rough[gap] = 0.78

        elif bname == "maintenance_hatch":
            # 4 segmented flush hatches with chamfered bezels & latch cutouts (satin-matte composite)
            col[bm] = np.array([0.36, 0.39, 0.43], dtype=np.float32)
            metal[bm] = 0.18
            rough[bm] = 0.58
            for k in range(4):
                hx0, hx1 = k * 0.25 + 0.025, (k + 1) * 0.25 - 0.025
                hy0, hy1 = v0 + (v1 - v0) * 0.14, v1 - (v1 - v0) * 0.14
                hm = draw_chamfer_rect_seam(u, v, height, ao, hx0, hx1, hy0, hy1, 0.012, 0.0022, 0.34)
                col[hm] = np.array([0.48, 0.51, 0.55], dtype=np.float32) if k % 2 == 0 else np.array([0.42, 0.45, 0.49], dtype=np.float32)
                # Latch pocket
                lm = bm & (u > hx1 - 0.055) & (u < hx1 - 0.018) & (lv > 0.36) & (lv < 0.64)
                height[lm] -= 0.18
                ao[lm] *= 0.52
                col[lm] = np.array([0.12, 0.13, 0.15], dtype=np.float32)
                metal[lm] = 0.85
                rough[lm] = 0.34
                for cx in (hx0 + 0.016, hx1 - 0.016):
                    for cy in (hy0 + 0.012, hy1 - 0.012):
                        add_fastener(u, v, height, ao, metal, cx, cy, 0.0045)

        elif bname == "greeble_trench":
            # Recessed mechanical conduit trench with 3 horizontal pipes & vertical clamp bridges
            trench = bm & (lv > 0.12) & (lv < 0.88)
            col[bm] = np.array([0.22, 0.24, 0.27], dtype=np.float32)
            height[trench] = 0.24
            ao[trench] = 0.28
            col[trench] = np.array([0.07, 0.075, 0.085], dtype=np.float32)
            # 3 parallel cylindrical pipes in trench
            for py, pr, pcol in (
                (0.28, 0.10, (0.56, 0.59, 0.63)),
                (0.50, 0.11, (0.68, 0.38, 0.18)),  # copper/braided hydraulic line
                (0.72, 0.09, (0.46, 0.49, 0.54)),
            ):
                dist = np.abs(lv - py) / pr
                pm = trench & (dist < 1.0)
                cyl_h = np.sqrt(np.clip(1.0 - dist * dist, 0.0, 1.0))
                braid = 0.5 + 0.5 * np.sin(2.0 * np.pi * (u * 80.0 + lv * 20.0)) * np.sin(2.0 * np.pi * (u * 80.0 - lv * 20.0))
                height[pm] = 0.32 + cyl_h[pm] * 0.42 + braid[pm] * 0.03
                ao[pm] = 0.35 + cyl_h[pm] * 0.60
                for ch in range(3):
                    col[pm, ch] = pcol[ch] * (0.65 + 0.35 * cyl_h[pm])
                metal[pm] = 0.88
                rough[pm] = 0.30
            # Clamp brackets every 1/8 U
            cl = trench & (((u * 8.0) % 1.0) < 0.16)
            height[cl] = 0.82
            ao[cl] = 0.90
            col[cl] = np.array([0.28, 0.30, 0.34], dtype=np.float32)
            metal[cl] = 0.80
            rough[cl] = 0.36

        elif bname == "caution_chevrons":
            # Left half: classic yellow/charcoal caution stripes; Right half: red/white rescue chevrons (satin-matte)
            inner = bm & (lv > 0.10) & (lv < 0.90)
            col[bm] = np.array([0.11, 0.12, 0.13], dtype=np.float32)
            metal[bm] = 0.06
            rough[bm] = 0.60
            stripe_val = ((u * 22.0 + lv * 2.2) % 1.0) < 0.50
            left_m = inner & (u < 0.50)
            right_m = inner & (u >= 0.50)
            col[left_m & stripe_val] = np.array([0.86, 0.63, 0.05], dtype=np.float32)
            col[left_m & (~stripe_val)] = np.array([0.07, 0.075, 0.082], dtype=np.float32)
            col[right_m & stripe_val] = np.array([0.76, 0.11, 0.08], dtype=np.float32)
            col[right_m & (~stripe_val)] = np.array([0.84, 0.85, 0.87], dtype=np.float32)
            height[inner] = 0.74

        elif bname == "livery_stripe":
            # Sleek RSI-style aerospace racing livery stripe: charcoal + crisp white + bold burnt crimson-orange
            col[bm] = np.array([0.11, 0.125, 0.15], dtype=np.float32)
            metal[bm] = 0.12
            rough[bm] = 0.56
            main_s = bm & (lv > 0.22) & (lv < 0.66)
            pin_w = bm & (lv > 0.72) & (lv < 0.84)
            col[main_s] = np.array([0.78, 0.18, 0.04], dtype=np.float32)
            col[pin_w] = np.array([0.86, 0.88, 0.90], dtype=np.float32)
            height[main_s] = 0.76
            height[pin_w] = 0.75

        elif bname == "titanium_thruster_ring":
            # Heat-blued machined titanium thruster ring with realistic temper gradient & micro-grooves
            grooves = 0.5 + 0.5 * np.cos(2.0 * np.pi * lv * 14.0)
            radial = 0.5 + 0.5 * np.cos(2.0 * np.pi * u * 48.0)
            height[bm] = 0.62 + grooves[bm] * 0.14 + radial[bm] * 0.06
            ao[bm] = 0.68 + grooves[bm] * 0.28
            # Heat temper shift across V: silver-titanium -> straw gold -> violet-blue -> gunmetal
            t_gold = np.exp(-((lv - 0.32) / 0.16) ** 2)
            t_viol = np.exp(-((lv - 0.56) / 0.15) ** 2)
            t_blue = np.exp(-((lv - 0.76) / 0.18) ** 2)
            r_c = 0.56 + t_gold * 0.22 - t_blue * 0.24 + t_viol * 0.04
            g_c = 0.57 + t_gold * 0.12 - t_viol * 0.20 - t_blue * 0.12
            b_c = 0.60 - t_gold * 0.24 + t_viol * 0.18 + t_blue * 0.26
            col[bm, 0] = np.clip(r_c[bm], 0.10, 0.92)
            col[bm, 1] = np.clip(g_c[bm], 0.10, 0.92)
            col[bm, 2] = np.clip(b_c[bm], 0.10, 0.94)
            metal[bm] = 0.95
            rough[bm] = np.clip(0.22 + (1.0 - grooves[bm]) * 0.14, 0.14, 0.48)
            for k in range(16):
                add_fastener(u, v, height, ao, metal, (k + 0.5) / 16.0, v0 + (v1 - v0) * 0.16, 0.0055)

        elif bname == "canopy_seal":
            # Dark matte ribbed rubber canopy gasket + anodized edge frame
            ribs = 0.5 + 0.5 * np.cos(2.0 * np.pi * lv * 7.0)
            gasket = bm & (lv > 0.18) & (lv < 0.82)
            col[bm] = np.array([0.08, 0.085, 0.095], dtype=np.float32)
            metal[bm] = 0.55
            rough[bm] = 0.42
            col[gasket] = np.array([0.032, 0.033, 0.038], dtype=np.float32)
            height[gasket] = 0.68 + ribs[gasket] * 0.14
            ao[gasket] = 0.55 + ribs[gasket] * 0.40
            metal[gasket] = 0.02
            rough[gasket] = 0.86

        elif bname == "emissive_nav_strip":
            # Recessed dark bezel housing with 4 emissive color segments
            col[bm] = np.array([0.08, 0.09, 0.10], dtype=np.float32)
            metal[bm] = 0.65
            rough[bm] = 0.34
            strip = bm & (lv > 0.28) & (lv < 0.72)
            height[strip] = 0.54
            rough[strip] = 0.16
            metal[strip] = 0.0
            # Segments: 0..0.35 cyan, 0.35..0.65 warm white, 0.65..0.82 amber, 0.82..0.91 red, 0.91..1.0 green
            segs = [
                (0.01, 0.34, (0.18, 0.84, 1.00)),
                (0.36, 0.64, (1.00, 0.94, 0.82)),
                (0.66, 0.81, (1.00, 0.64, 0.12)),
                (0.83, 0.905, (1.00, 0.12, 0.08)),
                (0.92, 0.99, (0.14, 1.00, 0.28)),
            ]
            for sx0, sx1, scol in segs:
                sm = strip & (u > sx0) & (u < sx1)
                col[sm] = np.array(scol, dtype=np.float32)
                emi[sm] = np.array(scol, dtype=np.float32)

        elif bname == "aerospace_stencils":
            # Dark satin-matte composite stencil strip with crisp painted military markings
            col[bm] = np.array([0.13, 0.145, 0.165], dtype=np.float32)
            metal[bm] = 0.08
            rough[bm] = 0.60
            mw, ma = _render_stencils_band(size, r0, r1)
            sub_col = col[r0:r1, :, :]
            sub_col[:] = (
                sub_col * (1.0 - np.clip(mw + ma, 0.0, 1.0))[:, :, None]
                + np.array([0.88, 0.90, 0.92], dtype=np.float32) * mw[:, :, None]
                + np.array([0.92, 0.42, 0.05], dtype=np.float32) * ma[:, :, None]
            )
            rough[r0:r1, :] = np.clip(rough[r0:r1, :] - (mw + ma) * 0.04, 0.50, 0.88)

    # Fine metal brushing across non-emissive bands
    height += (brush - 0.5) * 0.014 + (micro - 0.5) * 0.010
    col = np.clip(col * (0.94 + 0.12 * brush[:, :, None]) * (0.45 + 0.55 * ao[:, :, None]), 0.01, 0.98)
    # Restore crisp emissive albedo where lit
    lit_mask = np.max(emi, axis=-1) > 0.05
    col[lit_mask] = emi[lit_mask]

    orm = np.stack([np.clip(ao, 0.14, 1.0), np.clip(rough, 0.12, 0.96), np.clip(metal, 0.0, 1.0)], axis=-1)
    nor = height_to_normal_dx(height, strength=6.4)
    return col, nor, orm, emi, bands_meta


# ----------------------------------------------------------------------------------------------
# 3. ship_interior_wall — Clean ribbed aerospace cabin bulkhead panels & acoustic padding
# ----------------------------------------------------------------------------------------------

def gen_ship_interior_wall(size, seed=203):
    rng = np.random.default_rng(seed)
    u, v = make_uv(size)

    height = np.full((size, size), 0.82, dtype=np.float32)
    ao = np.ones((size, size), dtype=np.float32)
    metal = np.full((size, size), 0.06, dtype=np.float32)
    rough = np.full((size, size), 0.62, dtype=np.float32)
    lum = np.full((size, size), 0.72, dtype=np.float32)

    # Architectural spacecraft cabin wall bands:
    # 0.00..0.24 : Upper padded acoustic bulkhead with micro-perforated sound baffle inserts
    # 0.24..0.76 : Clean ribbed aerospace composite mid panels (2 wide chamfered bays)
    # 0.76..0.84 : Recessed accent utility rail / wiring reveal
    # 0.84..1.00 : Dark brushed metallic scuff kickplate
    sw = 0.0028
    for y_s in (0.00, 0.24, 0.76, 0.84):
        draw_seam_h(u, v, height, ao, y_s, 0.0, 1.0, sw, 0.34)
    draw_seam_v(u, v, height, ao, 0.00, 0.0, 1.0, sw, 0.34)
    draw_seam_v(u, v, height, ao, 0.50, 0.24, 0.76, sw, 0.30)

    # Upper acoustic padding: softly quilted horizontal cushions + perforated baffle strip
    ac_m = (v > 0.03) & (v < 0.21)
    pillow = np.sin(np.pi * np.clip((v - 0.03) / 0.18, 0.0, 1.0))
    height[ac_m] = 0.80 + pillow[ac_m] * 0.09
    lum[ac_m] = 0.66
    rough[ac_m] = 0.74
    perf = (v > 0.065) & (v < 0.175) & (((u * 2.0) % 1.0) > 0.08) & (((u * 2.0) % 1.0) < 0.92)
    dots = np.clip((np.sin(2.0 * np.pi * u * 72.0) * np.sin(2.0 * np.pi * v * 72.0) - 0.52) * 4.5, 0.0, 1.0) * perf
    height -= dots * 0.13
    ao *= (1.0 - dots * 0.38)

    # Mid composite bulkhead subtle horizontal structural ribs (clean recessed bevel flutes)
    for ry in (0.38, 0.50, 0.62):
        draw_seam_h(u, v, height, ao, ry, 0.04, 0.46, 0.0045, 0.14)
        draw_seam_h(u, v, height, ao, ry, 0.54, 0.96, 0.0045, 0.14)

    # Utility rail recess (0.76..0.84)
    rail = (v > 0.765) & (v < 0.835)
    height[rail] = 0.62
    ao[rail] *= 0.74
    lum[rail] = 0.34
    metal[rail] = 0.72
    rough[rail] = 0.36

    # Lower kickplate (0.84..1.00) with brushed horizontal metal finish
    kick = v >= 0.845
    lum[kick] = 0.44
    metal[kick] = 0.58
    rough[kick] = 0.40

    # Flush corner fasteners
    for cx in (0.026, 0.474, 0.526, 0.974):
        for cy in (0.268, 0.732):
            add_fastener(u, v, height, ao, metal, cx, cy, 0.0046)

    grain = fbm(size, [(36, 0.45), (110, 0.35), (260, 0.20)], rng)
    broad = fbm(size, [(5, 0.60), (14, 0.40)], rng)
    height += (grain - 0.5) * 0.014

    base = np.clip((lum + (broad - 0.5) * 0.032 + (grain - 0.5) * 0.020) * (0.48 + 0.52 * ao), 0.12, 0.94)
    col = np.stack([base * 1.004, base, base * 0.994], axis=-1)
    rough = np.clip(rough + (grain - 0.5) * 0.09 + (1.0 - ao) * 0.26, 0.22, 0.94)
    orm = np.stack([np.clip(ao, 0.26, 1.0), rough, np.clip(metal, 0.0, 1.0)], axis=-1)
    nor = height_to_normal_dx(height, strength=5.0)
    return col, nor, orm, None


# ----------------------------------------------------------------------------------------------
# 4. ship_deck_grate — Anti-slip walkways + slotted steel grating over recessed cable sub-floor
# ----------------------------------------------------------------------------------------------

def gen_ship_deck_grate(size, seed=204):
    rng = np.random.default_rng(seed)
    u, v = make_uv(size)

    # 2x2 modular floor deck panels with solid anti-slip walkway borders & deep slotted grating wells
    tu = (u * 2.0) % 1.0
    tv = (v * 2.0) % 1.0

    height = np.full((size, size), 0.78, dtype=np.float32)
    ao = np.ones((size, size), dtype=np.float32)
    metal = np.full((size, size), 0.74, dtype=np.float32)
    rough = np.full((size, size), 0.42, dtype=np.float32)
    col = np.full((size, size, 3), 0.42, dtype=np.float32)

    # Tile perimeter groove
    bd = np.minimum(np.minimum(tu, 1.0 - tu), np.minimum(tv, 1.0 - tv))
    seam = np.clip(1.0 - bd / 0.015, 0.0, 1.0)
    height -= seam * 0.44
    ao *= (1.0 - seam * 0.68)

    # Anti-slip border frame (0.00..0.11 & 0.89..1.00) with crisp diamond tread studs
    in_well = (tu > 0.11) & (tu < 0.89) & (tv > 0.11) & (tv < 0.89)
    # Grating bars inside well: 12 crisp longitudinal bars + 3 cross stiffeners
    bu = np.abs(((tu - 0.11) / 0.78 * 12.0) % 1.0 - 0.5)
    bv = np.abs(((tv - 0.11) / 0.78 * 3.0) % 1.0 - 0.5)
    on_bar = (bu < 0.21) | (bv < 0.11)
    slot = in_well & (~on_bar)

    # Dark recessed cable sub-floor visible through the grating slots!
    sub_h = np.full((size, size), 0.10, dtype=np.float32)
    sub_col = np.full((size, size, 3), 0.06, dtype=np.float32)
    # Subtle braided under-floor conduits running along U and V
    cable1 = np.exp(-(((v * 4.0) % 1.0 - 0.30) / 0.07) ** 2)
    cable2 = np.exp(-(((v * 4.0) % 1.0 - 0.72) / 0.06) ** 2)
    sub_h += cable1 * 0.14 + cable2 * 0.12
    sub_col[:, :, 0] += cable1 * 0.18 + cable2 * 0.08
    sub_col[:, :, 1] += cable1 * 0.10 + cable2 * 0.12
    sub_col[:, :, 2] += cable1 * 0.05 + cable2 * 0.16

    height[slot] = sub_h[slot]
    ao[slot] = 0.18 + (sub_h[slot] - 0.10) * 0.90
    col[slot] = sub_col[slot]
    metal[slot] = 0.40
    rough[slot] = 0.76

    # Raised anti-slip diamond tread on solid walkways & cross-bars
    solid_top = (~slot) & (bd > 0.018)
    du = (tu * 28.0) % 1.0 - 0.5
    dv = (tv * 28.0) % 1.0 - 0.5
    diamond = np.clip(1.0 - (np.abs(du + dv) + np.abs(du - dv)) * 2.5, 0.0, 1.0)
    height += diamond * solid_top.astype(np.float32) * 0.12
    metal[solid_top] = np.clip(0.76 + diamond[solid_top] * 0.20, 0.0, 1.0)

    # Boot scuff & brushed steel wear along central walkway
    scuff = fbm(size, [(10, 0.5), (34, 0.3), (120, 0.2)], rng)
    foot_lane = np.exp(-((u - 0.50) / 0.28) ** 2) * (0.45 + 0.55 * scuff)
    height += (scuff - 0.5) * 0.022 * solid_top.astype(np.float32)
    top_val = np.clip((0.54 + (scuff - 0.5) * 0.14 + diamond * 0.11 + foot_lane * 0.06) * (0.30 + 0.70 * ao), 0.08, 0.92)
    col[solid_top, 0] = top_val[solid_top] * 0.98
    col[solid_top, 1] = top_val[solid_top] * 1.00
    col[solid_top, 2] = top_val[solid_top] * 1.03
    rough[solid_top] = np.clip(
        0.52 + (1.0 - ao[solid_top]) * 0.28 - diamond[solid_top] * 0.15 - foot_lane[solid_top] * 0.08 + (scuff[solid_top] - 0.5) * 0.14,
        0.28, 0.92,
    )

    orm = np.stack([np.clip(ao, 0.14, 1.0), rough, metal], axis=-1)
    nor = height_to_normal_dx(height, strength=7.8)
    return col, nor, orm, None


# ----------------------------------------------------------------------------------------------
# 5. ship_machinery — Bare titanium/gunmetal engines, copper heat-exchangers, braided hoses
# ----------------------------------------------------------------------------------------------

def gen_ship_machinery(size, seed=205):
    rng = np.random.default_rng(seed)
    u, v = make_uv(size)

    height = np.full((size, size), 0.44, dtype=np.float32)
    ao = np.full((size, size), 0.52, dtype=np.float32)
    metal = np.full((size, size), 0.84, dtype=np.float32)
    rough = np.full((size, size), 0.36, dtype=np.float32)
    col = np.full((size, size, 3), 0.34, dtype=np.float32)

    # Quadrant 1 (u<0.48, v<0.48): Copper heat-exchanger radiator fins with dark structural rails
    q1 = (u > 0.02) & (u < 0.48) & (v > 0.02) & (v < 0.48)
    fin_w = 0.5 + 0.5 * np.cos(2.0 * np.pi * u * 52.0)
    height[q1] = 0.42 + fin_w[q1] * 0.40
    ao[q1] = 0.28 + fin_w[q1] * 0.70
    col[q1, 0] = 0.56 + fin_w[q1] * 0.26
    col[q1, 1] = 0.30 + fin_w[q1] * 0.18
    col[q1, 2] = 0.15 + fin_w[q1] * 0.10
    metal[q1] = 0.94
    rough[q1] = 0.26 + (1.0 - fin_w[q1]) * 0.22
    # Horizontal titanium tie-bars over copper fins
    rail1 = q1 & ((np.abs(v - 0.16) < 0.018) | (np.abs(v - 0.34) < 0.018))
    height[rail1] = 0.88
    ao[rail1] = 0.92
    col[rail1] = np.array([0.48, 0.51, 0.55], dtype=np.float32)

    # Quadrant 2 (u>0.52, v<0.48): Braided titanium/steel hydraulic hoses + anodized clamps
    q2 = (u > 0.52) & (u < 0.98) & (v > 0.02) & (v < 0.48)
    height[q2] = 0.22
    ao[q2] = 0.24
    col[q2] = np.array([0.09, 0.10, 0.12], dtype=np.float32)
    phase = ((v - 0.02) / 0.46 * 5.0) % 1.0
    pr = np.abs(phase - 0.5) * 2.0
    cyl_h = np.sqrt(np.clip(1.0 - pr * pr, 0.0, 1.0))
    braid = 0.5 + 0.5 * np.sin(2.0 * np.pi * (u * 76.0 + v * 76.0)) * np.sin(2.0 * np.pi * (u * 76.0 - v * 76.0))
    on_pipe = q2 & (pr < 0.88)
    height[on_pipe] = 0.30 + cyl_h[on_pipe] * 0.52 + braid[on_pipe] * 0.045
    ao[on_pipe] = 0.30 + cyl_h[on_pipe] * 0.68
    col[on_pipe, 0] = 0.44 + cyl_h[on_pipe] * 0.24
    col[on_pipe, 1] = 0.47 + cyl_h[on_pipe] * 0.25
    col[on_pipe, 2] = 0.51 + cyl_h[on_pipe] * 0.26
    metal[on_pipe] = 0.92
    rough[on_pipe] = 0.28 + (1.0 - braid[on_pipe]) * 0.14
    clamp = q2 & (((u > 0.63) & (u < 0.68)) | ((u > 0.82) & (u < 0.87)))
    height[clamp] = 0.90
    ao[clamp] = 0.94
    col[clamp] = np.array([0.68, 0.46, 0.10], dtype=np.float32)  # gold-anodized clamp collars

    # Quadrant 3 (u<0.48, v>0.52): Machined titanium hydraulic manifold with bolted circular valves
    q3 = (u > 0.02) & (u < 0.48) & (v > 0.52) & (v < 0.98)
    height[q3] = 0.68
    ao[q3] = 0.84
    col[q3] = np.array([0.36, 0.39, 0.43], dtype=np.float32)
    for cx, cy, rad, is_cu in ((0.155, 0.75, 0.105, True), (0.355, 0.75, 0.095, False)):
        d = np.sqrt((u - cx) ** 2 + (v - cy) ** 2)
        ring = (d < rad) & (d > rad * 0.66)
        hub = d <= rad * 0.66
        height[ring] = 0.88
        ao[ring] = 0.95
        col[ring] = np.array([0.74, 0.48, 0.24], dtype=np.float32) if is_cu else np.array([0.62, 0.65, 0.70], dtype=np.float32)
        height[hub] = 0.56 + (1.0 - d[hub] / (rad * 0.66)) * 0.26
        ao[hub] = 0.64 + (1.0 - d[hub] / (rad * 0.66)) * 0.30
        col[hub] = np.array([0.24, 0.26, 0.30], dtype=np.float32)
        for k in range(6):
            ang = 2.0 * math.pi * k / 6.0
            add_fastener(u, v, height, ao, metal, cx + math.cos(ang) * rad * 0.82, cy + math.sin(ang) * rad * 0.82, 0.008)

    # Quadrant 4 (u>0.52, v>0.52): Gunmetal power-distribution housing with cooling slots & copper busbars
    q4 = (u > 0.52) & (u < 0.98) & (v > 0.52) & (v < 0.98)
    height[q4] = 0.76
    ao[q4] = 0.88
    col[q4] = np.array([0.26, 0.28, 0.32], dtype=np.float32)
    metal[q4] = 0.74
    for k in range(4):
        sy0 = 0.57 + k * 0.092
        sm = (u > 0.57) & (u < 0.93) & (v > sy0) & (v < sy0 + 0.048)
        height[sm] = 0.46
        ao[sm] = 0.40
        col[sm] = np.array([0.12, 0.13, 0.15], dtype=np.float32) if k != 1 else np.array([0.66, 0.38, 0.18], dtype=np.float32)

    # Structural dividing gunmetal web
    frame = (~q1) & (~q2) & (~q3) & (~q4)
    height[frame] = 0.74
    ao[frame] = 0.78
    col[frame] = np.array([0.22, 0.24, 0.28], dtype=np.float32)

    grime = fbm(size, [(12, 0.45), (48, 0.35), (150, 0.20)], rng)
    height += (grime - 0.5) * 0.020
    col = np.clip(col * (0.90 + 0.20 * grime[:, :, None]) * (0.34 + 0.66 * ao[:, :, None]), 0.04, 0.94)
    rough = np.clip(rough + (1.0 - ao) * 0.32 + (grime - 0.5) * 0.14, 0.14, 0.94)
    orm = np.stack([np.clip(ao, 0.16, 1.0), rough, np.clip(metal, 0.0, 1.0)], axis=-1)
    nor = height_to_normal_dx(height, strength=7.2)
    return col, nor, orm, None


# ----------------------------------------------------------------------------------------------
# 6. ship_fabric — Stitched technical ballistic cockpit upholstery
# ----------------------------------------------------------------------------------------------

def gen_ship_fabric(size, seed=206):
    rng = np.random.default_rng(seed)
    u, v = make_uv(size)

    # Fine technical ripstop ballistic weave
    wx = np.sin(2.0 * np.pi * u * 180.0)
    wy = np.sin(2.0 * np.pi * v * 180.0)
    weave = 0.5 + 0.22 * wx + 0.22 * wy + 0.20 * wx * wy
    ripstop = ((np.abs(((u * 28.0) % 1.0) - 0.5) < 0.05) | (np.abs(((v * 28.0) % 1.0) - 0.5) < 0.05)).astype(np.float32)

    # Ergonomic quilted aerospace bolster channels (4 horizontal ribs)
    quilt = np.abs(np.sin(np.pi * v * 4.0))
    quilt_h = np.power(quilt, 0.32)

    # Double-stitched seam dashes flanking each channel valley
    stitch = np.zeros((size, size), dtype=np.float32)
    for k in range(4):
        vy = k * 0.25
        for off in (-0.012, 0.012):
            dy = np.abs(((v - (vy + off) + 0.5) % 1.0) - 0.5)
            dash = ((u * 90.0) % 1.0) < 0.56
            stitch = np.maximum(stitch, (dy < 0.0022).astype(np.float32) * dash.astype(np.float32))

    grain = fbm(size, [(16, 0.50), (60, 0.30), (190, 0.20)], rng)
    height = 0.32 + quilt_h * 0.46 + weave * 0.08 + ripstop * 0.025 + stitch * 0.10 + (grain - 0.5) * 0.035
    ao = np.clip(0.50 + quilt_h * 0.44 + (weave - 0.5) * 0.10, 0.24, 1.0)

    base = np.clip((0.56 + (grain - 0.5) * 0.06 + (weave - 0.5) * 0.04 + ripstop * 0.02) * (0.48 + 0.52 * ao), 0.12, 0.88)
    col = np.stack([base * 0.94, base * 0.97, base * 1.04], axis=-1)
    # Subtle contrasting titanium-grey double-stitch thread
    col = col * (1.0 - stitch[:, :, None] * 0.65) + np.array([0.74, 0.77, 0.82], dtype=np.float32) * (stitch[:, :, None] * 0.65)

    rough = np.clip(0.78 + (1.0 - ao) * 0.16 + (grain - 0.5) * 0.08 - stitch * 0.14, 0.48, 0.98)
    orm = np.stack([ao, rough, np.zeros_like(ao)], axis=-1)
    nor = height_to_normal_dx(height, strength=4.6)
    return col, nor, orm, None


# ----------------------------------------------------------------------------------------------
# Labelled Contact Sheet Generator (matches Pillar 2A COL | NOR | ORM | EMI layout)
# ----------------------------------------------------------------------------------------------

def build_contact_sheet(out_dir, entries):
    if Image is None:
        print("[ship_textures] Warning: PIL unavailable, skipping contact_sheet.jpg", file=sys.stderr)
        return
    tile = 384
    pad = 14
    header_h = 46
    cols = 4
    rows = len(entries)
    sheet_w = pad + cols * (tile + pad)
    sheet_h = header_h + pad + rows * (tile + pad)

    canvas = Image.new("RGB", (sheet_w, sheet_h), (20, 22, 26))
    draw = ImageDraw.Draw(canvas)
    f_hdr = load_bold_font(20)
    f_lbl = load_bold_font(14)
    f_sub = load_bold_font(12)

    draw.text(
        (pad, 12),
        "SHIP AEROSPACE PBR TEXTURE SUITE (2048x2048) - COL | NOR | ORM (R:AO G:ROUGH B:MET) | EMI",
        fill=(228, 234, 242),
        font=f_hdr,
    )

    for r, entry in enumerate(entries):
        name = entry["name"]
        y0 = header_h + pad + r * (tile + pad)
        maps = [
            ("COL", entry["col"]),
            ("NOR", entry["nor"]),
            ("ORM", entry["orm"]),
            ("EMI", entry["emi"]),
        ]
        for c, (tag, arr) in enumerate(maps):
            x0 = pad + c * (tile + pad)
            if arr is None:
                draw.rectangle([x0, y0, x0 + tile, y0 + tile], fill=(28, 30, 36), outline=(52, 56, 66), width=1)
                draw.text((x0 + 22, y0 + tile // 2 - 8), f"{name.upper()} ({tag}: N/A)", fill=(130, 138, 152), font=f_lbl)
                continue
            thumb = Image.fromarray(arr, mode="RGB").resize((tile, tile), Image.Resampling.LANCZOS)
            canvas.paste(thumb, (x0, y0))
            draw.rectangle([x0, y0, x0 + tile, y0 + tile], outline=(62, 68, 80), width=1)
            # Label pill top-left
            lbl = f"{name.upper()}  {tag}"
            draw.rectangle([x0 + 4, y0 + 4, x0 + 12 + len(lbl) * 9, y0 + 26], fill=(16, 18, 24))
            draw.text((x0 + 9, y0 + 7), lbl, fill=(235, 240, 248), font=f_lbl)

            # Band callouts on ship_hull_trim NOR panel
            if name == "ship_hull_trim" and tag == "NOR":
                for b_idx, (bname, _, _) in enumerate(TRIM_BAND_SPECS):
                    by = y0 + int((b_idx + 0.25) * tile / len(TRIM_BAND_SPECS))
                    btxt = f"{b_idx}:{bname[:16].upper()}"
                    draw.rectangle([x0 + tile - 146, by - 2, x0 + tile - 4, by + 15], fill=(14, 16, 22))
                    draw.text((x0 + tile - 142, by), btxt, fill=(195, 220, 255), font=f_sub)

    out_path = os.path.join(out_dir, "contact_sheet.jpg")
    canvas.save(out_path, format="JPEG", quality=91, subsampling=1)
    print(f"[ship_textures] wrote contact sheet -> {out_path} ({sheet_w}x{sheet_h})")


# ----------------------------------------------------------------------------------------------
# Main
# ----------------------------------------------------------------------------------------------

SET_SPECS = [
    ("ship_hull_composite", gen_ship_hull_composite),
    ("ship_hull_trim", gen_ship_hull_trim),
    ("ship_interior_wall", gen_ship_interior_wall),
    ("ship_deck_grate", gen_ship_deck_grate),
    ("ship_machinery", gen_ship_machinery),
    ("ship_fabric", gen_ship_fabric),
]


def main():
    parser = argparse.ArgumentParser(description="Generate 6 seamless 2K aerospace ship PBR texture sets.")
    parser.add_argument("--out", default=DEFAULT_OUT, help="Output directory")
    parser.add_argument("--size", type=int, default=2048, help="Texture resolution (default: 2048)")
    args = parser.parse_args()

    os.makedirs(args.out, exist_ok=True)
    t0 = time.time()
    manifest = {"version": "4.5", "size": args.size, "sets": {}}
    contact_entries = []

    for name, fn in SET_SPECS:
        ts = time.time()
        res = fn(args.size)
        if len(res) == 5:
            col, nor, orm, emi, bands_meta = res
        else:
            col, nor, orm, emi = res
            bands_meta = None

        col_u8 = to_u8(col)
        orm_u8 = to_u8(orm)
        emi_u8 = to_u8(emi) if emi is not None else None

        files = {
            "col": f"{name}_col.png",
            "nor": f"{name}_nor.png",
            "orm": f"{name}_orm.png",
        }
        write_png_rgb(os.path.join(args.out, files["col"]), col_u8)
        write_png_rgb(os.path.join(args.out, files["nor"]), nor)
        write_png_rgb(os.path.join(args.out, files["orm"]), orm_u8)
        if emi_u8 is not None:
            files["emi"] = f"{name}_emi.png"
            write_png_rgb(os.path.join(args.out, files["emi"]), emi_u8)

        manifest["sets"][name] = files
        contact_entries.append({"name": name, "col": col_u8, "nor": nor, "orm": orm_u8, "emi": emi_u8})

        if bands_meta is not None:
            trim_json = {"texture": name, "size": args.size, "bands": bands_meta}
            with open(os.path.join(args.out, "trim_bands.json"), "w", encoding="utf-8") as fh:
                json.dump(trim_json, fh, indent=2)
                fh.write("\n")

        print(f"[ship_textures] generated {name} ({args.size}x{args.size}, {', '.join(files)}) in {time.time() - ts:.2f}s", flush=True)

    with open(os.path.join(args.out, "manifest.json"), "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=2)
        fh.write("\n")

    build_contact_sheet(args.out, contact_entries)
    print(f"[ship_textures] DONE ({len(SET_SPECS)} sets) in {time.time() - t0:.2f}s -> {args.out}", flush=True)


if __name__ == "__main__":
    main()
