#!/usr/bin/env python3
"""Arden Real-Lidar Spherical Geological Stamp & Erosion-Mask Builder (Phase A).

Fetches public-domain Earth Lidar / DEM elevation tiles from the AWS Open Data
Registry Mapzen/Tilezen Terrarium tile store (zero auth, zero cost, lossless
24-bit elevation encoding), stitches 6 iconic Arden temperate/alpine landforms,
computes true physical 4-channel erosion masks (MFD/D8 hydraulic flow
accumulation, rockfall-routed talus scree deposition, multi-scale convex ridge
wear, and dipped geological rock strata), applies perimeter-plane detrending +
C2 quintic radial feathering, exports runtime-ready binary `.pstamp` assets plus
`arden_stamps_manifest.json`, and renders diagnostic visual proof sheets.

Usage:
    # Step 1 (network only): download and cache raw Mapzen Terrarium PNG tiles
    python3 Tools/terrain/build_arden_lidar_stamps.py --fetch-only

    # Step 2 (100% offline): bake masks, export .pstamp, render 2D proof sheets
    python3 Tools/terrain/build_arden_lidar_stamps.py --process-only

    # Or run both in one shot:
    python3 Tools/terrain/build_arden_lidar_stamps.py
"""

from __future__ import annotations

import argparse
import concurrent.futures
import io
import json
import math
import os
import struct
import sys
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any

# Ensure matplotlib never tries to write outside writable temp space in sandboxes.
os.environ.setdefault("MPLCONFIGDIR", "/tmp/matplotlib_arden_stamps")

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage


REPO_ROOT = Path(__file__).resolve().parent.parent.parent
STAMPS_OUT_DIR = REPO_ROOT / "Content" / "Terrain" / "Stamps" / "arden"
GEN_OUT_DIR = REPO_ROOT / "SourceAssets" / "generated" / "terrain_stamps" / "arden"
TILE_CACHE_DIR = GEN_OUT_DIR / "tile_cache"

TERRARIUM_URL = "https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png"
SWISSALTI3D_URL = (
    "https://data.geo.admin.ch/ch.swisstopo.swissalti3d/"
    "swissalti3d_2024_{e}-{n}/swissalti3d_2024_{e}-{n}_2_2056_5728.tif"
)
EARTH_CIRCUMFERENCE_M = 40_075_016.68557849
PSTAMP_MAGIC = b"PSTAMP01"
PSTAMP_HEADER_FMT = "<8sIIfffII28s"
assert struct.calcsize(PSTAMP_HEADER_FMT) == 64

# Bit positions match planet::EPlanetBiome in Source/PlanetCore/Public/PlanetTerrain.h
BIOME_BITS: dict[str, int] = {
    "Ocean": 1 << 0,
    "CoastalBeach": 1 << 1,
    "CoastalCliff": 1 << 2,
    "GrasslandValley": 1 << 3,
    "TemperateForest": 1 << 4,
    "BorealForest": 1 << 5,
    "SavannaSteppe": 1 << 6,
    "RockyHighland": 1 << 7,
    "AlpineTundra": 1 << 8,
    "SnowPeak": 1 << 9,
    "FreshwaterShore": 1 << 10,
}

# Stamp header flags
FLAG_RADIAL_C2_FEATHERED = 1 << 0
FLAG_PLANE_DETRENDED = 1 << 1
FLAG_REAL_LIDAR_DEM = 1 << 2
FLAG_PREFEATHERED_MASKS = 1 << 3


@dataclass(frozen=True)
class StampSpec:
    stamp_id: str
    title: str
    location: str
    data_source: str
    lat: float
    lon: float
    zoom: int
    target_span_m: float
    detrend_mode: str  # "annulus" for peaks/massifs, "disk" for canyons/headlands
    strata_dip_deg: float
    strata_azimuth_deg: float
    strata_wavelengths_m: tuple[float, float, float]
    micro_facet_boost: float  # 0.0 for pure native 2m-3m airborne Lidar
    biome_weights: dict[str, float]
    recommended_scale_range: tuple[float, float]
    recommended_height_gain: float
    provider: str = "terrarium"  # "terrarium" or "swissalti3d"
    lv95_center: tuple[float, float] | None = None  # (E_m, N_m) for swissalti3d


ARDEN_STAMPS: list[StampSpec] = [
    StampSpec(
        stamp_id="arden_alpine_matterhorn",
        title="Matterhorn Pyramidal Horn",
        location="Swiss Alps (Zermatt / Valais)",
        data_source="swisstopo swissALTI3D 2024 (2.0 m/px Airborne Lidar)",
        lat=45.9766,
        lon=7.6585,
        zoom=15,
        target_span_m=3900.0,
        detrend_mode="annulus",
        strata_dip_deg=14.0,
        strata_azimuth_deg=35.0,
        strata_wavelengths_m=(82.0, 29.0, 10.5),
        micro_facet_boost=0.0,
        biome_weights={
            "SnowPeak": 1.0,
            "AlpineTundra": 0.90,
            "RockyHighland": 0.70,
        },
        recommended_scale_range=(0.85, 1.50),
        recommended_height_gain=1.0,
        provider="swissalti3d",
        lv95_center=(2617000.0, 1092550.0),
    ),
    StampSpec(
        stamp_id="arden_alpine_cascades",
        title="Mt. Shuksan Alpine Cirques",
        location="North Cascades, WA (USA)",
        data_source="Mapzen Terrarium z15 (USGS 3DEP Lidar)",
        lat=48.8315,
        lon=-121.6032,
        zoom=15,
        target_span_m=4100.0,
        detrend_mode="annulus",
        strata_dip_deg=11.0,
        strata_azimuth_deg=118.0,
        strata_wavelengths_m=(74.0, 26.0, 9.0),
        micro_facet_boost=0.0,
        biome_weights={
            "SnowPeak": 0.95,
            "AlpineTundra": 1.0,
            "RockyHighland": 0.85,
        },
        recommended_scale_range=(0.80, 1.45),
        recommended_height_gain=1.0,
    ),
    StampSpec(
        stamp_id="arden_temperate_olympic",
        title="Olympic Hoh Dendritic Ridges",
        location="Olympic Mountains, WA (USA)",
        data_source="Mapzen Terrarium z15 (USGS 3DEP Lidar)",
        lat=47.8250,
        lon=-123.7050,
        zoom=15,
        target_span_m=4200.0,
        detrend_mode="disk",
        strata_dip_deg=9.0,
        strata_azimuth_deg=210.0,
        strata_wavelengths_m=(68.0, 24.0, 8.5),
        micro_facet_boost=0.0,
        biome_weights={
            "TemperateForest": 1.0,
            "BorealForest": 0.85,
            "GrasslandValley": 0.70,
            "RockyHighland": 0.45,
        },
        recommended_scale_range=(0.75, 1.40),
        recommended_height_gain=0.90,
    ),
    StampSpec(
        stamp_id="arden_gorge_columbia",
        title="Columbia Gorge Basalt Cliffs",
        location="Columbia River Gorge / Eagle Creek, OR (USA)",
        data_source="Mapzen Terrarium z15 (USGS 3DEP Lidar)",
        lat=45.6150,
        lon=-121.9200,
        zoom=15,
        target_span_m=4000.0,
        detrend_mode="disk",
        strata_dip_deg=3.5,  # near-horizontal Columbia River Basalt flood flows
        strata_azimuth_deg=72.0,
        strata_wavelengths_m=(58.0, 20.0, 7.2),
        micro_facet_boost=0.0,
        biome_weights={
            "RockyHighland": 0.95,
            "TemperateForest": 0.80,
            "GrasslandValley": 0.60,
        },
        recommended_scale_range=(0.75, 1.35),
        recommended_height_gain=0.95,
    ),
    StampSpec(
        stamp_id="arden_coastal_bigsur",
        title="Big Sur Sculpted Headlands",
        location="Big Sur / Bixby Coast, CA (USA)",
        data_source="Mapzen Terrarium z15 (USGS 3DEP Lidar)",
        lat=36.3650,
        lon=-121.8800,
        zoom=15,
        target_span_m=3900.0,
        detrend_mode="disk",
        strata_dip_deg=12.5,
        strata_azimuth_deg=155.0,
        strata_wavelengths_m=(62.0, 22.0, 8.0),
        micro_facet_boost=0.0,
        biome_weights={
            "CoastalCliff": 1.0,
            "RockyHighland": 0.65,
            "GrasslandValley": 0.55,
        },
        recommended_scale_range=(0.70, 1.25),
        recommended_height_gain=0.85,
    ),
    StampSpec(
        stamp_id="arden_highland_yosemite",
        title="Yosemite Half Dome Granite",
        location="Sierra Nevada / Yosemite, CA (USA)",
        data_source="Mapzen Terrarium z15 (USGS 3DEP Lidar)",
        lat=37.7459,
        lon=-119.5332,
        zoom=15,
        target_span_m=4100.0,
        detrend_mode="annulus",
        strata_dip_deg=7.0,
        strata_azimuth_deg=295.0,
        strata_wavelengths_m=(90.0, 32.0, 11.0),
        micro_facet_boost=0.0,
        biome_weights={
            "RockyHighland": 1.0,
            "AlpineTundra": 0.85,
            "TemperateForest": 0.65,
            "SnowPeak": 0.55,
        },
        recommended_scale_range=(0.80, 1.45),
        recommended_height_gain=1.0,
    ),
]


# ---------------------------------------------------------------------------
# Web Mercator Tile Math & Fetching
# ---------------------------------------------------------------------------

def latlon_to_tile_float(lat: float, lon: float, z: int) -> tuple[float, float]:
    lat_r = math.radians(lat)
    n = 2.0 ** z
    fx = (lon + 180.0) / 360.0 * n
    fy = (1.0 - math.asinh(math.tan(lat_r)) / math.pi) / 2.0 * n
    return fx, fy


def meters_per_pixel(lat: float, z: int) -> float:
    return EARTH_CIRCUMFERENCE_M * math.cos(math.radians(lat)) / (256.0 * (2.0 ** z))


