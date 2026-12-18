#!/usr/bin/env python3
"""Tier 0 Architectural PBR Texture & Trim Sheet Generator for SpaceGame Locations.

Generates six 2048x2048 PBR texture sets into SourceAssets/generated/location_textures/:
  1. loc_concrete_deck     (_col, _nor, _orm)
  2. loc_industrial_steel  (_col, _nor, _orm)
  3. loc_white_cladding    (_col, _nor, _orm)
  4. loc_curtain_glass     (_col, _nor, _orm, _emi)
  5. loc_trim_arch         (_col, _nor, _orm, _emi) + trim_bands.json (10 horizontal bands)
  6. loc_interior_finish   (_col, _nor, _orm)

Channel packing:
  - _col.png : sRGB 8-bit Albedo
  - _nor.png : DirectX/Unreal tangent-space normal map (+X right, +Y down, flat = 128,128,255)
  - _orm.png : Linear masks packed as R = Ambient Occlusion, G = Roughness, B = Metallic
  - _emi.png : sRGB 8-bit Emissive mask/color (where applicable)

Also renders a labelled JPEG contact sheet:
  SourceAssets/generated/location_textures/contact_sheet.jpg

Usage:
  python3 Tools/assets/generate_location_textures.py [--size 2048] [--out DIR]
"""

import argparse
import json
import math
import os
import struct
import subprocess
import sys
import time
import zlib

# Auto-reexec with Blender's bundled Python if numpy is missing from system Python.
try:
    import numpy as np
except ModuleNotFoundError:
    _candidates = [
        "/Applications/Blender.app/Contents/Resources/5.2/python/bin/python3.13",
        "/Applications/Blender.app/Contents/Resources/5.1/python/bin/python3.11",
        "/Applications/Blender.app/Contents/Resources/4.3/python/bin/python3.11",
    ]
    for _py in _candidates:
        if os.path.exists(_py):
            os.execv(_py, [_py] + sys.argv)
    raise

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(os.path.dirname(HERE))
DEFAULT_OUT = os.path.join(PROJECT, "SourceAssets", "generated", "location_textures")


# ----------------------------------------------------------------------------------------------
# Fast Pure-NumPy PNG Writer + macOS sips JPEG Converter
# ----------------------------------------------------------------------------------------------

def write_png_rgb(path, rgb_u8):
    """Writes an (H, W, 3) uint8 numpy array as an 8-bit RGB PNG."""
    h, w, c = rgb_u8.shape
    assert c == 3 and rgb_u8.dtype == np.uint8

    def chunk(kind, data):
        body = kind + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)

    raw_rows = np.empty((h, w * 3 + 1), dtype=np.uint8)
    raw_rows[:, 0] = 0
    raw_rows[:, 1:] = rgb_u8.reshape(h, w * 3)
    compressed = zlib.compress(raw_rows.tobytes(), level=5)

    os.makedirs(os.path.dirname(path), exist_ok=True)
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", compressed) + chunk(b"IEND", b""))


def write_jpeg_via_sips(path_jpg, rgb_u8, quality=88):
    """Writes a compact JPEG via temporary PNG + macOS sips (no PIL dependency)."""
    tmp_png = path_jpg + ".tmp.png"
    write_png_rgb(tmp_png, rgb_u8)
    try:
        subprocess.run(
            ["/usr/bin/sips", "-s", "format", "jpeg", "-s", "formatOptions", str(quality), tmp_png, "--out", path_jpg],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    finally:
        if os.path.exists(tmp_png):
            os.remove(tmp_png)


# ----------------------------------------------------------------------------------------------
# Vectorized Procedural Math, Seamless Noise, Blur, Normal & AO Primitives
# ----------------------------------------------------------------------------------------------

def make_uv(size):
    """Returns (U, V) in [0, 1), where U increases left->right and V increases top->bottom."""
    g = np.linspace(0.0, 1.0, size, endpoint=False, dtype=np.float32)
    return np.meshgrid(g, g)


def smoothstep(e0, e1, x):
    span = e1 - e0
    safe_span = np.where(np.abs(span) < 1e-7, 1.0, span)
    t = np.clip((x - e0) / safe_span, 0.0, 1.0)
    return (t * t * (3.0 - 2.0 * t)).astype(np.float32)


def tileable_noise(h, w, freq_x, freq_y, rng):
    """Periodic quintic-interpolated value noise in [0, 1] of shape (h, w)."""
    grid = rng.random((freq_y, freq_x)).astype(np.float32)
    y = np.linspace(0.0, freq_y, h, endpoint=False, dtype=np.float32)
    x = np.linspace(0.0, freq_x, w, endpoint=False, dtype=np.float32)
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


def fbm(h, w, octaves, rng, aniso=(1.0, 1.0)):
    """Seamless multi-octave fractal noise in [0, 1]."""
    out = np.zeros((h, w), dtype=np.float32)
    amp = 1.0
    total = 0.0
    for freq, weight in octaves:
        fx = max(1, int(round(freq * aniso[0])))
        fy = max(1, int(round(freq * aniso[1])))
        out += tileable_noise(h, w, fx, fy, rng) * (amp * weight)
        total += amp * weight
        amp *= 0.5
    return out / max(total, 1e-6)


def fft_blur(img, sigma, axis_scale=(1.0, 1.0)):
    """Periodic 2D Gaussian blur via real FFT."""
    if sigma <= 0.0:
        return img.copy()
    h, w = img.shape
    fy = np.fft.fftfreq(h)[:, None] * axis_scale[0]
    fx = np.fft.rfftfreq(w)[None, :] * axis_scale[1]
    kernel = np.exp(-2.0 * (np.pi ** 2) * (sigma ** 2) * (fx * fx + fy * fy)).astype(np.float32)
    return np.fft.irfft2(np.fft.rfft2(img) * kernel, s=(h, w)).astype(np.float32)


def height_to_normal_dx(height, strength=4.0, wrap_y=True):
    """Converts heightfield [0..1] to DirectX/UE5 tangent-space normal map (uint8 RGB).
    DirectX: +X right -> +R, +Y down -> +G, flat = (128, 128, 255)."""
    h = height.astype(np.float32)
    h_l = np.roll(h, 1, axis=1)
    h_r = np.roll(h, -1, axis=1)
    if wrap_y:
        h_u = np.roll(h, 1, axis=0)
        h_d = np.roll(h, -1, axis=0)
    else:
        h_u = np.vstack([h[0:1, :], h[:-1, :]])
        h_d = np.vstack([h[1:, :], h[-1:, :]])
    h_ul = np.roll(h_u, 1, axis=1)
    h_ur = np.roll(h_u, -1, axis=1)
    h_dl = np.roll(h_d, 1, axis=1)
    h_dr = np.roll(h_d, -1, axis=1)

    dx = (3.0 * (h_ur - h_ul) + 10.0 * (h_r - h_l) + 3.0 * (h_dr - h_dl)) / 32.0
    dy = (3.0 * (h_dl - h_ul) + 10.0 * (h_d - h_u) + 3.0 * (h_dr - h_ur)) / 32.0

    nx = -dx * strength
    ny = -dy * strength
    nz = np.ones_like(nx)
    inv_len = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz)
    nx *= inv_len
    ny *= inv_len
    nz *= inv_len

    rgb = np.empty((*h.shape, 3), dtype=np.uint8)
    rgb[..., 0] = np.clip(np.round((nx * 0.5 + 0.5) * 255.0), 0, 255).astype(np.uint8)
    rgb[..., 1] = np.clip(np.round((ny * 0.5 + 0.5) * 255.0), 0, 255).astype(np.uint8)
    rgb[..., 2] = np.clip(np.round((nz * 0.5 + 0.5) * 255.0), 0, 255).astype(np.uint8)
    return rgb


def height_to_ao(height, radius_small=5.0, radius_large=22.0, strength=1.35):
    """Derives crisp crevice AO in [0, 1] from a heightfield."""
    blur_s = fft_blur(height, radius_small)
    blur_l = fft_blur(height, radius_large)
    cav_s = np.clip(blur_s - height, 0.0, 1.0)
    cav_l = np.clip(blur_l - height, 0.0, 1.0)
    return np.clip(1.0 - (cav_s * 1.8 + cav_l * 1.0) * strength, 0.15, 1.0).astype(np.float32)


def edge_convexity(height, radius=4.0):
    """Detects raised convex bevel edges in [0, 1]."""
    blur = fft_blur(height, radius)
    return np.clip((height - blur) * 6.0, 0.0, 1.0).astype(np.float32)


def pack_orm(ao, rough, metal):
    """Packs R=AO, G=Roughness, B=Metallic into uint8 RGB."""
    rgb = np.empty((*ao.shape, 3), dtype=np.uint8)
    rgb[..., 0] = np.clip(np.round(np.clip(ao, 0.0, 1.0) * 255.0), 0, 255).astype(np.uint8)
    rgb[..., 1] = np.clip(np.round(np.clip(rough, 0.0, 1.0) * 255.0), 0, 255).astype(np.uint8)
    rgb[..., 2] = np.clip(np.round(np.clip(metal, 0.0, 1.0) * 255.0), 0, 255).astype(np.uint8)
    return rgb


