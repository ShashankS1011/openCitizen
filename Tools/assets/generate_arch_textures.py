#!/usr/bin/env python3
"""Generates 8 seamless 1024x1024 architectural & ship PBR texture sets for SpaceGame.

Outputs into SourceAssets/generated/textures/<name>/:
  - <name>_diff.png  : neutral grayscale/subtle-detail albedo centered around 0.55-0.75
                       so it multiplies cleanly onto any palette color
  - <name>_nor.png   : crisp tangent-space DirectX/Unreal normal map (flat = 128, 128, 255)
  - <name>_arm.png   : R = Ambient Occlusion, G = Roughness variation, B = Metallic / edge highlight mask

Usage:
  python3 Tools/assets/generate_arch_textures.py [--out DIR] [--size 1024]
"""

import os
import struct
import sys
import time
import zlib

# Auto-reexec with Blender's bundled Python if numpy is not in the default system Python.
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
DEFAULT_OUT = os.path.join(PROJECT, "SourceAssets", "generated", "textures")


# ----------------------------------------------------------------------------------------------
# Fast pure-Python + numpy PNG writer (8-bit RGB, filter type 0)
# ----------------------------------------------------------------------------------------------

def write_png_rgb(path, rgb_u8):
    """Writes an (H, W, 3) uint8 array as a valid 8-bit RGB PNG."""
    h, w, c = rgb_u8.shape
    assert c == 3 and rgb_u8.dtype == np.uint8

    def chunk(kind, data):
        body = kind + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)

    # Prepend filter byte 0x00 to each scanline using vectorized numpy concatenation
    raw_rows = np.empty((h, w * 3 + 1), dtype=np.uint8)
    raw_rows[:, 0] = 0
    raw_rows[:, 1:] = rgb_u8.reshape(h, w * 3)
    compressed = zlib.compress(raw_rows.tobytes(), level=6)

    os.makedirs(os.path.dirname(path), exist_ok=True)
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)  # bit depth 8, color type 2 (RGB)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", compressed) + chunk(b"IEND", b""))


# ----------------------------------------------------------------------------------------------
# Seamless periodic signal / noise / normal / AO helpers
# ----------------------------------------------------------------------------------------------

def tileable_noise(size, freq_x, freq_y, rng):
    """Smooth periodic bicubic-like (cosine-smoothed) value noise on [0, 1]."""
    grid = rng.random((freq_y, freq_x)).astype(np.float32)
    y = np.linspace(0.0, freq_y, size, endpoint=False, dtype=np.float32)
    x = np.linspace(0.0, freq_x, size, endpoint=False, dtype=np.float32)
    yi = np.floor(y).astype(np.int32)
    xi = np.floor(x).astype(np.int32)
    yf = y - yi
    xf = x - xi
    # Quintic smoothstep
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
    return ((c00 * (1.0 - tx) + c10 * tx) * (1.0 - ty) + (c01 * (1.0 - tx) + c11 * tx) * ty)


def fbm(size, octaves, rng, aniso=(1, 1)):
    """Seamless multi-octave fractal Brownian motion in [0, 1]."""
    out = np.zeros((size, size), dtype=np.float32)
    amp = 1.0
    total = 0.0
    for freq, weight in octaves:
        fx = max(1, int(round(freq * aniso[0])))
        fy = max(1, int(round(freq * aniso[1])))
        out += tileable_noise(size, fx, fy, rng) * (amp * weight)
        total += amp * weight
        amp *= 0.5
    return out / max(total, 1e-6)


def fft_blur(img, sigma):
    """Mathematically seamless periodic Gaussian blur via 2D real FFT."""
    if sigma <= 0.0:
        return img.copy()
    h, w = img.shape
    fy = np.fft.fftfreq(h)[:, None]
    fx = np.fft.rfftfreq(w)[None, :]
    kernel = np.exp(-2.0 * (np.pi ** 2) * (sigma ** 2) * (fx * fx + fy * fy)).astype(np.float32)
    return np.fft.irfft2(np.fft.rfft2(img) * kernel, s=(h, w)).astype(np.float32)


def height_to_normal_dx(height, strength=3.0):
    """Converts periodic heightfield [0..1] to DirectX/Unreal tangent-space normal map (uint8 RGB).

    Uses periodic Scharr 3x3 gradient for crisp, low-aliasing slopes.
    DirectX convention: +X right -> +R, +Y down -> +G, flat = (128, 128, 255).
    """
    h = height.astype(np.float32)
    # Periodic Scharr kernel
    h_l = np.roll(h, 1, axis=1)
    h_r = np.roll(h, -1, axis=1)
    h_u = np.roll(h, 1, axis=0)
    h_d = np.roll(h, -1, axis=0)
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