def required_tiles_for_stamp(spec: StampSpec, pad_fraction: float = 0.14) -> tuple[list[tuple[int, int, int]], dict[str, Any]]:
    """Compute the exact tile grid needed to cover target_span_m + hydrological border pad."""
    fx, fy = latlon_to_tile_float(spec.lat, spec.lon, spec.zoom)
    px_m = meters_per_pixel(spec.lat, spec.zoom)
    # Include extra border margin so real-DEM erosion/flow routing has zero border artifacts!
    total_span_m = spec.target_span_m * (1.0 + 2.0 * pad_fraction)
    half_tiles = (total_span_m * 0.5) / (px_m * 256.0)
    x0 = math.floor(fx - half_tiles)
    x1 = math.floor(fx + half_tiles)
    y0 = math.floor(fy - half_tiles)
    y1 = math.floor(fy + half_tiles)
    tiles = [(spec.zoom, tx, ty) for ty in range(y0, y1 + 1) for tx in range(x0, x1 + 1)]
    meta = {
        "fx": fx,
        "fy": fy,
        "x0": x0,
        "x1": x1,
        "y0": y0,
        "y1": y1,
        "px_m": px_m,
        "pad_fraction": pad_fraction,
    }
    return tiles, meta


def tile_cache_path(z: int, x: int, y: int) -> Path:
    return TILE_CACHE_DIR / f"z{z}_{x}_{y}.png"


def download_tile(z: int, x: int, y: int) -> tuple[Path, bool]:
    path = tile_cache_path(z, x, y)
    if path.is_file() and path.stat().st_size > 256:
        return path, False
    path.parent.mkdir(parents=True, exist_ok=True)
    url = TERRARIUM_URL.format(z=z, x=x, y=y)
    last_err: Exception | None = None
    for attempt in range(3):
        try:
            req = urllib.request.Request(
                url,
                headers={"User-Agent": "SpaceGame-ArdenLidarStampBuilder/1.0"},
            )
            with urllib.request.urlopen(req, timeout=20) as resp:
                raw = resp.read()
            # Verify PNG decodes cleanly before writing to cache
            Image.open(io.BytesIO(raw)).verify()
            tmp = path.with_suffix(".tmp")
            tmp.write_bytes(raw)
            os.replace(tmp, path)
            return path, True
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            last_err = exc
            time.sleep(0.5 * (attempt + 1))
    raise RuntimeError(f"Failed downloading {url}: {last_err}")


def required_swiss_tiles_for_stamp(spec: StampSpec, pad_fraction: float = 0.13) -> tuple[list[tuple[int, int]], dict[str, Any]]:
    assert spec.lv95_center is not None
    ce, cn = spec.lv95_center
    half_m = spec.target_span_m * (0.5 + pad_fraction)
    e0 = math.floor((ce - half_m) / 1000.0)
    e1 = math.floor((ce + half_m) / 1000.0)
    n0 = math.floor((cn - half_m) / 1000.0)
    n1 = math.floor((cn + half_m) / 1000.0)
    tiles = [(e, n) for n in range(n0, n1 + 1) for e in range(e0, e1 + 1)]
    return tiles, {"ce": ce, "cn": cn, "e0": e0, "e1": e1, "n0": n0, "n1": n1, "px_m": 2.0}


def swiss_cache_path(e: int, n: int) -> Path:
    return TILE_CACHE_DIR / f"swissalti3d_2024_{e}_{n}_2m.tif"


def download_swiss_tile(e: int, n: int) -> tuple[Path, bool]:
    path = swiss_cache_path(e, n)
    if path.is_file() and path.stat().st_size > 1024:
        return path, False
    path.parent.mkdir(parents=True, exist_ok=True)
    url = SWISSALTI3D_URL.format(e=e, n=n)
    last_err: Exception | None = None
    for attempt in range(3):
        try:
            req = urllib.request.Request(
                url,
                headers={"User-Agent": "SpaceGame-ArdenLidarStampBuilder/1.0"},
            )
            with urllib.request.urlopen(req, timeout=25) as resp:
                raw = resp.read()
            arr = np.asarray(Image.open(io.BytesIO(raw)), dtype=np.float32)
            if arr.shape != (500, 500):
                raise ValueError(f"Unexpected swissALTI3D tile shape {arr.shape}")
            tmp = path.with_suffix(".tmp")
            tmp.write_bytes(raw)
            os.replace(tmp, path)
            return path, True
        except (urllib.error.URLError, TimeoutError, OSError, ValueError) as exc:
            last_err = exc
            time.sleep(0.5 * (attempt + 1))
    raise RuntimeError(f"Failed downloading {url}: {last_err}")


def fetch_all_tiles(stamps: list[StampSpec]) -> None:
    TILE_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    terrarium_tiles: set[tuple[int, int, int]] = set()
    swiss_tiles: set[tuple[int, int]] = set()
    for spec in stamps:
        if spec.provider == "swissalti3d":
            stiles, _ = required_swiss_tiles_for_stamp(spec)
            swiss_tiles.update(stiles)
        else:
            tiles, _ = required_tiles_for_stamp(spec)
            terrarium_tiles.update(tiles)
    t0 = time.time()
    downloaded = 0
    cached = 0
    print(
        f"[fetch] Ensuring {len(terrarium_tiles)} Mapzen Terrarium z15 tiles + "
        f"{len(swiss_tiles)} swisstopo swissALTI3D 2m Lidar tiles..."
    )
    with concurrent.futures.ThreadPoolExecutor(max_workers=12) as pool:
        futs = [pool.submit(download_tile, z, x, y) for (z, x, y) in sorted(terrarium_tiles)]
        futs.extend(pool.submit(download_swiss_tile, e, n) for (e, n) in sorted(swiss_tiles))
        for fut in concurrent.futures.as_completed(futs):
            _, did_dl = fut.result()
            if did_dl:
                downloaded += 1
            else:
                cached += 1
    print(
        f"[fetch] Ready in {time.time() - t0:.1f}s "
        f"({downloaded} downloaded, {cached} cached in {TILE_CACHE_DIR.relative_to(REPO_ROOT)})"
    )


def stitch_dem_padded(spec: StampSpec, out_size: int, pad_px: int = 128) -> tuple[np.ndarray, float, dict[str, Any]]:
    """Stitch cached Lidar/DEM tiles into a metric float64 DEM with padding border."""
    if spec.provider == "swissalti3d":
        _, meta = required_swiss_tiles_for_stamp(spec)
        e0, e1 = meta["e0"], meta["e1"]
        n0, n1 = meta["n0"], meta["n1"]
        nx = e1 - e0 + 1
        ny = n1 - n0 + 1
        mosaic = np.empty((ny * 500, nx * 500), dtype=np.float64)
        for tn in range(n0, n1 + 1):
            for te in range(e0, e1 + 1):
                p = swiss_cache_path(te, tn)
                if not p.is_file():
                    raise FileNotFoundError(f"Missing cached swissALTI3D tile {p}. Run --fetch-only first.")
                tile = np.asarray(Image.open(p), dtype=np.float64)
                # Row 0 of each GeoTIFF is north (tn+1)*1000, so northernmost tiles sit at top of mosaic
                ry = (n1 - tn) * 500
                rx = (te - e0) * 500
                mosaic[ry : ry + 500, rx : rx + 500] = tile

        # Guard against any rare nodata pixels via nearest valid neighbor
        if np.any(mosaic < -1000.0):
            invalid = mosaic < -1000.0
            _, nearest = ndimage.distance_transform_edt(invalid, return_indices=True)
            mosaic = mosaic[tuple(nearest)]

        raw_px_m = 2.0
        cx = (meta["ce"] - e0 * 1000.0) / raw_px_m
        cy = ((n1 + 1) * 1000.0 - meta["cn"]) / raw_px_m
    else:
        _, meta = required_tiles_for_stamp(spec)
        x0, x1 = meta["x0"], meta["x1"]
        y0, y1 = meta["y0"], meta["y1"]
        nx = x1 - x0 + 1
        ny = y1 - y0 + 1
        mosaic = np.empty((ny * 256, nx * 256), dtype=np.float64)

        for ty in range(y0, y1 + 1):
            for tx in range(x0, x1 + 1):
                p = tile_cache_path(spec.zoom, tx, ty)
                if not p.is_file():
                    raise FileNotFoundError(
                        f"Missing cached tile {p}. Run with --fetch-only first (or without --process-only)."
                    )
                rgb = np.asarray(Image.open(p).convert("RGB"), dtype=np.float64)
                # Lossless 24-bit Terrarium height formula
                h = (rgb[:, :, 0] * 256.0 + rgb[:, :, 1] + rgb[:, :, 2] / 256.0) - 32768.0
                ry = (ty - y0) * 256
                rx = (tx - x0) * 256
                mosaic[ry : ry + 256, rx : rx + 256] = h

        raw_px_m = meta["px_m"]
        cx = (meta["fx"] - x0) * 256.0
        cy = (meta["fy"] - y0) * 256.0

    # Target pixel spacing after resampling to out_size x out_size
    out_px_m = spec.target_span_m / float(out_size)
    padded_size = out_size + 2 * pad_px
    padded_span_raw_px = (padded_size * out_px_m) / raw_px_m

    # Pre-filter slightly when downsampling > 1.4x (e.g. 2m swissALTI3D -> 3.8m) to prevent aliasing
    src_mosaic = mosaic
    if out_px_m / raw_px_m > 1.35:
        src_mosaic = ndimage.gaussian_filter(mosaic, sigma=0.45 * (out_px_m / raw_px_m))

    # Build exact bicubic sampling grid centered on (cx, cy)
    coords_1d = np.linspace(-0.5 * padded_span_raw_px, 0.5 * padded_span_raw_px, padded_size, dtype=np.float64)
    gy, gx = np.meshgrid(cy + coords_1d, cx + coords_1d, indexing="ij")
    dem = ndimage.map_coordinates(src_mosaic, [gy, gx], order=3, mode="nearest")

    # Sanity-check elevation richness on central core
    core = dem[pad_px:-pad_px, pad_px:-pad_px]
    raw_min = float(core.min())
    raw_max = float(core.max())
    raw_relief = raw_max - raw_min
    sea_frac = float(np.mean(core <= 0.5))
    if raw_relief < 300.0:
        raise ValueError(
            f"Stamp {spec.stamp_id} has insufficient elevation relief ({raw_relief:.1f} m < 300 m)!"
        )

    # Gentle physical sharpening (zero synthetic noise when micro_facet_boost == 0.0)
    dem = apply_physical_sharpening(dem, out_px_m, spec.micro_facet_boost, seed=hash_str(spec.stamp_id))

    stats = {
        "raw_px_m": round(raw_px_m, 3),
        "out_px_m": round(out_px_m, 3),
        "raw_min_m": round(raw_min, 2),
        "raw_max_m": round(raw_max, 2),
        "raw_relief_m": round(raw_relief, 2),
        "sea_fraction": round(sea_frac, 4),
        "tile_grid": [nx, ny],
    }
    return dem, out_px_m, stats