def to_u8_rgb(arr):
    """Converts (H, W, 3) float [0..1] to uint8 RGB."""
    return np.clip(np.round(np.clip(arr, 0.0, 1.0) * 255.0), 0, 255).astype(np.uint8)


def clipped_panel_sdf(u, v, u0, u1, v0, v1, cut):
    """Signed distance (negative inside) to a 45-degree chamfered rectangle."""
    cu = 0.5 * (u0 + u1)
    cv = 0.5 * (v0 + v1)
    hu = 0.5 * (u1 - u0)
    hv = 0.5 * (v1 - v0)
    du = np.abs(u - cu) - hu
    dv = np.abs(v - cv) - hv
    box_d = np.maximum(du, dv)
    diag_d = (np.abs(u - cu) + np.abs(v - cv) - (hu + hv - cut)) * 0.70710678
    return np.maximum(box_d, diag_d)


def rect_sdf(u, v, u0, u1, v0, v1):
    cu = 0.5 * (u0 + u1)
    cv = 0.5 * (v0 + v1)
    hu = 0.5 * (u1 - u0)
    hv = 0.5 * (v1 - v0)
    return np.maximum(np.abs(u - cu) - hu, np.abs(v - cv) - hv)


# ----------------------------------------------------------------------------------------------
# Crisp 5x7 Bitmap Font (for Industrial Stencils & Contact Sheet Labels)
# ----------------------------------------------------------------------------------------------

FONT_5X7 = {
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
    "_": ["00000", "00000", "00000", "00000", "00000", "00000", "11111"],
    ":": ["00000", "00100", "00100", "00000", "00100", "00100", "00000"],
    ".": ["00000", "00000", "00000", "00000", "00000", "01100", "01100"],
    "/": ["00001", "00010", "00010", "00100", "01000", "01000", "10000"],
    ">": ["10000", "01000", "00100", "00010", "00100", "01000", "10000"],
    "|": ["00100", "00100", "00100", "00100", "00100", "00100", "00100"],
    "(": ["00010", "00100", "01000", "01000", "01000", "00100", "00010"],
    ")": ["01000", "00100", "00010", "00010", "00010", "00100", "01000"],
}


def stamp_text_mask(h, w, text, x0, y0, scale_x, scale_y=None, spacing=1, bold=False):
    """Renders crisp upscaled text into a float32 mask of shape (h, w)."""
    if scale_y is None:
        scale_y = scale_x
    mask = np.zeros((h, w), dtype=np.float32)
    cx = x0
    for ch in text.upper():
        glyph = FONT_5X7.get(ch, FONT_5X7[" "])
        for gy, row in enumerate(glyph):
            for gx, bit in enumerate(row):
                if bit == "1":
                    px0 = int(cx + gx * scale_x)
                    py0 = int(y0 + gy * scale_y)
                    px1 = int(px0 + scale_x + (1 if bold else 0))
                    py1 = int(py0 + scale_y)
                    if px1 > 0 and py1 > 0 and px0 < w and py0 < h:
                        mask[max(0, py0):min(h, py1), max(0, px0):min(w, px1)] = 1.0
        cx += (5 + spacing) * scale_x
    return mask


def stencil_mask(h, w, text, x0, y0, scale_x, scale_y):
    """Ink relief for the sixths of trim band 8, preserving the cell layout."""
    if (__package__ or "").startswith("Tools."):
        from Tools.site_letters.paint import coverage
    else:
        from pathlib import Path as _Path
        import sys as _sys
        _tools = str(_Path(__file__).resolve().parents[1])
        if _tools not in _sys.path:
            _sys.path.insert(0, _tools)
        from site_letters.paint import coverage
    cols = max(1,min((6*len(text)-1)*scale_x, w-x0))
    rows = max(1,min(7*scale_y, h-y0))
    mask = np.zeros((h, w), dtype=np.float32)
    mask[y0:y0+rows,x0:x0+cols] = coverage(text, cols, rows)
    return mask


def draw_label_on_rgb(img_u8, text, x0, y0, scale=2, color=(240, 245, 250), bg=(18, 22, 28)):
    """Draws a crisp legible label bar onto an uint8 RGB image in-place."""
    h, w, _ = img_u8.shape
    tw = len(text) * 6 * scale + 10
    th = 7 * scale + 8
    bx0, by0 = max(0, x0 - 4), max(0, y0 - 4)
    bx1, by1 = min(w, bx0 + tw), min(h, by0 + th)
    img_u8[by0:by1, bx0:bx1] = (img_u8[by0:by1, bx0:bx1].astype(np.float32) * 0.25 + np.array(bg, dtype=np.float32) * 0.75).astype(np.uint8)
    mask = stamp_text_mask(h, w, text, x0, y0, scale, scale, spacing=1)
    idx = mask > 0.5
    img_u8[idx] = np.array(color, dtype=np.uint8)


# ----------------------------------------------------------------------------------------------
# 1. loc_concrete_deck — Poured architectural/industrial concrete slabs
# ----------------------------------------------------------------------------------------------

def gen_concrete_deck(size, seed=101):
    rng = np.random.default_rng(seed)
    u, v = make_uv(size)

    # 4x4 poured concrete slabs with crisp recessed expansion joints
    nx, ny = 4, 4
    su = (u * nx) % 1.0
    sv = (v * ny) % 1.0
    cu = np.floor(u * nx).astype(np.int32)
    cv = np.floor(v * ny).astype(np.int32)

    # Distance to nearest slab joint
    du = np.minimum(su, 1.0 - su) / nx
    dv = np.minimum(sv, 1.0 - sv) / ny
    d_joint = np.minimum(du, dv)

    # Subtle edge chipping perturbation along joints
    chip_n = fbm(size, size, [(16, 0.5), (32, 0.35), (64, 0.15)], rng)
    d_joint_j = d_joint + (chip_n - 0.5) * 0.0022

    # Joint profile: deep narrow tarred sealant seam + subtle chamfered slab lip
    seam_mask = 1.0 - smoothstep(0.0018, 0.0046, d_joint_j)
    bevel_lip = smoothstep(0.0038, 0.0115, d_joint_j)
    height = 0.78 + 0.10 * bevel_lip - 0.48 * seam_mask

    # Formwork tie-holes (4 per slab, near corners)
    tie_u = np.minimum(np.abs(su - 0.16), np.abs(su - 0.84))
    tie_v = np.minimum(np.abs(sv - 0.18), np.abs(sv - 0.82))
    r_tie = np.sqrt(tie_u * tie_u + tie_v * tie_v)
    tie_hole = 1.0 - smoothstep(0.016, 0.028, r_tie)
    tie_ring = smoothstep(0.018, 0.025, r_tie) * (1.0 - smoothstep(0.025, 0.042, r_tie))
    height -= 0.24 * tie_hole + 0.03 * tie_ring

    # Water runoff streaks descending from formwork tie-holes & horizontal joints
    streak_n = fbm(size, size, [(12, 0.5), (28, 0.35), (64, 0.15)], rng, aniso=(3.2, 0.45))
    below_tie = np.maximum(
        np.exp(-((su - 0.16) / 0.045) ** 2) * smoothstep(0.18, 0.24, sv) * (1.0 - smoothstep(0.24, 0.65, sv)),
        np.exp(-((su - 0.84) / 0.045) ** 2) * smoothstep(0.18, 0.24, sv) * (1.0 - smoothstep(0.24, 0.65, sv)),
    )
    below_joint = (1.0 - smoothstep(0.0, 0.22, sv)) * smoothstep(0.35, 0.78, streak_n)
    water_stain = np.clip(below_tie * (0.45 + 0.75 * streak_n) + below_joint * 0.42, 0.0, 1.0)

    # Aggregate micro-grain, trowelled variation, and macro damp patches
    macro = fbm(size, size, [(3, 0.5), (6, 0.3), (12, 0.2)], rng)
    med = fbm(size, size, [(16, 0.5), (32, 0.3), (64, 0.2)], rng)
    micro = fbm(size, size, [(96, 0.55), (192, 0.45)], rng)
    pitting = smoothstep(0.76, 0.90, fbm(size, size, [(48, 0.5), (128, 0.5)], rng))

    height += (macro - 0.5) * 0.04 + (med - 0.5) * 0.035 + (micro - 0.5) * 0.03 - pitting * 0.06

    # Tire/foot wear tracks running smoothly across slab lanes (seamless horizontally/vertically)
    lane_u = np.exp(-((u - 0.32) / 0.075) ** 2) + np.exp(-((u - 0.68) / 0.075) ** 2)
    lane_v = np.exp(-((v - 0.50) / 0.12) ** 2) * 0.45
    wear_n = fbm(size, size, [(8, 0.5), (24, 0.5)], rng, aniso=(1.8, 0.6))
    tire_wear = np.clip((lane_u * 0.75 + lane_v * 0.45) * (0.45 + 0.75 * wear_n), 0.0, 1.0) * (1.0 - seam_mask)

    # Per-slab batch color variation
    slab_tone = rng.uniform(-0.045, 0.045, (ny, nx)).astype(np.float32)
    slab_warm = rng.uniform(-0.015, 0.015, (ny, nx)).astype(np.float32)
    st = slab_tone[cv, cu]
    sw = slab_warm[cv, cu]

    # Albedo (architectural neutral concrete ~0.50-0.66 sRGB so it reads crisp under daylight and tints cleanly)
    base_val = 0.56 + st + (macro - 0.5) * 0.10 + (med - 0.5) * 0.06 + (micro - 0.5) * 0.05
    # Subtle pale chipped highlight right along joint edges
    edge_hi = edge_convexity(height, radius=3.5)
    base_val += edge_hi * 0.07

    col = np.empty((size, size, 3), dtype=np.float32)
    col[..., 0] = base_val + sw + 0.008
    col[..., 1] = base_val + 0.004
    col[..., 2] = base_val - sw - 0.006

    # Darken tie holes, water runoff, tire wear, and expansion sealant seams
    col *= (1.0 - water_stain[..., None] * 0.24)
    col *= (1.0 - tire_wear[..., None] * 0.26)
    col *= (1.0 - tie_hole[..., None] * 0.55)
    col = col * (1.0 - seam_mask[..., None]) + np.array([0.13, 0.135, 0.14], dtype=np.float32) * seam_mask[..., None]

    # Normal, AO, Roughness, Metallic
    nor = height_to_normal_dx(height, strength=6.5)
    ao = height_to_ao(height, radius_small=4.5, radius_large=22.0, strength=1.55)
    ao = np.clip(ao * (1.0 - 0.45 * seam_mask) * (1.0 - 0.35 * tie_hole), 0.15, 1.0)
    rough = np.clip(0.84 + (micro - 0.5) * 0.14 - tire_wear * 0.18 - water_stain * 0.08 + seam_mask * 0.08, 0.48, 0.97)
    metal = np.zeros((size, size), dtype=np.float32)

    return to_u8_rgb(col), nor, pack_orm(ao, rough, metal), None


