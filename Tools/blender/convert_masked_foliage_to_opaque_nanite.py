#!/usr/bin/env python3
"""
Convert Alpha-Masked Foliage Cards -> 100% Opaque Contoured Nanite 3D Meshes.

Pipeline (zero external dependencies beyond Blender + NumPy):
1. Import input foliage mesh (.gltf/.glb/.fbx/.usd/.blend) and its opacity & PBR textures.
2. Decompose each target mesh into UV-connected components (cards vs 3D tubular solids/stems).
   - Components that are already opaque (>= 96% opaque pixels) or folded 3D solids (stems/stalks
     with bidirectional UV winding wrapping an opaque strip) are preserved verbatim in 3D.
   - Alpha-masked foliage cards undergo exact silhouette contouring:
     a. Rasterize card UV footprint onto a tight local pixel crop of the opacity mask so
        neighboring atlas cards never leak in.
     b. Optional inward erosion (default 0 px; pull-push RGB bleed dilation eliminates fringes).
     c. Extract exact sub-pixel closed contours (outer CCW loops + CW holes) via Marching Squares
        with asymptotic saddle disambiguation and manifold perturbation.
     d. Filter dust islands (< min_island_area_px) and scanning pinholes (< min_hole_area_px),
        then simplify every loop with closed-loop Douglas-Peucker (tolerance = epsilon_px).
     e. Run Blender's C++ Constrained Delaunay Triangulation (mathutils.geometry.delaunay_2d_cdt)
        constrained by the simplified contour loops + original card interior mesh edges (preserving
        100% of 3D frond arch, leaflet curl, and midrib V-folds with zero chord flattening!).
     f. Filter CDT triangles cleanly via exact point-in-simplified-polygon winding (handles holes).
     g. Barycentrically project every generated 2D UV triangle back onto the exact 3D curved
        surface of the original mesh (Position, Smooth Normal, UV, COLOR_0 / wind vertex color),
        preserving front-face winding.
3. Generate a pull-push bleed-dilated 100% opaque companion BaseColor PNG (so mipmaps never bleed
   dark/bright fringes at silhouette edges) and a clean opaque PBR material (BLEND_Opaque, zero
   alpha cutout, double-sided).
4. Verify strict quality gates (residual transparent coverage <= 2%, opaque area retention >= 97%,
   0 NaNs, 0 zero-area tris, 0 flipped normals) and export a Nanite-ready .glb (POSITION, NORMAL,
   TEXCOORD_0, COLOR_0, alphaMode=OPAQUE).

Usage:
    /opt/blender/blender -b --python Tools/blender/convert_masked_foliage_to_opaque_nanite.py -- \\
        --input /path/to/asset.gltf \\
        --mesh-name SM_wdvlditia_VarA \\
        --output-glb /path/to/out_opaque_nanite.glb \\
        --epsilon-px 1.75
"""

import argparse
import heapq
import json
import math
import os
import sys
import time
from collections import defaultdict

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.geometry import delaunay_2d_cdt


# ---------------------------------------------------------------------------
# CLI Parsing
# ---------------------------------------------------------------------------

def parse_args():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1 :]
    else:
        argv = []

    p = argparse.ArgumentParser(
        description="Convert alpha-masked foliage meshes into 100% opaque contoured Nanite 3D meshes."
    )
    p.add_argument("--input", required=True, help="Input mesh file (.gltf/.glb/.fbx/.usd/.blend)")
    p.add_argument("--mesh-name", default="", help="Optional exact or substring mesh object name (e.g. SM_wdvlditia_VarA). If empty, converts all non-LOD meshes.")
    p.add_argument("--output-glb", required=True, help="Output Nanite-ready OPAQUE .glb path")
    p.add_argument("--output-blend", default="", help="Optional .blend file containing both Original and Converted objects for inspection/rendering")
    p.add_argument("--opacity-tex", default="", help="Optional explicit opacity texture path (PNG/TGA/etc.)")
    p.add_argument("--opacity-channel", default="auto", choices=["auto", "alpha", "r", "g", "b", "luma"])
    p.add_argument("--basecolor-tex", default="", help="Optional explicit basecolor texture path")
    p.add_argument("--normal-tex", default="", help="Optional explicit normal texture path")
    p.add_argument("--ort-tex", default="", help="Optional explicit ORT/Roughness texture path (Quixel R=Opacity, G=Roughness, B=Translucency)")
    p.add_argument("--alpha-threshold", type=float, default=0.5, help="Alpha cutoff threshold in [0, 1] (default 0.5)")
    p.add_argument("--epsilon-px", type=float, default=1.5, help="Initial Douglas-Peucker simplification tolerance in texture pixels (default 1.5)")
    p.add_argument("--vw-area-px2", type=float, default=0.0, help="Optional 2D Visvalingam-Whyatt contour collapse threshold in px^2 (default 0.0; prefer --target-tri-multiplier QEM for 3D-arch-preserving reduction)")
    p.add_argument("--erode-px", type=int, default=0, help="Optional inward binary erosion in pixels before contouring (default 0)")
    p.add_argument("--min-island-area-px", type=float, default=24.0, help="Drop tiny opaque noise specks smaller than this pixel^2 area (default 24)")
    p.add_argument("--min-hole-area-px", type=float, default=32.0, help="Ignore tiny scan pinholes smaller than this pixel^2 area (default 32)")
    p.add_argument(
        "--interior-mode",
        default="all_edges",
        choices=["all_edges", "bend_verts", "none"],
        help="How to preserve 3D frond curvature inside silhouettes: 'all_edges' (exact 0-chord-error 3D surface; best paired with --target-tri-multiplier QEM!), 'bend_verts', or 'none'",
    )
    p.add_argument("--bend-deg", type=float, default=1.0, help="Min 3D normal-bend angle (degrees) for bend_verts mode (default 1.0)")
    p.add_argument("--min-steiner-dist-px", type=float, default=18.0, help="Min UV pixel spacing between interior Steiner vertices in bend_verts mode (default 18.0)")
    p.add_argument("--solid-decimate-ratio", type=float, default=1.0, help="Optional pre-QEM collapse ratio on kept 3D solid stems (default 1.0)")
    p.add_argument(
        "--target-tri-multiplier",
        type=float,
        default=2.0,
        help="3D Quadric-Error-Metric (QEM) decimation target expressed as a multiple of original triangle count (e.g. 2.0 => <= 2.0x orig tris; 0 disables QEM). Preserves 3D frond arches, midrib folds, UVs, and sharp silhouettes!",
    )
    p.add_argument("--no-interior-edges", action="store_true", help="Deprecated alias for --interior-mode bend_verts")
    p.add_argument("--reuse-opaque-albedo", action="store_true", help="Reuse existing --opaque-albedo-out PNG on disk instead of recomputing pull-push dilation")
    p.add_argument("--only-dilate-albedo", action="store_true", help="Only generate the shared pull-push bleed-dilated --opaque-albedo-out PNG and exit (fast pre-pass for parallel batches)")
    p.add_argument("--export-image-format", default="AUTO", choices=["AUTO", "NONE"], help="glTF texture embedding mode: AUTO embeds PNGs for standalone preview; NONE keeps lightweight geometry-only GLBs for UE5 batch import")
    p.add_argument("--opaque-albedo-out", default="", help="Path to write companion bleed-dilated 100% opaque RGB PNG")
    p.add_argument("--stats-json", default="", help="Optional path to write verification metrics JSON")
    return p.parse_args(argv)


# ---------------------------------------------------------------------------
# Image Loading, Texture Auto-Discovery, & Pull-Push RGB Bleed Dilation
# ---------------------------------------------------------------------------

def load_image_rgba_float(path):
    """Load an image via Blender into a float32 (H, W, 4) array in bottom-to-top UV order (row 0 = v=0)."""
    img = bpy.data.images.load(path, check_existing=True)
    w, h = img.size[0], img.size[1]
    buf = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(buf)
    arr = buf.reshape((h, w, 4))
    return arr, img


def save_rgb_float_png(rgb_float, out_path, colorspace="sRGB"):
    """Save a bottom-to-top float32 (H, W, 3) array as a 24-bit opaque PNG via Blender."""
    h, w, _ = rgb_float.shape
    rgba = np.ones((h, w, 4), dtype=np.float32)
    rgba[:, :, :3] = np.clip(rgb_float, 0.0, 1.0)
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    img = bpy.data.images.new(name=os.path.basename(out_path), width=w, height=h, alpha=False)
    img.colorspace_settings.name = colorspace
    img.pixels.foreach_set(rgba.ravel())
    img.filepath_raw = out_path
    img.file_format = "PNG"
    # Force RGB (no alpha channel) so UE5 & glTF treat it strictly as 100% opaque
    scene = bpy.context.scene
    prev_mode = scene.render.image_settings.color_mode
    prev_fmt = scene.render.image_settings.file_format
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    img.save_render(out_path, scene=scene) if False else img.save()
    scene.render.image_settings.color_mode = prev_mode
    scene.render.image_settings.file_format = prev_fmt
    # Reload cleanly from disk so packing/glTF export sees the clean file
    reloaded = bpy.data.images.load(out_path, check_existing=False)
    reloaded.colorspace_settings.name = colorspace
    return reloaded


def extract_opacity_channel(arr_rgba, channel_mode, filepath=""):
    """Extract float32 (H, W) opacity mask in [0, 1]."""
    if channel_mode == "alpha":
        return arr_rgba[:, :, 3].copy()
    if channel_mode == "r":
        return arr_rgba[:, :, 0].copy()
    if channel_mode == "g":
        return arr_rgba[:, :, 1].copy()
    if channel_mode == "b":
        return arr_rgba[:, :, 2].copy()
    if channel_mode == "luma":
        return (0.299 * arr_rgba[:, :, 0] + 0.587 * arr_rgba[:, :, 1] + 0.114 * arr_rgba[:, :, 2]).astype(np.float32)

    # Auto-detect: check alpha channel first
    alpha = arr_rgba[:, :, 3]
    if float(alpha.min()) < 0.95 and float(alpha.max()) > 0.05:
        return alpha.copy()
    fname = os.path.basename(filepath).upper()
    if "_ORT" in fname or "_ORM" in fname or "_O." in fname or "OPACITY" in fname:
        return arr_rgba[:, :, 0].copy()
    return alpha.copy()