def height_to_ao(height, radius_small=4.0, radius_large=18.0, strength=1.2):
    """Derives crisp crevice Ambient Occlusion in [0, 1] from a periodic heightfield."""
    blur_s = fft_blur(height, radius_small)
    blur_l = fft_blur(height, radius_large)
    cav_s = np.clip(blur_s - height, 0.0, 1.0)
    cav_l = np.clip(blur_l - height, 0.0, 1.0)
    ao = 1.0 - np.clip((cav_s * 1.6 + cav_l * 0.9) * strength, 0.0, 0.85)
    return ao.astype(np.float32)


def edge_convexity(height, radius=3.5):
    """Detects raised convex bevel edges in [0, 1] for metallic/wear highlight mask."""
    blur = fft_blur(height, radius)
    return np.clip((height - blur) * 5.0, 0.0, 1.0).astype(np.float32)


def smoothstep(e0, e1, x):
    span = e1 - e0
    if abs(span) < 1e-6:
        return (x >= e0).astype(np.float32)
    t = np.clip((x - e0) / span, 0.0, 1.0)
    return (t * t * (3.0 - 2.0 * t)).astype(np.float32)


def make_uv(size):
    """Returns (U, V) grids in [0, 1)."""
    g = np.linspace(0.0, 1.0, size, endpoint=False, dtype=np.float32)
    return np.meshgrid(g, g)


def to_rgb_gray(val, tint=(1.0, 1.0, 1.0)):
    """Converts a [0..1] float array to uint8 RGB with optional subtle neutral tint."""
    rgb = np.empty((*val.shape, 3), dtype=np.uint8)
    for c in range(3):
        rgb[..., c] = np.clip(np.round(val * tint[c] * 255.0), 0, 255).astype(np.uint8)
    return rgb


def pack_arm(ao, rough, metal_mask):
    """Packs R=AO, G=Roughness, B=Metallic/edge-highlight mask into uint8 RGB."""
    rgb = np.empty((*ao.shape, 3), dtype=np.uint8)
    rgb[..., 0] = np.clip(np.round(np.clip(ao, 0.0, 1.0) * 255.0), 0, 255).astype(np.uint8)
    rgb[..., 1] = np.clip(np.round(np.clip(rough, 0.0, 1.0) * 255.0), 0, 255).astype(np.uint8)
    rgb[..., 2] = np.clip(np.round(np.clip(metal_mask, 0.0, 1.0) * 255.0), 0, 255).astype(np.uint8)
    return rgb


def clipped_panel_sdf(u, v, u0, u1, v0, v1, cut):
    """Signed distance (negative inside, positive outside) to a 45°-clipped rectangle in [0,1]^2."""
    cu = 0.5 * (u0 + u1)
    cv = 0.5 * (v0 + v1)
    hu = 0.5 * (u1 - u0)
    hv = 0.5 * (v1 - v0)
    du = np.abs(u - cu) - hu
    dv = np.abs(v - cv) - hv
    d_box = np.maximum(du, dv)
    # 45-degree corner bevel plane: |u - cu| + |v - cv| <= hu + hv - cut
    d_chamfer = (np.abs(u - cu) + np.abs(v - cv) - (hu + hv - cut)) * 0.70710678
    return np.maximum(d_box, d_chamfer)


# ----------------------------------------------------------------------------------------------
# The 8 PBR Archetypes
# ----------------------------------------------------------------------------------------------