# ----------------------------------------------------------------------------------------------
# 2. loc_industrial_steel — Heavy charcoal/slate riveted steel + corrugated cladding
# ----------------------------------------------------------------------------------------------

def gen_industrial_steel(size, seed=202):
    rng = np.random.default_rng(seed)
    u, v = make_uv(size)

    # Architectural layout: heavy structural steel panels with recessed corrugated rib inserts
    height = np.full((size, size), 0.72, dtype=np.float32)
    is_corrug = np.zeros((size, size), dtype=np.float32)
    is_flange = np.zeros((size, size), dtype=np.float32)
    rivet_mask = np.zeros((size, size), dtype=np.float32)

    # 2 columns x 2 main structural rows, with upper-right & lower-left corrugated inserts
    panel_boxes = [
        (0.015, 0.485, 0.015, 0.485, False),
        (0.515, 0.985, 0.015, 0.485, True),
        (0.015, 0.485, 0.515, 0.985, True),
        (0.515, 0.985, 0.515, 0.985, False),
    ]

    # Deep vertical/horizontal seam channels between major plates
    du_main = np.minimum(np.minimum(u, 1.0 - u), np.abs(u - 0.5))
    dv_main = np.minimum(np.minimum(v, 1.0 - v), np.abs(v - 0.5))
    seam_main = 1.0 - smoothstep(0.004, 0.011, np.minimum(du_main, dv_main))
    flange_band = smoothstep(0.008, 0.015, np.minimum(du_main, dv_main)) * (1.0 - smoothstep(0.032, 0.044, np.minimum(du_main, dv_main)))
    is_flange = np.maximum(is_flange, flange_band)
    height = height - 0.40 * seam_main + 0.08 * flange_band

    # Corrugated trapezoid ribbing inside the corrugated bays
    rib_wave = np.clip(np.sin(v * 2.0 * np.pi * 24.0) * 1.45, -1.0, 1.0) * 0.5 + 0.5
    for u0, u1, v0, v1, corrug in panel_boxes:
        d = clipped_panel_sdf(u, v, u0, u1, v0, v1, 0.022)
        inside = 1.0 - smoothstep(-0.004, 0.004, d)
        bevel = smoothstep(-0.022, -0.003, d) * inside
        height = height + 0.05 * inside - 0.04 * bevel
        if corrug:
            d_in = rect_sdf(u, v, u0 + 0.045, u1 - 0.045, v0 + 0.045, v1 - 0.045)
            in_corrug = 1.0 - smoothstep(-0.006, 0.006, d_in)
            is_corrug = np.maximum(is_corrug, in_corrug)
            height = height * (1.0 - in_corrug) + (0.50 + 0.24 * rib_wave) * in_corrug
        else:
            # Recessed access hatch groove inside flat steel plates
            d_h = clipped_panel_sdf(u, v, u0 + 0.10, u1 - 0.10, v0 + 0.11, v1 - 0.11, 0.028)
            hatch_groove = np.exp(-((d_h) / 0.0045) ** 2)
            height -= 0.16 * hatch_groove

    # Rivet rows along the seam flanges
    for line_pos in (0.024, 0.476, 0.524, 0.976):
        # Horizontal rows along v = line_pos
        n_riv = 16
        ru = ((u * n_riv) % 1.0) - 0.5
        rv = (v - line_pos) * n_riv
        r2 = np.sqrt(ru * ru + rv * rv)
        riv = 1.0 - smoothstep(0.08, 0.15, r2)
        rivet_mask = np.maximum(rivet_mask, riv)
        # Vertical rows along u = line_pos
        rv2 = ((v * n_riv) % 1.0) - 0.5
        ru2 = (u - line_pos) * n_riv
        r2v = np.sqrt(ru2 * ru2 + rv2 * rv2)
        riv2 = 1.0 - smoothstep(0.08, 0.15, r2v)
        rivet_mask = np.maximum(rivet_mask, riv2)

    height += 0.11 * rivet_mask

    # Fine brushed metal grain + hammered steel macro variation
    macro = fbm(size, size, [(4, 0.5), (8, 0.3), (16, 0.2)], rng)
    brushed = fbm(size, size, [(16, 0.4), (64, 0.35), (160, 0.25)], rng, aniso=(0.4, 3.0))
    micro = fbm(size, size, [(96, 0.6), (192, 0.4)], rng)
    height += (macro - 0.5) * 0.025 + (brushed - 0.5) * 0.018 + (micro - 0.5) * 0.012

    # Rust & oil runoff streaks below horizontal seams and rivets
    streak = fbm(size, size, [(14, 0.5), (36, 0.35), (80, 0.15)], rng, aniso=(3.6, 0.4))
    below_hseam = np.maximum(
        (1.0 - smoothstep(0.01, 0.16, v)),
        smoothstep(0.50, 0.52, v) * (1.0 - smoothstep(0.52, 0.68, v)),
    )
    rust_mask = np.clip(below_hseam * smoothstep(0.40, 0.78, streak) * 0.85 + smoothstep(0.72, 0.90, macro * streak) * 0.35, 0.0, 1.0)
    oil_mask = np.clip(below_hseam * smoothstep(0.50, 0.82, 1.0 - streak) * 0.65, 0.0, 1.0)

    # Edge wear metallic highlights on raised bevels & rivets
    edge_hi = np.clip(edge_convexity(height, radius=3.5) * 1.15 + rivet_mask * 0.65, 0.0, 1.0)

    # Dark charcoal/slate painted industrial steel albedo (centered ~0.30-0.44 sRGB for clean tinting)
    base = np.zeros((size, size, 3), dtype=np.float32)
    base[..., 0] = 0.27 + (macro - 0.5) * 0.07 + (brushed - 0.5) * 0.04
    base[..., 1] = 0.295 + (macro - 0.5) * 0.07 + (brushed - 0.5) * 0.04
    base[..., 2] = 0.33 + (macro - 0.5) * 0.08 + (brushed - 0.5) * 0.045

    # Slightly lighter bare-steel tint on corrugated bays & flanges
    base += is_corrug[..., None] * np.array([0.045, 0.045, 0.048], dtype=np.float32)
    base += is_flange[..., None] * np.array([0.03, 0.032, 0.035], dtype=np.float32)

    # Blend subtle rust, oil grime, and bare steel edge wear
    rust_col = np.array([0.36, 0.18, 0.10], dtype=np.float32)
    oil_col = np.array([0.09, 0.095, 0.10], dtype=np.float32)
    steel_hi = np.array([0.62, 0.64, 0.68], dtype=np.float32)
    col = base * (1.0 - rust_mask[..., None] * 0.55) + rust_col * (rust_mask[..., None] * 0.55)
    col = col * (1.0 - oil_mask[..., None] * 0.45) + oil_col * (oil_mask[..., None] * 0.45)
    col = col * (1.0 - edge_hi[..., None] * 0.45) + steel_hi * (edge_hi[..., None] * 0.45)
    col *= (1.0 - seam_main[..., None] * 0.65)

    nor = height_to_normal_dx(height, strength=7.5)
    ao = height_to_ao(height, radius_small=4.5, radius_large=20.0, strength=1.5)
    ao = np.clip(ao * (1.0 - 0.55 * seam_main), 0.15, 1.0)
    rough = np.clip(
        0.48 + (macro - 0.5) * 0.14 + (micro - 0.5) * 0.08
        + rust_mask * 0.32 - oil_mask * 0.16 - edge_hi * 0.22 - is_corrug * 0.06,
        0.20, 0.90,
    )
    metal = np.clip(0.76 + is_corrug * 0.10 + edge_hi * 0.20 - rust_mask * 0.55 - oil_mask * 0.35 - seam_main * 0.40, 0.05, 0.98)

    return to_u8_rgb(col), nor, pack_orm(ao, rough, metal), None


