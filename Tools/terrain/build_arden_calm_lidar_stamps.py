#!/usr/bin/env python3
"""Arden Calm-Biome Low-Relief Real-Lidar Stamp Builder (4 Calm Lowland Stamps -> 14 Total).

Extends Arden's real-Lidar `PSTAMP01` binary stamp library from 10 dramatic highland/valley/cliff
stamps to 14 total stamps (84.0 MiB base / 112.0 MiB mipped) by adding 4 dedicated low-relief
calm-biome USGS 3DEP z15 airborne Lidar stamps so 100% of Arden — including serene meadows,
braided river valleys, sandy coastal beaches, and glaciated woodland lowlands — uses the full
3-tier Real-Lidar + Erosion-Mask + 3D Object pipeline rather than falling back to plain noise:

  1. arden_calm_palouse_meadows     — Palouse Rolling Loess Hills, WA (~82 m relief)
  2. arden_calm_braided_floodplain  — Willamette Terraced Floodplain & Oxbows, OR (~18 m relief)
  3. arden_calm_coastal_beach_dunes — Oregon Dunes Beach Berms & Fore-Dunes, OR (~45 m relief)
  4. arden_calm_kettle_woodland     — Kettle Moraine Glaciated Drumlins & Kettles, WI (~75 m relief)

Key low-relief calibration:
  - Normalizes masks cleanly for gentle slopes (1°–18°) so 15–90 m terrain yields rich, readable
    R (moist swale/creek/oxbow flow), G (alluvial soil/sand/gravel deposition), and B (sunny dry
    ridge/dune/drumlin crest) masks.
  - Keeps channel A (rock strata) at 0.0 so calm meadows, beaches, and woodlands never receive
    cliff rock banding.
  - Reuses verified tile math, depression filling, MFD/D8 wavefront routing, plane detrending,
    C2 quintic radial feathering, and PSTAMP01 serialization from `build_arden_lidar_stamps.py`
    without modifying any of Arden's existing 10 highland/valley/cliff stamps.

Usage:
    # Step 1 (network only): download and cache USGS 3DEP z15 Terrarium tiles
    python3 Tools/terrain/build_arden_calm_lidar_stamps.py --fetch-only

    # Step 2 (100% offline): bake 4 calm .pstamp assets, update manifest, render 2400x1200 sheet
    python3 Tools/terrain/build_arden_calm_lidar_stamps.py --process-only

    # Or run both in one shot:
    python3 Tools/terrain/build_arden_calm_lidar_stamps.py
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

os.environ.setdefault("MPLCONFIGDIR", "/tmp/matplotlib_arden_calm_stamps")

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import build_arden_lidar_stamps as arden


REPO_ROOT = arden.REPO_ROOT
STAMPS_OUT_DIR = arden.STAMPS_OUT_DIR
GEN_OUT_DIR = arden.GEN_OUT_DIR
TILE_CACHE_DIR = arden.TILE_CACHE_DIR
MANIFEST_PATH = STAMPS_OUT_DIR / "arden_stamps_manifest.json"
PROOF_SHEET_PATH = GEN_OUT_DIR / "arden_calm_lidar_stamps_sheet.jpg"

# Existing 10 Arden highland/valley/cliff stamps that MUST NEVER be modified or overwritten
PROTECTED_ARDEN_HIGHLAND_IDS: tuple[str, ...] = (
    "arden_alpine_matterhorn",
    "arden_alpine_cascades",
    "arden_temperate_olympic",
    "arden_gorge_columbia",
    "arden_coastal_bigsur",
    "arden_highland_yosemite",
    "arden_hills_appalachian",
    "arden_valley_glacier_river",
    "arden_cliff_acadia_coast",
    "arden_plateau_ozark_karst",
)


@dataclass(frozen=True)
class CalmStampSpec:
    stamp_id: str
    title: str
    location: str
    data_source: str
    lat: float
    lon: float
    zoom: int
    target_span_m: float
    detrend_mode: str              # "disk" for balanced rolling swells + swales
    relief_bounds_m: tuple[float, float]
    max_flat_fraction: float
    depression_flow_weight: float  # extra moisture weight in closed kettle/oxbow hollows
    preview_style: str             # "palouse" | "floodplain" | "dunes" | "kettle"
    preview_hillshade_exag: float  # cartographic vertical exaggeration for sheet readability
    biome_weights: dict[str, float]
    recommended_scale_range: tuple[float, float]
    recommended_height_gain: float

    def to_arden_spec(self) -> arden.StampSpec:
        return arden.StampSpec(
            stamp_id=self.stamp_id,
            title=self.title,
            location=self.location,
            data_source=self.data_source,
            lat=self.lat,
            lon=self.lon,
            zoom=self.zoom,
            target_span_m=self.target_span_m,
            detrend_mode=self.detrend_mode,
            strata_dip_deg=0.0,
            strata_azimuth_deg=0.0,
            strata_wavelengths_m=(60.0, 20.0, 8.0),
            micro_facet_boost=0.0,
            biome_weights=self.biome_weights,
            recommended_scale_range=self.recommended_scale_range,
            recommended_height_gain=self.recommended_height_gain,
            provider="terrarium",
            lv95_center=None,
        )


ARDEN_CALM_STAMPS: list[CalmStampSpec] = [
    CalmStampSpec(
        stamp_id="arden_calm_palouse_meadows",
        title="Palouse Rolling Loess Hills",
        location="Palouse Hills / Pullman, WA (USA)",
        data_source="Mapzen Terrarium z15 (USGS 3DEP Lidar)",
        lat=46.8150,
        lon=-117.1650,
        zoom=15,
        target_span_m=3600.0,
        detrend_mode="disk",
        relief_bounds_m=(55.0, 150.0),
        max_flat_fraction=0.10,
        depression_flow_weight=0.14,
        preview_style="palouse",
        preview_hillshade_exag=2.4,
        biome_weights={
            "GrasslandValley": 1.0,
            "SavannaSteppe": 0.85,
            "TemperateForest": 0.65,
        },
        recommended_scale_range=(0.80, 1.50),
        recommended_height_gain=0.90,
    ),
    CalmStampSpec(
        stamp_id="arden_calm_braided_floodplain",
        title="Willamette Oxbow River Floodplain",
        location="Willamette River Valley / Peoria, OR (USA)",
        data_source="Mapzen Terrarium z15 (USGS 3DEP Lidar)",
        lat=44.4150,
        lon=-123.2250,
        zoom=15,
        target_span_m=3800.0,
        detrend_mode="disk",
        relief_bounds_m=(8.0, 50.0),
        max_flat_fraction=0.18,
        depression_flow_weight=0.34,
        preview_style="floodplain",
        preview_hillshade_exag=5.5,
        biome_weights={
            "GrasslandValley": 1.0,
            "FreshwaterShore": 1.0,
            "TemperateForest": 0.55,
        },
        recommended_scale_range=(0.85, 1.55),
        recommended_height_gain=1.0,
    ),
    CalmStampSpec(
        stamp_id="arden_calm_coastal_beach_dunes",
        title="Oregon Dunes Fore-Dunes & Beach Berms",
        location="Oregon Dunes NRA / Horsfall Spit, OR (USA)",
        data_source="Mapzen Terrarium z15 (USGS 3DEP Lidar)",
        lat=43.4750,
        lon=-124.2420,
        zoom=15,
        target_span_m=2400.0,
        detrend_mode="disk",
        relief_bounds_m=(10.0, 70.0),
        max_flat_fraction=0.18,
        depression_flow_weight=0.22,
        preview_style="dunes",
        preview_hillshade_exag=2.2,
        biome_weights={
            "CoastalBeach": 1.0,
            "GrasslandValley": 0.45,
            "FreshwaterShore": 0.40,
        },
        recommended_scale_range=(0.75, 1.35),
        recommended_height_gain=0.95,
    ),
    CalmStampSpec(
        stamp_id="arden_calm_kettle_woodland",
        title="Kettle Moraine Glaciated Woodland",
        location="Kettle Moraine Northern Unit / Dundee, WI (USA)",
        data_source="Mapzen Terrarium z15 (USGS 3DEP Lidar)",
        lat=43.6520,
        lon=-88.1480,
        zoom=15,
        target_span_m=3400.0,
        detrend_mode="disk",
        relief_bounds_m=(35.0, 105.0),
        max_flat_fraction=0.16,
        depression_flow_weight=0.40,
        preview_style="kettle",
        preview_hillshade_exag=2.6,
        biome_weights={
            "TemperateForest": 1.0,
            "BorealForest": 0.90,
            "FreshwaterShore": 0.65,
            "GrasslandValley": 0.50,
        },
        recommended_scale_range=(0.80, 1.45),
        recommended_height_gain=0.92,
    ),
]


# ---------------------------------------------------------------------------
# Low-Relief Lidar DEM Stitching & Quality Verification
# ---------------------------------------------------------------------------

def stitch_calm_dem_padded(
    spec: CalmStampSpec,
    out_size: int,
    pad_px: int = 128,
) -> tuple[np.ndarray, float, dict[str, Any]]:
    """Stitch cached USGS 3DEP z15 Terrarium tiles into a padded float64 low-relief DEM."""
    aspec = spec.to_arden_spec()
    _, meta = arden.required_tiles_for_stamp(aspec)
    x0, x1 = meta["x0"], meta["x1"]
    y0, y1 = meta["y0"], meta["y1"]
    nx = x1 - x0 + 1
    ny = y1 - y0 + 1
    mosaic = np.empty((ny * 256, nx * 256), dtype=np.float64)

    for ty in range(y0, y1 + 1):
        for tx in range(x0, x1 + 1):
            p = arden.tile_cache_path(spec.zoom, tx, ty)
            if not p.is_file():
                raise FileNotFoundError(
                    f"Missing cached tile {p}. Run with --fetch-only first (or without --process-only)."
                )
            rgb = np.asarray(Image.open(p).convert("RGB"), dtype=np.float64)
            h = (rgb[:, :, 0] * 256.0 + rgb[:, :, 1] + rgb[:, :, 2] / 256.0) - 32768.0
            ry = (ty - y0) * 256
            rx = (tx - x0) * 256
            mosaic[ry : ry + 256, rx : rx + 256] = h

    raw_px_m = meta["px_m"]
    cx = (meta["fx"] - x0) * 256.0
    cy = (meta["fy"] - y0) * 256.0

    out_px_m = spec.target_span_m / float(out_size)
    padded_size = out_size + 2 * pad_px
    padded_span_raw_px = (padded_size * out_px_m) / raw_px_m

    src_mosaic = mosaic
    if out_px_m / raw_px_m > 1.35:
        src_mosaic = ndimage.gaussian_filter(mosaic, sigma=0.45 * (out_px_m / raw_px_m))

    coords_1d = np.linspace(-0.5 * padded_span_raw_px, 0.5 * padded_span_raw_px, padded_size, dtype=np.float64)
    gy, gx = np.meshgrid(cy + coords_1d, cx + coords_1d, indexing="ij")
    dem = ndimage.map_coordinates(src_mosaic, [gy, gx], order=3, mode="nearest")

    # Sanity-check whole padded DEM for bathymetry/nodata spikes
    pad_min = float(dem.min())
    if pad_min < -20.0:
        raise ValueError(f"Stamp {spec.stamp_id} contains bathymetry/nodata spike in padded DEM ({pad_min:.1f} m)!")

    core = dem[pad_px:-pad_px, pad_px:-pad_px]
    raw_min = float(core.min())
    raw_max = float(core.max())
    raw_relief = raw_max - raw_min

    gy_c, gx_c = np.gradient(core, out_px_m)
    slope_deg = np.degrees(np.arctan(np.hypot(gx_c, gy_c)))
    flat_frac = float(np.mean(slope_deg < 0.15))
    sea_frac = float(np.mean(core <= 0.5))
    p50_slp = float(np.percentile(slope_deg, 50))
    p95_slp = float(np.percentile(slope_deg, 95))

    min_rel, max_rel = spec.relief_bounds_m
    if not (min_rel <= raw_relief <= max_rel):
        raise ValueError(
            f"Stamp {spec.stamp_id} raw relief {raw_relief:.1f} m outside calm bounds [{min_rel:.0f}, {max_rel:.0f}] m!"
        )
    if flat_frac > spec.max_flat_fraction:
        raise ValueError(
            f"Stamp {spec.stamp_id} flat fraction {flat_frac * 100:.1f}% exceeds {spec.max_flat_fraction * 100:.1f}%!"
        )

    # Verify true continuous Lidar (no coarse stair-stepping on sloped terrain)
    sloped = slope_deg > 2.0
    if np.sum(sloped) > 500:
        d1 = np.abs(np.diff(core, axis=1))
        zero_step = float(np.mean(d1[sloped[:, :-1]] < 1e-3))
        if zero_step > 0.08:
            raise ValueError(f"Stamp {spec.stamp_id} shows DEM stair-stepping ({zero_step * 100:.1f}%)!")
    else:
        zero_step = 0.0

    # Keep 100% pure native airborne Lidar (zero synthetic micro-facets or harsh cliff unsharp ringing)
    stats = {
        "raw_px_m": round(raw_px_m, 3),
        "out_px_m": round(out_px_m, 3),
        "raw_min_m": round(raw_min, 2),
        "raw_max_m": round(raw_max, 2),
        "raw_relief_m": round(raw_relief, 2),
        "flat_fraction": round(flat_frac, 4),
        "sea_fraction": round(sea_frac, 4),
        "zero_step_ratio": round(zero_step, 5),
        "p50_slope_deg": round(p50_slp, 1),
        "p95_slope_deg": round(p95_slp, 1),
        "tile_grid": [nx, ny],
    }
    return dem, out_px_m, stats


# ---------------------------------------------------------------------------
# Exact Converged Calm Depression Fill & Organic Bank-Centered Flat Routing
# ---------------------------------------------------------------------------

try:
    from numba import njit as _njit
except ImportError:
    _njit = None


if _njit is not None:
    @_njit(cache=True)
    def _planchon_darboux_exact_numba(z: np.ndarray, eps: float, max_sweeps: int) -> np.ndarray:
        """Exact 8-neighbor Planchon-Darboux alternating scanline depression fill (zero Chebyshev boxes)."""
        h, w = z.shape
        out = np.empty((h, w), dtype=np.float64)
        z_hi = z.max() + 100.0
        for r in range(h):
            for c in range(w):
                if r == 0 or r == h - 1 or c == 0 or c == w - 1:
                    out[r, c] = z[r, c]
                else:
                    out[r, c] = z_hi

        for sweep in range(max_sweeps):
            changed = 0
            # Alternate all 4 scan directions so drainage across wide flat plains converges in ~4-12 sweeps
            mode = sweep & 3
            if mode == 0:
                r0, r1, rs = 1, h - 1, 1
                c0, c1, cs = 1, w - 1, 1
            elif mode == 1:
                r0, r1, rs = h - 2, 0, -1
                c0, c1, cs = w - 2, 0, -1
            elif mode == 2:
                r0, r1, rs = 1, h - 1, 1
                c0, c1, cs = w - 2, 0, -1
            else:
                r0, r1, rs = h - 2, 0, -1
                c0, c1, cs = 1, w - 1, 1

            r = r0
            while r != r1:
                c = c0
                while c != c1:
                    cur = out[r, c]
                    zr = z[r, c]
                    if cur > zr:
                        # Minimum of all 8 neighbors
                        nmin = out[r - 1, c - 1]
                        v = out[r - 1, c]
                        if v < nmin:
                            nmin = v
                        v = out[r - 1, c + 1]
                        if v < nmin:
                            nmin = v
                        v = out[r, c - 1]
                        if v < nmin:
                            nmin = v
                        v = out[r, c + 1]
                        if v < nmin:
                            nmin = v
                        v = out[r + 1, c - 1]
                        if v < nmin:
                            nmin = v
                        v = out[r + 1, c]
                        if v < nmin:
                            nmin = v
                        v = out[r + 1, c + 1]
                        if v < nmin:
                            nmin = v

                        cand = nmin + eps
                        if cand < zr:
                            cand = zr
                        if cand < cur - 1e-9:
                            out[r, c] = cand
                            changed += 1
                    c += cs
                r += rs
            if changed == 0:
                break
        return out


def fill_depressions_exact(z: np.ndarray, eps: float = 0.0, max_sweeps: int = 240) -> np.ndarray:
    """Exact globally converged depression filling (zero unconverged flat-basin box artifacts)."""
    z64 = np.ascontiguousarray(z, dtype=np.float64)
    if _njit is not None:
        return _planchon_darboux_exact_numba(z64, float(eps), int(max_sweeps))

    # Converged pure-NumPy fallback without artificial +2.5 m flat-basin inflation
    h, w = z64.shape
    out = np.full((h, w), float(z64.max()) + 10.0, dtype=np.float64)
    out[0, :] = z64[0, :]
    out[-1, :] = z64[-1, :]
    out[:, 0] = z64[:, 0]
    out[:, -1] = z64[:, -1]
    for _ in range(max(h, w) * 2):
        nbr_min = ndimage.minimum_filter(out, size=3, mode="nearest")
        cand = np.maximum(z64, nbr_min + eps)
        cand[0, :] = z64[0, :]
        cand[-1, :] = z64[-1, :]
        cand[:, 0] = z64[:, 0]
        cand[:, -1] = z64[:, -1]
        if float(np.max(np.abs(cand - out))) < 1e-5:
            out = cand
            break
        out = cand
    return out


def build_calm_routed_surface(dem_raw: np.ndarray, slope_deg: np.ndarray, seed: int) -> tuple[np.ndarray, np.ndarray]:
    """Compute exact depression depth & bank-centered Garbrecht-Martz drainage surface (zero grid streaks)."""
    # 1) Exact eps=0 depression fill gives exact physical closed-basin ponding depth (kettles & oxbows)
    w_exact = fill_depressions_exact(dem_raw, eps=0.0)
    dep_depth = np.maximum(w_exact - dem_raw, 0.0)

    # 2) On flat plains, braided channels & filled basins, carve a tiny Euclidean distance-from-bank
    #    gradient so drainage converges smoothly down organic channel centerlines rather than grid stripes!
    flat_zone = (dep_depth > 1e-3) | (slope_deg < 0.22)
    if np.any(flat_zone):
        dist_from_bank = ndimage.distance_transform_edt(flat_zone)
        # Smooth distance slightly so channel centerlines curve organically
        dist_smooth = ndimage.gaussian_filter(dist_from_bank, sigma=1.6)
        max_d = max(float(dist_smooth.max()), 1.0)
        # Tiny centerline trough (<= 0.015 m) inside flats + gentle depression fill (eps = 2.5e-4)
        z_guided = w_exact - (0.015 * (dist_smooth / max_d)) * flat_zone.astype(np.float64)
    else:
        z_guided = w_exact

    # 3) Exact strict-downhill pass so every flat centerline drains monotonically out of its real outlet
    w_routed = fill_depressions_exact(z_guided, eps=2.5e-4)

    # 4) Imperceptible isotropic smooth tie-breaker (eliminates linear X/Y grid-stripe bias)
    rng = np.random.default_rng(seed)
    iso_tie = ndimage.gaussian_filter(rng.standard_normal(dem_raw.shape), sigma=6.0)
    w_routed = w_routed + iso_tie * 1e-7
    return w_routed, dep_depth


# ---------------------------------------------------------------------------
# Calm-Biome Low-Relief Physical Geomorphology & Erosion-Mask Computation
# ---------------------------------------------------------------------------

def compute_calm_erosion_masks(
    dem_raw: np.ndarray,
    px_m: float,
    spec: CalmStampSpec,
) -> dict[str, np.ndarray]:
    """Compute low-relief gentle-slope (1°–18°) 4-channel calm biome masks on un-feathered DEM.

    Channels (compatible 1:1 with PSTAMP01 RGBA8 layout & M_PlanetGround):
        R (flow)   : Moist swale, creek, braided oxbow & kettle-basin drainage accumulation
        G (talus)  : Gentle alluvial soil, sand-apron, point-bar & toe-slope colluvium deposition
        B (wear)   : Sunny dry ridge crests, fore-dune ridges, terrace rims & drumlin crowns
        A (strata) : Strictly 0.0 so calm meadows, beaches & woods never receive cliff rock bands
    """
    h, w_dim = dem_raw.shape
    m = max(min(h, w_dim) // 10, 32)
    interior = (slice(m, h - m), slice(m, w_dim - m))

    # Metric slope
    gy, gx = np.gradient(dem_raw, px_m)
    slope_tan = np.hypot(gx, gy)
    slope_deg = np.degrees(np.arctan(slope_tan))

    # Adaptive gentle-slope quantiles for this calm landform (typically 1°–18°)
    slp_int = slope_deg[interior]
    slp_p35 = max(float(np.percentile(slp_int, 35.0)), 0.7)
    slp_p85 = max(float(np.percentile(slp_int, 85.0)), slp_p35 + 2.5)
    slp_p96 = max(float(np.percentile(slp_int, 96.0)), slp_p85 + 2.0)

    # Local micro-relief activity gate (keeps flat water or deflation pools free of false crest noise)
    mean_local = ndimage.gaussian_filter(dem_raw, sigma=45.0 / px_m)
    mean_sq = ndimage.gaussian_filter(dem_raw * dem_raw, sigma=45.0 / px_m)
    local_std = np.sqrt(np.maximum(mean_sq - mean_local * mean_local, 0.0))
    std_scale = max(float(np.percentile(local_std[interior], 55.0)), 0.35)
    relief_gate = arden.smoothstep(0.08 * std_scale, 0.75 * std_scale, local_std)

    # 1) Channel R — Moist Swale / Creek / Oxbow / Kettle Flow (Exact Converged Fill + Organic Flat Routing)
    w_filled, dep_depth = build_calm_routed_surface(dem_raw, slope_deg, seed=arden.hash_str(spec.stamp_id))

    # Slightly gentler MFD exponent (1.28) captures soft meandering swales & braided channels organically
    mfd_weights, d8_idx, _ = arden.compute_mfd_dag(w_filled, px_m, exponent=1.28)
    unit_rain = np.ones((h, w_dim), dtype=np.float64)
    flow_mfd = arden.route_mfd_wavefront(w_filled, mfd_weights, unit_rain)
    flow_d8 = arden.route_kahn_d8(d8_idx, unit_rain)

    log_mfd = np.log1p(flow_mfd)
    log_d8 = np.log1p(flow_d8)

    mfd_lo = float(np.percentile(log_mfd[interior], 46.0))
    mfd_hi = float(np.percentile(log_mfd[interior], 99.5))
    d8_lo = float(np.percentile(log_d8[interior], 58.0))
    d8_hi = float(np.percentile(log_d8[interior], 99.5))

    norm_mfd = np.clip((log_mfd - mfd_lo) / max(mfd_hi - mfd_lo, 1e-6), 0.0, 1.0)
    norm_d8 = np.clip((log_d8 - d8_lo) / max(d8_hi - d8_lo, 1e-6), 0.0, 1.0)
    norm_d8_soft = ndimage.gaussian_filter(norm_d8, sigma=1.0)

    # Multi-scale Relative Elevation Model / concave swale detection (traces oxbows, swales & interdune troughs cleanly!)
    tpi_fine_neg = np.maximum(-(dem_raw - ndimage.gaussian_filter(dem_raw, sigma=24.0 / px_m)), 0.0)
    tpi_meso_neg = np.maximum(-(dem_raw - ndimage.gaussian_filter(dem_raw, sigma=72.0 / px_m)), 0.0)
    swale_f = np.clip(tpi_fine_neg / max(float(np.percentile(tpi_fine_neg[interior], 98.0)), 0.40), 0.0, 1.0)
    swale_m = np.clip(tpi_meso_neg / max(float(np.percentile(tpi_meso_neg[interior], 98.0)), 0.60), 0.0, 1.0)
    swale_concavity = 0.58 * swale_f + 0.42 * swale_m

    # True physical closed-basin kettle-lake & oxbow depression moisture (strictly real depressions > 0.35 m)
    dep_clean = np.maximum(dep_depth - 0.30, 0.0)
    dep_p99 = float(np.percentile(dep_clean[interior], 99.2))
    if dep_p99 > 0.25:
        dep_norm = np.clip(np.log1p(dep_clean * 1.8) / max(math.log1p(dep_p99 * 1.8), 1e-4), 0.0, 1.0)
        dep_norm = ndimage.gaussian_filter(dep_norm, sigma=1.1)
    else:
        dep_norm = np.zeros_like(dem_raw)

    # On wide flat deflation/floodplain flats, lean on real Lidar swale concavity + true closed basins
    # rather than faint flat-sheet flow streaks so channels & oxbows read with crystal-clear realism.
    slope_conf = arden.smoothstep(0.18, 1.15, slope_deg)
    mfd_trusted = norm_mfd * (0.38 + 0.62 * np.maximum(slope_conf, swale_concavity))
    d8_trusted = norm_d8_soft * (0.35 + 0.65 * np.maximum(slope_conf, swale_concavity))

    flow_raw = (
        0.52 * np.power(mfd_trusted, 0.90)
        + 0.26 * np.power(d8_trusted, 0.85)
        + 0.34 * swale_concavity * (0.45 + 0.55 * norm_mfd)
        + spec.depression_flow_weight * dep_norm
    )
    flow_hi = max(float(np.percentile(flow_raw[interior], 99.2)), 0.45)
    flow_mask = np.clip(flow_raw / flow_hi, 0.0, 1.0)

    # 2) Channel B — Sunny Dry Ridge Crest / Dune Ridge / Drumlin Crown (Multi-Scale Positive TPI)
    tpi_fine = dem_raw - ndimage.gaussian_filter(dem_raw, sigma=20.0 / px_m)
    tpi_meso = dem_raw - ndimage.gaussian_filter(dem_raw, sigma=62.0 / px_m)
    tpi_macro = dem_raw - ndimage.gaussian_filter(dem_raw, sigma=160.0 / px_m)

    def pos_norm(arr: np.ndarray, pct: float = 98.2) -> np.ndarray:
        pos = np.maximum(arr, 0.0)
        scale = max(float(np.percentile(pos[interior], pct)), 0.20)
        return np.clip(pos / scale, 0.0, 1.0)

    convex_ridge = 0.38 * pos_norm(tpi_fine) + 0.40 * pos_norm(tpi_meso) + 0.22 * pos_norm(tpi_macro)
    wear_raw = convex_ridge * (0.28 + 0.72 * relief_gate) * (1.0 - 0.65 * flow_mask)
    wear_hi = max(float(np.percentile(wear_raw[interior], 98.8)), 0.30)
    wear_mask = np.power(np.clip(wear_raw / wear_hi, 0.0, 1.0), 0.90)

    # 3) Channel G — Alluvial Soil / Sand-Apron / Gravel-Bar / Toe-Slope Deposition
    wash_source = arden.smoothstep(slp_p35, slp_p85, slope_deg)
    runout_decay = np.clip(
        0.80 + 0.175 * arden.smoothstep(slp_p35 * 0.7, slp_p96, slope_deg),
        0.78,
        0.975,
    )
    runout_decay = np.where(slope_deg < max(slp_p35 * 0.55, 0.6), 0.68, runout_decay)
    wash_flux = arden.route_mfd_wavefront(w_filled, mfd_weights, wash_source, decay=runout_decay)
    wash_depo = np.maximum(wash_flux - wash_source * 0.88, 0.0)
    wd_log = np.log1p(wash_depo * 2.2)
    wd_hi = max(float(np.percentile(wd_log[interior], 98.5)), 0.40)
    wd_norm = np.clip(wd_log / wd_hi, 0.0, 1.0)

    depo_slope_band = arden.smoothstep(0.15, max(slp_p35 * 0.9, 1.2), slope_deg) * (
        1.0 - arden.smoothstep(slp_p85 * 1.05, max(slp_p96 * 1.45, slp_p85 + 6.0), slope_deg)
    )
    tpi_bench = dem_raw - ndimage.gaussian_filter(dem_raw, sigma=82.0 / px_m)
    bench_scale = max(float(np.percentile(np.abs(tpi_bench[interior]), 95.0)), 0.6)
    toe_apron = arden.smoothstep(-0.40 * bench_scale, 0.85 * bench_scale, -tpi_bench)

    alluvial_raw = (
        (0.58 * wd_norm + 0.42 * toe_apron * (0.35 + 0.65 * wd_norm))
        * (0.42 + 0.58 * depo_slope_band)
        * (1.0 - 0.58 * wear_mask)
        * (1.0 - 0.42 * arden.smoothstep(0.50, 0.88, flow_mask))
    )
    alluvial_smooth = ndimage.gaussian_filter(np.clip(alluvial_raw, 0.0, 1.0), sigma=1.2)
    g_hi = max(float(np.percentile(alluvial_smooth[interior], 98.8)), 0.25)
    talus_mask = np.power(np.clip(alluvial_smooth / g_hi, 0.0, 1.0), 0.92)

    # 4) Channel A — Geological Rock Strata kept strictly at 0.0 for calm lowlands!
    strata_mask = np.zeros((h, w_dim), dtype=np.float64)

    return {
        "flow": flow_mask,
        "talus": talus_mask,
        "wear": wear_mask,
        "strata": strata_mask,
        "slope_deg": slope_deg,
    }


# ---------------------------------------------------------------------------
# Calm-Biome Cartographic Hillshade, Erosion Overlay & Simulated Material Renders
# ---------------------------------------------------------------------------

def render_calm_hillshade_rgb(
    z: np.ndarray,
    px_m: float,
    window: np.ndarray,
    z_exag: float,
) -> np.ndarray:
    """Warm sunlit low-relief cartographic hillshade with calibrated vertical exaggeration."""
    shade, _, _ = arden.compute_hillshade(
        z,
        px_m,
        azimuth_deg=315.0,
        altitude_deg=28.0,
        z_exag=z_exag,
    )
    sun_tint = np.array([1.05, 1.02, 0.94])
    shd_tint = np.array([0.46, 0.56, 0.68])
    t = np.clip((shade - 0.14) / 0.86, 0.0, 1.0)[:, :, None]
    rgb = (shd_tint * (1.0 - t) + sun_tint * t) * (0.20 + 0.84 * shade[:, :, None])

    z_lo, z_hi = float(np.percentile(z, 4)), float(np.percentile(z, 97))
    zn = np.clip((z - z_lo) / max(z_hi - z_lo, 0.5), 0.0, 1.0)
    rgb *= (0.84 + 0.20 * zn)[:, :, None]

    ring_fade = 0.74 + 0.26 * arden.smoothstep(0.0, 0.12, window)
    rgb *= ring_fade[:, :, None]
    return np.round(np.clip(rgb, 0.0, 1.0) * 255.0).astype(np.uint8)


def render_calm_erosion_overlay_rgb(
    z: np.ndarray,
    px_m: float,
    masks: dict[str, np.ndarray],
    z_exag: float,
) -> np.ndarray:
    """Dark relief with R=Cyan Moist Swale/Flow, G=Amber Alluvial Soil/Sand, B=White Sunny Crest (A=0)."""
    shade, _, _ = arden.compute_hillshade(z, px_m, azimuth_deg=315.0, altitude_deg=28.0, z_exag=z_exag)
    base = np.stack([shade * 0.22, shade * 0.26, shade * 0.31], axis=-1)

    flow = np.power(np.clip(masks["flow"], 0.0, 1.0), 0.80)[:, :, None]
    alluvial = np.power(np.clip(masks["talus"], 0.0, 1.0), 0.86)[:, :, None]
    crest = np.power(np.clip(masks["wear"], 0.0, 1.0), 0.92)[:, :, None]

    # G = Warm Amber/Gold Alluvial Soil & Sand Deposition
    col = base * (1.0 - 0.56 * alluvial) + alluvial * np.array([0.98, 0.66, 0.14]) * (0.48 + 0.62 * shade[:, :, None])
    # B = Crisp Sunlit White-Ivory Ridge / Dune / Drumlin Crests
    col = col * (1.0 - 0.64 * crest) + crest * np.array([0.96, 0.98, 1.00]) * (0.55 + 0.48 * shade[:, :, None])
    # R = Electric Cyan Moist Swales, Oxbows & Kettle Drainage
    col = col * (1.0 - 0.74 * flow) + flow * np.array([0.08, 0.94, 0.98]) * (0.55 + 0.48 * shade[:, :, None])

    return np.round(np.clip(col, 0.0, 1.0) * 255.0).astype(np.uint8)


def render_calm_biome_pbr(
    z_delta: np.ndarray,
    px_m: float,
    masks: dict[str, np.ndarray],
    window: np.ndarray,
    spec: CalmStampSpec,
) -> np.ndarray:
    """Simulate lush calm-biome PBR material blends driven purely by calm masks (zero cliff rock)."""
    shade, ao, _ = arden.compute_hillshade(
        z_delta,
        px_m,
        azimuth_deg=312.0,
        altitude_deg=30.0,
        z_exag=spec.preview_hillshade_exag,
    )
    flow = masks["flow"]
    alluvial = masks["talus"]
    crest = masks["wear"]

    # Subtle micro-grain so the top-down material preview reads like real scanned vegetation/sand
    rng = np.random.default_rng(arden.hash_str(spec.stamp_id))
    grain_fine = ndimage.gaussian_filter(rng.standard_normal(z_delta.shape), sigma=1.0)
    grain_med = ndimage.gaussian_filter(rng.standard_normal(z_delta.shape), sigma=3.2)
    grain = np.clip(0.94 + 0.07 * grain_fine + 0.05 * grain_med, 0.78, 1.12)[:, :, None]

    if spec.preview_style == "palouse":
        # Sunlit rolling Palouse emerald prairie, golden wildflower crests, fertile loamy toe-slopes & dark grove swales
        base_col = np.array([0.23, 0.41, 0.14])
        alluvial_col = np.array([0.19, 0.35, 0.12])
        crest_col = np.array([0.46, 0.51, 0.21])
        flow_col = np.array([0.07, 0.22, 0.08])

        col = np.broadcast_to(base_col, (*z_delta.shape, 3)).copy()
        w_alluv = np.clip(arden.smoothstep(0.14, 0.72, alluvial) * 0.72, 0.0, 1.0)[:, :, None]
        col = col * (1.0 - w_alluv) + alluvial_col * w_alluv
        w_crest = np.clip(arden.smoothstep(0.12, 0.70, crest) * 0.85, 0.0, 1.0)[:, :, None]
        col = col * (1.0 - w_crest) + crest_col * w_crest
        w_flow = np.clip(arden.smoothstep(0.16, 0.68, flow) * 0.88, 0.0, 1.0)[:, :, None]
        col = col * (1.0 - w_flow) + flow_col * w_flow

    elif spec.preview_style == "floodplain":
        # Serene river valley meadows, golden terrace rims, warm gravel/silt point bars, emerald riparian banks & shallow river
        base_col = np.array([0.24, 0.40, 0.16])
        bench_col = np.array([0.56, 0.51, 0.38])    # alluvial gravel/silt scroll bars
        rim_col = np.array([0.42, 0.47, 0.23])      # warm sunny upper meadow terrace rims
        riparian_col = np.array([0.09, 0.25, 0.10]) # lush moist riparian willow & sedge margin
        water_col = np.array([0.11, 0.32, 0.38])    # clear shallow braided creek & oxbow water

        col = np.broadcast_to(base_col, (*z_delta.shape, 3)).copy()
        w_bench = np.clip(arden.smoothstep(0.18, 0.74, alluvial) * 0.78, 0.0, 1.0)[:, :, None]
        col = col * (1.0 - w_bench) + bench_col * w_bench
        w_rim = np.clip(arden.smoothstep(0.14, 0.68, crest) * 0.72, 0.0, 1.0)[:, :, None]
        col = col * (1.0 - w_rim) + rim_col * w_rim
        w_rip = np.clip(arden.smoothstep(0.14, 0.55, flow) * 0.82, 0.0, 1.0)[:, :, None]
        col = col * (1.0 - w_rip) + riparian_col * w_rip
        w_water = np.clip(arden.smoothstep(0.56, 0.86, flow) * 0.90, 0.0, 1.0)[:, :, None]
        col = col * (1.0 - w_water) + water_col * w_water

    elif spec.preview_style == "dunes":
        # Warm golden coastal beach sand, bright sunlit quartz dune crests, sage marram beachgrass aprons & damp deflation swales
        base_col = np.array([0.74, 0.65, 0.49])
        grass_col = np.array([0.33, 0.43, 0.23])    # vegetated coastal marram fore-dune grass
        crest_col = np.array([0.88, 0.82, 0.68])    # bright wind-swept dry quartz sand crest
        swale_col = np.array([0.34, 0.40, 0.26])    # damp coastal sedge deflation plain
        wet_sand = np.array([0.44, 0.41, 0.33])     # sheltered moist sand flat

        col = np.broadcast_to(base_col, (*z_delta.shape, 3)).copy()
        w_grass = np.clip(arden.smoothstep(0.18, 0.74, alluvial) * 0.76, 0.0, 1.0)[:, :, None]
        col = col * (1.0 - w_grass) + grass_col * w_grass
        w_crest = np.clip(arden.smoothstep(0.12, 0.65, crest) * 0.88, 0.0, 1.0)[:, :, None]
        col = col * (1.0 - w_crest) + crest_col * w_crest
        w_swale = np.clip(arden.smoothstep(0.18, 0.64, flow) * 0.78, 0.0, 1.0)[:, :, None]
        col = col * (1.0 - w_swale) + swale_col * w_swale
        w_wet = np.clip(arden.smoothstep(0.62, 0.92, flow) * 0.72, 0.0, 1.0)[:, :, None]
        col = col * (1.0 - w_wet) + wet_sand * w_wet

    else:  # "kettle"
        # Lush temperate/boreal mossy woodland, warm sunlit drumlin hillocks, fern skirts & reflective kettle pond hollows
        base_col = np.array([0.16, 0.31, 0.13])
        skirt_col = np.array([0.13, 0.27, 0.14])    # mossy fern understory on drumlin toes
        crown_col = np.array([0.33, 0.40, 0.19])    # sunlit birch/meadow woodland hilltops
        bog_col = np.array([0.08, 0.21, 0.10])      # damp emerald peat-moss hollow rim
        pond_col = np.array([0.10, 0.27, 0.32])     # shallow woodland kettle pond

        col = np.broadcast_to(base_col, (*z_delta.shape, 3)).copy()
        w_skirt = np.clip(arden.smoothstep(0.16, 0.70, alluvial) * 0.74, 0.0, 1.0)[:, :, None]
        col = col * (1.0 - w_skirt) + skirt_col * w_skirt
        w_crown = np.clip(arden.smoothstep(0.12, 0.68, crest) * 0.82, 0.0, 1.0)[:, :, None]
        col = col * (1.0 - w_crown) + crown_col * w_crown
        w_bog = np.clip(arden.smoothstep(0.18, 0.60, flow) * 0.85, 0.0, 1.0)[:, :, None]
        col = col * (1.0 - w_bog) + bog_col * w_bog
        w_pond = np.clip(arden.smoothstep(0.62, 0.90, flow) * 0.88, 0.0, 1.0)[:, :, None]
        col = col * (1.0 - w_pond) + pond_col * w_pond

    # Sun + cool sky ambient lighting + mild filmic rolloff
    sun_light = np.array([1.22, 1.16, 1.04])
    sky_fill = np.array([0.32, 0.42, 0.56])
    lit = col * grain * (
        sky_fill * ao[:, :, None] * 0.66
        + sun_light * np.clip((shade - 0.10) / 0.90, 0.0, 1.0)[:, :, None] * 0.96
    )
    lit = lit / (lit + 0.44) * 1.40

    # Gentle darkened perimeter fade matching circular C2 feather boundary
    ring_fade = 0.62 + 0.38 * arden.smoothstep(0.0, 0.14, window)
    lit *= ring_fade[:, :, None]
    return np.round(np.clip(lit, 0.0, 1.0) * 255.0).astype(np.uint8)


def build_calm_stamps_sheet(records: list[dict[str, Any]], out_path: Path) -> None:
    """Render crisp 2400x1200 2x2 visual proof sheet with 3 panels per calm stamp."""
    W, H = 2400, 1200
    canvas = Image.new("RGB", (W, H), (13, 17, 23))
    draw = ImageDraw.Draw(canvas)

    f_title = arden.load_font(31, bold=True)
    f_sub = arden.load_font(17, bold=False)
    f_card_t = arden.load_font(20, bold=True)
    f_card_m = arden.load_font(14, bold=False)
    f_badge = arden.load_font(12, bold=True)
    f_pill = arden.load_font(12, bold=True)

    # Top studio header bar
    draw.rectangle([0, 0, W, 94], fill=(18, 24, 33))
    draw.line([0, 94, W, 94], fill=(56, 152, 124), width=2)
    draw.text(
        (32, 14),
        "ARDEN CALM-BIOME LOW-RELIEF REAL-LIDAR STAMPS  (4 CALM LOWLANDS  •  100% LIDAR COVERAGE  •  14 STAMPS TOTAL)",
        fill=(242, 248, 252),
        font=f_title,
    )
    draw.text(
        (32, 56),
        "USGS 3DEP z15 Airborne Lidar (PSTAMP01, 1024×1024, C2 Feathered)   |   "
        "Left: Lidar Hillshade   •   Center: Gentle-Slope Masks [R=Cyan Swale Flow, G=Amber Alluvial/Sand, B=White Crest, A=0.0 No Cliff Strata]   •   Right: Simulated Calm Biome PBR",
        fill=(164, 188, 206),
        font=f_sub,
    )

    margin_x = 28
    margin_top = 112
    margin_bot = 22
    gap_x = 24
    gap_y = 20
    card_w = (W - 2 * margin_x - gap_x) // 2       # 1160 px
    card_h = (H - margin_top - margin_bot - gap_y) // 2  # 523 px

    for idx, rec in enumerate(records):
        row = idx // 2
        col = idx % 2
        cx0 = margin_x + col * (card_w + gap_x)
        cy0 = margin_top + row * (card_h + gap_y)

        spec: CalmStampSpec = rec["spec"]
        st = rec["stats"]
        exp = rec["export"]

        # Card container
        draw.rounded_rectangle(
            [cx0, cy0, cx0 + card_w, cy0 + card_h],
            radius=11,
            fill=(21, 26, 36),
            outline=(50, 76, 84),
            width=2,
        )

        # Card header
        draw.text((cx0 + 16, cy0 + 10), f"{idx + 1}. {spec.stamp_id}", fill=(244, 249, 255), font=f_card_t)
        draw.text((cx0 + 16, cy0 + 34), f"{spec.title} — {spec.location}", fill=(148, 178, 198), font=f_card_m)

        # Right-aligned relief_class pill badge
        pill_txt = f"CALM LOWLAND  •  p95 SLOPE {st['p95_slope_deg']:.1f}°"
        pb = draw.textbbox((0, 0), pill_txt, font=f_pill)
        pw = (pb[2] - pb[0]) + 18
        px_pill = cx0 + card_w - 16 - pw
        draw.rounded_rectangle([px_pill, cy0 + 14, px_pill + pw, cy0 + 36], radius=6, fill=(22, 54, 46), outline=(74, 204, 156), width=1)
        draw.text((px_pill + 9, cy0 + 18), pill_txt, fill=(138, 242, 198), font=f_pill)

        # Three side-by-side square visual panels inside card
        pad = 14
        img_gap = 10
        inner_w = card_w - 2 * pad
        img_sz = min((inner_w - 2 * img_gap) // 3, card_h - 156)  # ~367 px max, ~367x367!
        total_trio_w = img_sz * 3 + 2 * img_gap
        ix0 = cx0 + (card_w - total_trio_w) // 2
        iy0 = cy0 + 56

        panels = [
            (rec["hillshade_rgb"], f"LIDAR HILLSHADE ({spec.preview_hillshade_exag:.1f}x)", (228, 236, 246)),
            (rec["overlay_rgb"], "CALM MASKS (R/G/B, A=0)", (106, 238, 246)),
            (rec["biome_pbr_rgb"], "SIMULATED CALM BIOME PBR", (134, 236, 162)),
        ]
        for pi, (arr, tag, tcol) in enumerate(panels):
            px_i = ix0 + pi * (img_sz + img_gap)
            im = Image.fromarray(arr).resize((img_sz, img_sz), Image.Resampling.LANCZOS)
            canvas.paste(im, (px_i, iy0))
            draw.rectangle([px_i, iy0, px_i + img_sz, iy0 + img_sz], outline=(64, 80, 102), width=1)
            tb = draw.textbbox((0, 0), tag, font=f_badge)
            tw = (tb[2] - tb[0]) + 12
            draw.rectangle([px_i + 5, iy0 + 5, px_i + 5 + tw, iy0 + 24], fill=(12, 16, 22))
            draw.text((px_i + 11, iy0 + 8), tag, fill=tcol, font=f_badge)

        # Telemetry block below images
        ty = iy0 + img_sz + 10
        biomes_str = ", ".join(spec.biome_weights.keys())
        draw.text(
            (cx0 + 16, ty),
            f"Span: {spec.target_span_m / 1000.0:.2f} km ({st['out_px_m']:.2f} m/px)   |   "
            f"Raw Relief: {st['raw_relief_m']:.1f} m   |   Delta: [{exp['min_delta_m']:+.1f}m, {exp['max_delta_m']:+.1f}m]   |   "
            f"Quant: {exp['quant_step_mm']:.2f} mm   |   File: 6.00 MiB",
            fill=(216, 228, 242),
            font=f_card_m,
        )
        draw.text(
            (cx0 + 16, ty + 20),
            f"Arden Biomes: {biomes_str}   |   Source: {spec.data_source} (Lat {spec.lat:.3f}, Lon {spec.lon:.3f})",
            fill=(118, 214, 174),
            font=f_card_m,
        )

        # 4-channel calm mask p95 bars (highlighting rich R/G/B and strictly 0.00 A rock strata!)
        mm = exp["mask_p95"]
        bar_y = ty + 46
        channels_meta = [
            ("R SWALE FLOW", mm["flow"], (32, 228, 244)),
            ("G ALLUVIAL/SAND", mm["talus"], (248, 170, 38)),
            ("B SUNNY CREST", mm["wear"], (236, 242, 252)),
            ("A ROCK STRATA (OFF)", mm["strata"], (156, 126, 232)),
        ]
        slot_w = (card_w - 32 - 3 * 14) // 4
        for ci, (cname, cval, ccol) in enumerate(channels_meta):
            bx0 = cx0 + 16 + ci * (slot_w + 14)
            draw.text((bx0, bar_y), f"{cname}  p95={cval:.2f}", fill=ccol, font=f_badge)
            by_track = bar_y + 18
            draw.rounded_rectangle([bx0, by_track, bx0 + slot_w, by_track + 10], radius=4, fill=(32, 40, 54))
            if cval > 0.001:
                fill_w = max(5, int(slot_w * min(max(cval, 0.0), 1.0)))
                draw.rounded_rectangle([bx0, by_track, bx0 + fill_w, by_track + 10], radius=4, fill=ccol)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path, quality=94, subsampling=0)
    print(f"[sheet] Wrote {out_path.relative_to(REPO_ROOT)} ({W}x{H})")


# ---------------------------------------------------------------------------
# Manifest Appending (Preserves Existing 10 Highland Stamps Untouched)
# ---------------------------------------------------------------------------

def build_calm_manifest_entry(
    spec: CalmStampSpec,
    resolution: int,
    stats: dict[str, Any],
    exp_info: dict[str, Any],
) -> dict[str, Any]:
    return {
        "id": spec.stamp_id,
        "file": f"{spec.stamp_id}.pstamp",
        "title": spec.title,
        "relief_class": "calm_lowland",
        "provenance": {
            "location": spec.location,
            "source": spec.data_source,
            "license": "Public Domain / Open Data (AWS Terrain Tiles — USGS 3DEP Airborne Lidar)",
            "lat": spec.lat,
            "lon": spec.lon,
            "zoom": spec.zoom,
            "raw_px_m": stats["raw_px_m"],
            "raw_elevation_min_m": stats["raw_min_m"],
            "raw_elevation_max_m": stats["raw_max_m"],
            "raw_relief_m": stats["raw_relief_m"],
            "flat_fraction": stats["flat_fraction"],
            "p50_slope_deg": stats["p50_slope_deg"],
            "p95_slope_deg": stats["p95_slope_deg"],
        },
        "format": {
            "magic": "PSTAMP01",
            "width": resolution,
            "height": resolution,
            "physical_span_m": spec.target_span_m,
            "texel_size_m": stats["out_px_m"],
            "min_delta_m": exp_info["min_delta_m"],
            "max_delta_m": exp_info["max_delta_m"],
            "delta_relief_m": exp_info["delta_relief_m"],
            "quant_step_mm": exp_info["quant_step_mm"],
            "detrend_mode": spec.detrend_mode,
            "radial_feather_c2": [0.68, 0.98],
            "file_bytes": exp_info["file_bytes"],
            "biome_mask": exp_info["biome_mask_hex"],
            "flags": exp_info["flags_hex"],
            "channels": {
                "height": "uint16 normalized [minDeltaM, maxDeltaM]",
                "R": "moist_swale_creek_flow (low-relief MFD+D8+hollows)",
                "G": "alluvial_soil_sand_deposition (gentle-slope routed wash & benches)",
                "B": "sunny_dry_ridge_crest (multi-scale positive TPI)",
                "A": "rock_strata_suppressed (0.0 for calm lowlands)",
            },
            "mask_p95": exp_info["mask_p95"],
        },
        "arden_placement": {
            "relief_class": "calm_lowland",
            "biome_weights": spec.biome_weights,
            "recommended_scale_range": list(spec.recommended_scale_range),
            "recommended_height_gain": spec.recommended_height_gain,
        },
    }


def update_arden_manifest(new_calm_entries: list[dict[str, Any]], resolution: int) -> None:
    """Append the 4 calm lowland entries while preserving all 10 existing highland entries untouched."""
    if not MANIFEST_PATH.is_file():
        raise FileNotFoundError(f"Expected existing Arden manifest at {MANIFEST_PATH}")

    existing_manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    existing_by_id: dict[str, dict[str, Any]] = {e["id"]: e for e in existing_manifest.get("stamps", [])}

    merged_entries: list[dict[str, Any]] = []
    for hid in PROTECTED_ARDEN_HIGHLAND_IDS:
        if hid not in existing_by_id:
            raise RuntimeError(f"Missing expected existing Arden highland stamp '{hid}' in {MANIFEST_PATH}")
        # Preserve all existing fields verbatim and tag clearly with relief_class = dramatic_highland
        orig = existing_by_id[hid]
        tagged: dict[str, Any] = {}
        for k, v in orig.items():
            tagged[k] = v
            if k == "title" and "relief_class" not in orig:
                tagged["relief_class"] = "dramatic_highland"
        tagged["relief_class"] = "dramatic_highland"
        if "arden_placement" in tagged and isinstance(tagged["arden_placement"], dict):
            placement = dict(tagged["arden_placement"])
            placement["relief_class"] = "dramatic_highland"
            tagged["arden_placement"] = placement
        merged_entries.append(tagged)

    # Append the 4 new calm lowland entries
    merged_entries.extend(new_calm_entries)

    total_bytes = sum(int(e["format"]["file_bytes"]) for e in merged_entries)
    updated_manifest = {
        "schema_version": existing_manifest.get("schema_version", 1),
        "planet": existing_manifest.get("planet", "Arden"),
        "archetype": existing_manifest.get("archetype", "Earthlike"),
        "stamp_count": len(merged_entries),
        "relief_class_counts": {
            "dramatic_highland": len(PROTECTED_ARDEN_HIGHLAND_IDS),
            "calm_lowland": len(new_calm_entries),
        },
        "resolution": resolution,
        "total_disk_bytes": total_bytes,
        "total_ram_base_mib": round(total_bytes / (1024 * 1024), 2),
        "total_ram_mipped_mib": round((total_bytes * 4.0 / 3.0) / (1024 * 1024), 2),
        "stamps": merged_entries,
    }
    MANIFEST_PATH.write_text(json.dumps(updated_manifest, indent=2) + "\n", encoding="utf-8")
    print(
        f"[manifest] Updated {MANIFEST_PATH.relative_to(REPO_ROOT)} "
        f"({len(merged_entries)} stamps: 10 dramatic_highland + 4 calm_lowland, "
        f"{updated_manifest['total_ram_base_mib']:.2f} MiB base / "
        f"{updated_manifest['total_ram_mipped_mib']:.2f} MiB mipped)"
    )


# ---------------------------------------------------------------------------
# Main Pipeline
# ---------------------------------------------------------------------------

def fetch_calm_tiles(stamps: list[CalmStampSpec]) -> None:
    arden.fetch_all_tiles([s.to_arden_spec() for s in stamps])


def process_calm_stamps(stamps: list[CalmStampSpec], resolution: int) -> None:
    STAMPS_OUT_DIR.mkdir(parents=True, exist_ok=True)
    GEN_OUT_DIR.mkdir(parents=True, exist_ok=True)

    records: list[dict[str, Any]] = []
    calm_manifest_entries: list[dict[str, Any]] = []
    t_total = time.time()
    pad_px = max(resolution // 8, 96)

    for spec in stamps:
        assert spec.stamp_id not in PROTECTED_ARDEN_HIGHLAND_IDS, (
            f"Refusing to overwrite protected highland stamp {spec.stamp_id}!"
        )
        t0 = time.time()
        print(f"\n[build] === [CALM LOWLAND] {spec.stamp_id} ({spec.title}) ===")
        dem_pad, px_m, stats = stitch_calm_dem_padded(spec, out_size=resolution, pad_px=pad_px)
        print(
            f"  stitched {dem_pad.shape[0]}x{dem_pad.shape[1]} padded DEM @ {px_m:.2f} m/px "
            f"(relief={stats['raw_relief_m']:.1f} m, min={stats['raw_min_m']:.1f} m, max={stats['raw_max_m']:.1f} m, "
            f"p50slp={stats['p50_slope_deg']}°, p95slp={stats['p95_slope_deg']}°, flat={stats['flat_fraction']*100:.1f}%)"
        )

        # Run low-relief calm geomorphology & erosion-mask pipeline on padded un-feathered DEM
        masks_pad = compute_calm_erosion_masks(dem_pad, px_m, spec)

        dem_core = dem_pad[pad_px : pad_px + resolution, pad_px : pad_px + resolution]
        masks_raw = {
            k: masks_pad[k][pad_px : pad_px + resolution, pad_px : pad_px + resolution]
            for k in ("flow", "talus", "wear", "strata")
        }

        # Plane detrend + C2 quintic radial feathering (0.68 -> 0.98)
        delta_h, masks_feathered, window = arden.detrend_and_feather(dem_core, masks_raw, spec.detrend_mode)

        # Verify border is exactly zero (seamless spherical stamping!)
        border_max = max(
            float(np.max(np.abs(delta_h[0, :]))),
            float(np.max(np.abs(delta_h[-1, :]))),
            float(np.max(np.abs(delta_h[:, 0]))),
            float(np.max(np.abs(delta_h[:, -1]))),
        )
        assert border_max < 1e-6, f"Non-zero border on {spec.stamp_id}: {border_max}"

        # Export binary PSTAMP01
        biome_mask = arden.encode_biome_mask(spec.biome_weights)
        pstamp_path = STAMPS_OUT_DIR / f"{spec.stamp_id}.pstamp"
        exp_info = arden.write_pstamp(
            pstamp_path,
            delta_h,
            masks_feathered,
            physical_span_m=spec.target_span_m,
            biome_mask=biome_mask,
        )

        # Round-trip decode verification
        _, h_rt, m_rt = arden.read_pstamp(pstamp_path)
        max_err = float(np.max(np.abs(h_rt - delta_h)))
        assert max_err < 0.01, f"Quantization error too high on calm stamp {spec.stamp_id}: {max_err}"
        assert int(m_rt[:, :, 3].max()) == 0, f"Expected 0 rock strata on calm stamp {spec.stamp_id}!"

        hillshade_rgb = render_calm_hillshade_rgb(delta_h, px_m, window, spec.preview_hillshade_exag)
        overlay_rgb = render_calm_erosion_overlay_rgb(delta_h, px_m, masks_feathered, spec.preview_hillshade_exag)
        biome_pbr_rgb = render_calm_biome_pbr(delta_h, px_m, masks_feathered, window, spec)

        elapsed = time.time() - t0
        mm = exp_info["mask_p95"]
        print(
            f"  exported {pstamp_path.name} ({exp_info['file_bytes']/(1024*1024):.2f} MiB, "
            f"delta=[{exp_info['min_delta_m']:+.1f}, {exp_info['max_delta_m']:+.1f}] m, "
            f"err={max_err*1000:.2f} mm, biome={exp_info['biome_mask_hex']}, "
            f"p95[F={mm['flow']:.2f}, G={mm['talus']:.2f}, B={mm['wear']:.2f}, A={mm['strata']:.2f}]) in {elapsed:.1f}s"
        )

        calm_manifest_entries.append(build_calm_manifest_entry(spec, resolution, stats, exp_info))
        records.append(
            {
                "spec": spec,
                "stats": stats,
                "export": exp_info,
                "hillshade_rgb": hillshade_rgb,
                "overlay_rgb": overlay_rgb,
                "biome_pbr_rgb": biome_pbr_rgb,
            }
        )

    update_arden_manifest(calm_manifest_entries, resolution=resolution)
    build_calm_stamps_sheet(records, PROOF_SHEET_PATH)
    print(f"\n[done] Arden 4 calm-biome low-relief stamps baked & verified in {time.time() - t_total:.1f}s.")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Build Arden's 4 Calm-Biome Low-Relief Real-Lidar .pstamp assets (10 -> 14 stamps total)."
    )
    parser.add_argument("--fetch-only", action="store_true", help="Only download/cache raw USGS 3DEP z15 tiles.")
    parser.add_argument("--process-only", action="store_true", help="Only bake cached tiles offline.")
    parser.add_argument(
        "--resolution",
        type=int,
        default=1024,
        choices=(1024, 2048),
        help="Output stamp resolution in pixels (default: 1024 -> 6.00 MiB/stamp).",
    )
    args = parser.parse_args()

    if not args.process_only:
        fetch_calm_tiles(ARDEN_CALM_STAMPS)
    if not args.fetch_only:
        process_calm_stamps(ARDEN_CALM_STAMPS, resolution=args.resolution)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