def gen_armor_plate(size):
    """1. Beveled sci-fi hull/wall panels, recessed seam lines, corner rivets/bolts, brushed micro-grain, seam grime."""
    rng = np.random.default_rng(101)
    u, v = make_uv(size)

    # Sleek aerospace hull/armor plates (wider 2:1 proportions with subtle recessed panel lines, not brick tiles)
    panels = [
        # Row 0 (v in 0..0.5): wide interlocking titanium plate
        (0.0, 0.62, 0.0, 0.5, 0.022),
        (0.62, 1.0, 0.0, 0.5, 0.022),
        # Row 1 (v in 0.5..1.0): offset long plate + wrap-around service panel
        (0.18, 0.82, 0.5, 1.0, 0.022),
        (-0.18, 0.18, 0.5, 1.0, 0.022),
        (0.82, 1.18, 0.5, 1.0, 0.022),
    ]

    plate_h = np.zeros((size, size), dtype=np.float32)
    panel_tone = np.full((size, size), 0.64, dtype=np.float32)
    tones = [0.66, 0.625, 0.65, 0.615, 0.615]
    seam_gap = 0.0045
    bevel_w = 0.010

    for idx, (u0, u1, v0, v1, cut) in enumerate(panels):
        d = clipped_panel_sdf(u, v, u0, u1, v0, v1, cut)
        # Sleek raised aerospace plate: crisp thin bevel
        h_p = smoothstep(-seam_gap, -(seam_gap + bevel_w), d) * 0.68
        mask = d < -seam_gap
        plate_h = np.maximum(plate_h, h_p)
        panel_tone = np.where(mask, tones[idx], panel_tone)

    # Subtle micro-subpanel inspection hatches inside major plates
    sub_grooves = np.zeros((size, size), dtype=np.float32)
    for (u0, u1, v0, v1) in [(0.08, 0.52, 0.10, 0.40), (0.28, 0.72, 0.60, 0.90)]:
        d = clipped_panel_sdf(u, v, u0, u1, v0, v1, 0.020)
        band = np.exp(-((d / 0.003) ** 2))
        sub_grooves = np.maximum(sub_grooves, band)
    plate_h = np.clip(plate_h - sub_grooves * 0.07, 0.0, 1.0)

    # Flush countersunk aerospace fasteners near panel corners
    rivets = np.zeros((size, size), dtype=np.float32)
    rivet_pts = []
    for (u0, u1, v0, v1, _) in panels[:4]:
        for du in (0.042, (u1 - u0) - 0.042):
            for dv in (0.042, (v1 - v0) - 0.042):
                rivet_pts.append(((u0 + du) % 1.0, (v0 + dv) % 1.0))

    for ru, rv in rivet_pts:
        du = np.abs(u - ru)
        du = np.minimum(du, 1.0 - du)
        dv = np.abs(v - rv)
        dv = np.minimum(dv, 1.0 - dv)
        dist = np.sqrt(du * du + dv * dv)
        ring = -smoothstep(0.008, 0.006, dist) * 0.08
        head = smoothstep(0.0055, 0.003, dist) * 0.12
        rivets += ring + head

    # Brushed micro-grain + subtle surface weathering
    brush = fbm(size, [(16, 0.3), (48, 0.4), (128, 0.3)], rng, aniso=(1.0, 6.0))
    macro = fbm(size, [(4, 0.5), (12, 0.35), (32, 0.15)], rng)
    height = np.clip(plate_h + rivets + (brush - 0.5) * 0.035 + (macro - 0.5) * 0.022, 0.0, 1.0)

    ao = height_to_ao(height, radius_small=2.5, radius_large=11.0, strength=0.85)
    # Soft aerospace seam shading (crisp panel lines via normals, never heavy dark brick grout)
    seam_mask = 1.0 - smoothstep(0.05, 0.32, plate_h)
    seam_grime = fft_blur(seam_mask, 8.0) * (0.45 + 0.55 * macro)
    ao = np.clip(ao * (1.0 - seam_mask * 0.24) * (1.0 - seam_grime * 0.10), 0.45, 1.0)

    edges = edge_convexity(plate_h, radius=3.5)
    diff = panel_tone * (0.94 + 0.12 * brush + 0.06 * (macro - 0.5))
    diff = diff * (1.0 - seam_mask * 0.16) * (1.0 - seam_grime * 0.08)
    diff = np.clip(diff + edges * 0.06, 0.36, 0.88)

    rough = np.clip(0.38 + 0.14 * (1.0 - brush) + seam_grime * 0.18 + seam_mask * 0.16 - edges * 0.12, 0.18, 0.88)
    metal = np.clip(0.40 + edges * 0.48 + np.clip(rivets, 0.0, 0.18) * 1.8 - seam_mask * 0.18, 0.0, 1.0)

    nor = height_to_normal_dx(height, strength=5.2)
    return to_rgb_gray(diff), nor, pack_arm(ao, rough, metal)