# ----------------------------------------------------------------------------------------------
# 3. loc_white_cladding — Star Citizen microTech / Nyx white-and-gunmetal composite panels
# ----------------------------------------------------------------------------------------------

def gen_white_cladding(size, seed=303):
    rng = np.random.default_rng(seed)
    u, v = make_uv(size)

    # Clean aerospace composite panel grid with 45-deg clipped chamfers & gunmetal shadow gaps
    height = np.full((size, size), 0.22, dtype=np.float32)  # dark gunmetal sub-chassis backing
    panel_mask = np.zeros((size, size), dtype=np.float32)
    accent_slate = np.zeros((size, size), dtype=np.float32)
    panel_tint = np.zeros((size, size), dtype=np.float32)

    # Asymmetric modern sci-fi cladding layout (tileable cleanly across 0..1)
    panels = [
        # Top row: wide hero composite plate + slim technical vertical strip
        (0.012, 0.635, 0.012, 0.470, 0.032, 0.015, False),
        (0.655, 0.988, 0.012, 0.470, 0.026, -0.025, True),
        # Middle architectural reveal band (gunmetal accent band + twin plates)
        (0.012, 0.345, 0.492, 0.625, 0.018, -0.015, True),
        (0.365, 0.988, 0.492, 0.625, 0.022, 0.010, False),
        # Bottom row: twin crisp white plates
        (0.012, 0.488, 0.648, 0.988, 0.030, 0.005, False),
        (0.512, 0.988, 0.648, 0.988, 0.030, -0.010, False),
    ]

    for u0, u1, v0, v1, cut, tone, is_slate in panels:
        d = clipped_panel_sdf(u, v, u0, u1, v0, v1, cut)
        # Sharp crisp bevelled panel profile
        m = 1.0 - smoothstep(-0.003, 0.002, d)
        bevel = smoothstep(-0.014, -0.002, d)
        p_h = 0.86 - 0.14 * bevel
        height = np.where(m > 0.5, np.maximum(height, p_h), np.maximum(height, 0.22 + (p_h - 0.22) * m))
        panel_mask = np.maximum(panel_mask, m)
        panel_tint = np.where(m > 0.5, tone, panel_tint)
        if is_slate:
            accent_slate = np.maximum(accent_slate, m)

    # Flush maintenance access hatches with crisp narrow groove & recessed latch pocket
    hatches = [
        (0.11, 0.30, 0.14, 0.34, 0.020),
        (0.60, 0.82, 0.72, 0.90, 0.018),
    ]
    hatch_groove = np.zeros((size, size), dtype=np.float32)
    latch_mask = np.zeros((size, size), dtype=np.float32)
    for u0, u1, v0, v1, cut in hatches:
        dh = clipped_panel_sdf(u, v, u0, u1, v0, v1, cut)
        hg = np.exp(-((dh) / 0.0026) ** 2)
        hatch_groove = np.maximum(hatch_groove, hg)
        # Recessed rectangular latch pocket near right edge of hatch
        dl = rect_sdf(u, v, u1 - 0.055, u1 - 0.022, 0.5 * (v0 + v1) - 0.022, 0.5 * (v0 + v1) + 0.022)
        lm = 1.0 - smoothstep(-0.002, 0.002, dl)
        latch_mask = np.maximum(latch_mask, lm)

    height -= 0.18 * hatch_groove + 0.22 * latch_mask

    # Flush tiny countersunk aerospace fasteners near panel corners
    fastener_mask = np.zeros((size, size), dtype=np.float32)
    fastener_pts = [
        (0.055, 0.045), (0.595, 0.045), (0.055, 0.435), (0.595, 0.435),
        (0.690, 0.045), (0.955, 0.045), (0.690, 0.435), (0.955, 0.435),
        (0.055, 0.680), (0.450, 0.680), (0.055, 0.955), (0.450, 0.955),
        (0.550, 0.680), (0.950, 0.680), (0.550, 0.955), (0.950, 0.955),
    ]
    for fu, fv in fastener_pts:
        r = np.sqrt((u - fu) ** 2 + (v - fv) ** 2)
        fastener_mask = np.maximum(fastener_mask, 1.0 - smoothstep(0.0038, 0.0062, r))
    height -= 0.10 * fastener_mask

    # Fine satin brushed composite micro-sheen
    satin = fbm(size, size, [(12, 0.35), (48, 0.35), (144, 0.30)], rng, aniso=(0.35, 2.8))
    macro = fbm(size, size, [(4, 0.6), (10, 0.4)], rng)
    height += (satin - 0.5) * 0.007 * panel_mask

    # Albedo: crisp aerospace white composite (#e1e5ea) + cool gunmetal slate accents + dark shadow gaps
    white_col = np.empty((size, size, 3), dtype=np.float32)
    w_lum = 0.84 + panel_tint + (macro - 0.5) * 0.035 + (satin - 0.5) * 0.020
    white_col[..., 0] = w_lum - 0.008
    white_col[..., 1] = w_lum
    white_col[..., 2] = w_lum + 0.015

    slate_col = np.empty((size, size, 3), dtype=np.float32)
    s_lum = 0.40 + (macro - 0.5) * 0.03 + (satin - 0.5) * 0.02
    slate_col[..., 0] = s_lum - 0.018
    slate_col[..., 1] = s_lum - 0.004
    slate_col[..., 2] = s_lum + 0.022

    gap_col = np.array([0.11, 0.125, 0.145], dtype=np.float32)
    metal_col = np.array([0.28, 0.30, 0.33], dtype=np.float32)

    plate_rgb = white_col * (1.0 - accent_slate[..., None]) + slate_col * accent_slate[..., None]
    col = gap_col * (1.0 - panel_mask[..., None]) + plate_rgb * panel_mask[..., None]
    col = col * (1.0 - hatch_groove[..., None] * 0.55)
    col = col * (1.0 - latch_mask[..., None]) + metal_col * latch_mask[..., None]
    col = col * (1.0 - fastener_mask[..., None] * 0.45) + metal_col * (fastener_mask[..., None] * 0.45)

    nor = height_to_normal_dx(height, strength=7.0)
    ao = height_to_ao(height, radius_small=4.0, radius_large=18.0, strength=1.45)
    ao = np.clip(ao * (0.45 + 0.55 * panel_mask) * (1.0 - 0.45 * latch_mask), 0.18, 1.0)
    rough = np.clip(
        0.29 + (satin - 0.5) * 0.07 + (1.0 - panel_mask) * 0.24 + accent_slate * 0.08 + latch_mask * 0.12,
        0.18, 0.68,
    )
    metal = np.clip(
        0.10 + accent_slate * 0.25 + (1.0 - panel_mask) * 0.62 + latch_mask * 0.70 + fastener_mask * 0.72,
        0.05, 0.92,
    )

    return to_u8_rgb(col), nor, pack_orm(ao, rough, metal), None


# ----------------------------------------------------------------------------------------------
# 4. loc_curtain_glass — High-rise skyscraper reflective glazing + emissive interior grid
# ----------------------------------------------------------------------------------------------

