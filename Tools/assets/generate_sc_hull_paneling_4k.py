#!/usr/bin/env python3
"""Star-Citizen 4K (4096x4096) Aerospace Hull Paneling & Hard-Surface Trim-Sheet PBR Suite.

Generates 3 seamlessly tileable 4096x4096 PBR material suites (12 4K PNG maps) into
`SourceAssets/generated/ship_textures/` plus a < 480 KB visual proof sheet into
`SourceAssets/generated/ship_kits/exterior_paneling_kit/sc_paneling_4k_texture_proof.jpg`:

  1. sc_hull_panel_light_4k_{col,nor,orm,height}.png
     Weathered cool chalk-titanium / light naval warship hull paneling:
     asymmetric chamfered/trapezoidal beveled armor plates (ZERO repetitive square grid!),
     multi-hierarchy seams, recessed hinged hatches, micro-fastener rivet lines,
     louver vents, feature-seeded longitudinal airflow streaks & weathered micro-stencils.
  2. sc_hull_panel_dark_4k_{col,nor,orm,height}.png
     Dark gunship slate / stealth titanium armor paneling (RSI Polaris dorsal vibe):
     overlapping beveled glacis plates, armored service-bay frames, cooling fin clusters,
     muted slate-blue tactical markings & subtle metallic edge-wear.
  3. sc_hull_greeble_trim_4k_{col,nor,orm,height}.png
     12-band horizontal hard-surface mechanical trim sheet (seamlessly tileable in X):
     beveled fascia rails, louver grilles, expansion clamps, cable trenches, hatch rows,
     stiffener ribs, micro-vents, weathered stencils, fastener rails, diagonal truss webbing,
     shingled armor plates & recessed seam backing.

Channel conventions (100% UE5 + Cycles compatible):
  - _col.png    : 8-bit sRGB Albedo (strict matte-satin military palette; ZERO glossy/toy tones)
  - _nor.png    : 8-bit DirectX/Unreal tangent-space Normal map (+X right, +Y down, Scharr/Sobel)
  - _orm.png    : 8-bit Linear packed R = Cavity AO, G = Roughness (0.50..0.86), B = Metallic
  - _height.png : 8-bit Linear Height / POM displacement map

Usage (AWS GPU/CPU worker):
    python3 Tools/cloud_gpu.py py Tools/assets/generate_sc_hull_paneling_4k.py \
      --sync-out SourceAssets/generated/ship_textures \
      --sync-out SourceAssets/generated/ship_kits/exterior_paneling_kit
"""

from __future__ import annotations

import argparse
import json
import math
import os
import time
from typing import Any

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(os.path.dirname(HERE))
DEFAULT_TEX_OUT = os.path.join(PROJECT, "SourceAssets", "generated", "ship_textures")
DEFAULT_PROOF_OUT = os.path.join(
    PROJECT, "SourceAssets", "generated", "ship_kits", "exterior_paneling_kit", "sc_paneling_4k_texture_proof.jpg"
)


# ---------------------------------------------------------------------------
# Crisp 5x7 Aerospace Stencil Font (for crisp pixel-exact technical markings)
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
    "-": ["00000", "00000", "00000", "11111", "00000", "00000", "00000"],
    ".": ["00000", "00000", "00000", "00000", "00000", "01100", "01100"],
    "/": ["00001", "00010", "00010", "00100", "01000", "01000", "10000"],
    ":": ["00000", "00100", "00100", "00000", "00100", "00100", "00000"],
    "_": ["00000", "00000", "00000", "00000", "00000", "00000", "11111"],
    "+": ["00000", "00100", "00100", "11111", "00100", "00100", "00000"],
    "(": ["00010", "00100", "01000", "01000", "01000", "00100", "00010"],
    ")": ["01000", "00100", "00010", "00010", "00010", "00100", "01000"],
    "&": ["01100", "10010", "10100", "01000", "10101", "10010", "01101"],
    "|": ["00100", "00100", "00100", "00100", "00100", "00100", "00100"],
    "=": ["00000", "00000", "11111", "00000", "11111", "00000", "00000"],
    " ": ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
}


def draw_stencil_text(
    draw: ImageDraw.ImageDraw,
    text: str,
    x0: int,
    y0: int,
    scale: int = 3,
    fill: int | tuple[int, int, int] = 255,
) -> int:
    """Draws crisp military aerospace stencil text and returns total pixel width."""
    cx = int(x0)
    s = max(1, int(scale))
    for ch in text.upper():
        glyph = _FONT_5X7.get(ch, _FONT_5X7[" "])
        for ry, row in enumerate(glyph):
            for rx, bit in enumerate(row):
                if bit == "1":
                    px0 = cx + rx * s
                    py0 = y0 + ry * s
                    draw.rectangle([px0, py0, px0 + s - 1, py0 + s - 1], fill=fill)
        cx += 6 * s
    return cx - int(x0)


def draw_stencil_wrapped(
    img: Image.Image,
    text: str,
    x0: int,
    y0: int,
    scale: int = 3,
    fill: int = 255,
    wrap_x: bool = True,
    wrap_y: bool = True,
) -> None:
    """Draws stencil text seamlessly across periodic boundaries."""
    w, h = img.size
    if wrap_x:
        x0 = int(x0) % w
    if wrap_y:
        y0 = int(y0) % h
    draw = ImageDraw.Draw(img)
    ox_list = (-w, 0, w) if wrap_x else (0,)
    oy_list = (-h, 0, h) if wrap_y else (0,)
    for ox in ox_list:
        for oy in oy_list:
            px, py = x0 + ox, y0 + oy
            if -600 <= px <= w + 600 and -200 <= py <= h + 200:
                draw_stencil_text(draw, text, px, py, scale=scale, fill=fill)


# ---------------------------------------------------------------------------
# Periodic Torus-Safe Vector & Signal Processing Helpers (Fast at 4096x4096!)
# ---------------------------------------------------------------------------
def to_u8(arr: np.ndarray) -> np.ndarray:
    return np.clip(arr * 255.0 + 0.5, 0.0, 255.0).astype(np.uint8)


def periodic_value_noise(size: int, fx: int, fy: int, rng: np.random.Generator) -> np.ndarray:
    """Fast periodic quintic-interpolated value noise in [0, 1] at 4096x4096."""
    grid = rng.random((fy, fx), dtype=np.float32)
    y = np.linspace(0.0, float(fy), size, endpoint=False, dtype=np.float32)
    x = np.linspace(0.0, float(fx), size, endpoint=False, dtype=np.float32)
    yi = np.floor(y).astype(np.int32)
    xi = np.floor(x).astype(np.int32)
    yf = y - yi
    xf = x - xi
    ty = (yf * yf * yf * (yf * (yf * 6.0 - 15.0) + 10.0))[:, None]
    tx = (xf * xf * xf * (xf * (xf * 6.0 - 15.0) + 10.0))[None, :]
    y0 = yi % fy
    y1 = (yi + 1) % fy
    x0 = xi % fx
    x1 = (xi + 1) % fx
    c00 = grid[y0[:, None], x0[None, :]]
    c10 = grid[y0[:, None], x1[None, :]]
    c01 = grid[y1[:, None], x0[None, :]]
    c11 = grid[y1[:, None], x1[None, :]]
    return (c00 * (1.0 - tx) + c10 * tx) * (1.0 - ty) + (c01 * (1.0 - tx) + c11 * tx) * ty


def periodic_fbm(
    size: int,
    octaves: list[tuple[int, int, float]],
    rng: np.random.Generator,
) -> np.ndarray:
    """Multi-octave anisotropic periodic fBm in [0, 1]."""
    acc = np.zeros((size, size), dtype=np.float32)
    wt = 0.0
    for fx, fy, w in octaves:
        acc += periodic_value_noise(size, max(1, fx), max(1, fy), rng) * w
        wt += w
    return acc / max(wt, 1e-6)


def periodic_gaussian_blur(arr: np.ndarray, sigma: float, sigma_y: float | None = None) -> np.ndarray:
    """Exact periodic 2D Gaussian blur via rfft2 (guarantees 0.0 seam error at tile borders)."""
    sx = float(sigma)
    sy = sx if sigma_y is None else float(sigma_y)
    if sx <= 0.05 and sy <= 0.05:
        return arr.copy()
    h, w = arr.shape
    fy = np.fft.fftfreq(h).astype(np.float32)[:, None]
    fx = np.fft.rfftfreq(w).astype(np.float32)[None, :]
    kernel = np.exp(-2.0 * (math.pi ** 2) * ((sx * fx) ** 2 + (sy * fy) ** 2)).astype(np.float32)
    return np.fft.irfft2(np.fft.rfft2(arr.astype(np.float32)) * kernel, s=(h, w)).astype(np.float32)