def gen_brushed_metal(size):
    """2. Anisotropic brushed titanium/steel, subtle scratches and directional sheen variation."""
    rng = np.random.default_rng(202)
    u, v = make_uv(size)

    # Strong horizontal anisotropic streaks (high frequency in V, stretched in U)
    streak1 = fbm(size, [(8, 0.3), (24, 0.4), (64, 0.3)], rng, aniso=(1.0, 12.0))
    streak2 = fbm(size, [(16, 0.4), (48, 0.6)], rng, aniso=(1.0, 20.0))
    macro = fbm(size, [(4, 0.6), (12, 0.4)], rng, aniso=(1.0, 2.0))

    # Fine micro-scratches (periodic thin arcs/lines)
    scratch = np.zeros((size, size), dtype=np.float32)
    for _ in range(42):
        su = rng.random()
        sv = rng.random()
        ang = rng.uniform(-0.35, 0.35)
        length = rng.uniform(0.06, 0.24)
        du = ((u - su + 0.5) % 1.0) - 0.5
        dv = ((v - sv + 0.5) % 1.0) - 0.5
        ca, sa = np.cos(ang), np.sin(ang)
        along = du * ca + dv * sa
        across = -du * sa + dv * ca
        line = np.exp(-((across / 0.0014) ** 2)) * smoothstep(length, length * 0.3, np.abs(along))
        scratch = np.maximum(scratch, line * rng.uniform(0.3, 0.85))

    # Subtle hairline sheet seam at v=0.5
    seam = np.exp(-((((v - 0.5 + 0.5) % 1.0 - 0.5) / 0.0022) ** 2))

    height = np.clip(0.55 + (streak1 - 0.5) * 0.18 + (streak2 - 0.5) * 0.12 - scratch * 0.12 - seam * 0.28, 0.0, 1.0)
    ao = np.clip(height_to_ao(height, radius_small=2.5, radius_large=10.0, strength=0.9) * (1.0 - seam * 0.35), 0.35, 1.0)

    diff = np.clip(0.67 + (streak1 - 0.5) * 0.14 + (streak2 - 0.5) * 0.08 + (macro - 0.5) * 0.08 + scratch * 0.07 - seam * 0.25, 0.30, 0.88)
    rough = np.clip(0.32 + (1.0 - streak1) * 0.22 + (macro - 0.5) * 0.14 - scratch * 0.10 + seam * 0.3, 0.15, 0.78)
    metal = np.clip(0.82 + (streak2 - 0.5) * 0.15 + scratch * 0.15 - seam * 0.5, 0.2, 1.0)

    nor = height_to_normal_dx(height, strength=4.2)
    return to_rgb_gray(diff), nor, pack_arm(ao, rough, metal)


def gen_corrugated_clad(size):
    """3. Clean sci-fi horizontal ribbed/fluted cladding with structural ribs & fasteners."""
    rng = np.random.default_rng(303)
    u, v = make_uv(size)

    # 8 clean trapezoidal horizontal sci-fi ribs (flat crests, beveled slopes, flat valleys)
    n_ribs = 8.0
    phase = (v * n_ribs) % 1.0
    # Trapezoid wave: 0..0.18 valley, 0.18..0.32 slope up, 0.32..0.72 crest, 0.72..0.86 slope down, 0.86..1.0 valley
    rib = np.where(phase < 0.18, 0.0,
          np.where(phase < 0.32, (phase - 0.18) / 0.14,
          np.where(phase < 0.72, 1.0,
          np.where(phase < 0.86, 1.0 - (phase - 0.72) / 0.14, 0.0))))
    # Subtle center micro-flute on each crest
    flute = np.exp(-(((phase - 0.52) / 0.04) ** 2)) * 0.14
    rib = np.clip(rib - flute, 0.0, 1.0)

    # Vertical structural clamp ribs at u = 0.0 and u = 0.5
    du0 = np.minimum(u, 1.0 - u)
    du1 = np.abs(u - 0.5)
    du_rib = np.minimum(du0, du1)
    v_rib = smoothstep(0.032, 0.018, du_rib)
    # Countersunk bolts along the vertical ribs
    bolt_v = (v * n_ribs + 0.48) % 1.0 - 0.5
    bolt_dist = np.sqrt((du_rib * 1.0) ** 2 + (bolt_v / n_ribs) ** 2)
    bolts = smoothstep(0.009, 0.005, bolt_dist) * 0.22 - smoothstep(0.012, 0.009, bolt_dist) * 0.08

    grain = fbm(size, [(16, 0.4), (64, 0.6)], rng, aniso=(1.0, 6.0))
    macro = fbm(size, [(4, 0.6), (12, 0.4)], rng)

    height = np.clip(rib * 0.58 + v_rib * (0.28 + 0.14 * (1.0 - rib)) + bolts + (grain - 0.5) * 0.035, 0.0, 1.0)
    ao = np.clip(height_to_ao(height, radius_small=3.5, radius_large=16.0, strength=1.45), 0.22, 1.0)
    edges = edge_convexity(height, radius=3.5)

    diff = np.clip(0.56 + rib * 0.12 + v_rib * 0.04 + (grain - 0.5) * 0.08 + (macro - 0.5) * 0.06 - (1.0 - ao) * 0.18 + edges * 0.06, 0.25, 0.86)
    rough = np.clip(0.46 + (1.0 - rib) * 0.16 + (1.0 - grain) * 0.12 - edges * 0.14 - v_rib * 0.06, 0.20, 0.85)
    metal = np.clip(0.38 + edges * 0.48 + v_rib * 0.25 + np.clip(bolts, 0.0, 0.25) * 2.0, 0.1, 1.0)

    nor = height_to_normal_dx(height, strength=8.5)
    return to_rgb_gray(diff), nor, pack_arm(ao, rough, metal)