def gen_curtain_glass(size, seed=404):
    rng = np.random.default_rng(seed)
    u, v = make_uv(size)

    # 8 panes horizontally x 6 floors vertically (each floor has glass + opaque structural spandrel)
    cols, rows = 8, 6
    su = (u * cols) % 1.0
    sv = (v * rows) % 1.0
    cu = np.floor(u * cols).astype(np.int32)
    cv = np.floor(v * rows).astype(np.int32)

    # Vertical mullions (thick structural + slim intermediate) and horizontal transoms + floor spandrel
    v_mul_w = np.where((cu % 2) == 0, 0.055, 0.036)
    is_v_mul = (su < v_mul_w) | (su > (1.0 - 0.036))
    is_spandrel = (sv < 0.22)  # structural floor slab spandrel band
    is_h_mul = (sv < 0.045) | ((sv > 0.20) & (sv < 0.245)) | (sv > 0.965)
    mullion_mask = (is_v_mul | is_h_mul).astype(np.float32)
    mullion_soft = fft_blur(mullion_mask, 1.4)
    spandrel_mask = np.clip(is_spandrel.astype(np.float32) * (1.0 - mullion_soft), 0.0, 1.0)
    glass_mask = np.clip(1.0 - np.maximum(mullion_soft, spandrel_mask), 0.0, 1.0)

    # Heightfield: raised crisp mullions, recessed flat glass panes with tiny thermal bow
    bow = np.sin(su * np.pi) * np.sin(np.clip((sv - 0.24) / 0.72, 0.0, 1.0) * np.pi) * 0.012
    height = 0.28 + 0.56 * mullion_soft + 0.16 * spandrel_mask + bow * glass_mask

    # Subtle mirrored blue-slate glazing reflection variation per pane
    pane_var = rng.uniform(-0.025, 0.030, (rows, cols)).astype(np.float32)[cv, cu]
    sky_grad = (1.0 - sv) * 0.08 + fbm(size, size, [(4, 0.6), (12, 0.4)], rng) * 0.05

    col = np.zeros((size, size, 3), dtype=np.float32)
    # Dark reflective steel-blue glazing
    glass_r = 0.075 + pane_var * 0.6 + sky_grad * 0.45
    glass_g = 0.125 + pane_var * 0.8 + sky_grad * 0.65
    glass_b = 0.185 + pane_var * 1.0 + sky_grad * 0.95
    # Opaque dark charcoal-blue spandrel panels with horizontal louver rib texture
    span_rib = 0.5 + 0.5 * np.sin(sv * 2.0 * np.pi * 16.0)
    span_col = np.stack([
        0.10 + 0.025 * span_rib,
        0.13 + 0.030 * span_rib,
        0.165 + 0.035 * span_rib,
    ], axis=-1)
    # Dark anodized aluminum mullions
    mul_col = np.array([0.16, 0.18, 0.21], dtype=np.float32)

    col[..., 0] = glass_r * glass_mask + span_col[..., 0] * spandrel_mask + mul_col[0] * mullion_soft
    col[..., 1] = glass_g * glass_mask + span_col[..., 1] * spandrel_mask + mul_col[1] * mullion_soft
    col[..., 2] = glass_b * glass_mask + span_col[..., 2] * spandrel_mask + mul_col[2] * mullion_soft

    # Emissive interior office/atrium window patterns!
    # Realistic mix: ~48% dark/unoccupied, ~28% warm office glow, ~18% crisp cool microTech cyan-white, ~6% atrium bright
    pane_rand = rng.random((rows, cols)).astype(np.float32)
    pane_bright = rng.uniform(0.35, 1.0, (rows, cols)).astype(np.float32)
    pane_blinds = rng.uniform(0.32, 0.92, (rows, cols)).astype(np.float32)  # partial blind drop height
    pane_desk = rng.uniform(0.58, 0.85, (rows, cols)).astype(np.float32)

    pr = pane_rand[cv, cu]
    pb = pane_bright[cv, cu]
    pbl = pane_blinds[cv, cu]
    pdk = pane_desk[cv, cu]

    # Normalized vertical coord inside the visible glass pane [0=ceiling, 1=floor]
    gv = np.clip((sv - 0.25) / 0.71, 0.0, 1.0)
    # Interior ceiling light strip (brightest near top) + interior depth falloff + furniture silhouette near bottom
    ceil_glow = np.exp(-((gv - 0.10) / 0.16) ** 2) * 0.75 + (1.0 - gv * 0.55) * 0.65
    # Horizontal blinds attenuation on some offices
    has_blinds = ((pr > 0.52) & (pr < 0.72)).astype(np.float32)
    blind_shade = np.where(gv < pbl, 0.28 + 0.12 * np.sin(gv * 2.0 * np.pi * 12.0), 1.0)
    interior_pat = ceil_glow * (1.0 - has_blinds * (1.0 - blind_shade))
    # Subtle interior partition / desk silhouette along bottom of window
    desk_sil = 1.0 - 0.45 * smoothstep(pdk, pdk + 0.08, gv) * (0.4 + 0.6 * smoothstep(0.25, 0.75, np.sin(su * np.pi * 3.0 + cu)))
    interior_pat *= desk_sil

    is_warm = (pr > 0.48) & (pr <= 0.78)
    is_cool = (pr > 0.78) & (pr <= 0.94)
    is_atrium = (pr > 0.94)

    emi = np.zeros((size, size, 3), dtype=np.float32)
    warm_rgb = np.array([1.00, 0.78, 0.46], dtype=np.float32)
    cool_rgb = np.array([0.62, 0.86, 1.00], dtype=np.float32)
    atrium_rgb = np.array([0.88, 0.95, 1.00], dtype=np.float32)

    for c in range(3):
        emi[..., c] = (
            is_warm.astype(np.float32) * warm_rgb[c] * pb * 0.85
            + is_cool.astype(np.float32) * cool_rgb[c] * pb * 0.90
            + is_atrium.astype(np.float32) * atrium_rgb[c] * 1.00
        ) * interior_pat * glass_mask

    # Crisp AO & ORM
    nor = height_to_normal_dx(height, strength=5.5)
    ao = height_to_ao(height, radius_small=3.5, radius_large=14.0, strength=1.2)
    rough = np.clip(0.055 * glass_mask + 0.34 * spandrel_mask + 0.38 * mullion_soft, 0.04, 0.55)
    metal = np.clip(0.18 * glass_mask + 0.48 * spandrel_mask + 0.82 * mullion_soft, 0.10, 0.90)

    return to_u8_rgb(col), nor, pack_orm(ao, rough, metal), to_u8_rgb(emi)


# ----------------------------------------------------------------------------------------------
# 5. loc_trim_arch — 10-Band Horizontal Architectural Trim Sheet + trim_bands.json
# ----------------------------------------------------------------------------------------------

TRIM_BAND_SPECS = [
    ("hazard_stripes", "Diagonal yellow/black & white/black hazard apron stripes (left=yellow, right=white)"),
    ("cooling_louvers", "Recessed industrial cooling louver grille slats"),
    ("structural_girder", "Heavy structural I-beam / girder flange strip with stiffeners & bolts"),
    ("light_strip", "Illuminated cyan (left) & warm-white (right) architectural trim lightstrip"),
    ("window_gasket", "Dark anodized window/door gasket & stepped mullion frame"),
    ("tank_collar", "Brushed titanium industrial tank collar & bolted pressure seam"),
    ("catwalk_grating", "Perforated catwalk steel grating with tread bars"),
    ("interior_kickplate", "Clean interior acoustic wall trim, slat reveal & brushed kickplate"),
    ("industrial_stencils", "Industrial stencil decals: 01, 02, PAD A, CAUTION, CONCORD, arrows"),
    ("thermal_radiator", "Molten/thermal core radiator louver vents with amber/orange emissive glow"),
]