def periodic_aniso_brushed_grain(
    size: int,
    rng: np.random.Generator,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Synthesizes razor-crisp 4K periodic brushed-titanium alloy grain (X, Y) + anodized micro-pitting.

    Returns `(brush_x, brush_y, micro_pit)` as float32 arrays in [0, 1] centered cleanly around 0.5:
      - `brush_x` / `brush_y`: 1-3 px sharp anisotropic brushed/mill-rolled striations riding on
        subtle 4-8 px directional sheen bands (zero TV-static noise, zero blurry blobs, 100% periodic!).
      - `micro_pit`: crisp 1-3 px bead-blasted / anodized titanium oxide crystal micro-pitting.
    """
    fy = np.fft.fftfreq(size).astype(np.float32)[:, None]
    fx = np.fft.rfftfreq(size).astype(np.float32)[None, :]
    two_pi2 = np.float32(2.0 * (math.pi ** 2))
    fx2 = fx * fx
    fy2 = fy * fy

    def _band_brush(spec: np.ndarray, long_s: float, thin_s: float, supp_s: float, along_x: bool) -> np.ndarray:
        if along_x:
            k_long = np.exp(-two_pi2 * (long_s * long_s) * fx2)
            k_thin = np.exp(-two_pi2 * (thin_s * thin_s) * fy2)
            k_supp = np.exp(-two_pi2 * (supp_s * supp_s) * fy2)
        else:
            k_long = np.exp(-two_pi2 * (long_s * long_s) * fy2)
            k_thin = np.exp(-two_pi2 * (thin_s * thin_s) * fx2)
            k_supp = np.exp(-two_pi2 * (supp_s * supp_s) * fx2)
        out = np.fft.irfft2(spec * (k_long * (k_thin - np.float32(0.88) * k_supp)), s=(size, size)).astype(np.float32)
        std = float(out.std())
        if std > 1e-6:
            out /= std
        return out

    w_spec = np.fft.rfft2(rng.standard_normal((size, size)).astype(np.float32))
    # Dual-scale brushed titanium: crisp 1-2.5 px brush hairs + subtle 4-8 px mill-roll sheen
    bx_fine = _band_brush(w_spec, long_s=24.0, thin_s=0.60, supp_s=2.8, along_x=True)
    bx_med = _band_brush(w_spec, long_s=58.0, thin_s=1.90, supp_s=9.5, along_x=True)
    brush_x = np.clip(0.5 + 0.175 * (0.64 * bx_fine + 0.36 * bx_med), 0.0, 1.0).astype(np.float32)

    by_fine = _band_brush(w_spec, long_s=24.0, thin_s=0.60, supp_s=2.8, along_x=False)
    by_med = _band_brush(w_spec, long_s=58.0, thin_s=1.90, supp_s=9.5, along_x=False)
    brush_y = np.clip(0.5 + 0.175 * (0.64 * by_fine + 0.36 * by_med), 0.0, 1.0).astype(np.float32)

    # Crisp isotropic anodized / bead-blasted micro-pitting (1-3 px bandpass, zero harsh static)
    p_spec = np.fft.rfft2(rng.standard_normal((size, size)).astype(np.float32))
    r2 = fx2 + fy2
    k_pit = np.exp(-two_pi2 * (0.68 * 0.68) * r2) - np.float32(0.90) * np.exp(-two_pi2 * (2.6 * 2.6) * r2)
    pit_raw = np.fft.irfft2(p_spec * k_pit, s=(size, size)).astype(np.float32)
    pstd = float(pit_raw.std())
    if pstd > 1e-6:
        pit_raw /= pstd
    # Subtle micro-pores + fine bead texture centered at 0.5
    pores = np.clip(-pit_raw - 1.35, 0.0, 2.2) * 0.18
    micro_pit = np.clip(0.5 + 0.16 * np.tanh(pit_raw * 0.72) - pores, 0.0, 1.0).astype(np.float32)
    return brush_x, brush_y, micro_pit


def draw_hairline_scratches(
    size: int,
    rng: np.random.Generator,
    count: int = 280,
    wrap_y: bool = True,
) -> np.ndarray:
    """Draws crisp 1 px periodic maintenance hairline scratches & aerospace micro-scuffs in [0, 1]."""
    img = Image.new("L", (size, size), 0)
    draw = ImageDraw.Draw(img)
    for _ in range(count):
        x0 = float(rng.uniform(0.0, size))
        y0 = float(rng.uniform(0.0, size))
        length = float(rng.uniform(22.0, 118.0))
        if rng.random() < 0.72:
            # Longitudinal airflow / handling brush scuff
            ang = float(rng.normal(0.0, 0.16))
        else:
            # Diagonal maintenance-tool hairline scratch
            ang = float(rng.uniform(-math.pi, math.pi))
        dx = math.cos(ang) * length
        dy = math.sin(ang) * length
        # Slight organic mid-point bend so scratches read hand-worn, not rigid CAD lines
        bend = float(rng.normal(0.0, min(4.5, length * 0.05)))
        mx = x0 + dx * 0.5 - math.sin(ang) * bend
        my = y0 + dy * 0.5 + math.cos(ang) * bend
        pts = [(x0, y0), (mx, my), (x0 + dx, y0 + dy)]
        val = int(rng.integers(145, 255))
        draw_line_wrapped(draw, pts, size, fill=val, width=1, wrap_x=True, wrap_y=wrap_y)
    raw = np.asarray(img, dtype=np.float32) / 255.0
    # Softly break up scratches with fine periodic modulation so tips taper naturally
    brk = periodic_value_noise(size, 64, 64, rng)
    raw *= np.clip((brk - 0.18) * 1.7, 0.25, 1.0)
    return np.clip(periodic_gaussian_blur(raw, 0.34), 0.0, 1.0)


def periodic_downwind_streak(mask: np.ndarray, decay_px: float = 160.0, cross_sigma: float = 4.5) -> np.ndarray:
    """Generates authentic directional aerodynamic grime streaks trailing along +X behind vents/seams."""
    h, w = mask.shape
    # Causal 1D exponential impulse response along +X (wrapping seamlessly around torus!)
    x = np.arange(w, dtype=np.float32)
    kern_x = np.exp(-x / max(4.0, float(decay_px))).astype(np.float32)
    kern_x /= max(1e-6, float(np.sum(kern_x)))
    # Smooth cross-wind spread in Y
    fy = np.fft.fftfreq(h).astype(np.float32)[:, None]
    kern_y = np.exp(-2.0 * (math.pi ** 2) * ((cross_sigma * fy) ** 2)).astype(np.float32)
    spec = np.fft.rfft2(mask.astype(np.float32))
    kx_f = np.fft.rfft(kern_x)[None, :]
    out = np.fft.irfft2(spec * kx_f * kern_y, s=(h, w)).astype(np.float32)
    # Normalize peak gracefully
    p99 = float(np.percentile(out, 99.6)) if out.size else 1.0
    if p99 > 1e-6:
        out = np.clip(out / p99, 0.0, 1.0)
    return out


def height_to_normal_dx(height: np.ndarray, strength: float = 14.0, periodic_y: bool = True) -> np.ndarray:
    """Converts float32 heightfield [0..1] to crisp DirectX/UE5 tangent-space Normal map (Scharr 3x3)."""
    h = height.astype(np.float32)
    lt = np.roll(h, 1, axis=1)
    rt = np.roll(h, -1, axis=1)
    if periodic_y:
        up = np.roll(h, 1, axis=0)
        dn = np.roll(h, -1, axis=0)
    else:
        up = np.vstack([h[0:1, :], h[:-1, :]])
        dn = np.vstack([h[1:, :], h[-1:, :]])
    ul = np.roll(up, 1, axis=1)
    ur = np.roll(up, -1, axis=1)
    dl = np.roll(dn, 1, axis=1)
    dr = np.roll(dn, -1, axis=1)

    gx = (3.0 * (ur + dr) + 10.0 * rt - 3.0 * (ul + dl) - 10.0 * lt) / 32.0
    gy = (3.0 * (dl + dr) + 10.0 * dn - 3.0 * (ul + ur) - 10.0 * up) / 32.0

    # DirectX/UE5 tangent space: +X right, +Y down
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


def draw_poly_wrapped(
    draw: ImageDraw.ImageDraw,
    pts: list[tuple[float, float]],
    size: int,
    fill=None,
    outline=None,
    width: int = 1,
    wrap_x: bool = True,
    wrap_y: bool = True,
) -> None:
    """Draws a polygon (filled and/or thick stroked) wrapped seamlessly on the periodic torus."""
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)

    oxs = [0]
    if wrap_x:
        if min_x < width + 16:
            oxs.append(size)
        if max_x > size - width - 16:
            oxs.append(-size)
    oys = [0]
    if wrap_y:
        if min_y < width + 16:
            oys.append(size)
        if max_y > size - width - 16:
            oys.append(-size)

    for ox in oxs:
        for oy in oys:
            shifted = [(p[0] + ox, p[1] + oy) for p in pts]
            if fill is not None:
                draw.polygon(shifted, fill=fill)
            if outline is not None:
                closed = shifted + [shifted[0]]
                draw.line(closed, fill=outline, width=width, joint="curve")


def draw_line_wrapped(
    draw: ImageDraw.ImageDraw,
    pts: list[tuple[float, float]],
    size: int,
    fill=255,
    width: int = 3,
    wrap_x: bool = True,
    wrap_y: bool = True,
) -> None:
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)
    oxs = [0]
    if wrap_x:
        if min_x < width + 16:
            oxs.append(size)
        if max_x > size - width - 16:
            oxs.append(-size)
    oys = [0]
    if wrap_y:
        if min_y < width + 16:
            oys.append(size)
        if max_y > size - width - 16:
            oys.append(-size)
    for ox in oxs:
        for oy in oys:
            shifted = [(p[0] + ox, p[1] + oy) for p in pts]
            draw.line(shifted, fill=fill, width=width, joint="curve")


def chamfered_rect_poly(
    x0: float,
    y0: float,
    x1: float,
    y1: float,
    c_tl: float = 0.0,
    c_tr: float = 0.0,
    c_br: float = 0.0,
    c_bl: float = 0.0,
) -> list[tuple[float, float]]:
    """Builds an asymmetric chamfered aerospace plate polygon (clipped 45-deg corners!)."""
    w = max(4.0, x1 - x0)
    h = max(4.0, y1 - y0)
    lim = min(w, h) * 0.36
    tl = max(0.0, min(lim, c_tl))
    tr = max(0.0, min(lim, c_tr))
    br = max(0.0, min(lim, c_br))
    bl = max(0.0, min(lim, c_bl))
    pts: list[tuple[float, float]] = []
    if tl > 1.0:
        pts.extend([(x0 + tl, y0), (x1 - tr, y0)])
    else:
        pts.extend([(x0, y0), (x1 - tr, y0)])
    if tr > 1.0:
        pts.append((x1, y0 + tr))
    if br > 1.0:
        pts.extend([(x1, y1 - br), (x1 - br, y1)])
    else:
        pts.append((x1, y1))
    if bl > 1.0:
        pts.extend([(x0 + bl, y1), (x0, y1 - bl)])
    else:
        pts.append((x0, y1))
    if tl > 1.0:
        pts.append((x0, y0 + tl))
    return pts


def notched_aerospace_plate_poly(
    x0: float,
    y0: float,
    x1: float,
    y1: float,
    rng: np.random.Generator,
    allow_notch: bool = True,
) -> list[tuple[float, float]]:
    """Generates an interlocking chamfered/notched Star-Citizen armor plate polygon."""
    w = x1 - x0
    h = y1 - y0
    lim = min(w, h) * 0.24
    # Asymmetric corner chamfers (some sharp, some 45-deg cut — classic aerospace skinning!)
    c_tl = float(rng.uniform(0.0, lim)) if rng.random() < 0.72 else 0.0
    c_tr = float(rng.uniform(0.0, lim)) if rng.random() < 0.72 else 0.0
    c_br = float(rng.uniform(0.0, lim)) if rng.random() < 0.72 else 0.0
    c_bl = float(rng.uniform(0.0, lim)) if rng.random() < 0.72 else 0.0

    # Optional stepped chamfer cutout notch on top or bottom long edge (RSI Polaris style!)
    if allow_notch and w > 340 and h > 220 and rng.random() < 0.55:
        nd = float(rng.uniform(0.08, 0.16) * h)
        nw = float(rng.uniform(0.24, 0.44) * w)
        nx0 = x0 + float(rng.uniform(0.18, 0.78 - nw / w)) * w
        nx1 = nx0 + nw
        nb = nd * 0.95
        if rng.random() < 0.5:
            # Top edge stepped recess notch
            pts = [
                (x0 + c_tl, y0),
                (max(x0 + c_tl + 8, nx0 - nb), y0),
                (nx0, y0 + nd),
                (nx1, y0 + nd),
                (min(x1 - c_tr - 8, nx1 + nb), y0),
                (x1 - c_tr, y0),
                (x1, y0 + c_tr),
                (x1, y1 - c_br),
                (x1 - c_br, y1),
                (x0 + c_bl, y1),
                (x0, y1 - c_bl),
                (x0, y0 + c_tl),
            ]
        else:
            # Bottom edge stepped recess notch
            pts = [
                (x0 + c_tl, y0),
                (x1 - c_tr, y0),
                (x1, y0 + c_tr),
                (x1, y1 - c_br),
                (x1 - c_br, y1),
                (min(x1 - c_br - 8, nx1 + nb), y1),
                (nx1, y1 - nd),
                (nx0, y1 - nd),
                (max(x0 + c_bl + 8, nx0 - nb), y1),
                (x0 + c_bl, y1),
                (x0, y1 - c_bl),
                (x0, y0 + c_tl),
            ]
        # Clean near-duplicate consecutive vertices
        clean: list[tuple[float, float]] = []
        for p in pts:
            if not clean or math.hypot(p[0] - clean[-1][0], p[1] - clean[-1][1]) > 2.0:
                clean.append(p)
        if len(clean) >= 4:
            return clean

    return chamfered_rect_poly(x0, y0, x1, y1, c_tl, c_tr, c_br, c_bl)


def inset_polygon_simple(pts: list[tuple[float, float]], margin: float) -> list[tuple[float, float]]:
    """Insets a convex/mostly-convex aerospace polygon inward by `margin` px toward centroid."""
    cx = sum(p[0] for p in pts) / len(pts)
    cy = sum(p[1] for p in pts) / len(pts)
    out = []
    for x, y in pts:
        dx, dy = cx - x, cy - y
        d = math.hypot(dx, dy)
        if d < 1e-4:
            out.append((x, y))
        else:
            step = min(margin * 1.18, d * 0.35)
            out.append((x + dx / d * step, y + dy / d * step))
    return out


# ---------------------------------------------------------------------------
# Periodic Recursive Asymmetric Aerospace BSP Partitioner (ZERO Brick Rows!)
# ---------------------------------------------------------------------------
def _partition_aerospace_bsp(
    size: int,
    rng: np.random.Generator,
    min_dim: float = 420.0,
    max_depth: int = 4,
) -> list[tuple[float, float, float, float]]:
    """Builds a 100% periodic, non-grid, non-row-aligned asymmetric BSP plate layout on [0, size)^2.

    Starts from a random torus phase offset so even the root cuts do NOT land on image edges,
    alternating elongated horizontal & vertical splits with staggered ratios to create iconic
    Star-Citizen interlocking fuselage plates of varied aspect ratios (ZERO bathroom-tile grid!).
    """
    ox = float(rng.uniform(0.15, 0.85) * size)
    oy = float(rng.uniform(0.15, 0.85) * size)
    rects: list[tuple[float, float, float, float]] = []

    def _split(x0: float, y0: float, x1: float, y1: float, depth: int, last_axis: int) -> None:
        w = x1 - x0
        h = y1 - y0
        # Stop naturally at varied scales so giant armor slabs coexist beside narrow service plates!
        if depth >= max_depth or (w < min_dim * 1.45 and h < min_dim * 1.45):
            rects.append((x0, y0, x1, y1))
            return
        if depth >= 2 and rng.random() < 0.22 and max(w, h) < size * 0.56:
            rects.append((x0, y0, x1, y1))
            return

        # Choose split axis biased by aspect ratio + slight preference for elongated hull strakes
        if w > h * 1.55:
            axis = 0  # vertical cut (split X)
        elif h > w * 1.45:
            axis = 1  # horizontal cut (split Y)
        else:
            axis = (1 - last_axis) if rng.random() < 0.72 else last_axis

        if axis == 0 and w >= min_dim * 1.35:
            t = float(rng.uniform(0.30, 0.70))
            xm = x0 + w * t
            _split(x0, y0, xm, y1, depth + 1, 0)
            _split(xm, y0, x1, y1, depth + 1, 0)
        elif axis == 1 and h >= min_dim * 1.35:
            t = float(rng.uniform(0.28, 0.72))
            ym = y0 + h * t
            _split(x0, y0, x1, ym, depth + 1, 1)
            _split(x0, ym, x1, y1, depth + 1, 1)
        else:
            rects.append((x0, y0, x1, y1))

    # 8-cell staggered Herringbone 4x4 torus decomposition with non-uniform random tracks:
    # Mathematically 100.00% airtight partition of the periodic torus where EVERY vertical grid
    # line (x0..x3) AND EVERY horizontal grid line (y0..y3) is broken by interlocking spans!
    wx = rng.uniform(0.70, 1.38, size=4)
    wx = wx / wx.sum() * size
    wy = rng.uniform(0.70, 1.38, size=4)
    wy = wy / wy.sum() * size
    xs = [ox, ox + wx[0], ox + wx[0] + wx[1], ox + wx[0] + wx[1] + wx[2], ox + size]
    ys = [oy, oy + wy[0], oy + wy[0] + wy[1], oy + wy[0] + wy[1] + wy[2], oy + size]

    # 4 Horizontal interlocking dominoes (breaking all 4 vertical lines x1, x2, x3, x0):
    dominoes = [
        (xs[0], ys[0], xs[2], ys[1], 0),              # (0,0)+(1,0)
        (xs[1], ys[1], xs[3], ys[2], 0),              # (1,1)+(2,1)
        (xs[2], ys[2], xs[4], ys[3], 0),              # (2,2)+(3,2)
        (xs[3], ys[3], xs[4] + wx[0], ys[4], 0),      # (3,3)+(0,3) wraps X!
        # 4 Vertical interlocking dominoes (breaking all 4 horizontal lines y2, y3, y0, y1):
        (xs[0], ys[1], xs[1], ys[3], 1),              # (0,1)+(0,2)
        (xs[1], ys[2], xs[2], ys[4], 1),              # (1,2)+(1,3)
        (xs[2], ys[3], xs[3], ys[4] + wy[0], 1),      # (2,3)+(2,0) wraps Y!
        (xs[3], ys[0], xs[4], ys[2], 1),              # (3,0)+(3,1)
    ]
    for dx0, dy0, dx1, dy1, axis in dominoes:
        _split(dx0, dy0, dx1, dy1, 1, axis)

    # Normalize every rect anchor into [0, size) so all wrapped draws stay strictly in [0, 1.8*size)
    norm_rects: list[tuple[float, float, float, float]] = []
    for rx0, ry0, rx1, ry1 in rects:
        w, h = rx1 - rx0, ry1 - ry0
        nx0 = rx0 % size
        ny0 = ry0 % size
        norm_rects.append((nx0, ny0, nx0 + w, ny0 + h))
    return norm_rects


# ---------------------------------------------------------------------------
# Core Generator: 4K Irregular Star-Citizen Hull Armor Paneling Suite
# ---------------------------------------------------------------------------
def build_hull_paneling_4k(
    size: int,
    seed: int,
    variant: str,
) -> dict[str, np.ndarray]:
    """Synthesizes a 100% seamlessly tileable 4096x4096 Star-Citizen hull paneling PBR set.

    `variant`: "light" (cool weathered chalk-titanium) or "dark" (Polaris gunship titanium-slate).
    """
    t0 = time.time()
    rng = np.random.default_rng(seed)
    is_dark = (variant == "dark")

    # 1. Cohesive Military Aerospace Palette (Tight panel-to-panel tonal restraint — ZERO noisy camo bricks!)
    if not is_dark:
        # Cool weathered chalk-titanium warship armor (right ship & light wing armor in Polaris ref!)
        base_rgb = np.array([0.536, 0.552, 0.572], dtype=np.float32)
        dark_sub_rgb = np.array([0.462, 0.480, 0.502], dtype=np.float32)      # Subtle -13% recessed titanium sheet!
        accent_slate_rgb = np.array([0.448, 0.482, 0.518], dtype=np.float32)  # Restrained cool-slate anodized plate!
        recess_rgb = np.array([0.145, 0.155, 0.170], dtype=np.float32)
        edge_metal_rgb = np.array([0.688, 0.705, 0.728], dtype=np.float32)
        stencil_rgb_main = np.array([0.24, 0.26, 0.29], dtype=np.float32)
        stencil_rgb_acc = np.array([0.46, 0.35, 0.21], dtype=np.float32)
        base_rough = 0.635
        base_metal = 0.26
    else:
        # Dark gunship slate / stealth titanium armor (exact RSI Polaris primary dorsal hull!)
        base_rgb = np.array([0.254, 0.272, 0.296], dtype=np.float32)
        dark_sub_rgb = np.array([0.214, 0.230, 0.252], dtype=np.float32)      # Cohesive -15% dark stealth panel!
        accent_slate_rgb = np.array([0.226, 0.258, 0.294], dtype=np.float32)  # Subtle cool slate-titanium shift!
        recess_rgb = np.array([0.080, 0.089, 0.102], dtype=np.float32)
        edge_metal_rgb = np.array([0.480, 0.505, 0.536], dtype=np.float32)
        stencil_rgb_main = np.array([0.58, 0.61, 0.65], dtype=np.float32)
        stencil_rgb_acc = np.array([0.52, 0.38, 0.22], dtype=np.float32)
        base_rough = 0.605
        base_metal = 0.56

    # 2. Construct True Periodic Asymmetric BSP Interlocking Aerospace Plate Graph (ZERO brick rows!)
    bsp_rects = _partition_aerospace_bsp(size, rng, min_dim=440.0 if is_dark else 410.0, max_depth=4)

    # PIL canvases for crisp anti-aliased multi-layer plate height, seams, IDs & features
    plate_elev_img = Image.new("L", (size, size), 128)
    plate_tone_img = Image.new("L", (size, size), 128)
    plate_rough_img = Image.new("L", (size, size), 128)
    plate_metal_img = Image.new("L", (size, size), int(round(base_metal * 255)))
    accent_mask_img = Image.new("L", (size, size), 0)
    dark_sub_img = Image.new("L", (size, size), 0)
    grain_orient_img = Image.new("L", (size, size), 0)

    seam_pri_img = Image.new("L", (size, size), 0)
    seam_sec_img = Image.new("L", (size, size), 0)
    seam_fine_img = Image.new("L", (size, size), 0)
    bevel_lip_img = Image.new("L", (size, size), 0)

    recess_deep_img = Image.new("L", (size, size), 0)
    recess_mid_img = Image.new("L", (size, size), 0)
    raised_feat_img = Image.new("L", (size, size), 0)
    rivet_dimple_img = Image.new("L", (size, size), 0)
    rivet_stud_img = Image.new("L", (size, size), 0)
    louver_saw_img = Image.new("L", (size, size), 0)
    louver_cav_img = Image.new("L", (size, size), 0)
    streak_seed_img = Image.new("L", (size, size), 0)
    stencil_main_img = Image.new("L", (size, size), 0)
    stencil_acc_img = Image.new("L", (size, size), 0)

    d_elev = ImageDraw.Draw(plate_elev_img)
    d_tone = ImageDraw.Draw(plate_tone_img)
    d_rough = ImageDraw.Draw(plate_rough_img)
    d_metal = ImageDraw.Draw(plate_metal_img)
    d_acc = ImageDraw.Draw(accent_mask_img)
    d_dsub = ImageDraw.Draw(dark_sub_img)
    d_gori = ImageDraw.Draw(grain_orient_img)

    d_spri = ImageDraw.Draw(seam_pri_img)
    d_ssec = ImageDraw.Draw(seam_sec_img)
    d_sfine = ImageDraw.Draw(seam_fine_img)
    d_blip = ImageDraw.Draw(bevel_lip_img)

    d_rdeep = ImageDraw.Draw(recess_deep_img)
    d_rmid = ImageDraw.Draw(recess_mid_img)
    d_rfeat = ImageDraw.Draw(raised_feat_img)
    d_rdim = ImageDraw.Draw(rivet_dimple_img)
    d_rstud = ImageDraw.Draw(rivet_stud_img)
    d_lsaw = ImageDraw.Draw(louver_saw_img)
    d_lcav = ImageDraw.Draw(louver_cav_img)
    d_sseed = ImageDraw.Draw(streak_seed_img)

    primary_plates: list[dict[str, Any]] = []
    sub_plates: list[dict[str, Any]] = []

    # Step 2A: Render each BSP aerospace plate with clipped 45-deg chamfers, interlocking notches & tight subtle tone!
    for px0, py0, px1, py1 in bsp_rects:
        pw = px1 - px0
        ph = py1 - py0
        poly = notched_aerospace_plate_poly(px0, py0, px1, py1, rng, allow_notch=True)

        # Subtle authentic aerospace sheet-to-sheet variation (tight +/- 7% value — NO noisy patchwork!)
        elev_val = int(np.clip(128 + rng.normal(0.0, 22.0), 86, 178))
        tone_val = int(np.clip(128 + rng.normal(0.0, 14.0), 98, 158))
        rough_val = int(np.clip(128 + rng.normal(0.0, 24.0), 76, 184))
        met_val = int(np.clip(round((base_metal + rng.normal(0.0, 0.06)) * 255), 24, 215))
        is_dark_sub = (rng.random() < 0.22)
        is_accent = (not is_dark_sub) and (rng.random() < 0.14)

        draw_poly_wrapped(d_elev, poly, size, fill=elev_val)
        draw_poly_wrapped(d_tone, poly, size, fill=tone_val)
        draw_poly_wrapped(d_rough, poly, size, fill=rough_val)
        draw_poly_wrapped(d_metal, poly, size, fill=met_val)
        if is_dark_sub:
            draw_poly_wrapped(d_dsub, poly, size, fill=int(rng.integers(140, 220)))
        if is_accent:
            draw_poly_wrapped(d_acc, poly, size, fill=int(rng.integers(120, 200)))
        if rng.random() < 0.28:
            # ~28% cross-brushed alloy sheets (authentic directional sheen contrast between adjacent hull plates!)
            draw_poly_wrapped(d_gori, poly, size, fill=255)

        # Razor-crisp machined aerospace chamfer lip + 3 px structural V-groove
        draw_poly_wrapped(d_blip, poly, size, outline=255, width=9)
        draw_poly_wrapped(d_spri, poly, size, outline=255, width=3)
        draw_poly_wrapped(d_sseed, poly, size, outline=95, width=3)

        primary_plates.append({
            "x0": px0, "y0": py0, "x1": px1, "y1": py1,
            "w": pw, "h": ph, "poly": poly,
            "is_dark_sub": is_dark_sub, "is_accent": is_accent,
            "elev": elev_val,
        })

        # Step 2B: Multi-scale internal sub-panels + angled 45-deg Polaris bevel cuts inside large slabs!
        if pw > 460 and ph > 360:
            n_subs = int(rng.integers(2, 4))
            sx_cur = px0 + 18.0
            inner_w = pw - 36.0
            sws = rng.uniform(0.55, 1.85, size=n_subs)
            sws = sws / sws.sum() * inner_w
            for si in range(n_subs):
                sx0 = sx_cur
                sx1 = sx_cur + float(sws[si])
                sx_cur = sx1
                do_hsplit = (ph > 520 and rng.random() < 0.65)
                if do_hsplit:
                    ymid = py0 + ph * float(rng.uniform(0.34, 0.66))
                    y_bands = [(py0 + 16.0, ymid - 3.0), (ymid + 3.0, py1 - 16.0)]
                else:
                    y_bands = [(py0 + 16.0, py1 - 16.0)]
                for sy0, sy1 in y_bands:
                    if sx1 - sx0 < 130 or sy1 - sy0 < 120:
                        continue
                    spoly = notched_aerospace_plate_poly(sx0, sy0, sx1, sy1, rng, allow_notch=False)
                    s_elev = int(np.clip(elev_val + rng.normal(0.0, 12.0), 78, 188))
                    s_tone = int(np.clip(tone_val + rng.normal(0.0, 9.0), 94, 162))
                    s_rough = int(np.clip(rough_val + rng.normal(0.0, 14.0), 72, 190))
                    draw_poly_wrapped(d_elev, spoly, size, fill=s_elev)
                    draw_poly_wrapped(d_tone, spoly, size, fill=s_tone)
                    draw_poly_wrapped(d_rough, spoly, size, fill=s_rough)
                    draw_poly_wrapped(d_blip, spoly, size, outline=195, width=6)
                    draw_poly_wrapped(d_ssec, spoly, size, outline=255, width=2)
                    sub_plates.append({
                        "x0": sx0, "y0": sy0, "x1": sx1, "y1": sy1,
                        "w": sx1 - sx0, "h": sy1 - sy0, "poly": spoly,
                    })

        # Signature Star-Citizen diagonal dogleg & double-bevel aero scribe cuts crossing plates!
        if pw > 440 and ph > 280 and rng.random() < 0.85:
            tx_a = px0 + pw * float(rng.uniform(0.18, 0.45))
            tx_b = tx_a + float(rng.uniform(65.0, 175.0))
            ty_m = py0 + ph * float(rng.uniform(0.30, 0.70))
            dogleg = [(tx_a, py0 + 8.0), (tx_a, ty_m - 32.0), (tx_b, ty_m + 32.0), (tx_b, py1 - 8.0)]
            draw_line_wrapped(d_ssec, dogleg, size, fill=230, width=2)
            draw_line_wrapped(d_blip, dogleg, size, fill=185, width=5)
            dogleg2 = [(p[0] + 18.0, p[1]) for p in dogleg]
            draw_line_wrapped(d_sfine, dogleg2, size, fill=215, width=1)
        if ph > 420 and pw > 320 and rng.random() < 0.70:
            ty_a = py0 + ph * float(rng.uniform(0.22, 0.50))
            ty_b = ty_a + float(rng.uniform(55.0, 140.0))
            tx_m = px0 + pw * float(rng.uniform(0.32, 0.68))
            hdog = [(px0 + 8.0, ty_a), (tx_m - 30.0, ty_a), (tx_m + 30.0, ty_b), (px1 - 8.0, ty_b)]
            draw_line_wrapped(d_ssec, hdog, size, fill=215, width=2)
            hdog2 = [(p[0], p[1] + 15.0) for p in hdog]
            draw_line_wrapped(d_sfine, hdog2, size, fill=190, width=1)

    # 3. Step 3: Dense Hard-Surface Mechanical Micro-Details Inside Panels!
    # 3A. Micro-Fastener / Dzuz Quarter-Turn Rivet Lines inset along primary & secondary plate borders!
    def stamp_rivet(rx: float, ry: float, rad: float = 2.6) -> None:
        rx = rx % size
        ry = ry % size
        r_out = rad + 1.15
        for ox in (-size, 0, size):
            px = rx + ox
            if -16 <= px <= size + 16:
                for oy in (-size, 0, size):
                    py = ry + oy
                    if -16 <= py <= size + 16:
                        d_rdim.ellipse([px - r_out, py - r_out, px + r_out, py + r_out], fill=240)
                        d_rstud.ellipse([px - rad * 0.72, py - rad * 0.72, px + rad * 0.72, py + rad * 0.72], fill=245)
                        d_sseed.ellipse([px - 1, py - 1, px + 1, py + 1], fill=48)

    for pl in primary_plates:
        inset_pts = inset_polygon_simple(pl["poly"], margin=22.0)
        n_v = len(inset_pts)
        for i in range(n_v):
            a = inset_pts[i]
            b = inset_pts[(i + 1) % n_v]
            seg_len = math.hypot(b[0] - a[0], b[1] - a[1])
            if seg_len < 68.0:
                continue
            step = float(rng.uniform(38.0, 54.0))
            n_pts = max(2, int(seg_len // step))
            for k in range(n_pts + 1):
                t = k / max(1, n_pts)
                if 0.04 <= t <= 0.96:
                    stamp_rivet(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, rad=2.5)

    for spl in sub_plates:
        if rng.random() < 0.72:
            inset_pts = inset_polygon_simple(spl["poly"], margin=15.0)
            n_v = len(inset_pts)
            for i in range(n_v):
                a = inset_pts[i]
                b = inset_pts[(i + 1) % n_v]
                seg_len = math.hypot(b[0] - a[0], b[1] - a[1])
                if seg_len < 72.0:
                    continue
                n_pts = max(2, int(seg_len // 46.0))
                for k in range(1, n_pts):
                    t = k / n_pts
                    stamp_rivet(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, rad=2.0)

    # 3B. Flush Machined Inspection & Maintenance Hatches (crisp CNC outline + shallow flush latch — ZERO black holes!)
    hatch_labels = [
        "AUX-04", "PNL-12", "HYD-B2", "RCS-07", "ACC-19", "SYS-3A",
        "AVN-08", "CLN-05", "PWR-11", "FUEL-2", "ECU-09", "SRV-14",
        "TRM-06", "MAN-01", "DAT-22", "VENT-4", "LOCK-8", "BAY-16",
    ]
    n_hatches = 0
    for pl in primary_plates + sub_plates:
        pw, ph = pl["w"], pl["h"]
        if pw < 220 or ph < 170:
            continue
        if rng.random() > 0.36:
            continue
        hw = float(rng.uniform(min(110.0, pw * 0.28), min(255.0, pw * 0.44)))
        hh = float(rng.uniform(min(82.0, ph * 0.28), min(170.0, ph * 0.44)))
        hx0 = pl["x0"] + float(rng.uniform(0.14, max(0.15, 0.84 - hw / pw))) * pw
        hy0 = pl["y0"] + float(rng.uniform(0.14, max(0.15, 0.84 - hh / ph))) * ph
        hx1, hy1 = hx0 + hw, hy0 + hh
        ch = min(hw, hh) * 0.16
        outer_h = chamfered_rect_poly(hx0, hy0, hx1, hy1, ch, ch, ch, ch)
        inner_h = chamfered_rect_poly(hx0 + 6, hy0 + 6, hx1 - 6, hy1 - 6, ch * 0.72, ch * 0.72, ch * 0.72, ch * 0.72)

        # Flush CNC inspection panel: subtle mid-tone step + razor 2 px perimeter seam + chamfer lip (NO dark blotches!)
        draw_poly_wrapped(d_rmid, outer_h, size, fill=72)
        draw_poly_wrapped(d_elev, inner_h, size, fill=int(rng.integers(116, 144)))
        draw_poly_wrapped(d_tone, inner_h, size, fill=int(rng.integers(114, 144)))
        draw_poly_wrapped(d_blip, outer_h, size, outline=205, width=6)
        draw_poly_wrapped(d_ssec, outer_h, size, outline=235, width=2)
        draw_poly_wrapped(d_sfine, inner_h, size, outline=190, width=1)
        draw_poly_wrapped(d_sseed, outer_h, size, outline=48, width=2)

        # Twin flush hinge knuckles on left edge (-X)
        for hy_f in (0.28, 0.72):
            ky = hy0 + hh * hy_f
            hpoly = chamfered_rect_poly(hx0 - 4, ky - 10, hx0 + 14, ky + 10, 2, 2, 2, 2)
            draw_poly_wrapped(d_rfeat, hpoly, size, fill=195)
            draw_poly_wrapped(d_ssec, hpoly, size, outline=210, width=1)

        # Shallow flush pull-latch recess on right edge (+X) — mid-tone stepped metal, ZERO black dot at carrier range!
        ly = hy0 + hh * 0.50
        lpoly = chamfered_rect_poly(hx1 - 36, ly - 13, hx1 - 14, ly + 13, 3, 3, 3, 3)
        draw_poly_wrapped(d_rmid, lpoly, size, fill=150)
        draw_poly_wrapped(d_ssec, lpoly, size, outline=220, width=1)
        bar_poly = chamfered_rect_poly(hx1 - 30, ly - 9, hx1 - 21, ly + 9, 1, 1, 1, 1)
        draw_poly_wrapped(d_rfeat, bar_poly, size, fill=215)

        # Corner fasteners on hatch lid
        for fx, fy in ((hx0 + 20, hy0 + 18), (hx1 - 20, hy0 + 18), (hx0 + 20, hy1 - 18), (hx1 - 20, hy1 - 18)):
            stamp_rivet(fx, fy, rad=1.9)

        # Subtle micro-stencil ID right beside hatch
        lbl = hatch_labels[n_hatches % len(hatch_labels)]
        draw_stencil_wrapped(stencil_main_img, lbl, int(hx0 + 18), int(hy0 - 22), scale=2, fill=210)
        n_hatches += 1

    # 3C. Cooling louver vent banks intentionally omitted from base tileable hull plating (n_vents=0):
    # V7 ship meshes supply true 3D recessed vent geometry, and sc_hull_greeble_trim_4k supplies trim louvers.
    # Omitting pitch-black vent boxes from base 4m armor tiles guarantees zero dark polka-dot tiling on 55m-156m hulls!
    n_vents = 0

    # 3D. Seam-Bridging Clamps, Flush Tie-Down Hardpoints & Crisp Micro-Scribe Lines
    for pl in primary_plates:
        px0, py0, px1, py1 = pl["x0"], pl["y0"], pl["x1"], pl["y1"]
        pw, ph = pl["w"], pl["h"]
        # Bridge clamp straps spanning top & left primary seams (classic armored plate retention!)
        for ci in range(int(rng.integers(1, 3))):
            cx = px0 + pw * float(rng.uniform(0.22, 0.78))
            strap = chamfered_rect_poly(cx - 24, py0 - 11, cx + 24, py0 + 11, 4, 4, 4, 4)
            draw_poly_wrapped(d_rfeat, strap, size, fill=210)
            draw_poly_wrapped(d_ssec, strap, size, outline=235, width=2)
            stamp_rivet(cx - 14, py0, rad=1.9)
            stamp_rivet(cx + 14, py0, rad=1.9)

        # Shallow flush EVA tie-down hardpoint plate (crisp perimeter scribe + raised bar — ZERO black pocket!)
        if rng.random() < 0.35 and pw > 280 and ph > 190:
            lx = px0 + pw * float(rng.uniform(0.18, 0.82))
            ly = py0 + ph * float(rng.uniform(0.20, 0.80))
            lug = chamfered_rect_poly(lx - 20, ly - 13, lx + 20, ly + 13, 6, 6, 6, 6)
            draw_poly_wrapped(d_rmid, lug, size, fill=135)
            draw_poly_wrapped(d_ssec, lug, size, outline=220, width=1)
            bar = [(lx - 15, ly - 3), (lx + 15, ly - 3), (lx + 15, ly + 3), (lx - 15, ly + 3)]
            draw_poly_wrapped(d_rfeat, bar, size, fill=215)
            draw_stencil_wrapped(stencil_main_img, "LIFT", int(lx - 16), int(ly + 18), scale=2, fill=190)

        # Crisp precision micro-scribe geometry inside open plate fields
        if pw > 320 and ph > 210:
            # Fine double parallel alignment line + corner L-ticks
            sy_line = py0 + ph * float(rng.uniform(0.22, 0.78))
            lx0 = px0 + 36.0
            lx1 = px1 - 36.0
            if lx1 > lx0 + 80:
                draw_line_wrapped(d_sfine, [(lx0, sy_line), (lx1, sy_line)], size, fill=205, width=1)
                if rng.random() < 0.5:
                    draw_line_wrapped(d_sfine, [(lx0 + 24, sy_line + 10), (lx1 - 24, sy_line + 10)], size, fill=150, width=1)
            # Small tactical corner chevron / registration tick
            if rng.random() < 0.65:
                rx = px0 + 42.0
                ry = py0 + 36.0
                draw_line_wrapped(d_sfine, [(rx, ry + 26), (rx, ry), (rx + 26, ry)], size, fill=220, width=1)
                draw_stencil_wrapped(
                    stencil_main_img,
                    f"S{int(rng.integers(1, 9))}-{int(rng.integers(10, 99))}",
                    int(rx + 8), int(ry + 8), scale=2, fill=215,
                )

    # 3E. Subtle Muted Tactical Aerospace Markings (thin dash lines & small `NO STEP` stencils)
    for _ in range(10):
        pl = primary_plates[int(rng.integers(0, len(primary_plates)))]
        if pl["w"] < 340 or pl["h"] < 200:
            continue
        sx = int(pl["x0"] + pl["w"] * float(rng.uniform(0.18, 0.55)))
        sy = int(pl["y0"] + pl["h"] * float(rng.uniform(0.18, 0.74)))
        tag = ["NO STEP", "CAUTION", "RCS CLEAR", "LOCKED", "PRESSURE", "AERO TRIM"][int(rng.integers(0, 6))]
        target_st = stencil_acc_img if rng.random() < 0.45 else stencil_main_img
        draw_stencil_wrapped(target_st, tag, sx, sy, scale=3, fill=225)
        # Thin crisp tactical bracket dashes flanking stencil
        draw_line_wrapped(ImageDraw.Draw(target_st), [(sx - 22, sy + 10), (sx - 8, sy + 10)], size, fill=215, width=2)
        draw_line_wrapped(ImageDraw.Draw(target_st), [(sx + len(tag) * 18 + 6, sy + 10), (sx + len(tag) * 18 + 24, sy + 10)], size, fill=215, width=2)

    # 4. Convert PIL layers -> float32 arrays & synthesize physically accurate Razor-Sharp CNC Heightfield + Maps!
    elev_f = (np.asarray(plate_elev_img, dtype=np.float32) / 255.0 - 0.5) * 0.13
    tone_f = (np.asarray(plate_tone_img, dtype=np.float32) / 255.0 - 0.5) * 2.0  # [-1, +1]
    rough_plate_f = (np.asarray(plate_rough_img, dtype=np.float32) / 255.0 - 0.5) * 2.0
    metal_plate_f = np.asarray(plate_metal_img, dtype=np.float32) / 255.0
    accent_f = np.asarray(accent_mask_img, dtype=np.float32) / 255.0
    dsub_f = np.asarray(dark_sub_img, dtype=np.float32) / 255.0
    grain_orient_f = periodic_gaussian_blur(np.asarray(grain_orient_img, dtype=np.float32) / 255.0, 0.55)

    spri_raw = np.asarray(seam_pri_img, dtype=np.float32) / 255.0
    ssec_raw = np.asarray(seam_sec_img, dtype=np.float32) / 255.0
    sfine_raw = np.asarray(seam_fine_img, dtype=np.float32) / 255.0
    blip_raw = np.asarray(bevel_lip_img, dtype=np.float32) / 255.0

    rdeep_raw = np.asarray(recess_deep_img, dtype=np.float32) / 255.0
    rmid_raw = np.asarray(recess_mid_img, dtype=np.float32) / 255.0
    rfeat_raw = np.asarray(raised_feat_img, dtype=np.float32) / 255.0
    rdim_raw = np.asarray(rivet_dimple_img, dtype=np.float32) / 255.0
    rstud_raw = np.asarray(rivet_stud_img, dtype=np.float32) / 255.0
    lsaw_raw = np.asarray(louver_saw_img, dtype=np.float32) / 255.0
    lcav_raw = np.asarray(louver_cav_img, dtype=np.float32) / 255.0
    sseed_raw = np.asarray(streak_seed_img, dtype=np.float32) / 255.0
    st_main_raw = np.asarray(stencil_main_img, dtype=np.float32) / 255.0
    st_acc_raw = np.asarray(stencil_acc_img, dtype=np.float32) / 255.0

    # Razor-crisp CNC periodic bevel profiles (2-4 px machined grooves + 1-2 px crisp 45-deg chamfers!)
    spri_core = periodic_gaussian_blur(spri_raw, 0.58)
    spri_chamfer = periodic_gaussian_blur(spri_raw, 1.45)
    ssec_core = periodic_gaussian_blur(ssec_raw, 0.42)
    ssec_chamfer = periodic_gaussian_blur(ssec_raw, 1.05)
    sfine_bevel = periodic_gaussian_blur(sfine_raw, 0.30)

    rdeep_core = periodic_gaussian_blur(rdeep_raw, 0.72)
    rdeep_bevel = periodic_gaussian_blur(rdeep_raw, 1.35)
    rmid_bevel = periodic_gaussian_blur(rmid_raw, 0.80)
    rfeat_bevel = periodic_gaussian_blur(rfeat_raw, 0.65)
    rdim_bevel = periodic_gaussian_blur(rdim_raw, 0.55)
    rstud_bevel = periodic_gaussian_blur(rstud_raw, 0.40)
    lsaw_bevel = periodic_gaussian_blur(lsaw_raw, 0.50)
    lcav_bevel = periodic_gaussian_blur(lcav_raw, 0.45)

    # Multi-scale 4K aerospace titanium surface detail:
    # macro oil-canning + broad weathering + true 4K 1-3 px brushed titanium alloy grain + anodized micro-pitting + 1 px hairline scratches!
    oil_can = periodic_fbm(size, [(4, 3, 0.55), (9, 7, 0.30), (19, 15, 0.15)], rng)
    macro_weath = periodic_fbm(size, [(6, 6, 0.40), (14, 14, 0.32), (32, 32, 0.18), (64, 64, 0.10)], rng)
    aniso_flow = periodic_fbm(size, [(5, 36, 0.45), (12, 90, 0.35), (28, 190, 0.20)], rng)
    brush_x, brush_y, micro_pit = periodic_aniso_brushed_grain(size, rng)
    brush_dir = brush_x * (1.0 - grain_orient_f) + brush_y * grain_orient_f
    scratches = draw_hairline_scratches(size, rng, count=290, wrap_y=True)

    # Feature-seeded downwind aerodynamic grime streaking trailing along +X behind vents, hatches & seams!
    feature_streaks = periodic_downwind_streak(sseed_raw, decay_px=155.0, cross_sigma=2.8)
    airflow_grime = np.clip(
        feature_streaks * (0.42 + 0.78 * aniso_flow) + np.clip(aniso_flow - 0.58, 0.0, 1.0) * 0.32,
        0.0, 1.0,
    )

    # Assemble crisp multi-scale heightfield H in [0, 1]
    height = np.full((size, size), 0.58, dtype=np.float32)
    height += periodic_gaussian_blur(elev_f, 1.2)
    height += (oil_can - 0.5) * 0.015
    # Authentic 4K brushed titanium micro-relief + bead-blasted micro-pitting + crisp hairline scratches
    height += (brush_dir - 0.5) * 0.014
    height += (micro_pit - 0.5) * 0.011
    height -= scratches * 0.022
    # Crisp CNC-machined seams, chamfers & recesses
    height -= spri_chamfer * 0.090
    height -= spri_core * 0.240
    height -= ssec_chamfer * 0.048
    height -= ssec_core * 0.148
    height -= sfine_bevel * 0.072
    height -= rmid_bevel * 0.115
    height -= rdeep_core * 0.210 + rdeep_bevel * 0.085
    height -= lcav_bevel * 0.215
    height += lsaw_bevel * 0.125
    height -= rdim_bevel * 0.095
    height += rstud_bevel * 0.082
    height += rfeat_bevel * 0.150
    height = np.clip(height, 0.02, 0.98)

    # 5. Compute Razor-Sharp DirectX/UE5 Tangent-Space Normal Map (high precision Scharr derivative!)
    nor_u8 = height_to_normal_dx(height, strength=22.0, periodic_y=True)

    # 6. Compute Tight Crevice Ambient Occlusion (ORM.R — crisp contact occlusion, ZERO wide halos or dark squares!)
    seam_ao = np.clip(
        spri_core * 0.82 + spri_chamfer * 0.14 + ssec_core * 0.58 + sfine_bevel * 0.24
        + rdeep_core * 0.45 + rmid_bevel * 0.18 + lcav_bevel * 0.86 + rdim_bevel * 0.48
        + np.clip(0.46 - micro_pit, 0.0, 0.46) * 0.24 + scratches * 0.16,
        0.0, 0.88,
    )
    ao = np.clip(1.0 - seam_ao, 0.12, 1.0)
    # Tight 2 px ambient contact shadow hugging raised clamps/hinges
    rfeat_halo = np.clip(periodic_gaussian_blur(rfeat_raw, 1.8) - rfeat_bevel, 0.0, 1.0)
    ao = np.clip(ao - rfeat_halo * 0.34, 0.12, 1.0)

    # 7. Razor-Sharp 1-2 px Bare-Titanium Chamfer Edge Highlights along machined seam lips!
    blip_tight = periodic_gaussian_blur(blip_raw, 0.65)
    lip_ring = np.clip((blip_tight - spri_core * 1.38 - ssec_core * 1.25) * 1.35, 0.0, 1.0)
    chamfer_shoulder = np.clip(
        (spri_chamfer - spri_core * 1.12) * 2.2 + (ssec_chamfer - ssec_core * 1.12) * 1.75
        + (rdeep_bevel - rdeep_core * 1.08) * 1.4,
        0.0, 1.0,
    )
    wear_mod = 0.42 + 0.58 * np.clip((macro_weath - 0.22) * 1.80, 0.0, 1.0)
    edge_wear = np.clip((lip_ring * 0.72 + chamfer_shoulder * 0.68) * wear_mod, 0.0, 1.0)
    edge_wear = np.clip(edge_wear + rfeat_bevel * 0.28, 0.0, 0.90)

    # 8. Synthesize Realistic Matte-Satin Brushed-Titanium Weathered Albedo (_col.png)
    col = np.broadcast_to(base_rgb[None, None, :], (size, size, 3)).copy()
    # Cohesive restrained plate-boundary blends (subtle alloy batch shift — ZERO dark squares at 156m carrier distance!)
    dsub_m = periodic_gaussian_blur(dsub_f, 0.55)[:, :, None] * 0.56
    col = col * (1.0 - dsub_m) + dark_sub_rgb[None, None, :] * dsub_m
    acc_m = periodic_gaussian_blur(accent_f, 0.55)[:, :, None] * 0.54
    col = col * (1.0 - acc_m) + accent_slate_rgb[None, None, :] * acc_m

    # Tight panel-to-panel tonal variation + crisp directional 4K brushed-titanium grain & micro-pitting
    tone_s = periodic_gaussian_blur(tone_f, 0.55)
    grain_albedo = (brush_dir - 0.5) * 0.085 + (micro_pit - 0.5) * 0.058
    col[:, :, 0] *= (1.0 + tone_s * 0.07 + (macro_weath - 0.5) * 0.080 + grain_albedo * 1.00)
    col[:, :, 1] *= (1.0 + tone_s * 0.07 + (macro_weath - 0.5) * 0.074 + grain_albedo * 0.97)
    col[:, :, 2] *= (1.0 + tone_s * 0.08 + (macro_weath - 0.5) * 0.066 + grain_albedo * 0.94)

    # Crisp dark CNC seam slots + subtle shallow recess shading (ZERO high-contrast black boxes!)
    cav_mask = np.clip(
        rdeep_core * 0.45 + rmid_bevel * 0.14 + lcav_bevel * 0.94 + spri_core * 0.86 + ssec_core * 0.62
        + sfine_bevel * 0.28 + rdim_bevel * 0.34,
        0.0, 0.92,
    )[:, :, None]
    col = col * (1.0 - cav_mask) + recess_rgb[None, None, :] * cav_mask

    # Raised louver fin highlights & machined latches/rivet studs (bare bead-blasted titanium!)
    metal_feat_mask = np.clip(lsaw_bevel * 0.46 + rstud_bevel * 0.80 + rfeat_bevel * 0.36, 0.0, 0.84)[:, :, None]
    col = col * (1.0 - metal_feat_mask) + edge_metal_rgb[None, None, :] * metal_feat_mask

    # Razor 1-2 px bare-titanium chamfer glints & hairline maintenance scratches
    ew_m = (edge_wear * (0.46 if is_dark else 0.36) + scratches * (0.48 if is_dark else 0.34))
    ew_m = np.clip(ew_m, 0.0, 0.80)[:, :, None]
    col = col * (1.0 - ew_m) + edge_metal_rgb[None, None, :] * ew_m

    # Razor-crisp painted micro-stencils (subtle authentic micro-chipping via anodized micro-pitting!)
    chip = np.clip((micro_pit - 0.24) * 2.1, 0.36, 1.0)
    stm_m = (st_main_raw * chip * 0.64)[:, :, None]
    sta_m = (st_acc_raw * chip * 0.66)[:, :, None]
    col = col * (1.0 - stm_m) + stencil_rgb_main[None, None, :] * stm_m
    col = col * (1.0 - sta_m) + stencil_rgb_acc[None, None, :] * sta_m

    # Controlled longitudinal aerodynamic grime & re-entry soot streaking (clean, subtle, never blotchy!)
    soot_rgb = np.array([0.09, 0.095, 0.105], dtype=np.float32)
    grime_m = (airflow_grime * (0.21 if not is_dark else 0.25))[:, :, None]
    col = col * (1.0 - grime_m) + soot_rgb[None, None, :] * grime_m

    # Bake tight crevice AO into albedo (34% weight so UE5 & Cycles shadows stay ultra crisp!)
    col *= (0.66 + 0.34 * ao[:, :, None])
    col = np.clip(col, 0.02, 0.92)

    # 9. Synthesize Realistic Dead-Matte / Brushed-Satin Roughness (ORM.G strictly [0.46, 0.86] — ZERO glossy plastic!)
    rough = np.full((size, size), base_rough + (0.015 if not is_dark else 0.010), dtype=np.float32)
    rough += periodic_gaussian_blur(rough_plate_f, 0.60) * 0.064
    rough += (macro_weath - 0.5) * 0.095
    # Authentic +/-0.07 directional brushed-titanium roughness sheen streaks + anodized micro-pitting!
    rough += (brush_dir - 0.5) * 0.26
    rough += (micro_pit - 0.5) * 0.11
    # Airflow grime & seams are rougher matte soot (0.76..0.86)
    rough += airflow_grime * 0.15
    rough += (1.0 - ao) * 0.15
    # Stenciled matte chalk paint slightly rougher
    rough += (st_main_raw + st_acc_raw) * 0.07
    # Bare machined studs, chamfer lips, clamps & hairline scratches slightly smoother satin titanium (>= 0.46!)
    rough -= edge_wear * 0.11
    rough -= scratches * 0.10
    rough -= rstud_bevel * 0.14
    rough -= rfeat_bevel * 0.08
    rough = np.clip(rough, 0.46, 0.86)

    # 10. Synthesize Physically Accurate Metallic Mask (ORM.B)
    metal = periodic_gaussian_blur(metal_plate_f, 0.60)
    metal += (macro_weath - 0.5) * 0.07
    metal += (brush_dir - 0.5) * 0.12 + (micro_pit - 0.5) * 0.05
    # Bare titanium on crisp chamfer lips, hairline scratches, rivets, hinges, louver fins
    metal = np.maximum(metal, np.clip(edge_wear * 0.86, 0.0, 0.88))
    metal = np.maximum(metal, np.clip(scratches * 0.86, 0.0, 0.88))
    metal = np.maximum(metal, np.clip(rstud_bevel * 0.90, 0.0, 0.92))
    metal = np.maximum(metal, np.clip(rfeat_bevel * 0.76, 0.0, 0.84))
    metal = np.maximum(metal, np.clip(lsaw_bevel * 0.72, 0.0, 0.80))
    # Dielectric matte paint on stencils & grime/soot streaks
    metal *= (1.0 - np.clip(airflow_grime * 0.60 + (st_main_raw + st_acc_raw) * 0.78, 0.0, 0.85))
    metal = np.clip(metal, 0.04, 0.92)

    orm = np.stack([ao, rough, metal], axis=-1)

    dt = time.time() - t0
    print(
        f"[generate_sc_hull_paneling_4k] Built {variant:5s} 4K ({size}x{size}) in {dt:.1f}s | "
        f"plates={len(primary_plates)}+{len(sub_plates)} hatches={n_hatches} vents={n_vents} | "
        f"rough=[{rough.min():.2f}..{rough.max():.2f}] mean={rough.mean():.2f}",
        flush=True,
    )
    return {
        "col": to_u8(col),
        "nor": nor_u8,
        "orm": to_u8(orm),
        "height": to_u8(height),
        "stats": {
            "primary_plates": len(primary_plates),
            "sub_plates": len(sub_plates),
            "hatches": n_hatches,
            "vents": n_vents,
            "rough_mean": round(float(rough.mean()), 3),
            "rough_min": round(float(rough.min()), 3),
            "rough_max": round(float(rough.max()), 3),
            "metal_mean": round(float(metal.mean()), 3),
        },
    }


# ---------------------------------------------------------------------------
# Generator #3: 4K Horizontal Hard-Surface Mechanical Greeble Trim Sheet
# ---------------------------------------------------------------------------
TRIM_BANDS: list[dict[str, Any]] = [
    {"id": "00_fascia_bolt_rail",    "y0": 0,    "y1": 320,  "desc": "Beveled armor fascia edge rail w/ recessed hex bolts"},
    {"id": "01_louver_grille_bank",  "y0": 320,  "y1": 680,  "desc": "Deep recessed cooling louver grille bank w/ dividers"},
    {"id": "02_expansion_clamps",    "y0": 680,  "y1": 1000, "desc": "Double-beveled expansion joint & bridge clamp straps"},
    {"id": "03_conduit_cable_tray",  "y0": 1000, "y1": 1360, "desc": "Recessed parallel braided pipe & cable channel strip"},
    {"id": "04_hatch_latch_row",     "y0": 1360, "y1": 1680, "desc": "Chamfered maintenance hatches, hinges & pull latches"},
    {"id": "05_stiffener_rib_strap", "y0": 1680, "y1": 1980, "desc": "Machined ribbed hull reinforcement strake flanges"},
    {"id": "06_micro_vent_matrix",   "y0": 1980, "y1": 2320, "desc": "Perforated micro-vent & radiator fin slot array"},
    {"id": "07_tactical_stencils",   "y0": 2320, "y1": 2640, "desc": "Matte weathered military stencils & muted hazard ticks"},
    {"id": "08_rivet_seam_rail",     "y0": 2640, "y1": 2960, "desc": "Twin parallel countersunk fastener & camlock rails"},
    {"id": "09_truss_web_cutout",    "y0": 2960, "y1": 3320, "desc": "Exposed diagonal structural spaceframe truss strip"},
    {"id": "10_stepped_shingles",    "y0": 3320, "y1": 3680, "desc": "Overlapping beveled armor shingle plates w/ notches"},
    {"id": "11_heatshield_backing",  "y0": 3680, "y1": 4096, "desc": "Dark mechanical seam recess & fine heat-tile strip"},
]


def build_greeble_trim_4k(size: int, seed: int) -> dict[str, np.ndarray]:
    """Synthesizes a 4096x4096 12-band horizontal hard-surface ship greeble trim sheet (periodic in X)."""
    t0 = time.time()
    rng = np.random.default_rng(seed)

    # PIL float/u8 feature layers (all wrapped horizontally!)
    h_base_img = Image.new("L", (size, size), 148)
    cav_img = Image.new("L", (size, size), 0)
    raise_img = Image.new("L", (size, size), 0)
    groove_img = Image.new("L", (size, size), 0)
    metal_img = Image.new("L", (size, size), 135)
    tone_img = Image.new("L", (size, size), 128)
    acc_blue_img = Image.new("L", (size, size), 0)
    acc_ochre_img = Image.new("L", (size, size), 0)
    st_light_img = Image.new("L", (size, size), 0)

    dh = ImageDraw.Draw(h_base_img)
    dc = ImageDraw.Draw(cav_img)
    dr = ImageDraw.Draw(raise_img)
    dg = ImageDraw.Draw(groove_img)
    dm = ImageDraw.Draw(metal_img)
    dtone = ImageDraw.Draw(tone_img)
    dab = ImageDraw.Draw(acc_blue_img)
    dao = ImageDraw.Draw(acc_ochre_img)

    # Band boundary crisp bevel separators (clean UV strip splits!)
    for b in TRIM_BANDS:
        y0, y1 = b["y0"], b["y1"]
        dg.line([(0, y0), (size, y0)], fill=255, width=4)
        dg.line([(0, y1 - 1), (size, y1 - 1)], fill=255, width=4)

    # --- Band 0: Heavy Beveled Armor Fascia Rail w/ Counterbored Hex Bolts ---
    y0, y1 = 0, 320
    ym = (y0 + y1) // 2
    dr.rectangle([0, y0 + 28, size, y1 - 28], fill=135)
    dg.line([(0, y0 + 54), (size, y0 + 54)], fill=230, width=3)
    dg.line([(0, y1 - 54), (size, y1 - 54)], fill=230, width=3)
    for x in range(0, size, 256):
        # Expansion gap every 256px + stepped plate bevel (wrapped in X for exact 0-seam tiling!)
        draw_line_wrapped(dg, [(x, y0 + 10), (x, y1 - 10)], size, fill=255, width=4, wrap_y=False)
        poly = chamfered_rect_poly(x + 20, y0 + 68, x + 236, y1 - 68, 18, 18, 18, 18)
        draw_poly_wrapped(dr, poly, size, fill=195, wrap_y=False)
        draw_poly_wrapped(dg, poly, size, outline=220, width=2, wrap_y=False)
        # Counterbored bolt pockets
        for bx in (x + 56, x + 128, x + 200):
            dc.ellipse([bx - 16, ym - 16, bx + 16, ym + 16], fill=235)
            dr.regular_polygon((bx, ym, 9), n_sides=6, fill=245)
            dm.ellipse([bx - 12, ym - 12, bx + 12, ym + 12], fill=230)

    # --- Band 1: Deep Recessed Cooling Louver Grille Bank (crisp metallic fin ridges!) ---
    y0, y1 = 320, 680
    dc.rectangle([0, y0 + 28, size, y1 - 28], fill=240)
    for sy in range(y0 + 44, y1 - 40, 22):
        dr.rectangle([0, sy, size, sy + 11], fill=225)
        dc.rectangle([0, sy, size, sy + 11], fill=0)
        dm.rectangle([0, sy, size, sy + 11], fill=215)
        dc.rectangle([0, sy + 11, size, sy + 21], fill=255)
    # Heavy vertical structural mullion ribs every 512px (wrapped in X!)
    for x in range(0, size, 512):
        rib = chamfered_rect_poly(x - 24, y0 + 18, x + 24, y1 - 18, 6, 6, 6, 6)
        draw_poly_wrapped(dr, rib, size, fill=235, wrap_y=False)
        draw_poly_wrapped(dc, rib, size, fill=0, wrap_y=False)
        draw_poly_wrapped(dg, rib, size, outline=230, width=2, wrap_y=False)
        for by in (y0 + 54, y1 - 54):
            for ox in (-size, 0, size):
                px = x + ox
                if -16 <= px <= size + 16:
                    dc.ellipse([px - 8, by - 8, px + 8, by + 8], fill=220)
                    dr.ellipse([px - 4, by - 4, px + 4, by + 4], fill=245)

    # --- Band 2: Double-Beveled Expansion Joint & Interlocking Bridge Clamp Straps ---
    y0, y1 = 680, 1000
    ym = (y0 + y1) // 2
    dc.rectangle([0, ym - 34, size, ym + 34], fill=230)
    dg.line([(0, ym), (size, ym)], fill=255, width=5)
    n_clamps = 12
    c_step = size / n_clamps
    for i in range(n_clamps):
        cx = (i + 0.5) * c_step
        clamp = chamfered_rect_poly(cx - 80, y0 + 42, cx + 80, y1 - 42, 20, 20, 20, 20)
        draw_poly_wrapped(dr, clamp, size, fill=225, wrap_y=False)
        draw_poly_wrapped(dc, clamp, size, fill=0, wrap_y=False)
        draw_poly_wrapped(dg, clamp, size, outline=245, width=3, wrap_y=False)
        draw_poly_wrapped(dm, clamp, size, fill=210, wrap_y=False)
        # Inner tension slot
        dc.rectangle([cx - 36, ym - 16, cx + 36, ym + 16], fill=215)
        for bx in (cx - 52, cx + 52):
            for by in (y0 + 74, y1 - 74):
                dc.ellipse([bx - 9, by - 9, bx + 9, by + 9], fill=220)
                dr.ellipse([bx - 5, by - 5, bx + 5, by + 5], fill=245)

    # --- Band 3: Recessed Mechanical Cable & Hydraulic Pipe Trench ---
    y0, y1 = 1000, 1360
    dc.rectangle([0, y0 + 26, size, y1 - 26], fill=250)
    # 5 parallel pressure pipes/braided lines with cylindrical cross-section ridges
    pipe_specs = [(y0 + 74, 24), (y0 + 132, 18), (y0 + 184, 28), (y0 + 244, 16), (y0 + 292, 22)]
    for py, pr in pipe_specs:
        # Smooth multi-step cylinder highlight profile
        for step_i, frac in enumerate((1.0, 0.78, 0.52, 0.28)):
            val = 110 + step_i * 44
            dr.rectangle([0, int(py - pr * frac), size, int(py + pr * frac)], fill=val)
        dm.rectangle([0, py - pr, size, py + pr], fill=215)
        # Subtle ribbed hose braid notches on the middle conduit
        if pr == 28:
            for rx in range(0, size, 16):
                dg.line([(rx, py - pr), (rx + 8, py + pr)], fill=150, width=1)
    # Armored pipe clamp bridges every 512px
    for x in range(128, size, 512):
        br = chamfered_rect_poly(x - 32, y0 + 16, x + 32, y1 - 16, 8, 8, 8, 8)
        draw_poly_wrapped(dr, br, size, fill=245, wrap_y=False)
        draw_poly_wrapped(dc, br, size, fill=0, wrap_y=False)
        draw_poly_wrapped(dg, br, size, outline=245, width=2, wrap_y=False)

    # --- Band 4: Chamfered Maintenance Hatch & Latch Bezel Row ---
    y0, y1 = 1360, 1680
    for i, x in enumerate(range(0, size, 512)):
        outer = chamfered_rect_poly(x + 28, y0 + 28, x + 484, y1 - 28, 28, 28, 28, 28)
        inner = chamfered_rect_poly(x + 44, y0 + 44, x + 468, y1 - 44, 22, 22, 22, 22)
        draw_poly_wrapped(dc, outer, size, fill=220, wrap_y=False)
        draw_poly_wrapped(dr, inner, size, fill=185, wrap_y=False)
        draw_poly_wrapped(dg, inner, size, outline=250, width=3, wrap_y=False)
        draw_poly_wrapped(dtone, inner, size, fill=115 + (i % 3) * 18, wrap_y=False)
        # Hinges left + latch pocket right
        for hy in (y0 + 96, y1 - 96):
            dr.rectangle([x + 30, hy - 14, x + 64, hy + 14], fill=235)
            dg.rectangle([x + 30, hy - 14, x + 64, hy + 14], outline=220, width=1)
        ym = (y0 + y1) // 2
        dc.rectangle([x + 404, ym - 28, x + 444, ym + 28], fill=245)
        dr.rectangle([x + 416, ym - 18, x + 432, ym + 18], fill=240)
        draw_stencil_wrapped(st_light_img, f"HATCH-{i + 1:02d}", x + 84, y0 + 68, scale=3, fill=230, wrap_y=False)

    # --- Band 5: Machined Ribbed Hull Stiffener Flanges ---
    y0, y1 = 1680, 1980
    for x in range(0, size, 128):
        rib = chamfered_rect_poly(x + 18, y0 + 30, x + 110, y1 - 30, 14, 14, 14, 14)
        draw_poly_wrapped(dr, rib, size, fill=215, wrap_y=False)
        draw_poly_wrapped(dg, rib, size, outline=235, width=2, wrap_y=False)
        inner_slot = chamfered_rect_poly(x + 42, y0 + 66, x + 86, y1 - 66, 8, 8, 8, 8)
        draw_poly_wrapped(dc, inner_slot, size, fill=210, wrap_y=False)

    # --- Band 6: Perforated Micro-Vent & Radiator Slot Matrix ---
    y0, y1 = 1980, 2320
    for bx in range(0, size, 512):
        frm = chamfered_rect_poly(bx + 24, y0 + 26, bx + 488, y1 - 26, 18, 18, 18, 18)
        draw_poly_wrapped(dr, frm, size, fill=165, wrap_y=False)
        draw_poly_wrapped(dg, frm, size, outline=245, width=3, wrap_y=False)
        # 4 rows x 12 columns of pill-shaped dark cooling vents
        for row_i in range(4):
            vy = y0 + 62 + row_i * 58
            for col_i in range(11):
                vx = bx + 54 + col_i * 38
                dc.rounded_rectangle([vx, vy, vx + 26, vy + 36], radius=6, fill=255)
                dg.rounded_rectangle([vx, vy, vx + 26, vy + 36], radius=6, outline=200, width=1)

    # --- Band 7: Tactical Aerospace Stencils & Muted Slate/Ochre Warning Ticks ---
    y0, y1 = 2320, 2640
    ym = (y0 + y1) // 2
    # Muted tactical steel-blue stripe along top & bottom edge
    dab.rectangle([0, y0 + 24, size, y0 + 60], fill=210)
    dab.rectangle([0, y1 - 60, size, y1 - 24], fill=210)
    # Restrained thin oxidized-ochre diagonal hazard ticks in center strip (NOT bright Nerf orange!)
    for x in range(0, size, 1024):
        for k in range(6):
            hx = x + 36 + k * 42
            poly = [(hx, ym - 42), (hx + 22, ym - 42), (hx - 6, ym + 42), (hx - 28, ym + 42)]
            draw_poly_wrapped(dao, poly, size, fill=215, wrap_y=False)
        lbl = ["CAUTION // RCS EXHAUST ZONE", "NO STEP // ARMOR COMPOSITE", "PRESSURIZED // EVAC HATCH", "AERO TRIM // LOCKED BAY"][(x // 1024) % 4]
        draw_stencil_wrapped(st_light_img, lbl, x + 320, ym - 16, scale=4, fill=235, wrap_y=False)
        draw_line_wrapped(dg, [(x, y0 + 12), (x, y1 - 12)], size, fill=235, width=3, wrap_y=False)

    # --- Band 8: Twin Parallel Countersunk Rivet & Fastener Seam Rails ---
    y0, y1 = 2640, 2960
    ym = (y0 + y1) // 2
    dg.line([(0, ym), (size, ym)], fill=255, width=4)
    dg.line([(0, y0 + 42), (size, y0 + 42)], fill=210, width=2)
    dg.line([(0, y1 - 42), (size, y1 - 42)], fill=210, width=2)
    for ry in (y0 + 96, y1 - 96):
        for rx in range(32, size, 64):
            dc.ellipse([rx - 9, ry - 9, rx + 9, ry + 9], fill=230)
            dr.ellipse([rx - 5, ry - 5, rx + 5, ry + 5], fill=245)
            dm.ellipse([rx - 6, ry - 6, rx + 6, ry + 6], fill=235)
    for x in range(0, size, 512):
        draw_line_wrapped(dg, [(x, y0 + 10), (x, y1 - 10)], size, fill=245, width=3, wrap_y=False)

    # --- Band 9: Exposed Structural Diagonal Spaceframe Truss Webbing Strip ---
    y0, y1 = 2960, 3320
    dc.rectangle([0, y0 + 28, size, y1 - 28], fill=255)
    # Top & bottom heavy chord beams
    dr.rectangle([0, y0 + 18, size, y0 + 58], fill=240)
    dr.rectangle([0, y1 - 58, size, y1 - 18], fill=240)
    dc.rectangle([0, y0 + 18, size, y0 + 58], fill=0)
    dc.rectangle([0, y1 - 58, size, y1 - 18], fill=0)
    # Iconic Warren diagonal truss struts (straight from Polaris under-armor cutout!)
    pitch = 256
    for x in range(0, size, pitch):
        p_bl = (x, y1 - 44)
        p_tm = (x + pitch * 0.5, y0 + 44)
        p_br = (x + pitch, y1 - 44)
        draw_line_wrapped(dr, [p_bl, p_tm, p_br], size, fill=235, width=28, wrap_y=False)
        draw_line_wrapped(dc, [p_bl, p_tm, p_br], size, fill=0, width=26, wrap_y=False)
        draw_line_wrapped(dg, [p_bl, p_tm, p_br], size, fill=190, width=2, wrap_y=False)
        # Gusset plates at truss nodes
        for gx, gy in (p_bl, p_tm):
            gpoly = chamfered_rect_poly(gx - 28, gy - 20, gx + 28, gy + 20, 8, 8, 8, 8)
            draw_poly_wrapped(dr, gpoly, size, fill=245, wrap_y=False)
            draw_poly_wrapped(dc, gpoly, size, fill=0, wrap_y=False)
            draw_poly_wrapped(dm, gpoly, size, fill=225, wrap_y=False)

    # --- Band 10: Stepped Overlapping Beveled Armor Shingle Plates (exact 12-way periodic X division!) ---
    y0, y1 = 3320, 3680
    n_shingles = 12
    sh_step = size / n_shingles
    for i in range(n_shingles):
        sx0 = i * sh_step
        sx1 = (i + 1) * sh_step
        sh = chamfered_rect_poly(sx0 + 10, y0 + 32, sx1 - 10, y1 - 32, 34, 10, 34, 10)
        draw_poly_wrapped(dr, sh, size, fill=175 + (i % 3) * 24, wrap_y=False)
        draw_poly_wrapped(dg, sh, size, outline=250, width=3, wrap_y=False)
        draw_poly_wrapped(dtone, sh, size, fill=104 + (i % 4) * 18, wrap_y=False)
        if i % 3 == 0:
            draw_poly_wrapped(dab, sh, size, fill=150, wrap_y=False)
        # Recessed tie-down slot inside each shingle
        cx = (sx0 + sx1) * 0.5
        dc.rounded_rectangle([cx - 48, y0 + 148, cx + 48, y1 - 148], radius=10, fill=235)
        dr.rectangle([cx - 36, (y0 + y1) // 2 - 5, cx + 36, (y0 + y1) // 2 + 5], fill=240)

    # --- Band 11: Dark Mechanical Seam Backing & Fine Thermal Heat-Shield Tiles (exact 16-way periodic X!) ---
    y0, y1 = 3680, 4096
    dtone.rectangle([0, y0, size, y1], fill=72)
    tile_step = size // 16  # 256 px divides 4096 exactly!
    for row_i, ry in enumerate(range(y0 + 24, y1 - 24, 92)):
        off = (row_i % 2) * (tile_step // 2)
        for rx in range(0, size, tile_step):
            tx0 = (rx + off) % size
            tp = chamfered_rect_poly(tx0 + 6, ry + 5, tx0 + tile_step - 6, ry + 86, 9, 9, 9, 9)
            draw_poly_wrapped(dr, tp, size, fill=150 + ((rx + row_i * 37) % 35), wrap_y=False)
            draw_poly_wrapped(dg, tp, size, outline=245, width=2, wrap_y=False)
            draw_poly_wrapped(dtone, tp, size, fill=68 + ((rx * 3 + row_i * 19) % 32), wrap_y=False)

    # Convert to numpy & build razor-crisp 4K height, normal, albedo, ORM
    cav_raw = np.asarray(cav_img, dtype=np.float32) / 255.0
    raise_raw = np.asarray(raise_img, dtype=np.float32) / 255.0
    groove_raw = np.asarray(groove_img, dtype=np.float32) / 255.0

    cav_core = periodic_gaussian_blur(cav_raw, 0.72)
    cav_bevel = periodic_gaussian_blur(cav_raw, 1.48)
    raise_core = periodic_gaussian_blur(raise_raw, 0.68)
    raise_bevel = periodic_gaussian_blur(raise_raw, 1.38)
    groove_core = periodic_gaussian_blur(groove_raw, 0.48)
    groove_bevel = periodic_gaussian_blur(groove_raw, 1.15)
    metal_f = periodic_gaussian_blur(np.asarray(metal_img, dtype=np.float32) / 255.0, 0.60)
    tone_f = (periodic_gaussian_blur(np.asarray(tone_img, dtype=np.float32) / 255.0, 0.60) - 0.5) * 2.0
    ab_f = np.asarray(acc_blue_img, dtype=np.float32) / 255.0
    ao_f = np.asarray(acc_ochre_img, dtype=np.float32) / 255.0
    stl_f = np.asarray(st_light_img, dtype=np.float32) / 255.0

    macro_n = periodic_fbm(size, [(8, 8, 0.42), (24, 24, 0.34), (64, 64, 0.24)], rng)
    brush_x, _brush_y, micro_pit = periodic_aniso_brushed_grain(size, rng)
    scratches = draw_hairline_scratches(size, rng, count=220, wrap_y=False)

    height = np.full((size, size), 0.54, dtype=np.float32)
    height += raise_core * 0.22 + raise_bevel * 0.08
    height -= cav_core * 0.26 + cav_bevel * 0.09
    height -= groove_core * 0.16 + groove_bevel * 0.055
    height += (brush_x - 0.5) * 0.014
    height += (micro_pit - 0.5) * 0.010
    height -= scratches * 0.020
    height = np.clip(height, 0.02, 0.98)

    nor_u8 = height_to_normal_dx(height, strength=22.0, periodic_y=False)

    ao = np.clip(
        1.0 - cav_core * 0.80 - cav_bevel * 0.08 - groove_core * 0.54
        - np.clip(0.46 - micro_pit, 0.0, 0.46) * 0.22 - scratches * 0.14,
        0.10, 1.0,
    )

    # Crisp 1-2 px bare-titanium chamfer edge highlights on raised ribs, clamps & machined grooves
    trim_chamfer = np.clip(
        (raise_bevel - raise_core * 0.90) * 2.1 + (groove_bevel - groove_core * 1.12) * 1.9,
        0.0, 1.0,
    ) * (0.48 + 0.52 * np.clip((macro_n - 0.22) * 1.8, 0.0, 1.0))

    # Dark gunship mechanical titanium base + muted tactical accents
    base_rgb = np.array([0.285, 0.305, 0.330], dtype=np.float32)
    recess_rgb = np.array([0.070, 0.078, 0.090], dtype=np.float32)
    metal_hi = np.array([0.520, 0.545, 0.575], dtype=np.float32)
    slate_blue = np.array([0.195, 0.280, 0.365], dtype=np.float32)
    muted_ochre = np.array([0.520, 0.375, 0.185], dtype=np.float32)
    chalk_st = np.array([0.70, 0.72, 0.74], dtype=np.float32)

    col = np.broadcast_to(base_rgb[None, None, :], (size, size, 3)).copy()
    grain_albedo = (brush_x - 0.5) * 0.090 + (micro_pit - 0.5) * 0.055
    col *= (1.0 + tone_f[:, :, None] * 0.24 + (macro_n[:, :, None] - 0.5) * 0.13 + grain_albedo[:, :, None])

    # Metallic highlights on raised ribs/trusses/clamps + razor chamfer glints + hairline scratches
    hi_m = np.clip((raise_core - 0.55) * 1.45 + trim_chamfer * 0.44 + scratches * 0.42, 0.0, 0.76)[:, :, None]
    col = col * (1.0 - hi_m) + metal_hi[None, None, :] * hi_m

    # Crisp dark cavities & machined grooves
    cm = np.clip(cav_core * 0.94 + groove_core * 0.76, 0.0, 0.94)[:, :, None]
    col = col * (1.0 - cm) + recess_rgb[None, None, :] * cm

    # Muted tactical stripes & crisp chipped stencils
    chip = np.clip((micro_pit - 0.24) * 2.1, 0.38, 1.0)
    col = col * (1.0 - (ab_f * 0.76)[:, :, None]) + slate_blue[None, None, :] * (ab_f * 0.76)[:, :, None]
    col = col * (1.0 - (ao_f * chip * 0.76)[:, :, None]) + muted_ochre[None, None, :] * (ao_f * chip * 0.76)[:, :, None]
    col = col * (1.0 - (stl_f * chip * 0.76)[:, :, None]) + chalk_st[None, None, :] * (stl_f * chip * 0.76)[:, :, None]
    col *= (0.65 + 0.35 * ao[:, :, None])
    col = np.clip(col, 0.02, 0.90)

    # Dead-serious satin-matte mechanical roughness (strictly [0.46, 0.86] — ZERO glossy plastic!)
    rough = np.full((size, size), 0.61, dtype=np.float32)
    rough += (macro_n - 0.5) * 0.105
    rough += (brush_x - 0.5) * 0.25 + (micro_pit - 0.5) * 0.10
    rough += cav_core * 0.20 + groove_core * 0.14
    rough -= np.clip(raise_core - 0.5, 0.0, 0.5) * 0.15
    rough -= trim_chamfer * 0.10 + scratches * 0.10
    rough += (ab_f + ao_f + stl_f) * 0.08
    rough = np.clip(rough, 0.46, 0.86)

    metal = np.clip(
        metal_f + np.clip(raise_core - 0.45, 0.0, 0.55) * 0.45 - cav_core * 0.30
        + (brush_x - 0.5) * 0.12 + (micro_pit - 0.5) * 0.05,
        0.12, 0.90,
    )
    metal = np.maximum(metal, np.clip(trim_chamfer * 0.84, 0.0, 0.86))
    metal = np.maximum(metal, np.clip(scratches * 0.86, 0.0, 0.88))
    metal *= (1.0 - np.clip((ab_f + ao_f + stl_f) * 0.72, 0.0, 0.80))

    orm = np.stack([ao, rough, metal], axis=-1)

    dt = time.time() - t0
    print(
        f"[generate_sc_hull_paneling_4k] Built trim  4K ({size}x{size}) in {dt:.1f}s | "
        f"bands={len(TRIM_BANDS)} | rough=[{rough.min():.2f}..{rough.max():.2f}] mean={rough.mean():.2f}",
        flush=True,
    )
    return {
        "col": to_u8(col),
        "nor": nor_u8,
        "orm": to_u8(orm),
        "height": to_u8(height),
        "stats": {
            "bands": len(TRIM_BANDS),
            "rough_mean": round(float(rough.mean()), 3),
            "rough_min": round(float(rough.min()), 3),
            "rough_max": round(float(rough.max()), 3),
            "metal_mean": round(float(metal.mean()), 3),
        },
    }


# ---------------------------------------------------------------------------
# Fast PNG Saver & < 480 KB Proof Sheet Builder
# ---------------------------------------------------------------------------
def save_png(path: str, arr: np.ndarray) -> int:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    mode = "RGB" if arr.ndim == 3 else "L"
    Image.fromarray(arr, mode=mode).save(path, format="PNG", compress_level=3)
    return os.path.getsize(path)


def save_jpeg_under_limit(path: str, img: Image.Image, max_bytes: int = 450_000) -> int:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    for q in (90, 86, 82, 78, 74, 70, 64, 58):
        img.save(path, format="JPEG", quality=q, optimize=True)
        sz = os.path.getsize(path)
        if sz <= max_bytes:
            return sz
    return os.path.getsize(path)


def build_texture_proof_sheet(
    suites: list[tuple[str, dict[str, np.ndarray]]],
    out_jpg: str,
) -> int:
    """Builds a crisp <= 1400x1000 (< 480 KB) 4K texture proof sheet:
    Rows = Light Hull / Dark Hull / Greeble Trim
    Cols = ALBEDO (2x2 tiled seamless check!) | NORMAL | ORM (AO/R/M) | 1:1 MACRO 4K CROP
    """
    W, H = 1400, 990
    header_h = 54
    row_h = (H - header_h - 16) // 3
    tile = min(row_h - 26, (W - 44) // 4)
    col_gap = (W - 24 - tile * 4) // 3

    canvas = Image.new("RGB", (W, H), (12, 14, 18))
    draw = ImageDraw.Draw(canvas)

    # Top title banner
    draw.rectangle([0, 0, W, header_h], fill=(19, 23, 29))
    draw.line([(0, header_h - 1), (W, header_h - 1)], fill=(78, 108, 128), width=2)
    draw_stencil_text(
        draw,
        "SPACEGAME 4K (4096X4096) STAR-CITIZEN HULL PANELING & TRIM PBR SUITE",
        18, 12, scale=2, fill=(226, 232, 238),
    )
    draw_stencil_text(
        draw,
        "SEAMLESS 2X2 TILE CHECK  |  DIRECTX NORMAL  |  ORM (AO/ROUGH/MET)  |  1:1 4K MACRO CROP",
        18, 33, scale=1, fill=(142, 168, 184),
    )

    col_titles = [
        "ALBEDO (2X2 SEAMLESS CHECK)",
        "NORMAL MAP (DIRECTX/UE5)",
        "ORM (R=AO G=ROUGH B=MET)",
        "1:1 NATIVE 4K MACRO CROP",
    ]
    for ci, title in enumerate(col_titles):
        cx = 12 + ci * (tile + col_gap)
        draw_stencil_text(draw, title, cx + 4, header_h + 6, scale=1, fill=(166, 184, 198))

    for ri, (label, maps) in enumerate(suites):
        y_top = header_h + 22 + ri * row_h
        col_u8 = maps["col"]
        nor_u8 = maps["nor"]
        orm_u8 = maps["orm"]
        sz = col_u8.shape[0]

        # Col 0: 2x2 tiled Albedo check (proves ZERO seam or square-grid checkerboard!)
        half = Image.fromarray(col_u8, mode="RGB").resize((tile // 2, tile // 2), Image.LANCZOS)
        t2x2 = Image.new("RGB", (tile, tile))
        t2x2.paste(half, (0, 0))
        t2x2.paste(half, (tile // 2, 0))
        t2x2.paste(half, (0, tile // 2))
        t2x2.paste(half, (tile // 2, tile // 2))

        # Col 1: Normal map full overview
        im_nor = Image.fromarray(nor_u8, mode="RGB").resize((tile, tile), Image.LANCZOS)

        # Col 2: ORM full overview
        im_orm = Image.fromarray(orm_u8, mode="RGB").resize((tile, tile), Image.LANCZOS)

        # Col 3: True 1:1 native 4K crop (zero upscaling — shows razor-sharp 4K rivets, louvers & stencils!)
        crop_sz = min(sz, max(tile * 2, 560))
        cx0 = sz // 5
        cy0 = sz // 4 if ri < 2 else 320
        im_crop = Image.fromarray(col_u8[cy0:cy0 + crop_sz, cx0:cx0 + crop_sz], mode="RGB").resize((tile, tile), Image.LANCZOS)

        for ci, im in enumerate((t2x2, im_nor, im_orm, im_crop)):
            px = 12 + ci * (tile + col_gap)
            canvas.paste(im, (px, y_top + 16))
            draw.rectangle([px - 1, y_top + 15, px + tile, y_top + 16 + tile], outline=(58, 72, 86), width=1)

        # Row label strip
        st = maps["stats"]
        row_txt = f"{label}  |  ROUGH {st['rough_min']:.2f}-{st['rough_max']:.2f} (MEAN {st['rough_mean']:.2f})  |  MET {st['metal_mean']:.2f}"
        draw_stencil_text(draw, row_txt, 14, y_top + 2, scale=1, fill=(214, 224, 232))

    sz_bytes = save_jpeg_under_limit(out_jpg, canvas, max_bytes=450_000)
    print(f"[generate_sc_hull_paneling_4k] Saved proof sheet -> {out_jpg} ({sz_bytes / 1024:.1f} KB)", flush=True)
    return sz_bytes


# ---------------------------------------------------------------------------
# Main Entrypoint
# ---------------------------------------------------------------------------
def main() -> int:
    ap = argparse.ArgumentParser(description="Generate 4K Star-Citizen aerospace hull paneling & trim PBR maps.")
    ap.add_argument("--size", type=int, default=4096, help="Texture resolution (default: 4096).")
    ap.add_argument("--out-dir", type=str, default=DEFAULT_TEX_OUT, help="Output directory for 12 4K PNGs.")
    ap.add_argument("--proof-jpg", type=str, default=DEFAULT_PROOF_OUT, help="Output path for < 480 KB proof sheet.")
    args = ap.parse_args()

    t_all = time.time()
    os.makedirs(args.out_dir, exist_ok=True)
    os.makedirs(os.path.dirname(args.proof_jpg), exist_ok=True)

    light = build_hull_paneling_4k(args.size, seed=20260501, variant="light")
    dark = build_hull_paneling_4k(args.size, seed=20260599, variant="dark")
    trim = build_greeble_trim_4k(args.size, seed=20260577)

    sets = [
        ("sc_hull_panel_light_4k", "LIGHT CHALK-TITANIUM HULL 4K", light),
        ("sc_hull_panel_dark_4k",  "DARK POLARIS GUNSHIP HULL 4K", dark),
        ("sc_hull_greeble_trim_4k", "HARD-SURFACE GREEBLE TRIM 4K", trim),
    ]

    manifest_files: dict[str, Any] = {}
    ue_split_dir = os.path.join(args.out_dir, "ue_split")
    os.makedirs(ue_split_dir, exist_ok=True)
    for stem, _title, data in sets:
        entry: dict[str, Any] = {"stats": data["stats"], "files": {}, "ue_split": {}}
        for suffix in ("col", "nor", "orm", "height"):
            fname = f"{stem}_{suffix}.png"
            fpath = os.path.join(args.out_dir, fname)
            nbytes = save_png(fpath, data[suffix])
            entry["files"][suffix] = {"file": fname, "bytes": nbytes, "size": [args.size, args.size]}
            print(f"  wrote {fname:36s} ({nbytes / (1024 * 1024):5.2f} MB)", flush=True)
        orm_arr = data["orm"]
        for ch_idx, ch_name in ((0, "ao"), (1, "rough"), (2, "metal")):
            sname = f"{stem}_{ch_name}.png"
            spath = os.path.join(ue_split_dir, sname)
            sbytes = save_png(spath, np.ascontiguousarray(orm_arr[:, :, ch_idx]))
            entry["ue_split"][ch_name] = {
                "file": os.path.join("ue_split", sname),
                "bytes": sbytes,
                "size": [args.size, args.size],
            }
            print(f"  wrote ue_split/{sname:30s} ({sbytes / (1024 * 1024):5.2f} MB)", flush=True)
        manifest_files[stem] = entry

    proof_bytes = build_texture_proof_sheet([(title, data) for _s, title, data in sets], args.proof_jpg)

    proof_abs = os.path.abspath(args.proof_jpg)
    proof_manifest_path = (
        os.path.relpath(proof_abs, PROJECT)
        if proof_abs.startswith(os.path.abspath(PROJECT) + os.sep)
        else proof_abs
    )
    manifest_path = os.path.join(args.out_dir, "sc_paneling_4k_manifest.json")
    with open(manifest_path, "w", encoding="utf-8") as fh:
        json.dump(
            {
                "resolution": args.size,
                "normal_convention": "DirectX_UE5_YDown",
                "orm_channels": {"R": "AmbientOcclusion", "G": "Roughness", "B": "Metallic"},
                "trim_bands": TRIM_BANDS,
                "proof_jpg": proof_manifest_path,
                "proof_bytes": proof_bytes,
                "suites": manifest_files,
            },
            fh,
            indent=2,
        )

    print(
        f"[generate_sc_hull_paneling_4k] ALL 12 4K MAPS + 9 UE_SPLIT + PROOF COMPLETE in {time.time() - t_all:.1f}s -> {args.out_dir}",
        flush=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