def erode_binary_mask(mask, iterations):
    """Pure-NumPy 4-connected inward erosion of a boolean 2D mask."""
    if iterations <= 0:
        return mask
    m = mask.copy()
    for _ in range(iterations):
        p = np.pad(m, 1, mode="constant", constant_values=False)
        m = p[1:-1, 1:-1] & p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:]
    return m


def pull_push_bleed_dilate_rgb(rgb, alpha, alpha_threshold=0.5, edge_bleed_iters=6):
    """
    Studio-grade Pull-Push Mipmap RGB Bleed Dilation (pure NumPy, zero external deps).
    Replaces all transparent pixels (and semi-transparent border fringe pixels) with
    seamless outward-bled foliage RGB so texture mipmaps NEVER produce dark/white halos.
    """
    h, w, _ = rgb.shape
    # Use core opaque interior (>= max(threshold, 0.75)) as clean seed so anti-aliased fringes
    # don't contaminate bled edges; fall back to >= threshold if very thin.
    core = alpha >= max(alpha_threshold, 0.78)
    valid = core if core.sum() > 0 else (alpha >= alpha_threshold)

    # Step 1: A few local 8-neighbor bleed passes right at the silhouette boundary
    # for crisp nearest-color continuation into the immediate 6-px halo.
    cur_rgb = rgb.copy()
    cur_val = valid.copy()
    for _ in range(edge_bleed_iters):
        need = ~cur_val
        if not np.any(need):
            break
        acc_c = np.zeros_like(cur_rgb)
        acc_w = np.zeros((h, w), dtype=np.float32)
        p_rgb = np.pad(cur_rgb, ((1, 1), (1, 1), (0, 0)), mode="edge")
        p_val = np.pad(cur_val.astype(np.float32), ((1, 1), (1, 1)), mode="constant", constant_values=0.0)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if dy == 0 and dx == 0:
                    continue
                wt = 1.0 if (dy == 0 or dx == 0) else 0.7071
                w_nb = p_val[1 + dy : h + 1 + dy, 1 + dx : w + 1 + dx] * wt
                acc_c += p_rgb[1 + dy : h + 1 + dy, 1 + dx : w + 1 + dx] * w_nb[:, :, None]
                acc_w += w_nb
        fill = need & (acc_w > 0.0)
        if not np.any(fill):
            break
        cur_rgb[fill] = acc_c[fill] / acc_w[fill, None]
        cur_val[fill] = True

    # Step 2: Pull-push pyramid to cleanly fill all remaining distant transparent regions
    # so even the lowest mipmap levels (8x8, 4x4) have pure foliage color.
    if not np.all(cur_val):
        pyr_c = [cur_rgb]
        pyr_w = [cur_val.astype(np.float32)]
        while pyr_c[-1].shape[0] > 1 or pyr_c[-1].shape[1] > 1:
            c = pyr_c[-1]
            wt = pyr_w[-1]
            ch, cw = c.shape[:2]
            if ch % 2 == 1:
                c = np.concatenate([c, c[-1:, :, :]], axis=0)
                wt = np.concatenate([wt, wt[-1:, :]], axis=0)
            if cw % 2 == 1:
                c = np.concatenate([c, c[:, -1:, :]], axis=1)
                wt = np.concatenate([wt, wt[:, -1:]], axis=1)
            cw_prod = c * wt[:, :, None]
            s_c = (
                cw_prod[0::2, 0::2]
                + cw_prod[0::2, 1::2]
                + cw_prod[1::2, 0::2]
                + cw_prod[1::2, 1::2]
            )
            s_w = wt[0::2, 0::2] + wt[0::2, 1::2] + wt[1::2, 0::2] + wt[1::2, 1::2]
            next_c = np.zeros_like(s_c)
            nz = s_w > 1e-6
            next_c[nz] = s_c[nz] / s_w[nz, None]
            next_w = (s_w > 1e-6).astype(np.float32)
            pyr_c.append(next_c)
            pyr_w.append(next_w)

        # Push back up
        for lvl in range(len(pyr_c) - 2, -1, -1):
            child_c = pyr_c[lvl]
            child_w = pyr_w[lvl]
            parent_c = pyr_c[lvl + 1]
            ch, cw = child_c.shape[:2]
            up = np.repeat(np.repeat(parent_c, 2, axis=0), 2, axis=1)[:ch, :cw]
            miss = child_w < 0.5
            child_c[miss] = up[miss]
            pyr_c[lvl] = child_c
            pyr_w[lvl] = np.ones_like(child_w)
        cur_rgb = pyr_c[0]

    # Restore exact original RGB inside strictly opaque core so interior texels are 100% bit-faithful
    cur_rgb[valid] = rgb[valid]
    return np.clip(cur_rgb, 0.0, 1.0)


def autodiscover_textures(input_path, obj):
    """Auto-discover BaseColor, Opacity, Normal, and ORT/Roughness textures from Blender material or sibling Textures/ dir."""
    found = {"basecolor": "", "opacity": "", "normal": "", "ort": ""}

    # 1. Inspect material image nodes first
    for mat in obj.data.materials:
        if not mat or mat.node_tree is None:
            continue
        for node in mat.node_tree.nodes:
            if node.type == "TEX_IMAGE" and node.image and node.image.filepath:
                p = bpy.path.abspath(node.image.filepath)
                if not os.path.isfile(p):
                    continue
                up = os.path.basename(p).upper()
                if "BILLBOARD" in up:
                    continue
                if "_B-O" in up or "BASECOLOR" in up or "_ALBEDO" in up:
                    found["basecolor"] = found["basecolor"] or p
                    if "_B-O" in up:
                        found["opacity"] = found["opacity"] or p
                elif "_B." in up:
                    found["basecolor"] = found["basecolor"] or p
                elif "_N." in up or "_NORMAL" in up:
                    found["normal"] = found["normal"] or p
                elif "_ORT" in up:
                    found["ort"] = found["ort"] or p
                    found["opacity"] = found["opacity"] or p

    # 2. Search sibling / parent Textures/ directory for Quixel Megascans layouts
    base_dir = os.path.dirname(os.path.abspath(input_path))
    cand_dirs = [
        os.path.join(base_dir, "Textures"),
        os.path.join(os.path.dirname(base_dir), "Textures"),
        base_dir,
    ]
    for d in cand_dirs:
        if not os.path.isdir(d):
            continue
        for fn in sorted(os.listdir(d)):
            if not fn.lower().endswith((".png", ".tga", ".jpg", ".jpeg", ".exr")):
                continue
            up = fn.upper()
            if "BILLBOARD" in up or "_OPAQUE_" in up:
                continue
            full = os.path.join(d, fn)
            if "_B-O." in up:
                found["basecolor"] = full
                found["opacity"] = full
            elif "_B." in up and not found["basecolor"]:
                found["basecolor"] = full
            elif "_N." in up and not found["normal"]:
                found["normal"] = full
            elif "_ORT." in up and not found["ort"]:
                found["ort"] = full
                if not found["opacity"]:
                    found["opacity"] = full
            elif ("_O." in up or "OPACITY" in up) and not found["opacity"]:
                found["opacity"] = full

    return found


# ---------------------------------------------------------------------------
# Pure-NumPy Rasterization, Marching Squares, Douglas-Peucker, Point-in-Poly
# ---------------------------------------------------------------------------

def rasterize_uv_triangles(uv_tris_px, width, height):
    """
    Rasterize a list of 2D triangles in local crop pixel coordinates onto a boolean mask (H, W).
    uv_tris_px: float32 array of shape (T, 3, 2) where pixel centers are at (x+0.5, y+0.5).
    Returns: footprint (bool HxW).
    """
    footprint = np.zeros((height, width), dtype=bool)
    for t in range(len(uv_tris_px)):
        p0 = uv_tris_px[t, 0]
        p1 = uv_tris_px[t, 1]
        p2 = uv_tris_px[t, 2]
        x0 = max(0, int(math.floor(min(p0[0], p1[0], p2[0]) - 0.5)))
        x1 = min(width - 1, int(math.ceil(max(p0[0], p1[0], p2[0]) + 0.5)))
        y0 = max(0, int(math.floor(min(p0[1], p1[1], p2[1]) - 0.5)))
        y1 = min(height - 1, int(math.ceil(max(p0[1], p1[1], p2[1]) + 0.5)))
        if x1 < x0 or y1 < y0:
            continue
        xs = np.arange(x0, x1 + 1, dtype=np.float32) + 0.5
        ys = np.arange(y0, y1 + 1, dtype=np.float32) + 0.5
        gx, gy = np.meshgrid(xs, ys)
        # Edge functions (winding invariant by allowing all >= -eps OR all <= +eps)
        e0 = (p1[0] - p0[0]) * (gy - p0[1]) - (p1[1] - p0[1]) * (gx - p0[0])
        e1 = (p2[0] - p1[0]) * (gy - p1[1]) - (p2[1] - p1[1]) * (gx - p1[0])
        e2 = (p0[0] - p2[0]) * (gy - p2[1]) - (p0[1] - p2[1]) * (gx - p2[0])
        eps = 1e-4
        inside = ((e0 >= -eps) & (e1 >= -eps) & (e2 >= -eps)) | (
            (e0 <= eps) & (e1 <= eps) & (e2 <= eps)
        )
        footprint[y0 : y1 + 1, x0 : x1 + 1] |= inside
    return footprint


# Verified CCW-around-inside Marching Squares segment table:
# Corners: c0=(x,y) bit0, c1=(x+1,y) bit1, c2=(x+1,y+1) bit2, c3=(x,y+1) bit3
# Edges:   0=bottom(c0-c1), 1=right(c1-c2), 2=top(c2-c3), 3=left(c3-c0)
_MS_TABLE = {
    0: (),
    1: ((0, 3),),
    2: ((1, 0),),
    3: ((1, 3),),
    4: ((2, 1),),
    6: ((2, 0),),
    7: ((2, 3),),
    8: ((3, 2),),
    9: ((0, 2),),
    11: ((1, 2),),
    12: ((3, 1),),
    13: ((0, 1),),
    14: ((3, 0),),
    15: (),
}