def gen_trim_arch(size, seed=505):
    rng = np.random.default_rng(seed)
    n_bands = 10
    col = np.zeros((size, size, 3), dtype=np.float32)
    emi = np.zeros((size, size, 3), dtype=np.float32)
    height = np.full((size, size), 0.5, dtype=np.float32)
    rough = np.full((size, size), 0.5, dtype=np.float32)
    metal = np.full((size, size), 0.4, dtype=np.float32)
    ao_override = np.ones((size, size), dtype=np.float32)

    bands_meta = []
    fine_noise = fbm(size, size, [(32, 0.5), (96, 0.3), (192, 0.2)], rng)
    brushed_h = fbm(size, size, [(8, 0.4), (32, 0.35), (128, 0.25)], rng, aniso=(0.25, 3.5))

    for bi, (bname, bdesc) in enumerate(TRIM_BAND_SPECS):
        y0 = int(round(bi * size / n_bands))
        y1 = int(round((bi + 1) * size / n_bands))
        bh = y1 - y0
        uu = np.linspace(0.0, 1.0, size, endpoint=False, dtype=np.float32)[None, :]
        vv = np.linspace(0.0, 1.0, bh, endpoint=False, dtype=np.float32)[:, None]
        fn = fine_noise[y0:y1, :]
        bh_n = brushed_h[y0:y1, :]

        # Record clean UV coordinates for both DirectX (0=top) and Blender/OpenGL (0=bottom)
        v_td0, v_td1 = y0 / size, y1 / size
        pad = 0.006
        bands_meta.append({
            "index": bi,
            "name": bname,
            "description": bdesc,
            "rows_px": [y0, y1],
            "v_dx": [round(v_td0, 5), round(v_td1, 5)],
            "v_dx_safe": [round(v_td0 + pad, 5), round(v_td1 - pad, 5)],
            "v_blender": [round(1.0 - v_td1, 5), round(1.0 - v_td0, 5)],
            "v_blender_safe": [round(1.0 - v_td1 + pad, 5), round(1.0 - v_td0 - pad, 5)],
            "emissive": bname in ("light_strip", "thermal_radiator"),
        })

        # Broadcast grid views
        U = np.broadcast_to(uu, (bh, size))
        V = np.broadcast_to(vv, (bh, size))

        b_col = np.zeros((bh, size, 3), dtype=np.float32)
        b_emi = np.zeros((bh, size, 3), dtype=np.float32)
        b_h = np.full((bh, size), 0.55, dtype=np.float32)
        b_r = np.full((bh, size), 0.45, dtype=np.float32)
        b_m = np.full((bh, size), 0.25, dtype=np.float32)
        b_ao = np.ones((bh, size), dtype=np.float32)

        if bi == 0:
            # Band 0: High-contrast diagonal yellow/black (U<0.5) & white/black (U>=0.5) hazard stripes
            # Subtle dark metallic border strips top & bottom
            border = (V < 0.11) | (V > 0.89)
            phase = ((U * 16.0 + V * 1.45) % 1.0)
            stripe = smoothstep(0.46, 0.50, phase) * (1.0 - smoothstep(0.96, 1.0, phase))
            is_right = (U >= 0.5).astype(np.float32)
            yellow = np.array([0.92, 0.68, 0.06], dtype=np.float32)
            white = np.array([0.88, 0.90, 0.92], dtype=np.float32)
            black = np.array([0.08, 0.085, 0.095], dtype=np.float32)
            paint_c = yellow * (1.0 - is_right[..., None]) + white * is_right[..., None]
            # Subtle chipped edge wear along stripes
            wear = smoothstep(0.72, 0.86, fn) * 0.28
            b_col = black * (1.0 - stripe[..., None]) + paint_c * stripe[..., None]
            b_col = b_col * (1.0 - wear[..., None]) + np.array([0.38, 0.40, 0.42], dtype=np.float32) * wear[..., None]
            b_col[border] = np.array([0.15, 0.16, 0.18], dtype=np.float32)
            b_h = np.where(border, 0.68, 0.56 + 0.04 * stripe - 0.03 * wear)
            b_r = np.where(border, 0.42, 0.52 - 0.08 * stripe + 0.12 * (fn - 0.5))
            b_m = np.where(border, 0.72, 0.12 + 0.55 * wear)

        elif bi == 1:
            # Band 1: Recessed industrial cooling louver grille slats
            frame = (V < 0.12) | (V > 0.88)
            v_inner = np.clip((V - 0.12) / 0.76, 0.0, 1.0)
            slat_n = 7.0
            slat_p = (v_inner * slat_n) % 1.0
            # Sawtooth angled louver blade profile: bright top edge, deep dark slot underneath
            blade_h = 0.22 + 0.56 * smoothstep(0.08, 0.25, slat_p) * (1.0 - 0.72 * slat_p)
            # Periodic vertical structural divider ribs
            v_rib = ((U * 8.0) % 1.0)
            is_rib = (v_rib < 0.045) | (v_rib > 0.955)
            b_h = np.where(frame, 0.86, np.where(is_rib, 0.82, blade_h))
            slat_ao = np.where(frame | is_rib, 1.0, 0.22 + 0.78 * smoothstep(0.05, 0.35, slat_p))
            b_ao = slat_ao
            shade = 0.14 + 0.22 * smoothstep(0.10, 0.30, slat_p) * (1.0 - 0.5 * slat_p)
            b_col[..., 0] = np.where(frame | is_rib, 0.24, shade) + (bh_n - 0.5) * 0.03
            b_col[..., 1] = np.where(frame | is_rib, 0.26, shade * 1.04) + (bh_n - 0.5) * 0.03
            b_col[..., 2] = np.where(frame | is_rib, 0.29, shade * 1.10) + (bh_n - 0.5) * 0.03
            b_r = np.where(frame | is_rib, 0.38, 0.46)
            b_m = np.full((bh, size), 0.78, dtype=np.float32)

        elif bi == 2:
            # Band 2: Heavy structural I-beam / girder flange strip
            flange = (V < 0.20) | (V > 0.80)
            flange_lip = ((V >= 0.20) & (V < 0.26)) | ((V > 0.74) & (V <= 0.80))
            stiff_u = ((U * 8.0) % 1.0)
            stiffener = (stiff_u < 0.07) | (stiff_u > 0.93)
            # Bolt clusters on web near stiffeners
            bu = np.minimum(np.abs(stiff_u - 0.14), np.abs(stiff_u - 0.86))
            bv = np.minimum(np.abs(V - 0.38), np.abs(V - 0.62))
            bolt = 1.0 - smoothstep(0.014, 0.024, np.sqrt(bu * bu * 0.25 + bv * bv))
            b_h = np.where(flange, 0.90, np.where(flange_lip, 0.62, np.where(stiffener, 0.78, 0.36)))
            b_h = np.maximum(b_h, 0.36 + 0.24 * bolt)
            lum = np.where(flange, 0.30, np.where(stiffener, 0.26, 0.20)) + 0.18 * bolt + (bh_n - 0.5) * 0.04
            b_col[..., 0] = lum * 0.95
            b_col[..., 1] = lum * 1.00
            b_col[..., 2] = lum * 1.08
            b_ao = np.where(flange, 1.0, np.where(flange_lip, 0.55, 0.82))
            b_r = np.clip(0.42 - 0.10 * bolt + (fn - 0.5) * 0.10, 0.22, 0.65)
            b_m = np.full((bh, size), 0.84, dtype=np.float32)

        elif bi == 3:
            # Band 3: Illuminated cyan (left U<0.5) & warm-white (right U>=0.5) architectural lightstrip
            housing = (V < 0.24) | (V > 0.76)
            bezel = ((V >= 0.24) & (V < 0.32)) | ((V > 0.68) & (V <= 0.76))
            lens = (V >= 0.32) & (V <= 0.68)
            # Subtle diffuser ribs along light strip
            seg = 1.0 - 0.15 * np.exp(-((((U * 16.0) % 1.0) - 0.5) / 0.04) ** 2)
            core = np.exp(-((V - 0.5) / 0.15) ** 2) * lens.astype(np.float32) * seg
            is_warm = (U >= 0.5).astype(np.float32)
            cyan_e = np.array([0.16, 0.88, 1.00], dtype=np.float32)
            warm_e = np.array([1.00, 0.90, 0.72], dtype=np.float32)
            e_rgb = cyan_e * (1.0 - is_warm[..., None]) + warm_e * is_warm[..., None]
            b_emi = e_rgb * np.clip(core[..., None] * 1.15, 0.0, 1.0)
            b_h = np.where(housing, 0.78, np.where(bezel, 0.52, 0.64 + 0.08 * core))
            b_col = np.where(housing[..., None], np.array([0.14, 0.155, 0.18]),
                             np.where(bezel[..., None], np.array([0.08, 0.09, 0.10]),
                                      0.25 + 0.72 * b_emi))
            b_r = np.where(lens, 0.12, 0.36)
            b_m = np.where(lens, 0.05, 0.78)

        elif bi == 4:
            # Band 4: Dark anodized window/door gasket & stepped mullion frame
            gasket_o = (V < 0.16) | (V > 0.84)
            step1 = ((V >= 0.16) & (V < 0.32)) | ((V > 0.68) & (V <= 0.84))
            channel = (V >= 0.32) & (V <= 0.68)
            center_bead = np.exp(-((V - 0.50) / 0.045) ** 2)
            seam_u = np.exp(-((((U * 4.0) % 1.0) - 0.5) / 0.008) ** 2)
            b_h = np.where(gasket_o, 0.74, np.where(step1, 0.86, 0.42 + 0.24 * center_bead)) - 0.16 * seam_u
            b_col[..., 0] = np.where(gasket_o, 0.07, np.where(step1, 0.17, 0.12)) + 0.05 * center_bead
            b_col[..., 1] = np.where(gasket_o, 0.075, np.where(step1, 0.19, 0.135)) + 0.05 * center_bead
            b_col[..., 2] = np.where(gasket_o, 0.085, np.where(step1, 0.22, 0.155)) + 0.06 * center_bead
            b_r = np.where(gasket_o, 0.78, np.where(step1, 0.30, 0.42))
            b_m = np.where(gasket_o, 0.02, 0.84)

        elif bi == 5:
            # Band 5: Brushed titanium industrial tank collar & bolted pressure seam
            rim = (V < 0.14) | (V > 0.86)
            seam = np.exp(-((V - 0.50) / 0.022) ** 2)
            # Twin rows of heavy hex bolts + washers
            n_bolts = 16.0
            bu = ((U * n_bolts) % 1.0) - 0.5
            bv = np.minimum(np.abs(V - 0.28), np.abs(V - 0.72))
            r_b = np.sqrt((bu * 0.48) ** 2 + bv ** 2)
            bolt_head = 1.0 - smoothstep(0.055, 0.082, r_b)
            washer = smoothstep(0.078, 0.090, r_b) * (1.0 - smoothstep(0.095, 0.125, r_b))
            b_h = np.where(rim, 0.84, 0.64) - 0.32 * seam + 0.24 * bolt_head + 0.06 * washer + (bh_n - 0.5) * 0.02
            lum = 0.54 + (bh_n - 0.5) * 0.09 + 0.10 * bolt_head - 0.28 * seam
            b_col[..., 0] = lum * 0.98
            b_col[..., 1] = lum * 1.00
            b_col[..., 2] = lum * 1.03
            b_r = np.clip(0.30 + (bh_n - 0.5) * 0.08 + 0.22 * seam - 0.06 * bolt_head, 0.16, 0.65)
            b_m = np.clip(0.90 - 0.40 * seam, 0.40, 0.96)

        elif bi == 6:
            # Band 6: Perforated catwalk steel grating
            edge_bar = (V < 0.10) | (V > 0.90)
            # Diamond/slotted steel grating bars
            gx = np.abs(np.sin(U * np.pi * 48.0))
            gy = np.abs(np.sin(V * np.pi * 10.0))
            diag1 = np.abs(np.sin((U * 24.0 + V * 4.0) * np.pi))
            diag2 = np.abs(np.sin((U * 24.0 - V * 4.0) * np.pi))
            bars = np.maximum(smoothstep(0.70, 0.85, gx), smoothstep(0.72, 0.86, gy))
            diamond = np.maximum(smoothstep(0.76, 0.90, diag1), smoothstep(0.76, 0.90, diag2))
            metal_top = np.clip(np.maximum(bars, diamond * 0.85), 0.0, 1.0)
            metal_top = np.where(edge_bar, 1.0, metal_top)
            b_h = 0.12 + 0.74 * metal_top
            b_ao = 0.18 + 0.82 * metal_top
            lum = 0.07 + 0.40 * metal_top + (fn - 0.5) * 0.04 * metal_top
            b_col[..., 0] = lum * 0.96
            b_col[..., 1] = lum * 1.00
            b_col[..., 2] = lum * 1.05
            b_r = np.where(metal_top > 0.5, 0.34, 0.80)
            b_m = np.where(metal_top > 0.5, 0.88, 0.15)

        elif bi == 7:
            # Band 7: Interior clean acoustic wall trim & brushed metal kickplate
            kick = (V > 0.62)
            reveal = (V > 0.56) & (V <= 0.62)
            top_cap = (V < 0.10)
            slats = (V >= 0.10) & (V <= 0.56)
            slat_rib = 0.5 + 0.5 * np.sin(U * 2.0 * np.pi * 48.0)
            b_h = np.where(kick, 0.78, np.where(reveal, 0.24, np.where(top_cap, 0.82, 0.56 + 0.12 * slat_rib)))
            # Warm-neutral light acoustic composite + brushed stainless kickplate
            b_col[..., 0] = np.where(kick, 0.62 + (bh_n - 0.5) * 0.07, np.where(reveal, 0.14, 0.74 + 0.05 * slat_rib))
            b_col[..., 1] = np.where(kick, 0.64 + (bh_n - 0.5) * 0.07, np.where(reveal, 0.15, 0.74 + 0.05 * slat_rib))
            b_col[..., 2] = np.where(kick, 0.67 + (bh_n - 0.5) * 0.07, np.where(reveal, 0.17, 0.72 + 0.04 * slat_rib))
            b_ao = np.where(reveal, 0.35, 0.86 + 0.14 * slat_rib)
            b_r = np.where(kick, 0.28, np.where(reveal, 0.55, 0.62))
            b_m = np.where(kick, 0.86, np.where(top_cap, 0.60, 0.06))

        elif bi == 8:
            # Band 8: Industrial stencil decals (01, 02, PAD A, CAUTION, CONCORD, directional arrows)
            # Dark charcoal plate backing with subtle horizontal border lines
            b_col[..., 0] = 0.15 + (fn - 0.5) * 0.03
            b_col[..., 1] = 0.165 + (fn - 0.5) * 0.03
            b_col[..., 2] = 0.185 + (fn - 0.5) * 0.03
            b_h = np.full((bh, size), 0.58, dtype=np.float32)
            # Subtle divider seams between 6 decal cells
            cell_edge = np.minimum((U * 6.0) % 1.0, 1.0 - ((U * 6.0) % 1.0))
            b_h -= 0.12 * (1.0 - smoothstep(0.01, 0.025, cell_edge))

            sc = max(2, int(round(bh / 15.0)))
            sc_sm = max(2, int(round(bh / 22.0)))
            sc_xs = max(2, int(round(bh / 28.0)))
            cy = int(bh * 0.27)
            cy_sm = int(bh * 0.34)
            cy_xs = int(bh * 0.37)

            # Stamp crisp stencils centered cleanly inside each of the 6 cells (1/6 width each)
            m_white = np.zeros((bh, size), dtype=np.float32)
            m_amber = np.zeros((bh, size), dtype=np.float32)

            m_white = np.maximum(m_white, stencil_mask(bh, size, "01", int(size * 0.042), cy, sc, sc))
            m_white = np.maximum(m_white, stencil_mask(bh, size, "02", int(size * 0.208), cy, sc, sc))
            m_white = np.maximum(m_white, stencil_mask(bh, size, "PAD A", int(size * 0.352), cy_sm, sc_sm, sc_sm))
            m_amber = np.maximum(m_amber, stencil_mask(bh, size, "CAUTION", int(size * 0.516), cy_xs, sc_xs, sc_sm))
            m_white = np.maximum(m_white, stencil_mask(bh, size, "CONCORD", int(size * 0.684), cy_xs, sc_xs, sc_sm))
            m_amber = np.maximum(m_amber, stencil_mask(bh, size, ">>>", int(size * 0.862), cy, sc, sc))

            # Subtle stencil paint distress
            wear_s = 1.0 - smoothstep(0.74, 0.90, fn) * 0.32
            m_white *= wear_s
            m_amber *= wear_s
            # Horizontal warning underline under CAUTION
            under = (U > 0.515) & (U < 0.652) & (V > 0.74) & (V < 0.81)
            m_amber = np.maximum(m_amber, under.astype(np.float32) * wear_s)

            w_rgb = np.array([0.88, 0.90, 0.92], dtype=np.float32)
            a_rgb = np.array([0.95, 0.68, 0.08], dtype=np.float32)
            b_col = b_col * (1.0 - m_white[..., None]) + w_rgb * m_white[..., None]
            b_col = b_col * (1.0 - m_amber[..., None]) + a_rgb * m_amber[..., None]
            b_h += 0.03 * np.maximum(m_white, m_amber)
            b_r = np.clip(0.46 + 0.08 * np.maximum(m_white, m_amber), 0.35, 0.68)
            b_m = np.where(np.maximum(m_white, m_amber) > 0.3, 0.12, 0.65)

        elif bi == 9:
            # Band 9: Molten/thermal core radiator glow (amber/orange emissive vents for refineries & stations!)
            frame = (V < 0.13) | (V > 0.87)
            v_in = np.clip((V - 0.13) / 0.74, 0.0, 1.0)
            # Heavy vertical dark radiator fins with blazing glowing molten channels between them
            fin_p = (U * 28.0) % 1.0
            fin_edge = np.minimum(fin_p, 1.0 - fin_p)
            fin_mask = 1.0 - smoothstep(0.20, 0.28, fin_edge)
            # Center core hottest, cooling slightly toward frame edges (clamp >= 0 to avoid float NaN at pi)
            heat_v = np.maximum(0.0, np.sin(v_in * np.pi)) ** 0.55
            heat_u = smoothstep(0.22, 0.42, fin_edge)
            heat = heat_v * heat_u * (1.0 - frame.astype(np.float32)) * (0.82 + 0.18 * fn)

            # Blackbody-inspired molten amber-orange -> bright gold core
            b_emi[..., 0] = np.clip(heat * 1.45, 0.0, 1.0)
            b_emi[..., 1] = np.clip((heat ** 1.45) * 0.92, 0.0, 1.0)
            b_emi[..., 2] = np.clip((heat ** 2.6) * 0.35, 0.0, 1.0)

            b_h = np.where(frame, 0.88, 0.24 + 0.58 * fin_mask)
            dark_metal = np.array([0.11, 0.105, 0.11], dtype=np.float32)
            b_col = dark_metal * (1.0 - heat[..., None] * 0.7) + b_emi * 0.85
            b_ao = np.where(frame, 1.0, 0.45 + 0.55 * fin_mask)
            b_r = np.where(frame | (fin_mask > 0.5), 0.38, 0.55)
            b_m = np.where(frame | (fin_mask > 0.5), 0.85, 0.15)

        col[y0:y1, :, :] = b_col
        emi[y0:y1, :, :] = b_emi
        height[y0:y1, :] = b_h
        rough[y0:y1, :] = b_r
        metal[y0:y1, :] = b_m
        ao_override[y0:y1, :] = b_ao

    nor = height_to_normal_dx(height, strength=6.8, wrap_y=False)
    ao = np.clip(height_to_ao(height, radius_small=3.5, radius_large=14.0, strength=1.25) * ao_override, 0.15, 1.0)
    return to_u8_rgb(col), nor, pack_orm(ao, rough, metal), to_u8_rgb(emi), bands_meta