def gen_concrete_slab(size):
    """4. Architectural cast concrete/basalt with formwork joints, tie-rod recesses, fine aggregate pitting."""
    rng = np.random.default_rng(404)
    u, v = make_uv(size)

    # 2x2 architectural formwork slabs with crisp subtle bevel joints
    gu = np.minimum((u * 2.0) % 1.0, 1.0 - (u * 2.0) % 1.0)
    gv = np.minimum((v * 2.0) % 1.0, 1.0 - (v * 2.0) % 1.0)
    joint_u = smoothstep(0.014, 0.003, gu)
    joint_v = smoothstep(0.014, 0.003, gv)
    joints = np.maximum(joint_u, joint_v)

    # Slight per-slab tonal shift
    slab_id = ((u >= 0.5).astype(np.int32) * 2 + (v >= 0.5).astype(np.int32))
    slab_tones = np.array([0.62, 0.65, 0.64, 0.60], dtype=np.float32)[slab_id]

    # Recessed circular tie-rod cone holes (2 per slab)
    tie_holes = np.zeros((size, size), dtype=np.float32)
    for su in (0.125, 0.375, 0.625, 0.875):
        for sv in (0.25, 0.75):
            du = np.minimum(np.abs(u - su), 1.0 - np.abs(u - su))
            dv = np.minimum(np.abs(v - sv), 1.0 - np.abs(v - sv))
            dist = np.sqrt(du * du + dv * dv)
            tie_holes = np.maximum(tie_holes, smoothstep(0.015, 0.006, dist))

    # Multi-scale concrete aggregate, blotches, and fine air-bubble pitting
    blotch = fbm(size, [(4, 0.45), (10, 0.35), (24, 0.2)], rng)
    agg = fbm(size, [(32, 0.35), (96, 0.4), (220, 0.25)], rng)
    # Air-bubble micro-pits (sparse dark pinholes)
    pit_raw = fbm(size, [(64, 0.4), (160, 0.6)], rng)
    pits = smoothstep(0.76, 0.88, pit_raw)

    # Subtle formwork wood/board streaks
    form_grain = fbm(size, [(8, 0.5), (32, 0.5)], rng, aniso=(1.0, 8.0))

    height = np.clip(0.68 - joints * 0.36 - tie_holes * 0.32 - pits * 0.22 + (agg - 0.5) * 0.16 + (blotch - 0.5) * 0.08 + (form_grain - 0.5) * 0.04, 0.0, 1.0)
    ao = np.clip(height_to_ao(height, radius_small=3.0, radius_large=16.0, strength=1.5) * (1.0 - joints * 0.32) * (1.0 - tie_holes * 0.42), 0.18, 1.0)

    diff = slab_tones + (blotch - 0.5) * 0.14 + (agg - 0.5) * 0.12 + (form_grain - 0.5) * 0.04
    diff = np.clip(diff - joints * 0.20 - tie_holes * 0.18 - pits * 0.14, 0.22, 0.84)

    rough = np.clip(0.76 + (1.0 - blotch) * 0.14 + pits * 0.12 + joints * 0.10 - (agg - 0.5) * 0.08, 0.55, 0.98)
    metal = np.clip(0.04 + edge_convexity(height, radius=3.0) * 0.12, 0.0, 0.22)

    nor = height_to_normal_dx(height, strength=6.8)
    return to_rgb_gray(diff), nor, pack_arm(ao, rough, metal)