def extract_marching_squares_contours(field_2d, threshold=0.5):
    """
    Extract exact sub-pixel closed contour loops from a 2D float32 field.
    Returns list of loops; each loop is an ndarray (N, 2) in field index coordinates
    (where sample field_2d[iy, ix] sits at coordinate (ix, iy), corresponding to pixel center
    (ix + 0.5, iy + 0.5) in pixel-edge coordinates).
    Outer boundaries are CCW (positive signed area); holes are CW (negative signed area).
    """
    # Pad by 1 zero pixel on all sides so every contour is guaranteed closed
    padded = np.pad(field_2d.astype(np.float32), 1, mode="constant", constant_values=0.0)
    # Perturb exact threshold matches so every active edge crossing is strictly interior
    eq_mask = np.abs(padded - threshold) < 1e-5
    if np.any(eq_mask):
        padded[eq_mask] = threshold + 1e-5

    v0 = padded[:-1, :-1]
    v1 = padded[:-1, 1:]
    v2 = padded[1:, 1:]
    v3 = padded[1:, :-1]

    b0 = v0 >= threshold
    b1 = v1 >= threshold
    b2 = v2 >= threshold
    b3 = v3 >= threshold

    case_idx = (
        b0.astype(np.uint8)
        | (b1.astype(np.uint8) << 1)
        | (b2.astype(np.uint8) << 2)
        | (b3.astype(np.uint8) << 3)
    )

    active_ys, active_xs = np.nonzero((case_idx != 0) & (case_idx != 15))
    if len(active_xs) == 0:
        return []

    def edge_key_and_pt(ix, iy, edge_id):
        if edge_id == 0:  # bottom: (ix, iy) -> (ix+1, iy)
            a, b = float(padded[iy, ix]), float(padded[iy, ix + 1])
            t = (threshold - a) / (b - a)
            return (0, ix, iy), (ix + t - 1.0, float(iy) - 1.0)
        elif edge_id == 1:  # right: (ix+1, iy) -> (ix+1, iy+1)
            a, b = float(padded[iy, ix + 1]), float(padded[iy + 1, ix + 1])
            t = (threshold - a) / (b - a)
            return (1, ix + 1, iy), (float(ix + 1) - 1.0, iy + t - 1.0)
        elif edge_id == 2:  # top: (ix, iy+1) -> (ix+1, iy+1)
            a, b = float(padded[iy + 1, ix]), float(padded[iy + 1, ix + 1])
            t = (threshold - a) / (b - a)
            return (0, ix, iy + 1), (ix + t - 1.0, float(iy + 1) - 1.0)
        else:  # left: (ix, iy) -> (ix, iy+1)
            a, b = float(padded[iy, ix]), float(padded[iy + 1, ix])
            t = (threshold - a) / (b - a)
            return (1, ix, iy), (float(ix) - 1.0, iy + t - 1.0)

    next_map = {}
    pt_map = {}

    for iy, ix in zip(active_ys.tolist(), active_xs.tolist()):
        c = int(case_idx[iy, ix])
        if c == 5:
            center = 0.25 * (
                float(padded[iy, ix])
                + float(padded[iy, ix + 1])
                + float(padded[iy + 1, ix + 1])
                + float(padded[iy + 1, ix])
            )
            segs = ((0, 1), (2, 3)) if center >= threshold else ((0, 3), (2, 1))
        elif c == 10:
            center = 0.25 * (
                float(padded[iy, ix])
                + float(padded[iy, ix + 1])
                + float(padded[iy + 1, ix + 1])
                + float(padded[iy + 1, ix])
            )
            segs = ((1, 2), (3, 0)) if center >= threshold else ((1, 0), (3, 2))
        else:
            segs = _MS_TABLE[c]

        for e_start, e_end in segs:
            ks, ps = edge_key_and_pt(ix, iy, e_start)
            ke, pe = edge_key_and_pt(ix, iy, e_end)
            next_map[ks] = ke
            pt_map[ks] = ps
            if ke not in pt_map:
                pt_map[ke] = pe

    visited = set()
    loops = []
    for start_k in next_map:
        if start_k in visited:
            continue
        pts = []
        k = start_k
        while k not in visited:
            visited.add(k)
            pts.append(pt_map[k])
            k = next_map.get(k)
            if k is None:
                break
        if len(pts) >= 3:
            loops.append(np.asarray(pts, dtype=np.float64))
    return loops


def polygon_signed_area(pts):
    """Shoelace signed area: > 0 for CCW (outer), < 0 for CW (hole)."""
    x = pts[:, 0]
    y = pts[:, 1]
    return 0.5 * float(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))


def _dp_open(pts, eps_sq):
    """Iterative Douglas-Peucker on an open polyline (N, 2) using squared epsilon."""
    n = len(pts)
    if n <= 2:
        return pts
    keep = np.zeros(n, dtype=bool)
    keep[0] = True
    keep[-1] = True
    stack = [(0, n - 1)]
    while stack:
        i0, i1 = stack.pop()
        if i1 <= i0 + 1:
            continue
        p0 = pts[i0]
        p1 = pts[i1]
        vx = p1[0] - p0[0]
        vy = p1[1] - p0[1]
        len_sq = vx * vx + vy * vy
        seg = pts[i0 + 1 : i1]
        dx = seg[:, 0] - p0[0]
        dy = seg[:, 1] - p0[1]
        if len_sq < 1e-18:
            d2 = dx * dx + dy * dy
        else:
            t = np.clip((dx * vx + dy * vy) / len_sq, 0.0, 1.0)
            px = dx - t * vx
            py = dy - t * vy
            d2 = px * px + py * py
        rel_max = int(np.argmax(d2))
        if float(d2[rel_max]) > eps_sq:
            mid = i0 + 1 + rel_max
            keep[mid] = True
            stack.append((i0, mid))
            stack.append((mid, i1))
    return pts[keep]


def simplify_closed_loop_dp(pts, epsilon_px):
    """
    Closed-loop Douglas-Peucker simplification that preserves sharp tips (e.g. fern pinnae apices).
    Splits the loop at its two maximally separated extreme points so tips are anchored.
    """
    n = len(pts)
    if n <= 3 or epsilon_px <= 0.0:
        return pts
    centroid = pts.mean(axis=0)
    d_c = np.sum((pts - centroid) ** 2, axis=1)
    i0 = int(np.argmax(d_c))
    d_0 = np.sum((pts - pts[i0]) ** 2, axis=1)
    i1 = int(np.argmax(d_0))
    if i0 == i1:
        return pts

    # Reorder so i0 is index 0
    rolled = np.roll(pts, -i0, axis=0)
    j = (i1 - i0) % n
    chain1 = rolled[: j + 1]
    chain2 = np.vstack([rolled[j:], rolled[0:1]])

    eps_sq = epsilon_px * epsilon_px
    s1 = _dp_open(chain1, eps_sq)
    s2 = _dp_open(chain2, eps_sq)
    merged = np.vstack([s1[:-1], s2[:-1]])
    return merged


def simplify_closed_loop_vw(pts, max_area_px2):
    """
    Area-optimal Visvalingam-Whyatt closed-loop polygon simplification.
    Iteratively removes the vertex whose removal causes the smallest triangle-area change,
    stopping once every remaining vertex has effective area >= max_area_px2.
    For a given triangle budget, this preserves ~2x more serrated silhouette fidelity than
    pure Douglas-Peucker (keeps sharp leaflet tips while collapsing flat/shallow runs first!).
    """
    n = len(pts)
    if n <= 3 or max_area_px2 <= 0.0:
        return pts

    xs = pts[:, 0].tolist()
    ys = pts[:, 1].tolist()
    prev_i = [(i - 1) % n for i in range(n)]
    next_i = [(i + 1) % n for i in range(n)]
    alive = [True] * n
    version = [0] * n
    alive_count = n

    def tri_area(i):
        p = prev_i[i]
        nx = next_i[i]
        return 0.5 * abs((xs[i] - xs[p]) * (ys[nx] - ys[p]) - (xs[nx] - xs[p]) * (ys[i] - ys[p]))

    heap = []
    for i in range(n):
        heap.append((tri_area(i), i, 0))
    heapq.heapify(heap)

    while alive_count > 3 and heap:
        area, idx, ver = heapq.heappop(heap)
        if not alive[idx] or ver != version[idx]:
            continue
        if area >= max_area_px2:
            break
        alive[idx] = False
        alive_count -= 1
        p = prev_i[idx]
        nx = next_i[idx]
        next_i[p] = nx
        prev_i[nx] = p
        for nb in (p, nx):
            if alive[nb]:
                version[nb] += 1
                a_nb = max(area, tri_area(nb))
                heapq.heappush(heap, (a_nb, nb, version[nb]))

    # Reconstruct remaining loop in order
    start = next(i for i in range(n) if alive[i])
    out = []
    cur = start
    while True:
        out.append((xs[cur], ys[cur]))
        cur = next_i[cur]
        if cur == start or len(out) > n:
            break
    return np.asarray(out, dtype=np.float64)


def points_in_polygons_evenodd(query_pts, loops):
    """
    Vectorized ray-casting even-odd point-in-polygon test across all outer + hole loops.
    query_pts: (M, 2) float64
    loops: list of (K_i, 2) float64 closed polygons
    Returns: bool array (M,) True where strictly inside the opaque region (outer minus holes).
    """
    m = len(query_pts)
    if m == 0 or not loops:
        return np.zeros(m, dtype=bool)
    qx = query_pts[:, 0]
    qy = query_pts[:, 1]
    inside = np.zeros(m, dtype=bool)

    for loop in loops:
        x0 = loop[:, 0]
        y0 = loop[:, 1]
        x1 = np.roll(x0, -1)
        y1 = np.roll(y0, -1)
        # Process edges in chunks to keep memory compact and fast
        xmin, xmax = float(x0.min()), float(x0.max())
        ymin, ymax = float(y0.min()), float(y0.max())
        cand = np.nonzero((qx >= xmin) & (qx <= xmax) & (qy >= ymin) & (qy <= ymax))[0]
        if len(cand) == 0:
            continue
        cx = qx[cand]
        cy = qy[cand]
        parity = np.zeros(len(cand), dtype=bool)
        # Vectorize per-edge over candidate points (fast when K_i is a few hundred)
        for k in range(len(x0)):
            yk0 = y0[k]
            yk1 = y1[k]
            if yk0 == yk1:
                continue
            cond = (yk0 > cy) != (yk1 > cy)
            if not np.any(cond):
                continue
            xk_int = x0[k] + (cy[cond] - yk0) * (x1[k] - x0[k]) / (yk1 - yk0)
            cross = cx[cond] < xk_int
            if np.any(cross):
                idx_hit = np.nonzero(cond)[0][cross]
                parity[idx_hit] ^= True
        inside[cand] ^= parity
    return inside


# ---------------------------------------------------------------------------
# Fast 2D Uniform Grid for Barycentric Lookup on Original UV Mesh
# ---------------------------------------------------------------------------