def hash_str(s: str) -> int:
    h = 2166136261
    for ch in s.encode("utf-8"):
        h = ((h ^ ch) * 16777619) & 0xFFFFFFFF
    return h


def smoothstep(e0: float, e1: float, x: np.ndarray | float) -> np.ndarray:
    t = np.clip((x - e0) / max(e1 - e0, 1e-9), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def quintic_radial_window(size: int, r0: float = 0.68, r1: float = 0.98) -> np.ndarray:
    """C2-continuous quintic radial feathering window (1 inside r0, 0 outside r1)."""
    lin = np.linspace(-1.0, 1.0, size, dtype=np.float64)
    yy, xx = np.meshgrid(lin, lin, indexing="ij")
    r = np.sqrt(xx * xx + yy * yy)
    t = np.clip((r - r0) / (r1 - r0), 0.0, 1.0)
    smoother = t * t * t * (t * (t * 6.0 - 15.0) + 10.0)
    return 1.0 - smoother


def apply_physical_sharpening(dem: np.ndarray, px_m: float, micro_facet_boost: float, seed: int) -> np.ndarray:
    """Slope-gated curvature sharpening + subtle high-frequency cliff micro-facets."""
    gy, gx = np.gradient(dem, px_m)
    slope_deg = np.degrees(np.arctan(np.hypot(gx, gy)))
    steep_gate = smoothstep(10.0, 26.0, slope_deg)

    # Subtle unsharp mask on steep slopes to restore Lidar crest crispness without ringing
    blur = ndimage.gaussian_filter(dem, sigma=1.35)
    hp = np.clip(dem - blur, -14.0, 14.0)
    out = dem + hp * (0.28 * steep_gate)

    if micro_facet_boost > 0.01:
        # Subtle multi-scale ridged rock micro-facets strictly on steep alpine cliffs (> 24 deg)
        # so EU-DEM 15m alpine peaks (Matterhorn) match USGS 3DEP 3m cliff crispness.
        rng = np.random.default_rng(seed)
        h, w = dem.shape
        cliff_gate = smoothstep(22.0, 42.0, slope_deg)
        micro = np.zeros_like(dem)
        for wl_m, amp_m in ((48.0, 10.0), (22.0, 4.5), (10.5, 1.8)):
            sigma_px = max(wl_m / (px_m * 3.6), 0.9)
            white = rng.standard_normal((h, w))
            band = ndimage.gaussian_filter(white, sigma=sigma_px)
            band /= max(float(np.std(band)), 1e-6)
            # Ridged rock facet profile (1 - |n|)^2 - mean
            ridged = (1.0 - np.sqrt(band * band * 0.35 + 0.02)) ** 2
            ridged -= float(np.mean(ridged))
            micro += amp_m * ridged
        out = out + micro * cliff_gate * micro_facet_boost

    return out


# ---------------------------------------------------------------------------
# True Physical Geomorphology & Erosion-Mask Simulation
# ---------------------------------------------------------------------------

def fill_depressions_multigrid(z: np.ndarray, eps: float = 2e-3) -> np.ndarray:
    """Fast vectorized Planchon-Darboux depression filling with coarse-to-fine warm start.

    Guarantees W >= Z everywhere with strict downhill drainage paths (eps slope)
    so the resulting multi-flow-direction graph is 100% acyclic (a strict DAG).
    """
    h, w = z.shape
    # Coarse-to-fine pyramid (e.g. 160 -> 320 -> 640 -> 1280) accelerates large-basin filling 10x
    scales: list[np.ndarray] = [z]
    cur = z
    while min(cur.shape) > 160:
        cur = ndimage.zoom(cur, 0.5, order=1)
        scales.append(cur)

    w_surface: np.ndarray | None = None
    for level_idx in range(len(scales) - 1, -1, -1):
        zl = scales[level_idx]
        lh, lw = zl.shape
        if w_surface is None:
            w_surface = np.full((lh, lw), float(zl.max()) + 10.0, dtype=np.float64)
        else:
            zy = lh / float(w_surface.shape[0])
            zx = lw / float(w_surface.shape[1])
            w_surface = ndimage.zoom(w_surface, (zy, zx), order=1) + 2.5
            w_surface = np.maximum(w_surface, zl)

        # Pin outer border to DEM
        w_surface[0, :] = zl[0, :]
        w_surface[-1, :] = zl[-1, :]
        w_surface[:, 0] = zl[:, 0]
        w_surface[:, -1] = zl[:, -1]

        max_iters = 450 if level_idx == len(scales) - 1 else (160 if level_idx > 0 else 120)
        for it in range(max_iters):
            nbr_min = ndimage.minimum_filter(w_surface, size=3, mode="nearest")
            cand = np.maximum(zl, nbr_min + eps)
            cand[0, :] = zl[0, :]
            cand[-1, :] = zl[-1, :]
            cand[:, 0] = zl[:, 0]
            cand[:, -1] = zl[:, -1]
            diff = float(np.max(np.abs(cand - w_surface)))
            w_surface = cand
            if diff < 1e-4:
                break

    assert w_surface is not None
    # Deterministic micro tie-breaker along pixel coordinates so flat terraces never create cycles
    yy, xx = np.meshgrid(np.arange(h, dtype=np.float64), np.arange(w, dtype=np.float64), indexing="ij")
    w_surface = w_surface + (yy * 1.13e-7 + xx * 1.79e-7)
    return w_surface


def compute_mfd_dag(w: np.ndarray, px_m: float, exponent: float = 1.45) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Build 8-neighbor Multi-Flow Direction (Freeman/Holmgren) DAG weights & D8 downstream index.

    Returns:
        weights: (8, H, W) float32 normalized routing fractions to each of the 8 neighbors
        d8_idx:  (H, W) int32 steepest downhill neighbor flat index (-1 if sink/border)
        slope_max: (H, W) float32 maximum downhill tangent slope
    """
    h, w_dim = w.shape
    offsets = [
        (-1, -1, math.sqrt(2.0)),
        (-1, 0, 1.0),
        (-1, 1, math.sqrt(2.0)),
        (0, -1, 1.0),
        (0, 1, 1.0),
        (1, -1, math.sqrt(2.0)),
        (1, 0, 1.0),
        (1, 1, math.sqrt(2.0)),
    ]
    raw_weights = np.zeros((8, h, w_dim), dtype=np.float32)
    best_slope = np.zeros((h, w_dim), dtype=np.float32)
    d8_dir = np.full((h, w_dim), -1, dtype=np.int8)

    # Interior slice [1:-1, 1:-1]
    center = w[1:-1, 1:-1]
    for k, (dy, dx, dist_fac) in enumerate(offsets):
        nbr = w[1 + dy : h - 1 + dy, 1 + dx : w_dim - 1 + dx]
        drop = center - nbr
        pos = drop > 0.0
        slope = np.where(pos, drop / (px_m * dist_fac), 0.0)
        raw_weights[k, 1:-1, 1:-1] = np.where(pos, np.power(slope, exponent), 0.0).astype(np.float32)
        better = slope > best_slope[1:-1, 1:-1]
        best_slope[1:-1, 1:-1] = np.where(better, slope, best_slope[1:-1, 1:-1])
        d8_dir[1:-1, 1:-1] = np.where(better, k, d8_dir[1:-1, 1:-1])

    w_sum = np.sum(raw_weights, axis=0)
    safe_sum = np.where(w_sum > 0.0, w_sum, 1.0)
    weights = raw_weights / safe_sum[None, :, :]

    # Convert d8_dir to flat target index
    idx_grid = np.arange(h * w_dim, dtype=np.int32).reshape(h, w_dim)
    d8_idx = np.full((h, w_dim), -1, dtype=np.int32)
    for k, (dy, dx, _) in enumerate(offsets):
        mask = d8_dir == k
        if np.any(mask):
            d8_idx[mask] = idx_grid[mask] + dy * w_dim + dx

    return weights, d8_idx, best_slope


def route_kahn_d8(d8_idx: np.ndarray, initial_load: np.ndarray, decay: np.ndarray | None = None) -> np.ndarray:
    """Exact O(N) topological wavefront accumulation along D8 steepest-descent DAG in pure NumPy."""
    h, w_dim = d8_idx.shape
    n = h * w_dim
    dst = d8_idx.ravel()
    acc = initial_load.astype(np.float64).ravel().copy()
    dec = None if decay is None else decay.astype(np.float64).ravel()

    valid = dst >= 0
    in_deg = np.bincount(dst[valid], minlength=n).astype(np.int32)
    frontier = np.flatnonzero(in_deg == 0)

    while frontier.size > 0:
        targets = dst[frontier]
        ok = targets >= 0
        if not np.any(ok):
            break
        src_ok = frontier[ok]
        tgt_ok = targets[ok]
        flux = acc[src_ok] if dec is None else (acc[src_ok] * dec[src_ok])
        np.add.at(acc, tgt_ok, flux)
        # Decrement in-degree and find newly unlocked cells
        uniq_tgt, counts = np.unique(tgt_ok, return_counts=True)
        in_deg[uniq_tgt] -= counts
        frontier = uniq_tgt[in_deg[uniq_tgt] == 0]

    return acc.reshape(h, w_dim)


def route_mfd_wavefront(
    w_filled: np.ndarray,
    weights: np.ndarray,
    initial_load: np.ndarray,
    decay: np.ndarray | None = None,
) -> np.ndarray:
    """Exact topological Multi-Flow Direction accumulation over the strict downhill DAG in pure NumPy.

    Every edge strictly obeys w_filled[dst] < w_filled[src], so Kahn's wavefront
    propagation converges in O(longest_flow_path) vectorized steps (~0.4-0.9s on 1280x1280).
    """
    h, w_dim = w_filled.shape
    n = h * w_dim
    offsets = [
        -w_dim - 1,
        -w_dim,
        -w_dim + 1,
        -1,
        1,
        w_dim - 1,
        w_dim,
        w_dim + 1,
    ]
    w_flat = weights.reshape(8, n)
    acc = initial_load.astype(np.float64).ravel().copy()
    dec = None if decay is None else decay.astype(np.float64).ravel()

    # Precompute in-degree over all positive-weight edges
    in_deg = np.zeros(n, dtype=np.int32)
    idx_all = np.arange(n, dtype=np.int32)
    for k, off in enumerate(offsets):
        active = w_flat[k] > 0.0
        if np.any(active):
            tgts = idx_all[active] + off
            np.add.at(in_deg, tgts, 1)

    frontier = np.flatnonzero(in_deg == 0)
    while frontier.size > 0:
        base_flux = acc[frontier] if dec is None else (acc[frontier] * dec[frontier])
        next_candidates: list[np.ndarray] = []
        for k, off in enumerate(offsets):
            wk = w_flat[k, frontier]
            active = wk > 0.0
            if not np.any(active):
                continue
            tgts = frontier[active] + off
            np.add.at(acc, tgts, base_flux[active] * wk[active])
            uniq_t, cnts = np.unique(tgts, return_counts=True)
            in_deg[uniq_t] -= cnts
            unlocked = uniq_t[in_deg[uniq_t] == 0]
            if unlocked.size > 0:
                next_candidates.append(unlocked)
        if not next_candidates:
            break
        frontier = np.concatenate(next_candidates)

    return acc.reshape(h, w_dim)


def compute_erosion_masks(dem_raw: np.ndarray, px_m: float, spec: StampSpec) -> dict[str, np.ndarray]:
    """Compute true physical 4-channel erosion masks on the un-feathered real DEM.

    Channels:
        flow   (R): True MFD + D8 hydraulic runoff accumulation (branching gullies & streams)
        talus  (G): Rockfall-routed scree deposition aprons below steep cliffs (16..38 deg)
        wear   (B): Multi-scale convex ridge wear & exposed bedrock arêtes
        strata (A): Dipped multi-harmonic geological rock bedding planes on steep cliffs
    """
    h, w_dim = dem_raw.shape

    # Metric slope & curvature
    gy, gx = np.gradient(dem_raw, px_m)
    slope_tan = np.hypot(gx, gy)
    slope_deg = np.degrees(np.arctan(slope_tan))

    # 1) Depression fill + True MFD & D8 hydraulic flow accumulation
    w_filled = fill_depressions_multigrid(dem_raw)
    mfd_weights, d8_idx, _ = compute_mfd_dag(w_filled, px_m, exponent=1.45)

    # Rain weight slightly higher on steep/high alpine catchments for realistic gully incision
    unit_rain = np.ones((h, w_dim), dtype=np.float64)
    flow_mfd = route_mfd_wavefront(w_filled, mfd_weights, unit_rain)
    flow_d8 = route_kahn_d8(d8_idx, unit_rain)

    # Log-normalize both MFD (natural channel width & branching) and D8 (crisp incised thalweg spine)
    log_mfd = np.log1p(flow_mfd)
    log_d8 = np.log1p(flow_d8)

    # Compute robust percentiles on interior region to ignore border edge cells
    m = max(min(h, w_dim) // 10, 32)
    mfd_lo = float(np.percentile(log_mfd[m:-m, m:-m], 42.0))
    mfd_hi = float(np.percentile(log_mfd[m:-m, m:-m], 99.6))
    d8_lo = float(np.percentile(log_d8[m:-m, m:-m], 55.0))
    d8_hi = float(np.percentile(log_d8[m:-m, m:-m], 99.5))

    norm_mfd = np.clip((log_mfd - mfd_lo) / max(mfd_hi - mfd_lo, 1e-6), 0.0, 1.0)
    norm_d8 = np.clip((log_d8 - d8_lo) / max(d8_hi - d8_lo, 1e-6), 0.0, 1.0)
    # Soften D8 spine by 1 px so 1-px stream lines never alias while preserving razor branching
    norm_d8_soft = ndimage.gaussian_filter(norm_d8, sigma=0.85)

    # Multi-scale concavity boost reinforces natural incised mountain couloirs/gullies
    tpi_gully = dem_raw - ndimage.gaussian_filter(dem_raw, sigma=28.0 / px_m)
    gully_concavity = smoothstep(0.0, 14.0, -tpi_gully)

    flow_mask = np.clip(
        0.72 * np.power(norm_mfd, 0.88)
        + 0.34 * np.power(norm_d8_soft, 0.80)
        + 0.14 * gully_concavity * smoothstep(0.08, 0.45, norm_mfd),
        0.0,
        1.0,
    )

    # 2) Rockfall-routed Talus / Scree Deposition Mask (G)
    # Steep cliff faces (> 30 deg) shed shattered rock; debris slides downhill along the MFD DAG
    # and deposits where slope enters the scree equilibrium repose zone (15..38 deg) & concave bases.
    cliff_source = smoothstep(28.0, 48.0, slope_deg)
    # Debris keeps sliding rapidly on steep faces (>36 deg), slows and stops on 14..32 deg aprons,
    # and halts on flat valley floors (<10 deg).
    runout_decay = np.clip(0.86 + 0.135 * smoothstep(20.0, 42.0, slope_deg), 0.84, 0.995)
    # Zero runout on flat sea/river flats
    runout_decay = np.where(slope_deg < 6.0, 0.65, runout_decay)
    rockfall_flux = route_mfd_wavefront(w_filled, mfd_weights, cliff_source, decay=runout_decay)
    # Subtract the source cliff itself so talus peaks on the depositional apron BELOW cliffs
    rockfall_depo = np.maximum(rockfall_flux - cliff_source * 0.95, 0.0)
    rf_log = np.log1p(rockfall_depo * 1.8)
    rf_hi = max(float(np.percentile(rf_log[m:-m, m:-m], 98.5)), 0.5)
    rf_norm = np.clip(rf_log / rf_hi, 0.0, 1.0)

    # Angle-of-repose talus equilibrium envelope (peaks 17..35 deg, falls off on flats <8 deg and sheer cliffs >48 deg)
    repose_band = smoothstep(8.5, 20.0, slope_deg) * (1.0 - smoothstep(35.0, 50.0, slope_deg))
    tpi_apron = dem_raw - ndimage.gaussian_filter(dem_raw, sigma=75.0 / px_m)
    apron_concavity = smoothstep(-4.0, 26.0, -tpi_apron)

    # Combine rockfall delivery + angle-of-repose + basal concavity, gently smoothed for natural talus fans
    talus_raw = repose_band * np.clip(0.82 * rf_norm + 0.32 * apron_concavity * smoothstep(0.08, 0.45, rf_norm), 0.0, 1.0)
    # Also allow minor scree pockets in steep concave chutes right below ridges
    chute_scree = smoothstep(20.0, 32.0, slope_deg) * (1.0 - smoothstep(42.0, 54.0, slope_deg)) * gully_concavity * 0.45
    talus_mask = ndimage.gaussian_filter(np.clip(np.maximum(talus_raw, chute_scree), 0.0, 1.0), sigma=1.1)
    t_hi = max(float(np.percentile(talus_mask[m:-m, m:-m], 99.0)), 0.25)
    talus_mask = np.clip(talus_mask / t_hi, 0.0, 1.0)

    # 3) Multi-Scale Ridge Wear / Convex Bedrock Exposure (B)
    tpi_fine = dem_raw - ndimage.gaussian_filter(dem_raw, sigma=18.0 / px_m)
    tpi_meso = dem_raw - ndimage.gaussian_filter(dem_raw, sigma=58.0 / px_m)
    tpi_macro = dem_raw - ndimage.gaussian_filter(dem_raw, sigma=155.0 / px_m)

    def pos_norm(arr: np.ndarray, pct: float = 98.5) -> np.ndarray:
        pos = np.maximum(arr, 0.0)
        scale = max(float(np.percentile(pos[m:-m, m:-m], pct)), 1e-3)
        return np.clip(pos / scale, 0.0, 1.0)

    convex_ridge = 0.44 * pos_norm(tpi_fine) + 0.36 * pos_norm(tpi_meso) + 0.20 * pos_norm(tpi_macro)
    cliff_exposure = smoothstep(28.0, 54.0, slope_deg)
    # Exclude incised stream channels from ridge wear
    wear_mask = np.clip(
        (0.76 * convex_ridge + 0.34 * cliff_exposure * (0.35 + 0.65 * convex_ridge)) * (1.0 - 0.55 * flow_mask),
        0.0,
        1.0,
    )
    wear_mask = np.power(wear_mask, 0.90)

    # 4) Geological Rock Strata / Bedding Mask (A)
    # Realistic dipped geological bedding planes modulated by steepness (> 22 deg)
    yy_m, xx_m = np.meshgrid(
        np.arange(h, dtype=np.float64) * px_m,
        np.arange(w_dim, dtype=np.float64) * px_m,
        indexing="ij",
    )
    dip_tan = math.tan(math.radians(spec.strata_dip_deg))
    az = math.radians(spec.strata_azimuth_deg)
    # Gentle geological folding warp so rock strata bend naturally across the massif
    fold_warp = 32.0 * np.sin(xx_m * 0.0014 + yy_m * 0.0009) + 16.0 * np.cos(xx_m * 0.0029 - yy_m * 0.0021)
    bed_coord = dem_raw + dip_tan * (xx_m * math.cos(az) + yy_m * math.sin(az)) + fold_warp

    wl0, wl1, wl2 = spec.strata_wavelengths_m
    p0 = (bed_coord / wl0) % 1.0
    p1 = (bed_coord / wl1) % 1.0
    p2 = (bed_coord / wl2) % 1.0
    # Asymmetric sedimentary/metamorphic resistant ledge vs recessed shale band profile
    b0 = smoothstep(0.10, 0.28, p0) - smoothstep(0.54, 0.78, p0)
    b1 = smoothstep(0.14, 0.34, p1) - smoothstep(0.58, 0.80, p1)
    b2 = smoothstep(0.18, 0.40, p2) - smoothstep(0.62, 0.84, p2)
    strata_pattern = np.clip(0.50 * b0 + 0.32 * b1 + 0.18 * b2, 0.0, 1.0)
    # Expose crisp rock strata on cliff walls (> 22 deg), softly suppressed under deep scree/gullies
    strata_slope_gate = smoothstep(20.0, 38.0, slope_deg)
    strata_mask = np.clip(strata_pattern * strata_slope_gate * (1.0 - 0.35 * talus_mask), 0.0, 1.0)

    return {
        "flow": flow_mask,
        "talus": talus_mask,
        "wear": wear_mask,
        "strata": strata_mask,
        "slope_deg": slope_deg,
    }


def detrend_and_feather(
    dem_core: np.ndarray,
    masks_core: dict[str, np.ndarray],
    detrend_mode: str,
) -> tuple[np.ndarray, dict[str, np.ndarray], np.ndarray]:
    """Subtract best-fit tilted plane and apply C2 quintic radial falloff (r in [0.68, 0.98])."""
    size = dem_core.shape[0]
    lin = np.linspace(-1.0, 1.0, size, dtype=np.float64)
    yy, xx = np.meshgrid(lin, lin, indexing="ij")
    rr = np.sqrt(xx * xx + yy * yy)

    if detrend_mode == "annulus":
        # Fit plane to outer perimeter annulus so mountain massifs rise cleanly from a 0 m base rim
        fit_mask = (rr >= 0.68) & (rr <= 0.98)
    else:
        # Fit plane to entire interior disk so canyons/headlands balance positive ridges & incised cuts
        fit_mask = rr <= 0.95

    A = np.column_stack([xx[fit_mask], yy[fit_mask], np.ones(int(np.sum(fit_mask)), dtype=np.float64)])
    coeffs, _, _, _ = np.linalg.lstsq(A, dem_core[fit_mask], rcond=None)
    plane = coeffs[0] * xx + coeffs[1] * yy + coeffs[2]
    detrended = dem_core - plane

    window = quintic_radial_window(size, r0=0.68, r1=0.98)
    delta_h = detrended * window

    feathered_masks = {
        k: np.clip(masks_core[k] * window, 0.0, 1.0)
        for k in ("flow", "talus", "wear", "strata")
    }
    return delta_h, feathered_masks, window


# ---------------------------------------------------------------------------
# Binary `.pstamp` Export & Round-Trip Verification
# ---------------------------------------------------------------------------

def encode_biome_mask(biome_weights: dict[str, float]) -> int:
    mask = 0
    for name, w in biome_weights.items():
        if w > 0.0 and name in BIOME_BITS:
            mask |= BIOME_BITS[name]
    return mask


def write_pstamp(
    out_path: Path,
    delta_h: np.ndarray,
    masks: dict[str, np.ndarray],
    physical_span_m: float,
    biome_mask: int,
) -> dict[str, Any]:
    h, w = delta_h.shape
    min_delta = float(delta_h.min())
    max_delta = float(delta_h.max())
    span = max(max_delta - min_delta, 1e-3)

    h_norm = np.clip((delta_h - min_delta) / span, 0.0, 1.0)
    h_u16 = np.round(h_norm * 65535.0).astype("<u2")

    rgba = np.empty((h, w, 4), dtype=np.uint8)
    rgba[:, :, 0] = np.round(np.clip(masks["flow"], 0.0, 1.0) * 255.0).astype(np.uint8)
    rgba[:, :, 1] = np.round(np.clip(masks["talus"], 0.0, 1.0) * 255.0).astype(np.uint8)
    rgba[:, :, 2] = np.round(np.clip(masks["wear"], 0.0, 1.0) * 255.0).astype(np.uint8)
    rgba[:, :, 3] = np.round(np.clip(masks["strata"], 0.0, 1.0) * 255.0).astype(np.uint8)

    flags = FLAG_RADIAL_C2_FEATHERED | FLAG_PLANE_DETRENDED | FLAG_REAL_LIDAR_DEM | FLAG_PREFEATHERED_MASKS
    header = struct.pack(
        PSTAMP_HEADER_FMT,
        PSTAMP_MAGIC,
        w,
        h,
        float(physical_span_m),
        float(min_delta),
        float(max_delta),
        int(biome_mask),
        int(flags),
        b"\x00" * 28,
    )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("wb") as fh:
        fh.write(header)
        fh.write(h_u16.tobytes())
        fh.write(rgba.tobytes())

    # Round-trip sanity check
    expected_bytes = 64 + w * h * 2 + w * h * 4
    actual_bytes = out_path.stat().st_size
    assert actual_bytes == expected_bytes, f"Size mismatch: {actual_bytes} != {expected_bytes}"

    return {
        "file_bytes": actual_bytes,
        "min_delta_m": round(min_delta, 2),
        "max_delta_m": round(max_delta, 2),
        "delta_relief_m": round(max_delta - min_delta, 2),
        "quant_step_mm": round((span / 65535.0) * 1000.0, 2),
        "biome_mask_hex": f"0x{biome_mask:08X}",
        "flags_hex": f"0x{flags:08X}",
        "mask_means": {
            "flow": round(float(masks["flow"].mean()), 4),
            "talus": round(float(masks["talus"].mean()), 4),
            "wear": round(float(masks["wear"].mean()), 4),
            "strata": round(float(masks["strata"].mean()), 4),
        },
        "mask_p95": {
            "flow": round(float(np.percentile(masks["flow"], 95)), 4),
            "talus": round(float(np.percentile(masks["talus"], 95)), 4),
            "wear": round(float(np.percentile(masks["wear"], 95)), 4),
            "strata": round(float(np.percentile(masks["strata"], 95)), 4),
        },
    }


def read_pstamp(path: Path) -> tuple[dict[str, Any], np.ndarray, np.ndarray]:
    """Reference reader matching the Phase B C++ loader."""
    raw = path.read_bytes()
    magic, w, h, span_m, min_d, max_d, biome_mask, flags, _ = struct.unpack(PSTAMP_HEADER_FMT, raw[:64])
    if magic != PSTAMP_MAGIC:
        raise ValueError(f"Bad magic {magic!r} in {path}")
    h_bytes = w * h * 2
    h_u16 = np.frombuffer(raw, dtype="<u2", count=w * h, offset=64).reshape(h, w)
    masks_u8 = np.frombuffer(raw, dtype=np.uint8, count=w * h * 4, offset=64 + h_bytes).reshape(h, w, 4)
    delta_h = min_d + (h_u16.astype(np.float32) / 65535.0) * (max_d - min_d)
    hdr = {
        "width": w,
        "height": h,
        "physicalSpanM": span_m,
        "minDeltaM": min_d,
        "maxDeltaM": max_d,
        "biomeMask": biome_mask,
        "flags": flags,
    }
    return hdr, delta_h, masks_u8


# ---------------------------------------------------------------------------
# High-Impact Shaded Relief & Diagnostic Visual Proof Renderers
# ---------------------------------------------------------------------------

def compute_hillshade(
    z: np.ndarray,
    px_m: float,
    azimuth_deg: float = 315.0,
    altitude_deg: float = 34.0,
    z_exag: float = 1.15,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Compute crisp directional hillshade + sky-view ambient occlusion + slope degrees."""
    gy, gx = np.gradient(z * z_exag, px_m)
    nx = -gx
    ny = -gy
    nz = np.ones_like(z)
    inv_len = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz)
    nx *= inv_len
    ny *= inv_len
    nz *= inv_len

    az = math.radians(azimuth_deg)
    alt = math.radians(altitude_deg)
    lx = math.cos(alt) * math.sin(az)
    ly = -math.cos(alt) * math.cos(az)
    lz = math.sin(alt)

    # Primary sunlit diffuse + soft sky fill
    ndotl = np.clip(nx * lx + ny * ly + nz * lz, 0.0, 1.0)
    # Multi-scale openness AO approximation (cavities darker, ridges brighter)
    lap_local = z - ndimage.gaussian_filter(z, sigma=24.0 / px_m)
    lap_broad = z - ndimage.gaussian_filter(z, sigma=110.0 / px_m)
    ao = np.clip(0.84 + 0.16 * np.tanh(lap_local / 35.0) + 0.12 * np.tanh(lap_broad / 110.0), 0.42, 1.12)

    shade = np.clip((0.18 + 0.88 * ndotl) * ao, 0.0, 1.0)
    slope_deg = np.degrees(np.arctan(np.hypot(gx / z_exag, gy / z_exag)))
    return shade, ao, slope_deg