def gen_tarmac_deck(size):
    """5. Heavy composite landing-pad / road surface with grit, expansion seams, subtle weathered markings."""
    rng = np.random.default_rng(505)
    u, v = make_uv(size)

    # Dense composite aggregate grit
    grit_hi = fbm(size, [(96, 0.45), (256, 0.55)], rng)
    grit_mid = fbm(size, [(24, 0.45), (64, 0.55)], rng)
    wear_macro = fbm(size, [(3, 0.5), (8, 0.35), (20, 0.15)], rng)
    scuff = fbm(size, [(6, 0.4), (20, 0.6)], rng, aniso=(4.0, 1.0))

    # Expansion seam grid (tar-filled joints)
    gu = np.minimum(u, 1.0 - u)
    gv = np.minimum(v, 1.0 - v)
    seams = np.maximum(smoothstep(0.011, 0.003, gu), smoothstep(0.011, 0.003, gv))
    tar_bleed = np.maximum(smoothstep(0.028, 0.006, gu), smoothstep(0.028, 0.006, gv))

    # Subtle weathered painted guidance strip along u=0.5 (worn/broken by grit)
    stripe_band = smoothstep(0.045, 0.035, np.abs(u - 0.5)) * smoothstep(0.32, 0.65, wear_macro * 0.7 + grit_mid * 0.3)
    # Dashed break so it reads like subtle deck markings
    dash = smoothstep(0.18, 0.22, (v * 2.0) % 1.0) * smoothstep(0.82, 0.78, (v * 2.0) % 1.0)
    marking = stripe_band * dash * 0.55

    height = np.clip(0.55 + (grit_hi - 0.5) * 0.26 + (grit_mid - 0.5) * 0.16 + (wear_macro - 0.5) * 0.06 - seams * 0.32, 0.0, 1.0)
    ao = np.clip(height_to_ao(height, radius_small=2.5, radius_large=12.0, strength=1.3) * (1.0 - seams * 0.45), 0.20, 1.0)

    # Keep neutral centered around ~0.55-0.65 so dark ground palettes stay grounded while bright ones don't blow out
    diff = 0.58 + (grit_hi - 0.5) * 0.18 + (grit_mid - 0.5) * 0.10 + (wear_macro - 0.5) * 0.12 - (scuff - 0.5) * 0.08
    diff = np.clip(diff - tar_bleed * 0.18 + marking * 0.18, 0.22, 0.85)

    # Glossy tar seams & faint oil/scuff patches vs rough aggregate
    rough = np.clip(0.80 + (grit_hi - 0.5) * 0.14 - tar_bleed * 0.28 - smoothstep(0.65, 0.85, scuff) * 0.18 - marking * 0.12, 0.35, 0.96)
    metal = np.clip(0.05 + smoothstep(0.78, 0.95, grit_hi) * 0.15, 0.0, 0.25)

    nor = height_to_normal_dx(height, strength=7.2)
    return to_rgb_gray(diff), nor, pack_arm(ao, rough, metal)


def gen_interior_panel(size):
    """6. Clean satin modular interior paneling with recessed channels, fine acoustic grain."""
    rng = np.random.default_rng(606)
    u, v = make_uv(size)

    # Sleek 2-column x 3-band interior wall paneling (lower dado, mid service channel, upper acoustic panels)
    panels = [
        (0.0, 0.5, 0.0, 0.30, 0.022),
        (0.5, 1.0, 0.0, 0.30, 0.022),
        (0.0, 0.5, 0.36, 0.68, 0.022),
        (0.5, 1.0, 0.36, 0.68, 0.022),
        (0.0, 0.5, 0.68, 1.0, 0.022),
        (0.5, 1.0, 0.68, 1.0, 0.022),
    ]
    h_pan = np.zeros((size, size), dtype=np.float32)
    for (u0, u1, v0, v1, cut) in panels:
        d = clipped_panel_sdf(u, v, u0, u1, v0, v1, cut)
        h_pan = np.maximum(h_pan, smoothstep(-0.005, -0.015, d) * 0.68)

    # Recessed horizontal service channel between v=0.30 and v=0.36 with inner rail ridge
    channel_mask = (v >= 0.30) & (v <= 0.36)
    rail = smoothstep(0.016, 0.008, np.abs(v - 0.33)) * 0.24

    # Fine acoustic micro-perforation / stipple in the upper band (v > 0.72, inside panels)
    perf_u = np.abs(((u * 64.0) % 1.0) - 0.5)
    perf_v = np.abs(((v * 64.0) % 1.0) - 0.5)
    perf_d = np.sqrt(perf_u * perf_u + perf_v * perf_v)
    perf_zone = (h_pan > 0.60) & (v > 0.73) & (v < 0.95)
    perfs = np.where(perf_zone, smoothstep(0.28, 0.16, perf_d) * 0.18, 0.0)

    satin = fbm(size, [(16, 0.4), (64, 0.6)], rng)
    height = np.clip(h_pan + np.where(channel_mask, rail, 0.0) - perfs + (satin - 0.5) * 0.02, 0.0, 1.0)

    ao = np.clip(height_to_ao(height, radius_small=2.5, radius_large=12.0, strength=1.2) * np.where(channel_mask, 0.72 + rail * 0.8, 1.0), 0.28, 1.0)
    edges = edge_convexity(h_pan, radius=4.0)

    diff = np.where(channel_mask, 0.44 + rail * 0.5, 0.70 + (satin - 0.5) * 0.05 - perfs * 0.45)
    diff = np.clip(diff * (0.82 + 0.18 * ao) + edges * 0.06, 0.26, 0.88)

    rough = np.clip(0.46 + (satin - 0.5) * 0.08 + perfs * 0.35 + np.where(channel_mask, -0.08, 0.0) - edges * 0.10, 0.24, 0.88)
    metal = np.clip(0.12 + np.where(channel_mask, 0.45, 0.0) + edges * 0.35, 0.05, 0.85)

    nor = height_to_normal_dx(height, strength=5.8)
    return to_rgb_gray(diff), nor, pack_arm(ao, rough, metal)