class UVTriangleGrid:
    """Fast 2D uniform spatial hash over a card's original UV triangles for exact barycentric lookup."""

    def __init__(self, tri_uvs, grid_res=48):
        """tri_uvs: float64 (T, 3, 2)"""
        self.tri_uvs = tri_uvs
        self.n_tris = len(tri_uvs)
        self.umin = float(tri_uvs[:, :, 0].min()) - 1e-6
        self.vmin = float(tri_uvs[:, :, 1].min()) - 1e-6
        self.umax = float(tri_uvs[:, :, 0].max()) + 1e-6
        self.vmax = float(tri_uvs[:, :, 1].max()) + 1e-6
        self.du = max(self.umax - self.umin, 1e-6)
        self.dv = max(self.vmax - self.vmin, 1e-6)
        self.res = grid_res
        self.cells = defaultdict(list)

        # Precompute barycentric inverse matrices
        self.p0 = tri_uvs[:, 0, :]
        self.v0 = tri_uvs[:, 1, :] - tri_uvs[:, 0, :]
        self.v1 = tri_uvs[:, 2, :] - tri_uvs[:, 0, :]
        self.denom = self.v0[:, 0] * self.v1[:, 1] - self.v0[:, 1] * self.v1[:, 0]

        for ti in range(self.n_tris):
            if abs(self.denom[ti]) < 1e-14:
                continue
            t_umin = float(tri_uvs[ti, :, 0].min())
            t_umax = float(tri_uvs[ti, :, 0].max())
            t_vmin = float(tri_uvs[ti, :, 1].min())
            t_vmax = float(tri_uvs[ti, :, 1].max())
            gx0 = max(0, int(math.floor((t_umin - self.umin) / self.du * grid_res)))
            gx1 = min(grid_res - 1, int(math.floor((t_umax - self.umin) / self.du * grid_res)))
            gy0 = max(0, int(math.floor((t_vmin - self.vmin) / self.dv * grid_res)))
            gy1 = min(grid_res - 1, int(math.floor((t_vmax - self.vmin) / self.dv * grid_res)))
            for gy in range(gy0, gy1 + 1):
                for gx in range(gx0, gx1 + 1):
                    self.cells[(gx, gy)].append(ti)

    def _bary_single(self, ti, u, v):
        d = self.denom[ti]
        if abs(d) < 1e-14:
            return None
        ru = u - self.p0[ti, 0]
        rv = v - self.p0[ti, 1]
        w1 = (ru * self.v1[ti, 1] - rv * self.v1[ti, 0]) / d
        w2 = (self.v0[ti, 0] * rv - self.v0[ti, 1] * ru) / d
        w0 = 1.0 - w1 - w2
        return (w0, w1, w2)

    def find_triangle(self, u, v, tol=1e-4):
        """Return (tri_idx, (w0, w1, w2)) for point (u, v), with nearest-triangle fallback."""
        gx = min(self.res - 1, max(0, int(math.floor((u - self.umin) / self.du * self.res))))
        gy = min(self.res - 1, max(0, int(math.floor((v - self.vmin) / self.dv * self.res))))

        best_ti = -1
        best_bary = None
        best_err = 1e9

        # Search cell first, then 3x3 ring if needed
        for radius in (0, 1, 2):
            checked = set()
            for dy in range(-radius, radius + 1):
                for dx in range(-radius, radius + 1):
                    if radius > 0 and abs(dx) < radius and abs(dy) < radius:
                        continue
                    key = (gx + dx, gy + dy)
                    for ti in self.cells.get(key, ()):
                        if ti in checked:
                            continue
                        checked.add(ti)
                        b = self._bary_single(ti, u, v)
                        if b is None:
                            continue
                        w0, w1, w2 = b
                        min_w = min(w0, w1, w2)
                        if min_w >= -1e-6:
                            return ti, (w0, w1, w2)
                        err = -min_w
                        if err < best_err:
                            best_err = err
                            best_ti = ti
                            best_bary = b
            if best_ti >= 0 and best_err <= tol:
                # Clamp slight numerical overshoot cleanly onto the triangle
                w0, w1, w2 = best_bary
                w0 = max(0.0, w0)
                w1 = max(0.0, w1)
                w2 = max(0.0, w2)
                s = w0 + w1 + w2
                if s > 1e-12:
                    return best_ti, (w0 / s, w1 / s, w2 / s)

        # Fallback: nearest triangle across all tris in this card (only for rare boundary edge cases)
        if best_ti >= 0:
            w0, w1, w2 = best_bary
            w0, w1, w2 = max(0.0, w0), max(0.0, w1), max(0.0, w2)
            s = w0 + w1 + w2
            if s > 1e-12:
                return best_ti, (w0 / s, w1 / s, w2 / s)

        # Ultimate fallback: brute force nearest centroid
        centroids = self.tri_uvs.mean(axis=1)
        d2 = (centroids[:, 0] - u) ** 2 + (centroids[:, 1] - v) ** 2
        ti = int(np.argmin(d2))
        b = self._bary_single(ti, u, v)
        if b is None:
            return ti, (1.0 / 3.0, 1.0 / 3.0, 1.0 / 3.0)
        w0, w1, w2 = max(0.0, b[0]), max(0.0, b[1]), max(0.0, b[2])
        s = w0 + w1 + w2
        return ti, (w0 / s, w1 / s, w2 / s) if s > 1e-12 else (1.0 / 3.0, 1.0 / 3.0, 1.0 / 3.0)


# ---------------------------------------------------------------------------
# Mesh Decomposition & Per-Card Opaque Contouring
# ---------------------------------------------------------------------------

def extract_world_triangulated_mesh_data(obj):
    """
    Extract triangulated world-space geometry, smooth normals, UVs, and vertex colors from obj.
    Returns dict of per-triangle corner arrays of shape (T, 3, ...).
    """
    depsgraph = bpy.context.evaluated_depsgraph_get()
    eval_obj = obj.evaluated_get(depsgraph)
    me = eval_obj.to_mesh()

    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method="BEAUTY", ngon_method="BEAUTY")
    bm.to_mesh(me)
    bm.free()

    # Ensure normals are up to date (Blender 5.x computes corner_normals automatically)
    mat_w = obj.matrix_world.copy()
    mat_n = mat_w.to_3x3().inverted_safe().transposed()

    n_polys = len(me.polygons)
    uv_layer = me.uv_layers.active
    if uv_layer is None:
        raise RuntimeError(f"Object {obj.name} has no active UV layer!")

    col_attr = me.color_attributes.active_color or me.color_attributes.get("Color")

    pos = np.zeros((n_polys, 3, 3), dtype=np.float64)
    nrm = np.zeros((n_polys, 3, 3), dtype=np.float64)
    uvs = np.zeros((n_polys, 3, 2), dtype=np.float64)
    cols = np.ones((n_polys, 3, 4), dtype=np.float64)
    vert_ids = np.zeros((n_polys, 3), dtype=np.int32)
    mat_ids = np.zeros(n_polys, dtype=np.int32)

    corner_normals = me.corner_normals

    for pi, poly in enumerate(me.polygons):
        mat_ids[pi] = poly.material_index
        loops = poly.loop_indices
        for k in range(3):
            li = loops[k]
            vi = me.loops[li].vertex_index
            vert_ids[pi, k] = vi
            pw = mat_w @ me.vertices[vi].co
            nw = (mat_n @ corner_normals[li].vector).normalized()
            if nw.length < 1e-8:
                nw = (mat_n @ poly.normal).normalized()
            pos[pi, k] = (pw.x, pw.y, pw.z)
            nrm[pi, k] = (nw.x, nw.y, nw.z)
            uv = uv_layer.data[li].uv
            uvs[pi, k] = (uv.x, uv.y)
            if col_attr is not None:
                if col_attr.domain == "CORNER":
                    c = col_attr.data[li].color
                else:
                    c = col_attr.data[vi].color
                cols[pi, k] = (c[0], c[1], c[2], c[3])

    eval_obj.to_mesh_clear()
    return {
        "pos": pos,
        "nrm": nrm,
        "uv": uvs,
        "col": cols,
        "vert_ids": vert_ids,
        "mat_ids": mat_ids,
    }


def split_uv_connected_islands(vert_ids, uvs, mat_ids):
    """
    Group triangles into connected islands where adjacent triangles share an edge in BOTH
    3D topology AND UV space (within 1e-5) and share the same material index.
    """
    n_tris = len(vert_ids)
    parent = list(range(n_tris))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb

    def corner_key(ti, k):
        u = int(round(float(uvs[ti, k, 0]) * 1e5))
        v = int(round(float(uvs[ti, k, 1]) * 1e5))
        return (int(vert_ids[ti, k]), u, v)

    edge_owner = {}
    for ti in range(n_tris):
        mi = int(mat_ids[ti])
        ck = (corner_key(ti, 0), corner_key(ti, 1), corner_key(ti, 2))
        for a, b in ((0, 1), (1, 2), (2, 0)):
            ka, kb = ck[a], ck[b]
            ek = (mi, ka, kb) if ka <= kb else (mi, kb, ka)
            prev = edge_owner.get(ek)
            if prev is None:
                edge_owner[ek] = ti
            else:
                union(prev, ti)

    islands = defaultdict(list)
    for ti in range(n_tris):
        islands[find(ti)].append(ti)
    return list(islands.values())