def render_hillshade_rgb(z: np.ndarray, px_m: float, window: np.ndarray) -> np.ndarray:
    """Warm sunlit alpine granite-slate topographic hillshade (uint8 RGB)."""
    shade, ao, slope_deg = compute_hillshade(z, px_m)
    # Subtle warm sunlit highlight + cool alpine sky shadow tint
    sun_tint = np.array([1.05, 1.01, 0.94])
    shd_tint = np.array([0.46, 0.56, 0.72])
    t = np.clip((shade - 0.15) / 0.85, 0.0, 1.0)[:, :, None]
    rgb = (shd_tint * (1.0 - t) + sun_tint * t) * (0.20 + 0.84 * shade[:, :, None])
    # Subtle elevation hypsometric nuance inside stamp circle
    z_lo, z_hi = float(np.percentile(z, 5)), float(np.percentile(z, 98))
    zn = np.clip((z - z_lo) / max(z_hi - z_lo, 1.0), 0.0, 1.0)
    rgb *= (0.86 + 0.18 * zn)[:, :, None]
    # Soft darkened border outside stamp feather radius so circular seamless falloff reads clearly
    ring_fade = 0.76 + 0.24 * smoothstep(0.0, 0.12, window)
    rgb *= ring_fade[:, :, None]
    return np.round(np.clip(rgb, 0.0, 1.0) * 255.0).astype(np.uint8)