def gen_deck_grate(size):
    """7. Industrial slotted/diamond-plate hangar & catwalk metal grating."""
    rng = np.random.default_rng(707)
    u, v = make_uv(size)

    # Structural frame grid (2x2 grating modules)
    gu = np.minimum((u * 2.0) % 1.0, 1.0 - (u * 2.0) % 1.0)
    gv = np.minimum((v * 2.0) % 1.0, 1.0 - (v * 2.0) % 1.0)
    frame = np.maximum(smoothstep(0.055, 0.038, gu), smoothstep(0.055, 0.038, gv))

    # Slotted drainage grate cells (16x8 repeating staggered slots)
    su = (u * 16.0) % 1.0
    row_idx = np.floor(v * 16.0).astype(np.int32)
    su_stag = (u * 8.0 + (row_idx % 2) * 0.5) % 1.0
    sv_cell = (v * 16.0) % 1.0
    # Capsule-like slot cutout in center of each cell
    slot_dx = np.maximum(np.abs(su_stag - 0.5) - 0.24, 0.0)
    slot_dy = np.abs(sv_cell - 0.5)
    slot_dist = np.sqrt((slot_dx * 1.0) ** 2 + (slot_dy * 0.55) ** 2)
    slot_hole = smoothstep(0.20, 0.14, slot_dist) * (1.0 - frame)

    # Raised diamond-plate tread lugs on the solid metal bars & frame
    # Two alternating 45° diamond ridges
    du_d = ((u * 16.0) % 1.0) - 0.5
    dv_d = ((v * 16.0) % 1.0) - 0.5
    p_rot = (du_d + dv_d) * 0.7071
    q_rot = (-du_d + dv_d) * 0.7071
    alt = ((np.floor(u * 16.0).astype(np.int32) + np.floor(v * 16.0).astype(np.int32)) % 2) == 0
    a_axis = np.where(alt, p_rot, q_rot)
    b_axis = np.where(alt, q_rot, p_rot)
    tread = smoothstep(0.32, 0.16, np.abs(a_axis)) * smoothstep(0.11, 0.04, np.abs(b_axis))
    tread = tread * (1.0 - slot_hole) * (0.45 + 0.55 * frame)

    metal_grain = fbm(size, [(24, 0.5), (96, 0.5)], rng)
    wear = fbm(size, [(4, 0.6), (16, 0.4)], rng)

    base_metal = 0.58 + frame * 0.14
    height = np.clip(base_metal - slot_hole * 0.54 + tread * 0.24 + (metal_grain - 0.5) * 0.04, 0.0, 1.0)

    ao = np.clip(height_to_ao(height, radius_small=2.5, radius_large=12.0, strength=1.5) * (1.0 - slot_hole * 0.78), 0.08, 1.0)
    edges = edge_convexity(height, radius=3.0)

    diff = np.clip((0.70 + frame * 0.08 + tread * 0.14 + (wear - 0.5) * 0.10 + (metal_grain - 0.5) * 0.06) * (1.0 - slot_hole * 0.65), 0.18, 0.90)
    rough = np.clip(0.42 + (1.0 - tread) * 0.16 + slot_hole * 0.45 + (1.0 - wear) * 0.14 - edges * 0.18, 0.18, 0.95)
    metal = np.clip(0.74 + tread * 0.22 + edges * 0.20 - slot_hole * 0.65, 0.05, 1.0)

    nor = height_to_normal_dx(height, strength=8.0)
    return to_rgb_gray(diff), nor, pack_arm(ao, rough, metal)