def compute_mesh_opacity_metrics(pos, uv, opacity_map, alpha_threshold=0.5, subdiv=5):
    """
    Measure exact 3D surface area, opaque 3D area, and transparent 3D area (wasted overdraw)
    using an exact subdiv^2 (default 25-point) uniform equal-area sub-triangle barycentric lattice
    on every triangle (unbiased even on long narrow grass blades and large CDT triangles).
    """
    h, w = opacity_map.shape
    v01 = pos[:, 1, :] - pos[:, 0, :]
    v02 = pos[:, 2, :] - pos[:, 0, :]
    areas = 0.5 * np.linalg.norm(np.cross(v01, v02), axis=1)

    # Exact equal-area subdiv^2 sub-triangle centroids inside the reference triangle
    bary_pts = []
    inv_n = 1.0 / float(subdiv)
    for i in range(subdiv):
        for j in range(subdiv - i):
            # Upward sub-triangle centroid
            u_c = (i + 1.0 / 3.0) * inv_n
            v_c = (j + 1.0 / 3.0) * inv_n
            bary_pts.append((1.0 - u_c - v_c, u_c, v_c))
            # Downward sub-triangle centroid (when inside main triangle)
            if i + j + 1 < subdiv:
                u_d = (i + 2.0 / 3.0) * inv_n
                v_d = (j + 2.0 / 3.0) * inv_n
                bary_pts.append((1.0 - u_d - v_d, u_d, v_d))

    qwt = 1.0 / float(len(bary_pts))
    opaque_frac = np.zeros(len(pos), dtype=np.float64)
    for w0, w1, w2 in bary_pts:
        su = w0 * uv[:, 0, 0] + w1 * uv[:, 1, 0] + w2 * uv[:, 2, 0]
        sv = w0 * uv[:, 0, 1] + w1 * uv[:, 1, 1] + w2 * uv[:, 2, 1]
        px = np.clip((su * w).astype(np.int32), 0, w - 1)
        py = np.clip((sv * h).astype(np.int32), 0, h - 1)
        a_val = opacity_map[py, px]
        opaque_frac += qwt * (a_val >= alpha_threshold).astype(np.float64)

    total_area = float(areas.sum())
    opaque_area = float(np.dot(areas, opaque_frac))
    trans_area = max(0.0, total_area - opaque_area)
    zero_area_tris = int(np.sum(areas < 1e-10))
    return {
        "tri_count": int(len(pos)),
        "total_area_m2": total_area,
        "opaque_area_m2": opaque_area,
        "transparent_area_m2": trans_area,
        "transparent_frac": (trans_area / total_area) if total_area > 1e-12 else 0.0,
        "opaque_frac": (opaque_area / total_area) if total_area > 1e-12 else 0.0,
        "zero_area_tris": zero_area_tris,
    }


def decimate_solid_island(pos, nrm, uv, col, ratio):
    """Cleanly decimate an already-opaque 3D solid island (e.g. overly dense 700-tri tubular fern stem) while preserving UVs, normals, and COLOR_0."""
    if ratio >= 0.999 or len(pos) < 32:
        return pos, nrm, uv, col
    tmp_obj = build_blender_mesh_from_triangles("_tmp_solid_dec", pos, nrm, uv, col)
    mod = tmp_obj.modifiers.new(name="DecimateSolid", type="DECIMATE")
    mod.decimate_type = "COLLAPSE"
    mod.ratio = max(0.1, min(1.0, float(ratio)))
    mod.use_collapse_triangulate = True
    dec_data = extract_world_triangulated_mesh_data(tmp_obj)
    me = tmp_obj.data
    bpy.data.objects.remove(tmp_obj, do_unlink=True)
    bpy.data.meshes.remove(me, do_unlink=True)
    return dec_data["pos"], dec_data["nrm"], dec_data["uv"], dec_data["col"]