def render_erosion_overlay_rgb(
    z: np.ndarray,
    px_m: float,
    masks: dict[str, np.ndarray],
) -> np.ndarray:
    """Vibrant dark-shaded relief with R=Cyan Flow, G=Amber Talus, B=White Wear, A=Strata accents."""
    shade, _, _ = compute_hillshade(z, px_m)
    # Dark slate hillshade substrate so erosion masks glow cleanly with maximum legibility
    base = np.stack([shade * 0.24, shade * 0.27, shade * 0.33], axis=-1)

    flow = np.power(np.clip(masks["flow"], 0.0, 1.0), 0.82)[:, :, None]
    talus = np.power(np.clip(masks["talus"], 0.0, 1.0), 0.88)[:, :, None]
    wear = np.power(np.clip(masks["wear"], 0.0, 1.0), 0.95)[:, :, None]
    strata = np.clip(masks["strata"], 0.0, 1.0)[:, :, None]

    # Subtle slate-violet rock strata bands on exposed cliffs
    base += strata * np.array([0.14, 0.12, 0.20]) * (0.4 + 0.6 * shade[:, :, None])
    # G = Warm Amber/Gold Talus Scree aprons
    col = base * (1.0 - 0.55 * talus) + talus * np.array([0.98, 0.62, 0.10]) * (0.45 + 0.65 * shade[:, :, None])
    # B = Crisp White / Ice-Silver Ridge Wear
    col = col * (1.0 - 0.65 * wear) + wear * np.array([0.95, 0.97, 1.00]) * (0.55 + 0.50 * shade[:, :, None])
    # R = Electric Cyan Hydraulic Flow gullies on top
    col = col * (1.0 - 0.72 * flow) + flow * np.array([0.08, 0.92, 0.98]) * (0.55 + 0.50 * shade[:, :, None])

    return np.round(np.clip(col, 0.0, 1.0) * 255.0).astype(np.uint8)