# ----------------------------------------------------------------------------------------------
# 6. loc_interior_finish — Clean walkable interior walls & tiled concourse flooring
# ----------------------------------------------------------------------------------------------

def gen_interior_finish(size, seed=606):
    rng = np.random.default_rng(seed)
    u, v = make_uv(size)

    # 4x4 large architectural interior composite/terrazzo tile & wall panel grid
    nx, ny = 4, 4
    su = (u * nx) % 1.0
    sv = (v * ny) % 1.0
    cu = np.floor(u * nx).astype(np.int32)
    cv = np.floor(v * ny).astype(np.int32)

    du = np.minimum(su, 1.0 - su) / nx
    dv = np.minimum(sv, 1.0 - sv) / ny
    d_seam = np.minimum(du, dv)

    # Crisp dark recessed reveal seam + subtle micro-bevel
    seam = 1.0 - smoothstep(0.0014, 0.0038, d_seam)
    bevel = smoothstep(0.0030, 0.0090, d_seam)

    # Brushed metal architectural inlay strip running cleanly along horizontal mid-lines
    inlay = 1.0 - smoothstep(0.006, 0.011, np.abs(v - 0.50))
    inlay2 = 1.0 - smoothstep(0.004, 0.008, np.minimum(v, 1.0 - v))
    metal_strip = np.maximum(inlay, inlay2)

    # Subtle architectural acoustic texture + terrazzo micro-speckle
    macro = fbm(size, size, [(4, 0.55), (8, 0.45)], rng)
    speck = fbm(size, size, [(64, 0.45), (160, 0.55)], rng)
    brushed = fbm(size, size, [(12, 0.4), (48, 0.6)], rng, aniso=(0.3, 3.0))

    height = 0.76 + 0.06 * bevel - 0.34 * seam + 0.04 * metal_strip + (speck - 0.5) * 0.012

    tile_var = rng.uniform(-0.024, 0.024, (ny, nx)).astype(np.float32)[cv, cu]
    # Clean warm-cool civic alabaster interior finish (~0.68-0.78 sRGB)
    lum = 0.72 + tile_var + (macro - 0.5) * 0.045 + (speck - 0.5) * 0.032
    col = np.empty((size, size, 3), dtype=np.float32)
    col[..., 0] = lum + 0.005
    col[..., 1] = lum + 0.003
    col[..., 2] = lum - 0.002

    # Subtle dark terrazzo flecks
    fleck = smoothstep(0.76, 0.84, speck)
    col *= (1.0 - fleck[..., None] * 0.14)

    # Dark recessed reveal trims & brushed stainless metal inlay strips
    trim_c = np.array([0.14, 0.15, 0.165], dtype=np.float32)
    metal_c = np.stack([
        0.58 + (brushed - 0.5) * 0.08,
        0.60 + (brushed - 0.5) * 0.08,
        0.63 + (brushed - 0.5) * 0.08,
    ], axis=-1)
    col = col * (1.0 - seam[..., None]) + trim_c * seam[..., None]
    col = col * (1.0 - metal_strip[..., None]) + metal_c * metal_strip[..., None]

    nor = height_to_normal_dx(height, strength=4.8)
    ao = height_to_ao(height, radius_small=3.5, radius_large=16.0, strength=1.3)
    ao = np.clip(ao * (1.0 - 0.42 * seam), 0.20, 1.0)
    rough = np.clip(0.38 + (macro - 0.5) * 0.10 + (speck - 0.5) * 0.06 + seam * 0.30 - metal_strip * 0.15, 0.18, 0.78)
    metal = np.clip(0.04 + metal_strip * 0.84 + seam * 0.18, 0.0, 0.92)

    return to_u8_rgb(col), nor, pack_orm(ao, rough, metal), None