def convert_card_island(
    tri_indices,
    mesh_data,
    opacity_map,
    alpha_threshold=0.5,
    epsilon_px=1.25,
    vw_area_px2=18.0,
    erode_px=0,
    min_island_area_px=48.0,
    min_hole_area_px=120.0,
    interior_mode="bend_verts",
    bend_deg=1.0,
    min_steiner_dist_px=18.0,
    solid_decimate_ratio=1.0,
):
    """
    Convert a single UV-connected island:
    - If already >= 96% opaque OR a folded 3D solid (e.g. tubular fern stem), preserve original 3D tris.
    - Otherwise contour in 2D UV space, run CDT with original interior curvature edges, and
      barycentrically project back onto the exact 3D curved surface.
    Returns (out_pos, out_nrm, out_uv, out_col, mode_str).
    """
    H, W = opacity_map.shape
    idx = np.asarray(tri_indices, dtype=np.int32)
    pos = mesh_data["pos"][idx]
    nrm = mesh_data["nrm"][idx]
    uv = mesh_data["uv"][idx]
    col = mesh_data["col"][idx]

    # Signed vs absolute UV area (detects 3D tubular stems whose UVs wrap front & back)
    u0, v0 = uv[:, 0, 0], uv[:, 0, 1]
    u1, v1 = uv[:, 1, 0], uv[:, 1, 1]
    u2, v2 = uv[:, 2, 0], uv[:, 2, 1]
    signed_areas = 0.5 * ((u1 - u0) * (v2 - v0) - (u2 - u0) * (v1 - v0))
    sum_signed = float(signed_areas.sum())
    sum_abs = float(np.abs(signed_areas).sum())
    winding_consistency = abs(sum_signed) / max(sum_abs, 1e-12)

    # Local pixel bounding box with 2 px margin
    px_min = max(0, int(math.floor(float(uv[:, :, 0].min()) * W)) - 2)
    px_max = min(W - 1, int(math.ceil(float(uv[:, :, 0].max()) * W)) + 2)
    py_min = max(0, int(math.floor(float(uv[:, :, 1].min()) * H)) - 2)
    py_max = min(H - 1, int(math.ceil(float(uv[:, :, 1].max()) * H)) + 2)
    bw = px_max - px_min + 1
    bh = py_max - py_min + 1

    # Preserve already-opaque 3D solids (stems, branches, stalks, solid leaflets) verbatim!
    # Filter out any pre-existing degenerate zero-area triangles from the source mesh.
    def _filter_nondegenerate_3d(p_arr, n_arr, u_arr, c_arr):
        e01 = p_arr[:, 1, :] - p_arr[:, 0, :]
        e02 = p_arr[:, 2, :] - p_arr[:, 0, :]
        a3d = 0.5 * np.linalg.norm(np.cross(e01, e02), axis=1)
        ok = (a3d >= 1e-9) & np.all(np.isfinite(p_arr), axis=(1, 2))
        if not np.any(ok):
            return None, None, None, None
        return p_arr[ok], n_arr[ok], u_arr[ok], c_arr[ok]

    # Handle degenerate zero-UV-area solid pieces (e.g. 1-tri stem caps)
    if sum_abs < 1e-9 or bw < 2 or bh < 2:
        cu = int(np.clip(float(uv[:, :, 0].mean()) * W, 0, W - 1))
        cv = int(np.clip(float(uv[:, :, 1].mean()) * H, 0, H - 1))
        if opacity_map[cv, cu] >= alpha_threshold:
            fp, fn, fu, fc = _filter_nondegenerate_3d(pos, nrm, uv, col)
            if fp is not None:
                return fp, fn, fu, fc, "kept_solid_micro"
        return None, None, None, None, "dropped_transparent"

    # Rasterize card UV footprint onto local crop
    uv_local_px = np.empty_like(uv, dtype=np.float32)
    uv_local_px[:, :, 0] = uv[:, :, 0] * W - px_min
    uv_local_px[:, :, 1] = uv[:, :, 1] * H - py_min
    footprint = rasterize_uv_triangles(uv_local_px, bw, bh)
    alpha_crop = opacity_map[py_min : py_max + 1, px_min : px_max + 1]

    footprint_px = int(footprint.sum())
    if footprint_px == 0:
        cu = int(np.clip(float(uv[:, :, 0].mean()) * W, 0, W - 1))
        cv = int(np.clip(float(uv[:, :, 1].mean()) * H, 0, H - 1))
        if opacity_map[cv, cu] >= alpha_threshold:
            fp, fn, fu, fc = _filter_nondegenerate_3d(pos, nrm, uv, col)
            if fp is not None:
                return fp, fn, fu, fc, "kept_solid_thin"
        return None, None, None, None, "dropped_transparent"

    opaque_mask = footprint & (alpha_crop >= alpha_threshold)
    opaque_px = int(opaque_mask.sum())
    if opaque_px == 0:
        return None, None, None, None, "dropped_transparent"

    opaque_frac = opaque_px / float(footprint_px)

    if opaque_frac >= 0.99 or (winding_consistency < 0.35 and opaque_frac >= 0.45):
        fp, fn, fu, fc = _filter_nondegenerate_3d(pos, nrm, uv, col)
        if fp is not None:
            if solid_decimate_ratio < 0.999 and len(fp) >= 32:
                fp, fn, fu, fc = decimate_solid_island(fp, fn, fu, fc, solid_decimate_ratio)
                fp, fn, fu, fc = _filter_nondegenerate_3d(fp, fn, fu, fc)
            if fp is not None:
                return fp, fn, fu, fc, "kept_opaque_3d_solid"
        return None, None, None, None, "dropped_degenerate_solid"

    # --- Alpha-Masked Foliage Card: Exact Sub-Pixel Contouring + CDT ---
    if erode_px > 0:
        eroded = erode_binary_mask(opaque_mask, erode_px)
        # Apply binary mask cleanly while preserving smooth alpha where eroded is true
        masked_field = np.where(eroded, np.maximum(alpha_crop, alpha_threshold + 0.05), 0.0).astype(np.float32)
    else:
        masked_field = np.where(footprint, alpha_crop, 0.0).astype(np.float32)

    raw_loops = extract_marching_squares_contours(masked_field, threshold=alpha_threshold)
    if not raw_loops:
        return None, None, None, None, "dropped_empty_contour"

    kept_loops_uv = []
    for lp in raw_loops:
        ar = polygon_signed_area(lp)
        if ar > 0.0:
            # Outer CCW island
            if ar < min_island_area_px:
                continue
        else:
            # CW hole cutout
            if abs(ar) < min_hole_area_px:
                continue
        simp = simplify_closed_loop_dp(lp, epsilon_px=epsilon_px)
        if vw_area_px2 > 0.0 and len(simp) > 3:
            simp = simplify_closed_loop_vw(simp, max_area_px2=vw_area_px2)
        if len(simp) < 3 or abs(polygon_signed_area(simp)) < 4.0:
            continue
        # Convert Marching Squares sample coords (gx, gy) -> UV:
        # Sample field[gy, gx] sits at pixel center (px_min + gx + 0.5, py_min + gy + 0.5)
        uv_lp = np.empty_like(simp, dtype=np.float64)
        uv_lp[:, 0] = (px_min + simp[:, 0] + 0.5) / float(W)
        uv_lp[:, 1] = (py_min + simp[:, 1] + 0.5) / float(H)
        kept_loops_uv.append(uv_lp)

    if not kept_loops_uv:
        return None, None, None, None, "dropped_filtered_contour"

    # Build CDT inputs: contour loops + original interior mesh structure for 100% 3D curvature fidelity
    cdt_verts = []
    cdt_edges = []

    # 1. Add simplified contour loops (outer + holes)
    for uv_lp in kept_loops_uv:
        base_i = len(cdt_verts)
        k = len(uv_lp)
        for p in uv_lp:
            cdt_verts.append(Vector((float(p[0]), float(p[1]))))
        for j in range(k):
            cdt_edges.append((base_i + j, base_i + ((j + 1) % k)))

    # 2. Add original mesh interior edges (or interior vertices) inside/straddling the opaque contour
    # Deduplicate original card UV vertices
    orig_uv_map = {}
    orig_uv_list = []
    tri_orig_vidx = np.zeros((len(uv), 3), dtype=np.int32)
    for ti in range(len(uv)):
        for k in range(3):
            u_val = float(uv[ti, k, 0])
            v_val = float(uv[ti, k, 1])
            key = (int(round(u_val * 1e6)), int(round(v_val * 1e6)))
            oi = orig_uv_map.get(key)
            if oi is None:
                oi = len(orig_uv_list)
                orig_uv_map[key] = oi
                orig_uv_list.append((u_val, v_val))
            tri_orig_vidx[ti, k] = oi

    orig_uv_arr = np.asarray(orig_uv_list, dtype=np.float64)
    orig_in_poly = points_in_polygons_evenodd(orig_uv_arr, kept_loops_uv)

    if interior_mode == "all_edges":
        # Include every original mesh edge whose triangle overlaps the opaque silhouette
        # (highest density: splits every contour edge crossed by an original grid edge)
        edge_set = set()
        for ti in range(len(uv)):
            a, b, c = int(tri_orig_vidx[ti, 0]), int(tri_orig_vidx[ti, 1]), int(tri_orig_vidx[ti, 2])
            if not (orig_in_poly[a] or orig_in_poly[b] or orig_in_poly[c]):
                tu0 = max(0, int(math.floor(float(uv_local_px[ti, :, 0].min()))))
                tu1 = min(bw - 1, int(math.ceil(float(uv_local_px[ti, :, 0].max()))))
                tv0 = max(0, int(math.floor(float(uv_local_px[ti, :, 1].min()))))
                tv1 = min(bh - 1, int(math.ceil(float(uv_local_px[ti, :, 1].max()))))
                if tu1 < tu0 or tv1 < tv0 or not np.any(opaque_mask[tv0 : tv1 + 1, tu0 : tu1 + 1]):
                    continue
            for e0, e1 in ((a, b), (b, c), (c, a)):
                if e0 != e1:
                    edge_set.add((e0, e1) if e0 < e1 else (e1, e0))

        used_orig_to_cdt = {}
        for e0, e1 in edge_set:
            if e0 not in used_orig_to_cdt:
                used_orig_to_cdt[e0] = len(cdt_verts)
                cdt_verts.append(Vector(orig_uv_list[e0]))
            if e1 not in used_orig_to_cdt:
                used_orig_to_cdt[e1] = len(cdt_verts)
                cdt_verts.append(Vector(orig_uv_list[e1]))
            cdt_edges.append((used_orig_to_cdt[e0], used_orig_to_cdt[e1]))
    elif interior_mode == "bend_verts":
        # Optimal Nanite curvature preservation: add ONLY interior original vertices where
        # the 3D frond genuinely bends (face-normal spread >= bend_deg) AND that sit safely
        # away from contour vertices (>= min_steiner_dist_px) so zero sliver tris are created!
        e01 = pos[:, 1, :] - pos[:, 0, :]
        e02 = pos[:, 2, :] - pos[:, 0, :]
        fn = np.cross(e01, e02)
        fn_len = np.linalg.norm(fn, axis=1, keepdims=True)
        fn_unit = np.divide(fn, np.maximum(fn_len, 1e-12))

        vert_tris = defaultdict(list)
        for ti in range(len(uv)):
            for k in range(3):
                vert_tris[int(tri_orig_vidx[ti, k])].append(ti)

        contour_pts_px = np.vstack(kept_loops_uv) * np.array([W, H], dtype=np.float64)
        contour_clear_sq = 4.0 ** 2
        steiner_space_sq = float(min_steiner_dist_px) ** 2
        cos_thresh = math.cos(math.radians(max(0.1, float(bend_deg))))

        kept_steiner_px = []
        for oi in np.nonzero(orig_in_poly)[0].tolist():
            tlist = vert_tris.get(oi)
            if not tlist or len(tlist) < 2:
                continue
            fns = fn_unit[tlist]
            avg_fn = fns.mean(axis=0)
            al = float(np.linalg.norm(avg_fn))
            if al < 1e-8:
                continue
            avg_fn /= al
            min_dot = float(np.min(fns @ avg_fn))
            if min_dot > cos_thresh:
                # Locally flat interior region — skip redundant Steiner vertex!
                continue
            px_pt = np.array([orig_uv_arr[oi, 0] * W, orig_uv_arr[oi, 1] * H], dtype=np.float64)
            # Keep slight clearance (4 px) from silhouette boundary to avoid border slivers,
            # while still supporting narrow curved frond midribs/arches!
            d2_c = np.sum((contour_pts_px - px_pt) ** 2, axis=1)
            if float(d2_c.min()) < contour_clear_sq:
                continue
            # Enforce minimum spacing between adjacent Steiner points to keep interior lean
            if kept_steiner_px:
                d2_s = min((px_pt[0] - sx) ** 2 + (px_pt[1] - sy) ** 2 for sx, sy in kept_steiner_px)
                if d2_s < steiner_space_sq:
                    continue
            kept_steiner_px.append((float(px_pt[0]), float(px_pt[1])))
            cdt_verts.append(Vector(orig_uv_list[oi]))
    # else interior_mode == "none": pure silhouette CDT only

    # 3. Run Blender C++ Constrained Delaunay Triangulation (intersects all edges cleanly!)
    out_v, _out_e, out_f, _ov, _oe, _of = delaunay_2d_cdt(
        cdt_verts, cdt_edges, [], 0, 1e-6, False
    )
    if not out_f:
        return None, None, None, None, "dropped_empty_cdt"

    v_arr = np.array([(v.x, v.y) for v in out_v], dtype=np.float64)
    tris_idx = np.array([f for f in out_f if len(f) == 3], dtype=np.int32)
    if len(tris_idx) == 0:
        return None, None, None, None, "dropped_no_tris"

    # Reject zero/sliver UV-area triangles
    p0 = v_arr[tris_idx[:, 0]]
    p1 = v_arr[tris_idx[:, 1]]
    p2 = v_arr[tris_idx[:, 2]]
    uv_area2 = np.abs((p1[:, 0] - p0[:, 0]) * (p2[:, 1] - p0[:, 1]) - (p2[:, 0] - p0[:, 0]) * (p1[:, 1] - p0[:, 1]))
    valid_tri = uv_area2 > 1e-12
    tris_idx = tris_idx[valid_tri]
    if len(tris_idx) == 0:
        return None, None, None, None, "dropped_degenerate"

    # 4. Keep ONLY triangles strictly inside our simplified opaque polygons (outer minus holes)
    centroids = (v_arr[tris_idx[:, 0]] + v_arr[tris_idx[:, 1]] + v_arr[tris_idx[:, 2]]) / 3.0
    tri_inside = points_in_polygons_evenodd(centroids, kept_loops_uv)
    kept_tris = tris_idx[tri_inside]
    kept_centroids = centroids[tri_inside]
    if len(kept_tris) == 0:
        return None, None, None, None, "dropped_none_inside"

    # 5. Project every unique kept CDT vertex ONCE onto the EXACT 3D curved surface!
    # Computing each CDT vertex deterministically guarantees 100% watertight shared edges (zero cracks!).
    grid = UVTriangleGrid(uv, grid_res=max(16, min(64, int(math.sqrt(len(uv)) * 2))))

    used_vids = np.unique(kept_tris)
    v_pos3 = np.zeros((len(v_arr), 3), dtype=np.float64)
    v_nrm3 = np.zeros((len(v_arr), 3), dtype=np.float64)
    v_col4 = np.ones((len(v_arr), 4), dtype=np.float64)

    for vid in used_vids.tolist():
        uu = float(v_arr[vid, 0])
        vv = float(v_arr[vid, 1])
        use_ti, (w0, w1, w2) = grid.find_triangle(uu, vv)
        v_pos3[vid] = w0 * pos[use_ti, 0] + w1 * pos[use_ti, 1] + w2 * pos[use_ti, 2]
        nn = w0 * nrm[use_ti, 0] + w1 * nrm[use_ti, 1] + w2 * nrm[use_ti, 2]
        nl = float(np.linalg.norm(nn))
        v_nrm3[vid] = (nn / nl) if nl > 1e-10 else nrm[use_ti, 0]
        v_col4[vid] = w0 * col[use_ti, 0] + w1 * col[use_ti, 1] + w2 * col[use_ti, 2]

    out_pos = v_pos3[kept_tris]
    out_nrm = v_nrm3[kept_tris]
    out_uv = v_arr[kept_tris]
    out_col = v_col4[kept_tris]

    # Filter degenerate 3D triangles & enforce exact original front-face winding (vectorized)
    e01 = out_pos[:, 1, :] - out_pos[:, 0, :]
    e02 = out_pos[:, 2, :] - out_pos[:, 0, :]
    face_n = np.cross(e01, e02)
    area3d = 0.5 * np.linalg.norm(face_n, axis=1)
    keep_mask = (area3d >= 1e-9) & np.all(np.isfinite(out_pos), axis=(1, 2))
    if not np.any(keep_mask):
        return None, None, None, None, "dropped_zero_3d_area"

    out_pos = out_pos[keep_mask]
    out_nrm = out_nrm[keep_mask]
    out_uv = out_uv[keep_mask]
    out_col = out_col[keep_mask]
    face_n = face_n[keep_mask]

    avg_n = out_nrm[:, 0, :] + out_nrm[:, 1, :] + out_nrm[:, 2, :]
    flip = np.einsum("ij,ij->i", face_n, avg_n) < 0.0
    if np.any(flip):
        out_pos[flip] = out_pos[flip][:, [0, 2, 1], :]
        out_nrm[flip] = out_nrm[flip][:, [0, 2, 1], :]
        out_uv[flip] = out_uv[flip][:, [0, 2, 1], :]
        out_col[flip] = out_col[flip][:, [0, 2, 1], :]

    return out_pos, out_nrm, out_uv, out_col, "contoured_opaque_card"