def render_simulated_3tier_pbr(
    z_raw: np.ndarray,
    px_m: float,
    masks: dict[str, np.ndarray],
) -> np.ndarray:
    """Simulate Arden 3-Tier material blend driven purely by the 4 erosion masks + slope/elevation."""
    shade, ao, slope_deg = compute_hillshade(z_raw, px_m, azimuth_deg=312.0, altitude_deg=32.0, z_exag=1.18)
    flow = masks["flow"]
    talus = masks["talus"]
    wear = masks["wear"]
    strata = masks["strata"]

    z_min, z_max = float(np.percentile(z_raw, 2)), float(np.percentile(z_raw, 99))
    elev_n = np.clip((z_raw - z_min) / max(z_max - z_min, 1.0), 0.0, 1.0)

    # High-frequency micro-grain so the top-down material preview reads like real scanned ground
    rng = np.random.default_rng(42)
    grain = ndimage.gaussian_filter(rng.standard_normal(z_raw.shape), sigma=1.1)
    grain = np.clip(0.92 + 0.10 * grain, 0.78, 1.08)[:, :, None]

    # 1) Base alpine meadow grass / subalpine conifer forest floor
    grass_lush = np.array([0.19, 0.34, 0.13])
    grass_tundra = np.array([0.36, 0.37, 0.23])
    alpine_t = smoothstep(0.32, 0.68, elev_n)[:, :, None]
    col = grass_lush * (1.0 - alpine_t) + grass_tundra * alpine_t

    # 2) Hydraulic Flow (R): lush dark wet emerald moss/fern gullies in valleys, dark wet stone streaks high up
    gully_moss = np.array([0.09, 0.24, 0.08])
    wet_channel = np.array([0.14, 0.17, 0.19])
    gully_col = gully_moss * (1.0 - smoothstep(0.42, 0.72, elev_n)[:, :, None]) + wet_channel * smoothstep(0.42, 0.72, elev_n)[:, :, None]
    w_flow = np.clip(smoothstep(0.18, 0.72, flow) * 0.82, 0.0, 1.0)[:, :, None]
    col = col * (1.0 - w_flow) + gully_col * w_flow

    # 3) Talus Scree Apron (G): warm weathered broken granite gravel & cobble fans
    scree_col = np.array([0.44, 0.41, 0.37]) * (0.86 + 0.28 * grain)
    w_talus = np.clip(smoothstep(0.16, 0.62, talus) * 0.90, 0.0, 1.0)[:, :, None]
    col = col * (1.0 - w_talus) + scree_col * w_talus

    # 4) Exposed Cliff Rock + Banded Strata (A) + Sun-Bleached Ridge Wear (B)
    rock_dark = np.array([0.24, 0.25, 0.28])
    rock_band = np.array([0.48, 0.45, 0.42])
    cliff_col = rock_dark * (1.0 - strata[:, :, None] * 0.78) + rock_band * (strata[:, :, None] * 0.78)
    # Wind-scoured convex ridge wear bleaches granite arêtes crisp pale silver-granite
    wear_col = np.array([0.62, 0.61, 0.59])
    cliff_col = cliff_col * (1.0 - 0.62 * wear[:, :, None]) + wear_col * (0.62 * wear[:, :, None])

    w_rock = np.clip(
        np.maximum(smoothstep(24.0, 38.0, slope_deg), smoothstep(0.35, 0.78, wear) * 0.85),
        0.0,
        1.0,
    )[:, :, None]
    col = col * (1.0 - w_rock) + cliff_col * w_rock

    # 5) Wind-scoured Alpine Snow: settles in high sheltered cirques & flow pockets, blown off razor wear ridges & sheer cliffs!
    snow_elev = smoothstep(0.54, 0.84, elev_n + 0.14 * flow - 0.16 * wear)
    snow_slope = 1.0 - smoothstep(38.0, 56.0, slope_deg)
    w_snow = np.clip(snow_elev * snow_slope, 0.0, 1.0)[:, :, None]
    snow_col = np.array([0.92, 0.95, 0.99])
    col = col * (1.0 - w_snow) + snow_col * w_snow

    # Apply physically believable sun + cool sky ambient shading
    sun_light = np.array([1.22, 1.15, 1.04])
    sky_fill = np.array([0.32, 0.42, 0.58])
    lit = col * grain * (sky_fill * ao[:, :, None] * 0.65 + sun_light * np.clip((shade - 0.12) / 0.88, 0.0, 1.0)[:, :, None] * 0.95)
    # Mild ACES-like filmic rolloff
    lit = lit / (lit + 0.42) * 1.38
    return np.round(np.clip(lit, 0.0, 1.0) * 255.0).astype(np.uint8)


def load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = (
        [
            "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
            "/System/Library/Fonts/Helvetica.ttc",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ]
        if bold
        else [
            "/System/Library/Fonts/Supplemental/Arial.ttf",
            "/System/Library/Fonts/Helvetica.ttc",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        ]
    )
    for fp in candidates:
        if os.path.exists(fp):
            try:
                return ImageFont.truetype(fp, size=size)
            except OSError:
                pass
    return ImageFont.load_default()


def build_stamps_sheet(records: list[dict[str, Any]], out_path: Path) -> None:
    """Render 2400x1600 2x3 visual catalog of all 6 real-Lidar Arden stamps."""
    W, H = 2400, 1600
    canvas = Image.new("RGB", (W, H), (14, 17, 23))
    draw = ImageDraw.Draw(canvas)

    f_title = load_font(34, bold=True)
    f_sub = load_font(19, bold=False)
    f_card_t = load_font(22, bold=True)
    f_card_m = load_font(16, bold=False)
    f_badge = load_font(15, bold=True)

    # Header bar
    draw.rectangle([0, 0, W, 110], fill=(19, 24, 33))
    draw.line([0, 110, W, 110], fill=(45, 58, 78), width=2)
    draw.text(
        (42, 22),
        "ARDEN REAL-LIDAR SPHERICAL GEOLOGICAL STAMPS  (PHASE A — 6 PUBLIC-DOMAIN DEM TILES)",
        fill=(242, 246, 252),
        font=f_title,
    )
    draw.text(
        (42, 68),
        "Left: Detrended & C2 Radially Feathered Real Lidar Hillshade   |   Right: 4-Channel Physical Erosion Masks  "
        "[ R = Cyan Hydraulic Flow  •  G = Amber Talus Scree  •  B = White Ridge Wear  •  A = Cliff Strata ]",
        fill=(164, 182, 206),
        font=f_sub,
    )

    margin_x = 36
    margin_top = 132
    gap_x = 28
    gap_y = 26
    card_w = (W - 2 * margin_x - 2 * gap_x) // 3  # 757 px
    card_h = (H - margin_top - 32 - gap_y) // 2   # 705 px

    for idx, rec in enumerate(records):
        row = idx // 3
        col = idx % 3
        cx0 = margin_x + col * (card_w + gap_x)
        cy0 = margin_top + row * (card_h + gap_y)

        # Card container
        draw.rounded_rectangle(
            [cx0, cy0, cx0 + card_w, cy0 + card_h],
            radius=12,
            fill=(22, 27, 37),
            outline=(48, 60, 80),
            width=2,
        )

        # Image area: side-by-side square hillshade (left) + square erosion overlay (right)
        pad = 14
        inner_w = card_w - 2 * pad
        img_w = (inner_w - 8) // 2  # ~360 px each
        img_h = min(img_w, card_h - 146)
        img_size = min(img_w, img_h)
        # Center the two squares horizontally
        total_pair_w = img_size * 2 + 8
        ix0 = cx0 + (card_w - total_pair_w) // 2
        iy0 = cy0 + 62

        hs_img = Image.fromarray(rec["hillshade_rgb"]).resize((img_size, img_size), Image.Resampling.LANCZOS)
        ov_img = Image.fromarray(rec["overlay_rgb"]).resize((img_size, img_size), Image.Resampling.LANCZOS)
        canvas.paste(hs_img, (ix0, iy0))
        canvas.paste(ov_img, (ix0 + img_size + 8, iy0))

        # Crisp framing borders + split tags
        draw.rectangle([ix0, iy0, ix0 + img_size, iy0 + img_size], outline=(62, 76, 98), width=1)
        draw.rectangle([ix0 + img_size + 8, iy0, ix0 + 2 * img_size + 8, iy0 + img_size], outline=(62, 76, 98), width=1)

        # Mini pill labels inside corners
        draw.rectangle([ix0 + 6, iy0 + 6, ix0 + 148, iy0 + 28], fill=(12, 16, 22))
        draw.text((ix0 + 12, iy0 + 9), "LIDAR HILLSHADE", fill=(225, 232, 242), font=f_badge)
        draw.rectangle([ix0 + img_size + 14, iy0 + 6, ix0 + img_size + 180, iy0 + 28], fill=(12, 16, 22))
        draw.text((ix0 + img_size + 20, iy0 + 9), "EROSION MASKS RGB", fill=(110, 235, 245), font=f_badge)

        # Top card header
        spec: StampSpec = rec["spec"]
        draw.text((cx0 + 16, cy0 + 12), f"{idx + 1}. {spec.stamp_id}", fill=(244, 248, 255), font=f_card_t)
        draw.text((cx0 + 16, cy0 + 38), f"{spec.title} — {spec.location}", fill=(150, 174, 204), font=f_card_m)

        # Bottom telemetry block (below images)
        ty = iy0 + img_size + 14
        st = rec["stats"]
        exp = rec["export"]
        biomes_str = ", ".join(spec.biome_weights.keys())
        draw.text(
            (cx0 + 16, ty),
            f"Span: {spec.target_span_m / 1000.0:.2f} km ({st['out_px_m']:.2f} m/px)   |   "
            f"Raw Relief: {st['raw_relief_m']:.0f} m   |   Delta: [{exp['min_delta_m']:+.0f}m, {exp['max_delta_m']:+.0f}m]",
            fill=(216, 226, 240),
            font=f_card_m,
        )
        draw.text(
            (cx0 + 16, ty + 24),
            f"Source: {spec.data_source}   |   File: {exp['file_bytes'] / (1024 * 1024):.2f} MiB (.pstamp)",
            fill=(142, 164, 192),
            font=f_card_m,
        )
        draw.text(
            (cx0 + 16, ty + 48),
            f"Arden Biomes: {biomes_str}",
            fill=(112, 208, 172),
            font=f_card_m,
        )

        # Mini bottom color legend strip showing 4 visual erosion-channel meters (fills card bottom cleanly)
        mm = exp["mask_p95"]
        bar_y = ty + 82
        channels_meta = [
            ("R FLOW", mm["flow"], (32, 224, 240)),
            ("G TALUS", mm["talus"], (248, 162, 34)),
            ("B WEAR", mm["wear"], (236, 242, 252)),
            ("A STRATA", mm["strata"], (172, 134, 246)),
        ]
        slot_w = (card_w - 32 - 3 * 12) // 4
        for ci, (cname, cval, ccol) in enumerate(channels_meta):
            bx0 = cx0 + 16 + ci * (slot_w + 12)
            draw.text((bx0, bar_y), f"{cname}  p95={cval:.2f}", fill=ccol, font=f_badge)
            by_track = bar_y + 22
            draw.rounded_rectangle([bx0, by_track, bx0 + slot_w, by_track + 12], radius=4, fill=(32, 40, 54))
            fill_w = max(6, int(slot_w * min(max(cval, 0.0), 1.0)))
            draw.rounded_rectangle([bx0, by_track, bx0 + fill_w, by_track + 12], radius=4, fill=ccol)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path, quality=94, subsampling=0)
    print(f"[sheet] Wrote {out_path.relative_to(REPO_ROOT)} ({W}x{H})")