# ----------------------------------------------------------------------------------------------
# Contact Sheet Builder (Compact Labelled Overview of All 6 Sets)
# ----------------------------------------------------------------------------------------------

def downsample_u8(img_u8, target):
    """Box-averaged downsample from square (S, S, 3) to (target, target, 3)."""
    h, w, c = img_u8.shape
    step = h // target
    if step >= 1 and h == step * target and w == step * target:
        return img_u8.reshape(target, step, target, step, c).mean(axis=(1, 3)).astype(np.uint8)
    yi = np.linspace(0, h - 1, target).astype(np.int32)
    xi = np.linspace(0, w - 1, target).astype(np.int32)
    return img_u8[yi[:, None], xi[None, :]]


def build_contact_sheet(results, out_jpg):
    """Builds a crisp 6-row x 4-column (COL, NOR, ORM, EMI) contact sheet JPEG."""
    tile = 384
    pad = 12
    header = 44
    cols_n = 4
    rows_n = len(results)
    W = cols_n * tile + (cols_n + 1) * pad
    H = header + rows_n * tile + (rows_n + 1) * pad
    sheet = np.full((H, W, 3), 20, dtype=np.uint8)

    draw_label_on_rgb(sheet, "TIER-0 LOCATION PBR TEXTURE SETS (2048x2048) - COL | NOR | ORM (R=AO G=R B=M) | EMI", pad, 12, scale=2)

    col_names = ["COL", "NOR", "ORM", "EMI"]
    for ri, (name, col_u8, nor_u8, orm_u8, emi_u8) in enumerate(results):
        y0 = header + pad + ri * (tile + pad)
        imgs = [col_u8, nor_u8, orm_u8, emi_u8]
        for ci, img in enumerate(imgs):
            x0 = pad + ci * (tile + pad)
            if img is None:
                # Subtle dark neutral placeholder for non-emissive sets
                sheet[y0:y0 + tile, x0:x0 + tile] = np.array([28, 30, 34], dtype=np.uint8)
                draw_label_on_rgb(sheet, f"{name} ({col_names[ci]}: N/A)", x0 + 8, y0 + tile // 2 - 8, scale=2, color=(120, 130, 145))
            else:
                thumb = downsample_u8(img, tile)
                sheet[y0:y0 + tile, x0:x0 + tile] = thumb
                draw_label_on_rgb(sheet, f"{name} [{col_names[ci]}]", x0 + 6, y0 + 6, scale=2)
                # Label the 10 bands cleanly along right edge of loc_trim_arch NOR panel so COL stays unobstructed
                if name == "loc_trim_arch" and ci == 1:
                    for bi, (bname, _) in enumerate(TRIM_BAND_SPECS):
                        by = y0 + int((bi + 0.30) * tile / 10)
                        draw_label_on_rgb(sheet, f"{bi}:{bname[:13]}", x0 + tile - 102, by, scale=1, color=(255, 240, 180))

    write_jpeg_via_sips(out_jpg, sheet, quality=88)


# ----------------------------------------------------------------------------------------------
# Main
# ----------------------------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate Tier-0 2K Location PBR texture sets.")
    parser.add_argument("--size", type=int, default=2048, help="Output texture size (default 2048)")
    parser.add_argument("--out", default=DEFAULT_OUT, help="Output directory")
    args = parser.parse_args()

    t0 = time.time()
    os.makedirs(args.out, exist_ok=True)
    print(f"[loc_tex] Generating 6 Tier-0 PBR texture sets at {args.size}x{args.size} -> {args.out}")

    generators = [
        ("loc_concrete_deck", gen_concrete_deck, 0.25),
        ("loc_industrial_steel", gen_industrial_steel, 0.25),
        ("loc_white_cladding", gen_white_cladding, 0.25),
        ("loc_curtain_glass", gen_curtain_glass, 0.125),
        ("loc_trim_arch", gen_trim_arch, 0.25),
        ("loc_interior_finish", gen_interior_finish, 0.25),
    ]

    results = []
    manifest = {"size": args.size, "sets": {}}

    for name, fn, uv_scale in generators:
        ts = time.time()
        out = fn(args.size)
        if name == "loc_trim_arch":
            col_u8, nor_u8, orm_u8, emi_u8, bands_meta = out
            bands_path = os.path.join(args.out, "trim_bands.json")
            with open(bands_path, "w") as f:
                json.dump({"texture": "loc_trim_arch", "size": args.size, "bands": bands_meta}, f, indent=2)
            print(f"  wrote {bands_path} ({len(bands_meta)} bands)")
        else:
            col_u8, nor_u8, orm_u8, emi_u8 = out

        files = {}
        for suffix, arr in (("col", col_u8), ("nor", nor_u8), ("orm", orm_u8), ("emi", emi_u8)):
            if arr is None:
                continue
            fpath = os.path.join(args.out, f"{name}_{suffix}.png")
            write_png_rgb(fpath, arr)
            files[suffix] = os.path.basename(fpath)

        manifest["sets"][name] = {
            "files": files,
            "uv_scale_per_meter": uv_scale,
            "has_emissive": emi_u8 is not None,
        }
        results.append((name, col_u8, nor_u8, orm_u8, emi_u8))
        print(f"  {name:22s} ({', '.join(files.keys())}) in {time.time() - ts:.1f}s")

    manifest_path = os.path.join(args.out, "manifest.json")
    with open(manifest_path, "w") as f:
        json.dump(manifest, f, indent=2)

    contact_jpg = os.path.join(args.out, "contact_sheet.jpg")
    build_contact_sheet(results, contact_jpg)
    print(f"[loc_tex] Contact sheet -> {contact_jpg}")
    print(f"[loc_tex] DONE in {time.time() - t0:.1f}s")


if __name__ == "__main__":
    main()