def build_blender_mesh_from_triangles(name, pos, nrm, uv, col):
    """
    Build a clean, watertight, Blender-validated mesh object from per-triangle corner arrays (T, 3, ...),
    deduplicating exact shared vertices & duplicate faces, and attaching UVMap, Color (COLOR_0),
    and smooth custom normals.
    """
    n_tris = len(pos)
    vert_map = {}
    verts = []
    faces = []
    seen_faces = set()
    kept_tris = []

    # Exact float32 vertex deduplication (deterministic per-CDT-vertex positions match bit-for-bit!)
    for ti in range(n_tris):
        f_idx = []
        for k in range(3):
            p = pos[ti, k]
            key = (round(float(p[0]), 6), round(float(p[1]), 6), round(float(p[2]), 6))
            vi = vert_map.get(key)
            if vi is None:
                vi = len(verts)
                vert_map[key] = vi
                verts.append((float(p[0]), float(p[1]), float(p[2])))
            f_idx.append(vi)
        if f_idx[0] == f_idx[1] or f_idx[1] == f_idx[2] or f_idx[2] == f_idx[0]:
            continue
        f_key = tuple(sorted(f_idx))
        if f_key in seen_faces:
            continue
        seen_faces.add(f_key)
        faces.append(tuple(f_idx))
        kept_tris.append(ti)

    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update(calc_edges=True)

    # Create UVMap
    uv_layer = me.uv_layers.new(name="UVMap")
    me.uv_layers.active = uv_layer
    uv_flat = np.empty(len(faces) * 3 * 2, dtype=np.float32)

    # Create Color (COLOR_0) attribute
    col_attr = me.color_attributes.new(name="Color", type="BYTE_COLOR", domain="CORNER")
    me.color_attributes.active_color = col_attr
    col_flat = np.empty(len(faces) * 3 * 4, dtype=np.float32)

    # Smooth normals per loop
    loop_normals = []

    for fi, ti in enumerate(kept_tris):
        base_uv = fi * 6
        base_col = fi * 12
        for k in range(3):
            uv_flat[base_uv + k * 2] = float(uv[ti, k, 0])
            uv_flat[base_uv + k * 2 + 1] = float(uv[ti, k, 1])
            c = col[ti, k]
            col_flat[base_col + k * 4 : base_col + (k + 1) * 4] = np.clip(c, 0.0, 1.0)
            nn = nrm[ti, k]
            v = Vector((float(nn[0]), float(nn[1]), float(nn[2])))
            loop_normals.append(v.normalized() if v.length > 1e-8 else Vector((0.0, 0.0, 1.0)))

    uv_layer.data.foreach_set("uv", uv_flat)
    col_attr.data.foreach_set("color", col_flat)

    # Smooth shading + exact preserved custom split normals
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    try:
        me.normals_split_custom_set(loop_normals)
    except Exception as exc:
        print(f"[WARN] Could not apply custom split normals: {exc}")

    me.validate(verbose=False)
    obj = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(obj)
    return obj


def build_opaque_foliage_material(mat_name, opaque_albedo_img, normal_path="", ort_path=""):
    """
    Create a 100% OPAQUE (alphaMode=OPAQUE, zero alpha socket) PBR foliage material.
    Uses ORT.G for Roughness with Metallic=0.0 so glTF & UE5 never misread Translucency as Metallic.
    """
    mat = bpy.data.materials.new(name=mat_name)
    if not mat.node_tree:
        mat.use_nodes = True
    mat.blend_method = "OPAQUE"
    mat.use_backface_culling = False
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (500, 0)

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (180, 0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Alpha"].default_value = 1.0
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.35
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    # BaseColor: 100% opaque bleed-dilated RGB (NO Alpha link!)
    tex_b = nt.nodes.new("ShaderNodeTexImage")
    tex_b.location = (-320, 220)
    tex_b.image = opaque_albedo_img
    nt.links.new(tex_b.outputs["Color"], bsdf.inputs["Base Color"])

    # Normal map
    if normal_path and os.path.isfile(normal_path):
        img_n = bpy.data.images.load(normal_path, check_existing=True)
        img_n.colorspace_settings.name = "Non-Color"
        tex_n = nt.nodes.new("ShaderNodeTexImage")
        tex_n.location = (-380, -260)
        tex_n.image = img_n
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.location = (-80, -260)
        nmap.inputs["Strength"].default_value = 1.0
        nt.links.new(tex_n.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    # Roughness from ORT.G (pure Roughness, Metallic stays 0.0)
    if ort_path and os.path.isfile(ort_path):
        img_ort = bpy.data.images.load(ort_path, check_existing=True)
        img_ort.colorspace_settings.name = "Non-Color"
        tex_ort = nt.nodes.new("ShaderNodeTexImage")
        tex_ort.location = (-380, -20)
        tex_ort.image = img_ort
        sep = nt.nodes.new("ShaderNodeSeparateColor")
        sep.location = (-80, -20)
        nt.links.new(tex_ort.outputs["Color"], sep.inputs["Color"])
        nt.links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])
    else:
        bsdf.inputs["Roughness"].default_value = 0.55

    return mat


# ---------------------------------------------------------------------------
# Import / Export & Main Pipeline
# ---------------------------------------------------------------------------

def import_input_file(filepath):
    ext = os.path.splitext(filepath)[1].lower()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if ext in (".gltf", ".glb"):
        bpy.ops.import_scene.gltf(filepath=filepath)
    elif ext == ".fbx":
        bpy.ops.import_scene.fbx(filepath=filepath)
    elif ext in (".usd", ".usda", ".usdc", ".usdz"):
        bpy.ops.wm.usd_import(filepath=filepath)
    elif ext == ".blend":
        bpy.ops.wm.open_mainfile(filepath=filepath)
    else:
        raise ValueError(f"Unsupported input format: {ext}")