def gen_fabric_weave(size):
    """8. Crisp fine upholstery / acoustic baffle weave."""
    rng = np.random.default_rng(808)
    u, v = make_uv(size)

    # Tight 2x2 twill / basket weave pattern (96 threads per tile)
    threads = 96.0
    tu = u * threads
    tv = v * threads
    iu = np.floor(tu).astype(np.int32)
    iv = np.floor(tv).astype(np.int32)
    fu = tu - iu
    fv = tv - iv

    # Twill weave modulation: warp over weft shifted by 1 each row
    warp_over = ((iu + iv) % 4) < 2
    warp_h = np.sin(np.pi * fu) * (0.55 + 0.45 * np.sin(np.pi * fv))
    weft_h = np.sin(np.pi * fv) * (0.55 + 0.45 * np.sin(np.pi * fu))
    weave = np.where(warp_over, warp_h * 0.85 + weft_h * 0.15, weft_h * 0.85 + warp_h * 0.15)

    # Subtle quilted acoustic baffle seam grid (2x2 large cushions)
    gu = np.minimum((u * 2.0) % 1.0, 1.0 - (u * 2.0) % 1.0)
    gv = np.minimum((v * 2.0) % 1.0, 1.0 - (v * 2.0) % 1.0)
    quilt_seam = np.maximum(smoothstep(0.025, 0.004, gu), smoothstep(0.025, 0.004, gv))

    # Soft macro cloth variation & micro-fiber fuzz
    soft_macro = fbm(size, [(4, 0.5), (12, 0.5)], rng)
    fuzz = fbm(size, [(64, 0.4), (192, 0.6)], rng)

    height = np.clip(0.52 + weave * 0.26 - quilt_seam * 0.28 + (soft_macro - 0.5) * 0.06 + (fuzz - 0.5) * 0.04, 0.0, 1.0)
    ao = np.clip(height_to_ao(height, radius_small=2.0, radius_large=12.0, strength=1.2) * (1.0 - quilt_seam * 0.30), 0.30, 1.0)

    diff = np.clip(0.62 + (weave - 0.5) * 0.16 + (soft_macro - 0.5) * 0.08 + (fuzz - 0.5) * 0.05 - quilt_seam * 0.16, 0.30, 0.84)
    rough = np.clip(0.84 + (1.0 - weave) * 0.10 + (fuzz - 0.5) * 0.06 + quilt_seam * 0.08, 0.72, 0.99)
    metal = np.zeros((size, size), dtype=np.float32)

    nor = height_to_normal_dx(height, strength=4.5)
    return to_rgb_gray(diff), nor, pack_arm(ao, rough, metal)


ARCHETYPES = {
    "armor_plate": gen_armor_plate,
    "brushed_metal": gen_brushed_metal,
    "corrugated_clad": gen_corrugated_clad,
    "concrete_slab": gen_concrete_slab,
    "tarmac_deck": gen_tarmac_deck,
    "interior_panel": gen_interior_panel,
    "deck_grate": gen_deck_grate,
    "fabric_weave": gen_fabric_weave,
}


def main():
    args = sys.argv[1:]
    out_dir = args[args.index("--out") + 1] if "--out" in args else DEFAULT_OUT
    size = int(args[args.index("--size") + 1]) if "--size" in args else 1024
    only = args[args.index("--only") + 1].split(",") if "--only" in args else None

    started = time.time()
    os.makedirs(out_dir, exist_ok=True)
    written = []
    for name, fn in ARCHETYPES.items():
        if only and name not in only:
            continue
        t0 = time.time()
        diff, nor, arm = fn(size)
        sub = os.path.join(out_dir, name)
        p_diff = os.path.join(sub, f"{name}_diff.png")
        p_nor = os.path.join(sub, f"{name}_nor.png")
        p_arm = os.path.join(sub, f"{name}_arm.png")
        write_png_rgb(p_diff, diff)
        write_png_rgb(p_nor, nor)
        write_png_rgb(p_arm, arm)
        written.extend([p_diff, p_nor, p_arm])

        # Edge seamlessness & value sanity check
        seam_err = max(
            float(np.mean(np.abs(diff[0].astype(np.float32) - diff[-1].astype(np.float32)))),
            float(np.mean(np.abs(diff[:, 0].astype(np.float32) - diff[:, -1].astype(np.float32)))),
        )
        print(
            f"TEX {name:16s} {size}x{size}: "
            f"diff_mean={diff.mean()/255.0:.3f} "
            f"nor_mean=({nor[...,0].mean():.1f},{nor[...,1].mean():.1f},{nor[...,2].mean():.1f}) "
            f"arm_mean=({arm[...,0].mean()/255.0:.2f},{arm[...,1].mean()/255.0:.2f},{arm[...,2].mean()/255.0:.2f}) "
            f"seam_err={seam_err:.2f}/255 ({time.time() - t0:.2f}s)"
        )
    print(f"DONE: wrote {len(written)} PNG files to {out_dir} in {time.time() - started:.2f}s")


if __name__ == "__main__":
    main()