def build_erosion_breakdown(rec: dict[str, Any], out_path: Path) -> None:
    """Render 2400x1200 deep-dive 4-panel breakdown (+ 2.5x detail crops) on hero stamp."""
    W, H = 2400, 1200
    canvas = Image.new("RGB", (W, H), (14, 17, 23))
    draw = ImageDraw.Draw(canvas)

    f_title = load_font(32, bold=True)
    f_sub = load_font(18, bold=False)
    f_pan = load_font(20, bold=True)
    f_cap = load_font(15, bold=False)

    spec: StampSpec = rec["spec"]
    z_raw: np.ndarray = rec["dem_core"]
    px_m: float = rec["px_m"]
    masks: dict[str, np.ndarray] = rec["masks_raw"]

    # Panel A: Raw Lidar Hillshade + subtle elevation contour lines
    shade, _, _ = compute_hillshade(z_raw, px_m, azimuth_deg=315.0, altitude_deg=32.0, z_exag=1.18)
    pan_a = np.stack([shade * 0.96, shade * 0.95, shade * 0.92], axis=-1)
    # Crisp subtle 100 m topographic contour lines
    contour_dist = np.abs(((z_raw / 100.0) + 0.5) % 1.0 - 0.5)
    contour_line = smoothstep(0.032, 0.008, contour_dist) * 0.28
    pan_a = pan_a * (1.0 - contour_line[:, :, None]) + np.array([0.16, 0.24, 0.34]) * contour_line[:, :, None]
    img_a = np.round(np.clip(pan_a, 0.0, 1.0) * 255.0).astype(np.uint8)

    # Panel B: True MFD + D8 Hydraulic Flow Gullies
    flow = np.power(np.clip(masks["flow"], 0.0, 1.0), 0.78)[:, :, None]
    pan_b = np.stack([shade * 0.22, shade * 0.25, shade * 0.30], axis=-1)
    # Deep turquoise -> electric cyan -> hot white core on major trunk gullies
    flow_col = (
        np.array([0.04, 0.58, 0.76]) * (1.0 - flow)
        + np.array([0.35, 0.98, 1.00]) * flow
    )
    pan_b = pan_b * (1.0 - 0.85 * flow) + flow_col * (0.95 * flow)
    img_b = np.round(np.clip(pan_b, 0.0, 1.0) * 255.0).astype(np.uint8)

    # Panel C: Rockfall Talus Scree (Amber) + Ridge Wear (White) + Rock Strata (Violet)
    talus = np.power(np.clip(masks["talus"], 0.0, 1.0), 0.82)[:, :, None]
    wear = np.power(np.clip(masks["wear"], 0.0, 1.0), 0.90)[:, :, None]
    strata = np.clip(masks["strata"], 0.0, 1.0)[:, :, None]
    pan_c = np.stack([shade * 0.22, shade * 0.24, shade * 0.29], axis=-1)
    pan_c += strata * np.array([0.36, 0.24, 0.58]) * (0.45 + 0.55 * shade[:, :, None])
    pan_c = pan_c * (1.0 - 0.72 * talus) + talus * np.array([1.00, 0.64, 0.08]) * (0.50 + 0.55 * shade[:, :, None])
    pan_c = pan_c * (1.0 - 0.76 * wear) + wear * np.array([0.96, 0.98, 1.00]) * (0.58 + 0.45 * shade[:, :, None])
    img_c = np.round(np.clip(pan_c, 0.0, 1.0) * 255.0).astype(np.uint8)

    # Panel D: Simulated 3-Tier Material Blend driven ONLY by erosion masks + elevation/slope
    img_d = render_simulated_3tier_pbr(z_raw, px_m, masks)

    # Header bar
    draw.rectangle([0, 0, W, 98], fill=(19, 24, 33))
    draw.line([0, 98, W, 98], fill=(45, 58, 78), width=2)
    draw.text(
        (36, 18),
        f"EROSION-MASK DEEP DIVE:  {spec.stamp_id}  ({spec.title} — {spec.location})",
        fill=(242, 246, 252),
        font=f_title,
    )
    draw.text(
        (36, 60),
        f"Real {spec.data_source}  •  {spec.target_span_m/1000.0:.2f} km span ({px_m:.2f} m/px)  •  "
        f"{rec['stats']['raw_relief_m']:.0f} m vertical relief  •  Top: Full Stamp   |   Bottom: 2.6x Central Detail Zoom",
        fill=(164, 182, 206),
        font=f_sub,
    )

    panels = [
        ("(a) Raw USGS 3DEP Lidar Hillshade", "Real topography + 100 m contours (zero procedural height)", img_a, (226, 234, 246)),
        ("(b) Channel R — Hydraulic Flow Gullies", "Depression-filled MFD + D8 runoff accumulation", img_b, (76, 234, 246)),
        ("(c) Channels G+B+A — Talus / Wear / Strata", "Amber = Rockfall Scree  •  White = Ridge Wear  •  Violet = Strata", img_c, (250, 186, 72)),
        ("(d) Simulated 3-Tier PBR Material Blend", "Rock, Strata, Scree, Moss/Gully, Meadow & Snow from masks alone", img_d, (124, 224, 152)),
    ]

    # Pick a high-contrast 2.6x crop centered on peak + cirque + scree + gully valley
    s = z_raw.shape[0]
    crop_w = int(s / 2.6)
    # Find the richest combined gradient + flow + talus window in the central 55% of the stamp
    score_map = ndimage.uniform_filter(masks["flow"] * 0.5 + masks["talus"] * 0.6 + masks["wear"] * 0.5, size=crop_w)
    margin_c = crop_w // 2 + int(s * 0.12)
    sub_score = score_map[margin_c : s - margin_c, margin_c : s - margin_c]
    by, bx = np.unravel_index(int(np.argmax(sub_score)), sub_score.shape)
    cy = int(by) + margin_c
    cx = int(bx) + margin_c
    y0, y1 = cy - crop_w // 2, cy + crop_w // 2
    x0, x1 = cx - crop_w // 2, cx + crop_w // 2

    margin_x = 28
    gap_x = 20
    pw = (W - 2 * margin_x - 3 * gap_x) // 4  # 571 px
    top_y = 148
    top_h = 540
    bot_y = top_y + top_h + 36
    bot_h = H - bot_y - 24  # 452 px

    for i, (ptitle, psub, arr, accent) in enumerate(panels):
        px0 = margin_x + i * (pw + gap_x)
        # Panel title above top row
        draw.text((px0 + 4, 106), ptitle, fill=accent, font=f_pan)
        draw.text((px0 + 4, 130), psub, fill=(148, 166, 192), font=f_cap)

        # Top row: full stamp (square fitted inside pw x top_h -> 540x540 centered)
        sq = min(pw, top_h)
        ox = px0 + (pw - sq) // 2
        full_im = Image.fromarray(arr).resize((sq, sq), Image.Resampling.LANCZOS)
        canvas.paste(full_im, (ox, top_y))
        draw.rectangle([ox, top_y, ox + sq, top_y + sq], outline=(62, 76, 98), width=2)

        # Draw crisp zoom indicator box on top image
        zx0 = ox + int(x0 / s * sq)
        zy0 = top_y + int(y0 / s * sq)
        zx1 = ox + int(x1 / s * sq)
        zy1 = top_y + int(y1 / s * sq)
        draw.rectangle([zx0, zy0, zx1, zy1], outline=(255, 224, 96), width=2)

        # Bottom row: 2.6x close-up crop
        draw.text((px0 + 4, bot_y - 22), f"2.6x Detail Crop ({crop_w * px_m:.0f} m × {crop_w * px_m:.0f} m)", fill=(235, 212, 128), font=f_cap)
        crop_arr = arr[y0:y1, x0:x1]
        crop_im = Image.fromarray(crop_arr).resize((pw, bot_h), Image.Resampling.LANCZOS)
        canvas.paste(crop_im, (px0, bot_y))
        draw.rectangle([px0, bot_y, px0 + pw, bot_y + bot_h], outline=(220, 194, 94), width=2)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path, quality=94, subsampling=0)
    print(f"[breakdown] Wrote {out_path.relative_to(REPO_ROOT)} ({W}x{H})")