def main():
    t0 = time.perf_counter()
    args = parse_args()

    print(f"[INFO] Loading input asset: {args.input}")
    import_input_file(args.input)

    # Select target mesh object(s)
    mesh_objs = [o for o in bpy.data.objects if o.type == "MESH"]
    if args.mesh_name:
        exact = [o for o in mesh_objs if o.name == args.mesh_name]
        targets = exact if exact else [o for o in mesh_objs if args.mesh_name in o.name]
    else:
        targets = [o for o in mesh_objs if "_LOD" not in o.name and "Billboard" not in o.name]

    if not targets:
        raise RuntimeError(
            f"No mesh objects matched --mesh-name='{args.mesh_name}'. Available: {[o.name for o in mesh_objs[:20]]}"
        )

    print(f"[INFO] Target mesh(es) ({len(targets)}): {[o.name for o in targets]}")

    # Discover textures from the first target
    auto_tex = autodiscover_textures(args.input, targets[0])
    opacity_path = args.opacity_tex or auto_tex["opacity"]
    basecolor_path = args.basecolor_tex or auto_tex["basecolor"]
    normal_path = args.normal_tex or auto_tex["normal"]
    ort_path = args.ort_tex or auto_tex["ort"]

    if not opacity_path or not os.path.isfile(opacity_path):
        raise RuntimeError(f"Opacity texture not found! Auto-discovered: {auto_tex}")
    if not basecolor_path or not os.path.isfile(basecolor_path):
        basecolor_path = opacity_path

    print(f"[INFO] Opacity texture   : {opacity_path}")
    print(f"[INFO] BaseColor texture : {basecolor_path}")
    print(f"[INFO] Normal texture    : {normal_path}")
    print(f"[INFO] ORT/Rough texture : {ort_path}")

    t_tex = time.perf_counter()
    op_rgba, _ = load_image_rgba_float(opacity_path)
    opacity_map = extract_opacity_channel(op_rgba, args.opacity_channel, opacity_path)
    tex_h, tex_w = opacity_map.shape
    print(
        f"[INFO] Loaded opacity mask {tex_w}x{tex_h} in {time.perf_counter()-t_tex:.2f}s "
        f"(atlas opaque frac={float((opacity_map >= args.alpha_threshold).mean())*100:.2f}%)"
    )

    # Generate or reuse pull-push bleed-dilated 100% opaque companion BaseColor PNG
    t_dil = time.perf_counter()
    opaque_albedo_path = args.opaque_albedo_out
    if not opaque_albedo_path:
        stem = os.path.splitext(args.output_glb)[0]
        opaque_albedo_path = f"{stem}_Opaque_B.png"

    if args.reuse_opaque_albedo and os.path.isfile(opaque_albedo_path):
        opaque_albedo_img = bpy.data.images.load(opaque_albedo_path, check_existing=True)
        opaque_albedo_img.colorspace_settings.name = "sRGB"
        print(f"[INFO] Reused existing opaque BaseColor: {opaque_albedo_path}")
    else:
        if os.path.abspath(basecolor_path) == os.path.abspath(opacity_path):
            bc_rgb = op_rgba[:, :, :3]
        else:
            bc_rgba, _ = load_image_rgba_float(basecolor_path)
            bc_rgb = bc_rgba[:, :, :3]
            if bc_rgb.shape[:2] != opacity_map.shape:
                raise RuntimeError(f"BaseColor shape {bc_rgb.shape[:2]} != Opacity shape {opacity_map.shape}")

        dilated_rgb = pull_push_bleed_dilate_rgb(bc_rgb, opacity_map, alpha_threshold=args.alpha_threshold)
        opaque_albedo_img = save_rgb_float_png(dilated_rgb, opaque_albedo_path, colorspace="sRGB")
        print(f"[INFO] Saved pull-push bleed-dilated 100% opaque BaseColor: {opaque_albedo_path} ({time.perf_counter()-t_dil:.2f}s)")

    if args.only_dilate_albedo:
        print(f"[INFO] --only-dilate-albedo complete in {time.perf_counter()-t0:.2f}s")
        return

    interior_mode = "bend_verts" if args.no_interior_edges else args.interior_mode

    opaque_mat = build_opaque_foliage_material(
        mat_name="M_OpaqueNanite_Foliage",
        opaque_albedo_img=opaque_albedo_img,
        normal_path=normal_path,
        ort_path=ort_path,
    )

    converted_objs = []
    all_stats = []

    for obj in targets:
        t_obj = time.perf_counter()
        mesh_data = extract_world_triangulated_mesh_data(obj)
        orig_metrics = compute_mesh_opacity_metrics(
            mesh_data["pos"], mesh_data["uv"], opacity_map, alpha_threshold=args.alpha_threshold
        )

        islands = split_uv_connected_islands(mesh_data["vert_ids"], mesh_data["uv"], mesh_data["mat_ids"])
        print(
            f"[INFO] Converting {obj.name}: {orig_metrics['tri_count']} orig tris, "
            f"{len(islands)} UV islands, orig wasted transparent area = {orig_metrics['transparent_frac']*100:.2f}%"
        )

        out_pos_list, out_nrm_list, out_uv_list, out_col_list = [], [], [], []
        mode_counts = defaultdict(int)
        for isl in islands:
            p, n, u, c, mode = convert_card_island(
                isl,
                mesh_data,
                opacity_map,
                alpha_threshold=args.alpha_threshold,
                epsilon_px=args.epsilon_px,
                vw_area_px2=args.vw_area_px2,
                erode_px=args.erode_px,
                min_island_area_px=args.min_island_area_px,
                min_hole_area_px=args.min_hole_area_px,
                interior_mode=interior_mode,
                bend_deg=args.bend_deg,
                min_steiner_dist_px=args.min_steiner_dist_px,
                solid_decimate_ratio=args.solid_decimate_ratio,
            )
            mode_counts[mode] += 1
            if p is not None and len(p) > 0:
                out_pos_list.append(p)
                out_nrm_list.append(n)
                out_uv_list.append(u)
                out_col_list.append(c)

        if not out_pos_list:
            raise RuntimeError(f"Conversion produced 0 triangles for {obj.name}!")

        conv_pos = np.concatenate(out_pos_list, axis=0)
        conv_nrm = np.concatenate(out_nrm_list, axis=0)
        conv_uv = np.concatenate(out_uv_list, axis=0)
        conv_col = np.concatenate(out_col_list, axis=0)

        conv_name = f"{obj.name}_OpaqueNanite"
        conv_obj = build_blender_mesh_from_triangles(conv_name, conv_pos, conv_nrm, conv_uv, conv_col)

        # Optional 3D Quadric-Error-Metric (QEM) Decimation:
        # Collapses flat interior splits & collinear micro-segments in 3D space first while
        # preserving 100% of curved 3D frond arches, midrib V-folds, sharp silhouettes, UVs & COLOR_0!
        pre_qem_tris = len(conv_obj.data.polygons)
        if args.target_tri_multiplier > 0.0:
            target_tris = max(64, int(round(orig_metrics["tri_count"] * args.target_tri_multiplier)))
            if pre_qem_tris > target_tris:
                ratio = max(0.05, min(1.0, target_tris / float(pre_qem_tris)))
                print(
                    f"[INFO] Running 3D QEM Decimate on {conv_name}: {pre_qem_tris:,} -> ~{target_tris:,} tris "
                    f"(ratio={ratio:.3f}, {args.target_tri_multiplier:.2f}x orig)"
                )
                # Clear custom split normals before collapse so Blender recomputes clean smooth normals
                try:
                    conv_obj.data.normals_split_custom_clear()
                except Exception:
                    pass
                mod = conv_obj.modifiers.new(name="QEM_Decimate", type="DECIMATE")
                mod.decimate_type = "COLLAPSE"
                mod.ratio = ratio
                mod.use_collapse_triangulate = True
                mod.delimit = {"UV"}

                # Transfer EXACT original Quixel custom foliage normals onto the QEM-decimated mesh
                # so shading on curved fronds matches the original mesh 1:1 (eliminates decimation faceting!)
                dt = conv_obj.modifiers.new(name="TransferOrigNormals", type="DATA_TRANSFER")
                dt.object = obj
                dt.use_loop_data = True
                dt.data_types_loops = {"CUSTOM_NORMAL"}
                dt.loop_mapping = "POLYINTERP_NEAREST"

                qem_data = extract_world_triangulated_mesh_data(conv_obj)

                # Filter any zero-area tris created during collapse & rebuild clean validated mesh
                qp, qn, qu, qc = qem_data["pos"], qem_data["nrm"], qem_data["uv"], qem_data["col"]
                qe01 = qp[:, 1, :] - qp[:, 0, :]
                qe02 = qp[:, 2, :] - qp[:, 0, :]
                qfn = np.cross(qe01, qe02)
                qa3d = 0.5 * np.linalg.norm(qfn, axis=1)
                qok = (qa3d >= 1e-9) & np.all(np.isfinite(qp), axis=(1, 2))
                qp, qn, qu, qc, qfn = qp[qok], qn[qok], qu[qok], qc[qok], qfn[qok]

                # Ensure every corner normal aligns with its face normal (0 flipped normals!)
                qavg_n = qn[:, 0, :] + qn[:, 1, :] + qn[:, 2, :]
                qflip = np.einsum("ij,ij->i", qfn, qavg_n) < 0.0
                if np.any(qflip):
                    fn_unit = qfn[qflip] / np.maximum(np.linalg.norm(qfn[qflip], axis=1, keepdims=True), 1e-12)
                    qn[qflip] = fn_unit[:, None, :]

                old_me = conv_obj.data
                bpy.data.objects.remove(conv_obj, do_unlink=True)
                bpy.data.meshes.remove(old_me, do_unlink=True)

                conv_pos, conv_nrm, conv_uv, conv_col = qp, qn, qu, qc
                conv_obj = build_blender_mesh_from_triangles(conv_name, conv_pos, conv_nrm, conv_uv, conv_col)

        conv_obj.data.materials.append(opaque_mat)
        converted_objs.append(conv_obj)

        conv_metrics = compute_mesh_opacity_metrics(
            conv_pos, conv_uv, opacity_map, alpha_threshold=args.alpha_threshold
        )

        # Verify finite values, non-degenerate tris, and normal alignment
        n_nan = int(np.sum(~np.isfinite(conv_pos)) + np.sum(~np.isfinite(conv_nrm)) + np.sum(~np.isfinite(conv_uv)))
        e01 = conv_pos[:, 1, :] - conv_pos[:, 0, :]
        e02 = conv_pos[:, 2, :] - conv_pos[:, 0, :]
        fn = np.cross(e01, e02)
        avg_n = conv_nrm[:, 0, :] + conv_nrm[:, 1, :] + conv_nrm[:, 2, :]
        n_flipped = int(np.sum(np.einsum("ij,ij->i", fn, avg_n) < 0.0))

        area_retention = (
            conv_metrics["opaque_area_m2"] / orig_metrics["opaque_area_m2"]
            if orig_metrics["opaque_area_m2"] > 1e-12
            else 1.0
        )
        trans_elim = (
            1.0 - (conv_metrics["transparent_area_m2"] / orig_metrics["transparent_area_m2"])
            if orig_metrics["transparent_area_m2"] > 1e-12
            else 1.0
        )

        elapsed_obj = time.perf_counter() - t_obj
        st = {
            "object_name": obj.name,
            "converted_name": conv_name,
            "epsilon_px": args.epsilon_px,
            "vw_area_px2": args.vw_area_px2,
            "interior_mode": interior_mode,
            "erode_px": args.erode_px,
            "alpha_threshold": args.alpha_threshold,
            "texture_resolution": [tex_w, tex_h],
            "uv_islands": len(islands),
            "island_modes": dict(mode_counts),
            "original": orig_metrics,
            "converted": {
                **conv_metrics,
                "vert_count": len(conv_obj.data.vertices),
                "nan_count": n_nan,
                "flipped_normals": n_flipped,
            },
            "opaque_area_retention_pct": round(area_retention * 100.0, 3),
            "residual_transparent_coverage_pct": round(conv_metrics["transparent_frac"] * 100.0, 3),
            "transparent_overdraw_eliminated_pct": round(trans_elim * 100.0, 3),
            "original_wasted_overdraw_pct": round(orig_metrics["transparent_frac"] * 100.0, 3),
            "tri_ratio": round(conv_metrics["tri_count"] / max(orig_metrics["tri_count"], 1), 3),
            "elapsed_sec": round(elapsed_obj, 3),
            "gates_passed": {
                "residual_transparent_le_2pct": conv_metrics["transparent_frac"] <= 0.02,
                "opaque_area_retention_ge_97pct": area_retention >= 0.97,
                "zero_nans": n_nan == 0,
                "zero_zero_area_tris": conv_metrics["zero_area_tris"] == 0,
                "zero_flipped_normals": n_flipped == 0,
            },
        }
        all_stats.append(st)

        print(f"\n=== CONVERSION REPORT: {obj.name} ===")
        print(f"  Original  : {orig_metrics['tri_count']:,} tris | total={orig_metrics['total_area_m2']:.4f} m^2 | opaque={orig_metrics['opaque_area_m2']:.4f} m^2 | wasted transparent={orig_metrics['transparent_frac']*100:.2f}%")
        print(f"  Converted : {conv_metrics['tri_count']:,} tris ({len(conv_obj.data.vertices):,} verts) | total={conv_metrics['total_area_m2']:.4f} m^2 | opaque={conv_metrics['opaque_area_m2']:.4f} m^2 | residual transparent={conv_metrics['transparent_frac']*100:.2f}%")
        print(f"  Retention : {area_retention*100:.2f}% opaque area retained | {trans_elim*100:.2f}% transparent overdraw eliminated")
        print(f"  Integrity : NaNs={n_nan}, zero_area_tris={conv_metrics['zero_area_tris']}, flipped_normals={n_flipped}")
        print(f"  Islands   : {dict(mode_counts)}")
        print(f"  Gates     : {st['gates_passed']}")
        print(f"  Time      : {elapsed_obj:.2f}s\n")

    # Export clean Nanite-ready OPAQUE .glb
    os.makedirs(os.path.dirname(os.path.abspath(args.output_glb)), exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    for co in converted_objs:
        co.select_set(True)
    bpy.context.view_layer.objects.active = converted_objs[0]

    bpy.ops.export_scene.gltf(
        filepath=args.output_glb,
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_yup=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_image_format=args.export_image_format,
        export_vertex_color="ACTIVE",
        export_vertex_color_name="Color",
    )
    print(f"[INFO] Exported Nanite-ready 100% OPAQUE GLB: {args.output_glb}")

    if args.output_blend:
        os.makedirs(os.path.dirname(os.path.abspath(args.output_blend)), exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=args.output_blend)
        print(f"[INFO] Saved inspection .blend: {args.output_blend}")

    summary = {
        "input": args.input,
        "output_glb": args.output_glb,
        "opaque_albedo_png": opaque_albedo_path,
        "total_elapsed_sec": round(time.perf_counter() - t0, 3),
        "meshes": all_stats,
    }
    if args.stats_json:
        os.makedirs(os.path.dirname(os.path.abspath(args.stats_json)), exist_ok=True)
        with open(args.stats_json, "w") as f:
            json.dump(summary, f, indent=2)
        print(f"[INFO] Wrote stats JSON: {args.stats_json}")


if __name__ == "__main__":
    main()