def composite_3d_before_after(
    before_path: Path,
    after_path: Path,
    out_path: Path,
) -> None:
    """Composite 800x900 BEFORE & AFTER Cycles OptiX halves into a labeled 1600x900 showcase."""
    W, H = 1600, 900
    before = Image.open(before_path).convert("RGB").resize((800, 900), Image.Resampling.LANCZOS)
    after = Image.open(after_path).convert("RGB").resize((800, 900), Image.Resampling.LANCZOS)

    canvas = Image.new("RGB", (W, H), (12, 15, 20))
    canvas.paste(before, (0, 0))
    canvas.paste(after, (800, 0))

    # Semi-transparent studio header & footer ribbons
    rgba = canvas.convert("RGBA")
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)

    # Top title ribbon
    od.rectangle([0, 0, W, 64], fill=(10, 14, 21, 198))
    od.line([0, 64, W, 64], fill=(80, 102, 132, 180), width=2)

    # Crisp central divider line (strictly below the unified top header bar)
    od.rectangle([798, 65, 802, H], fill=(235, 242, 252, 230))

    # Bottom tier comparison ribbons
    od.rectangle([0, H - 92, 798, H], fill=(14, 18, 25, 210))
    od.rectangle([802, H - 92, W, H], fill=(10, 20, 26, 215))
    od.line([0, H - 92, 798, H - 92], fill=(170, 110, 92, 210), width=2)
    od.line([802, H - 92, W, H - 92], fill=(64, 218, 196, 225), width=2)

    f_hdr = load_font(22, bold=True)
    f_sub = load_font(15, bold=False)
    f_tag = load_font(19, bold=True)
    f_body = load_font(14, bold=False)

    od.text(
        (24, 12),
        "ARDEN 3-TIER TERRAIN PROOF  —  MACRO REAL LIDAR  →  MICRO EROSION PBR  →  3D MASK-GUIDED OBJECTS",
        fill=(244, 248, 255, 255),
        font=f_hdr,
    )
    od.text(
        (24, 40),
        "Cycles OptiX GPU Render (Same Alpine Sky, Sun Angle, 4.1 km Span & Vertical Scale)   •   Hero Stamp: arden_alpine_cascades.pstamp (Mt. Shuksan USGS 3DEP Lidar)",
        fill=(172, 192, 218, 255),
        font=f_sub,
    )

    # Left bottom caption
    od.text((22, H - 82), "BEFORE  —  PROCEDURAL NOISE + SLOPE-ONLY", fill=(246, 178, 152, 255), font=f_tag)
    od.text(
        (22, H - 54),
        "• Macro: Analytical ridged fBM + cosine waves (rounded swells, no drainage hierarchy)",
        fill=(210, 218, 228, 255),
        font=f_body,
    )
    od.text(
        (22, H - 32),
        "• Micro & 3D: Simple slope-threshold rock/grass blend + sparse uniform scatter",
        fill=(186, 196, 210, 255),
        font=f_body,
    )

    # Right bottom caption
    od.text((824, H - 82), "AFTER  —  REAL 3DEP LIDAR + EROSION PBR + 3D OBJECTS", fill=(94, 242, 218, 255), font=f_tag)
    od.text(
        (824, H - 54),
        "• Macro + Micro: Real USGS 3DEP Lidar + 2K PBR driven by Flow (R), Talus (G), Wear (B), Strata (A)",
        fill=(226, 240, 244, 255),
        font=f_body,
    )
    od.text(
        (824, H - 32),
        "• Close-Up 3D: 3,000 conifers climbing moist Flow ravines + 1,600 boulders on Talus scree aprons",
        fill=(198, 224, 228, 255),
        font=f_body,
    )

    final = Image.alpha_composite(rgba, overlay).convert("RGB")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    final.save(out_path, quality=94, subsampling=0)
    print(f"[3d] Wrote {out_path.relative_to(REPO_ROOT)} ({W}x{H})")


# ---------------------------------------------------------------------------
# Main Pipeline
# ---------------------------------------------------------------------------

def process_all_stamps(stamps: list[StampSpec], resolution: int) -> None:
    STAMPS_OUT_DIR.mkdir(parents=True, exist_ok=True)
    GEN_OUT_DIR.mkdir(parents=True, exist_ok=True)

    records: list[dict[str, Any]] = []
    manifest_entries: list[dict[str, Any]] = []
    t_total = time.time()

    pad_px = max(resolution // 8, 96)
    for spec in stamps:
        t0 = time.time()
        print(f"\n[build] === {spec.stamp_id} ({spec.title}) ===")
        dem_pad, px_m, stats = stitch_dem_padded(spec, out_size=resolution, pad_px=pad_px)
        print(
            f"  stitched {dem_pad.shape[0]}x{dem_pad.shape[1]} padded DEM @ {px_m:.2f} m/px "
            f"(raw relief={stats['raw_relief_m']:.1f} m, min={stats['raw_min_m']:.1f} m, max={stats['raw_max_m']:.1f} m)"
        )

        # Run full physical erosion/flow/talus/wear/strata simulation on un-feathered padded DEM
        masks_pad = compute_erosion_masks(dem_pad, px_m, spec)

        # Extract exact central resolution x resolution core
        dem_core = dem_pad[pad_px : pad_px + resolution, pad_px : pad_px + resolution]
        masks_raw = {
            k: masks_pad[k][pad_px : pad_px + resolution, pad_px : pad_px + resolution]
            for k in ("flow", "talus", "wear", "strata")
        }

        # Plane detrend + C2 quintic radial feathering
        delta_h, masks_feathered, window = detrend_and_feather(dem_core, masks_raw, spec.detrend_mode)

        # Export binary .pstamp
        biome_mask = encode_biome_mask(spec.biome_weights)
        pstamp_path = STAMPS_OUT_DIR / f"{spec.stamp_id}.pstamp"
        exp_info = write_pstamp(
            pstamp_path,
            delta_h,
            masks_feathered,
            physical_span_m=spec.target_span_m,
            biome_mask=biome_mask,
        )

        # Verify clean round-trip decode
        hdr_rt, h_rt, m_rt = read_pstamp(pstamp_path)
        max_err = float(np.max(np.abs(h_rt - delta_h)))
        assert max_err < 0.05, f"Quantization error too high: {max_err}"

        # Render per-stamp preview imagery for the visual proof sheets
        hillshade_rgb = render_hillshade_rgb(delta_h, px_m, window)
        overlay_rgb = render_erosion_overlay_rgb(delta_h, px_m, masks_feathered)

        elapsed = time.time() - t0
        print(
            f"  exported {pstamp_path.name} ({exp_info['file_bytes']/(1024*1024):.2f} MiB, "
            f"delta=[{exp_info['min_delta_m']:+.1f}, {exp_info['max_delta_m']:+.1f}] m, "
            f"max_quant_err={max_err*1000:.1f} mm) in {elapsed:.1f}s"
        )

        records.append(
            {
                "spec": spec,
                "stats": stats,
                "export": exp_info,
                "px_m": px_m,
                "dem_core": dem_core,
                "delta_h": delta_h,
                "masks_raw": masks_raw,
                "masks_feathered": masks_feathered,
                "hillshade_rgb": hillshade_rgb,
                "overlay_rgb": overlay_rgb,
            }
        )

        manifest_entries.append(
            {
                "id": spec.stamp_id,
                "file": f"{spec.stamp_id}.pstamp",
                "title": spec.title,
                "provenance": {
                    "location": spec.location,
                    "source": spec.data_source,
                    "license": (
                        "Open Government Data / CC0-equivalent (swisstopo swissALTI3D 2024)"
                        if spec.provider == "swissalti3d"
                        else "Public Domain / Open Data (AWS Terrain Tiles — USGS 3DEP 1m-10m Lidar)"
                    ),
                    "lat": spec.lat,
                    "lon": spec.lon,
                    "zoom": spec.zoom,
                    "raw_px_m": stats["raw_px_m"],
                    "raw_elevation_min_m": stats["raw_min_m"],
                    "raw_elevation_max_m": stats["raw_max_m"],
                    "raw_relief_m": stats["raw_relief_m"],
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
                        "R": "hydraulic_flow_accumulation (MFD+D8)",
                        "G": "talus_scree_deposition (rockfall-routed repose)",
                        "B": "ridge_wear_exposure (multi-scale convex TPI)",
                        "A": "geological_rock_strata (dipped multi-harmonic)",
                    },
                    "mask_p95": exp_info["mask_p95"],
                },
                "arden_placement": {
                    "biome_weights": spec.biome_weights,
                    "recommended_scale_range": list(spec.recommended_scale_range),
                    "recommended_height_gain": spec.recommended_height_gain,
                },
            }
        )

    total_bytes = sum(e["format"]["file_bytes"] for e in manifest_entries)
    manifest = {
        "schema_version": 1,
        "planet": "Arden",
        "archetype": "Earthlike",
        "stamp_count": len(manifest_entries),
        "resolution": resolution,
        "total_disk_bytes": total_bytes,
        "total_ram_base_mib": round(total_bytes / (1024 * 1024), 2),
        "total_ram_mipped_mib": round((total_bytes * 4.0 / 3.0) / (1024 * 1024), 2),
        "stamps": manifest_entries,
    }
    manifest_path = STAMPS_OUT_DIR / "arden_stamps_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(
        f"\n[manifest] Wrote {manifest_path.relative_to(REPO_ROOT)} "
        f"({len(manifest_entries)} stamps, {manifest['total_ram_base_mib']:.2f} MiB base / "
        f"{manifest['total_ram_mipped_mib']:.2f} MiB mipped)"
    )

    # Generate Deliverable 3 images (1 & 2)
    build_stamps_sheet(records, GEN_OUT_DIR / "arden_lidar_stamps_sheet.jpg")

    # Hero breakdown on arden_alpine_cascades (Mt. Shuksan USGS 3DEP Lidar)
    hero_rec = next((r for r in records if r["spec"].stamp_id == "arden_alpine_cascades"), records[0])
    build_erosion_breakdown(hero_rec, GEN_OUT_DIR / "arden_erosion_mask_breakdown.jpg")

    print(f"\n[done] Built all {len(records)} Arden Lidar stamps + proof sheets in {time.time() - t_total:.1f}s.")


def main() -> int:
    parser = argparse.ArgumentParser(description="Build Arden real-Lidar spherical geological stamps & erosion masks.")
    parser.add_argument("--fetch-only", action="store_true", help="Only download/cache Mapzen Terrarium PNG tiles.")
    parser.add_argument("--process-only", action="store_true", help="Only process cached tiles (100% offline).")
    parser.add_argument(
        "--composite-3d",
        action="store_true",
        help="Composite before_half.png + after_half.png into arden_3tier_before_after_3d_preview.jpg.",
    )
    parser.add_argument(
        "--resolution",
        type=int,
        default=1024,
        choices=(1024, 2048),
        help="Output stamp resolution in pixels (default: 1024 -> 36 MiB base / 48 MiB mipped for 6 stamps).",
    )
    args = parser.parse_args()

    if args.composite_3d:
        composite_3d_before_after(
            GEN_OUT_DIR / "before_half.png",
            GEN_OUT_DIR / "after_half.png",
            GEN_OUT_DIR / "arden_3tier_before_after_3d_preview.jpg",
        )
        return 0

    if not args.process_only:
        fetch_all_tiles(ARDEN_STAMPS)
    if not args.fetch_only:
        process_all_stamps(ARDEN_STAMPS, resolution=args.resolution)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
