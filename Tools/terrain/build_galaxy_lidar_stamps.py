#!/usr/bin/env python3
"""Galaxy Real-Lidar Spherical Geological Stamp Builder (40-Stamp 10/Planet Library).

Expands the Phase A real-Lidar `PSTAMP01` binary stamp + 4-channel physical erosion-mask
pipeline to **10 diverse biome-specific stamps per planet across 4 flagship SpaceGame worlds**
(40 `.pstamp` assets total, 60.0 MiB base / 80.0 MiB mipped per planet):

  - Arden  (Earthlike, +4 new -> 10 total): Existing 6 untouched + Appalachian Hills,
                       Flathead Glacial River Valley, Acadia Granite Coast, Ozark Karst Plateau
  - Kharis (Desert, 10 stamps): Monument Valley, Grand Canyon, Zion Canyon, Capitol Reef Badlands,
                       Great Sand Dunes Star Erg, Canyonlands Mesas, Barchan Dunes Erg,
                       Death Valley Alluvial Fans, Badwater Playa Escarpment, Bryce Hoodoos
  - Vesper (Alpine, 10 stamps): Denali Ruth Gorge, Kenai Fjords Trough, Jungfrau/Aletsch (2m Swiss),
                       Grand Teton Spires, Mt. Rainier Willis Wall, Glacier NP Grinnell Cirque,
                       Aletsch Glacial Moraine (2m Swiss), Beartooth Arctic Plateau,
                       Kenai Bear Glacier Headland, Mt. Baker Volcanic Nunataks
  - Cinder (Volcanic, 10 stamps): Mt. St. Helens Caldera, Crater Lake Rim, Kilauea Caldera Pit,
                       Sunset Crater Cinder Cones, Rio Grande Basalt Gorge, Barringer Impact Crater,
                       Newberry Big Obsidian Plateau, Steens Basalt Fault Scarp,
                       Haleakala Ash/Cinder Rift, Mt. Shasta Shastina Volcanic Spur

Reuses the verified geomorphology, Planchon-Darboux MFD/D8 flow routing, rockfall talus,
multi-scale TPI ridge wear, geological strata, detrending, C2 quintic feathering, and
`PSTAMP01` binary serializer from `build_arden_lidar_stamps.py` without modifying Arden's
script or overwriting Arden's original 6 `.pstamp` assets.

Usage:
    # Step 1 (network only): download and cache raw Lidar/DEM tiles
    python3 Tools/terrain/build_galaxy_lidar_stamps.py --fetch-only

    # Step 2 (100% offline): bake missing stamps, update all 4 manifests, render 40-stamp overview
    python3 Tools/terrain/build_galaxy_lidar_stamps.py --process-only

    # Step 3 (after GPU render): composite 3-panel 2400x900 3D Cycles OptiX showcase
    python3 Tools/terrain/build_galaxy_lidar_stamps.py --composite-3d
"""

from __future__ import annotations

import argparse
import concurrent.futures
import io
import json
import math
import os
import sys
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any

os.environ.setdefault("MPLCONFIGDIR", "/tmp/matplotlib_galaxy_stamps")

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import build_arden_lidar_stamps as arden


REPO_ROOT = SCRIPT_DIR.parent.parent
STAMPS_BASE_DIR = REPO_ROOT / "Content" / "Terrain" / "Stamps"
GEN_OUT_DIR = REPO_ROOT / "SourceAssets" / "generated" / "terrain_stamps" / "galaxy"
TILE_CACHE_DIR = GEN_OUT_DIR / "tile_cache"

TERRARIUM_URL = arden.TERRARIUM_URL
SWISSALTI3D_YEAR_URL = (
    "https://data.geo.admin.ch/ch.swisstopo.swissalti3d/"
    "swissalti3d_{yr}_{e}-{n}/swissalti3d_{yr}_{e}-{n}_2_2056_5728.tif"
)
SWISS_SEARCH_YEARS = (2024, 2023, 2022, 2021, 2020, 2019)

# Full EPlanetBiome bitmask table matching Source/PlanetCore/Public/PlanetTerrain.h (bits 0..15)
GALAXY_BIOME_BITS: dict[str, int] = {
    **arden.BIOME_BITS,
    "DesertDunes": 1 << 11,
    "DesertMesa": 1 << 12,
    "VolcanicBasalt": 1 << 13,
    "GlacialIce": 1 << 14,
    "ToxicFlats": 1 << 15,
}

# Original 6 Phase A Arden stamps that MUST NEVER be overwritten
PROTECTED_ARDEN_IDS = {
    "arden_alpine_matterhorn",
    "arden_alpine_cascades",
    "arden_temperate_olympic",
    "arden_gorge_columbia",
    "arden_coastal_bigsur",
    "arden_highland_yosemite",
}


@dataclass(frozen=True)
class GalaxyStampSpec:
    planet_key: str        # "arden" | "kharis" | "vesper" | "cinder"
    stamp_id: str
    title: str
    location: str
    data_source: str
    lat: float
    lon: float
    zoom: int
    target_span_m: float
    detrend_mode: str      # "annulus" or "disk"
    strata_dip_deg: float
    strata_azimuth_deg: float
    strata_wavelengths_m: tuple[float, float, float]
    micro_facet_boost: float
    biome_weights: dict[str, float]
    recommended_scale_range: tuple[float, float]
    recommended_height_gain: float
    min_relief_m: float
    provider: str = "terrarium"  # "terrarium" | "swissalti3d"
    lv95_center: tuple[float, float] | None = None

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
            strata_dip_deg=self.strata_dip_deg,
            strata_azimuth_deg=self.strata_azimuth_deg,
            strata_wavelengths_m=self.strata_wavelengths_m,
            micro_facet_boost=self.micro_facet_boost,
            biome_weights=self.biome_weights,
            recommended_scale_range=self.recommended_scale_range,
            recommended_height_gain=self.recommended_height_gain,
            provider=self.provider,
            lv95_center=self.lv95_center,
        )


PLANET_META: dict[str, dict[str, Any]] = {
    "arden": {
        "name": "Arden",
        "archetype": "Earthlike",
        "subtitle": "TEMPERATE FORESTED RIDGES, ALPINE HORNS, COASTAL HEADLANDS & KARST PLATEAUS",
        "accent_rgb": (106, 224, 154),
        "bg_tint": (18, 32, 26),
        "hillshade_sun": np.array([1.05, 1.01, 0.94]),
        "hillshade_shd": np.array([0.46, 0.56, 0.72]),
    },
    "kharis": {
        "name": "Kharis",
        "archetype": "Desert",
        "subtitle": "ARID MESAS, RED-ROCK CANYONS, ALLUVIAL FANS, HOODOOS & STAR/BARCHAN DUNES",
        "accent_rgb": (244, 152, 74),
        "bg_tint": (34, 24, 20),
        "hillshade_sun": np.array([1.12, 0.94, 0.78]),
        "hillshade_shd": np.array([0.48, 0.36, 0.38]),
    },
    "vesper": {
        "name": "Vesper",
        "archetype": "Alpine",
        "subtitle": "ARCTIC ALPINE HORNS, GLACIAL FJORDS, MORAINES, TUNDRA PLATEAUS & NUNATAKS",
        "accent_rgb": (108, 212, 248),
        "bg_tint": (18, 28, 38),
        "hillshade_sun": np.array([1.02, 1.05, 1.10]),
        "hillshade_shd": np.array([0.36, 0.48, 0.68]),
    },
    "cinder": {
        "name": "Cinder",
        "archetype": "Volcanic",
        "subtitle": "VOLCANIC CALDERAS, BASALT RIFT GORGES, OBSIDIAN PLATEAUS, CONES & CRATERS",
        "accent_rgb": (250, 96, 62),
        "bg_tint": (34, 20, 22),
        "hillshade_sun": np.array([1.04, 0.88, 0.80]),
        "hillshade_shd": np.array([0.34, 0.30, 0.36]),
    },
}


# 4 NEW complementary Arden biome stamps (appended cleanly to Arden's existing 6 -> 10 total!)
ARDEN_EXPANSION_STAMPS: list[GalaxyStampSpec] = [
    GalaxyStampSpec(
        planet_key="arden",
        stamp_id="arden_hills_appalachian",
        title="Appalachian Folded Ridges",
        location="Great Smoky Mountains / Blue Ridge, TN/NC (USA)",
        data_source="Mapzen Terrarium z15 (USGS 3DEP Lidar)",
        lat=35.6150,
        lon=-83.4850,
        zoom=15,
        target_span_m=4400.0,
        detrend_mode="disk",
        strata_dip_deg=15.0,
        strata_azimuth_deg=45.0,
        strata_wavelengths_m=(64.0, 22.0, 8.0),
        micro_facet_boost=0.0,
        biome_weights={"TemperateForest": 1.0, "GrasslandValley": 0.75, "BorealForest": 0.60},
        recommended_scale_range=(0.75, 1.45),
        recommended_height_gain=0.88,
        min_relief_m=400.0,
    ),
    GalaxyStampSpec(
        planet_key="arden",
        stamp_id="arden_valley_glacier_river",
        title="Flathead Terraced River Valley",
        location="Flathead / Middle Fork River Valley, MT (USA)",
        data_source="Mapzen Terrarium z15 (USGS 3DEP Lidar)",
        lat=48.3550,
        lon=-113.8450,
        zoom=15,
        target_span_m=4400.0,
        detrend_mode="disk",
        strata_dip_deg=8.5,
        strata_azimuth_deg=140.0,
        strata_wavelengths_m=(70.0, 24.0, 8.5),
        micro_facet_boost=0.0,
        biome_weights={"GrasslandValley": 1.0, "FreshwaterShore": 0.90, "TemperateForest": 0.85, "BorealForest": 0.70},
        recommended_scale_range=(0.80, 1.45),
        recommended_height_gain=0.85,
        min_relief_m=400.0,
    ),
    GalaxyStampSpec(
        planet_key="arden",
        stamp_id="arden_cliff_acadia_coast",
        title="Acadia Granite Coastal Coves",
        location="Acadia National Park / Cadillac Mtn, ME (USA)",
        data_source="Mapzen Terrarium z15 (USGS 3DEP Lidar)",
        lat=44.3420,
        lon=-68.2150,
        zoom=15,
        target_span_m=4200.0,
        detrend_mode="annulus",
        strata_dip_deg=11.0,
        strata_azimuth_deg=85.0,
        strata_wavelengths_m=(56.0, 20.0, 7.2),
        micro_facet_boost=0.0,
        biome_weights={"CoastalCliff": 1.0, "CoastalBeach": 0.65, "BorealForest": 0.75, "RockyHighland": 0.65},
        recommended_scale_range=(0.70, 1.30),
        recommended_height_gain=0.90,
        min_relief_m=400.0,
    ),
    GalaxyStampSpec(
        planet_key="arden",
        stamp_id="arden_plateau_ozark_karst",
        title="Ozark Karst Limestone Plateau",
        location="Ozark Mountains / Buffalo National River, AR (USA)",
        data_source="Mapzen Terrarium z15 (USGS 3DEP Lidar)",
        lat=36.0450,
        lon=-93.3450,
        zoom=15,
        target_span_m=4400.0,
        detrend_mode="disk",
        strata_dip_deg=2.2,
        strata_azimuth_deg=190.0,
        strata_wavelengths_m=(48.0, 17.5, 6.2),
        micro_facet_boost=0.0,
        biome_weights={"TemperateForest": 0.95, "GrasslandValley": 0.85, "SavannaSteppe": 0.65, "FreshwaterShore": 0.70},
        recommended_scale_range=(0.75, 1.40),
        recommended_height_gain=0.85,
        min_relief_m=400.0,
    ),
]


GALAXY_STAMPS: list[GalaxyStampSpec] = [
    # =========================================================================
    # 1. KHARIS (10 Stamps) — Desert Mesas, Canyons, Alluvial Fans, Hoodoos & Dunes
    # =========================================================================
    GalaxyStampSpec(
        planet_key="kharis",
        stamp_id="kharis_mesa_monument_valley",
        title="Monument Valley / Hunts Mesa",
        location="Monument Valley, AZ/UT (USA)",
        data_source="Mapzen Terrarium z15 (USGS 3DEP Lidar)",
        lat=36.9050,
        lon=-110.0350,
        zoom=15,
        target_span_m=4400.0,
        detrend_mode="annulus",
        strata_dip_deg=2.2,
        strata_azimuth_deg=48.0,
        strata_wavelengths_m=(52.0, 19.0, 6.8),
        micro_facet_boost=0.0,
        biome_weights={"DesertMesa": 1.0, "RockyHighland": 0.75},
        recommended_scale_range=(0.80, 1.45),
        recommended_height_gain=1.05,
        min_relief_m=400.0,
    ),
    GalaxyStampSpec(
        planet_key="kharis",
        stamp_id="kharis_canyon_grand_canyon",
        title="Grand Canyon Vishnu Amphitheater",
        location="Grand Canyon, AZ (USA)",
        data_source="Mapzen Terrarium z15 (USGS 3DEP Lidar)",
        lat=36.0750,
        lon=-111.9650,
        zoom=15,
        target_span_m=4400.0,
        detrend_mode="disk",
        strata_dip_deg=1.8,
        strata_azimuth_deg=110.0,
        strata_wavelengths_m=(64.0, 22.0, 7.5),
        micro_facet_boost=0.0,
        biome_weights={"DesertMesa": 1.0, "RockyHighland": 0.90},
        recommended_scale_range=(0.85, 1.50),
        recommended_height_gain=0.95,
        min_relief_m=400.0,
    ),
    GalaxyStampSpec(
        planet_key="kharis",
        stamp_id="kharis_slot_zion_canyon",
        title="Zion Navajo Sandstone Walls",
        location="Zion Canyon / Angels Landing, UT (USA)",
        data_source="Mapzen Terrarium z15 (USGS 3DEP Lidar)",
        lat=37.2690,
        lon=-112.9480,
        zoom=15,
        target_span_m=4000.0,
        detrend_mode="disk",
        strata_dip_deg=2.8,
        strata_azimuth_deg=200.0,
        strata_wavelengths_m=(58.0, 21.0, 7.2),
        micro_facet_boost=0.0,
        biome_weights={"DesertMesa": 1.0, "RockyHighland": 0.85},
        recommended_scale_range=(0.75, 1.35),
        recommended_height_gain=0.95,
        min_relief_m=400.0,
    ),
    GalaxyStampSpec(
        planet_key="kharis",
        stamp_id="kharis_badlands_shiprock",
        title="Capitol Reef Arid Badlands",
        location="Capitol Reef / Waterpocket Fold, UT (USA)",
        data_source="Mapzen Terrarium z15 (USGS 3DEP Lidar)",
        lat=38.2850,
        lon=-111.2450,
        zoom=15,
        target_span_m=4200.0,
        detrend_mode="disk",
        strata_dip_deg=14.5,
        strata_azimuth_deg=72.0,
        strata_wavelengths_m=(44.0, 16.0, 5.8),
        micro_facet_boost=0.0,
        biome_weights={"DesertMesa": 0.95, "DesertDunes": 0.55, "RockyHighland": 0.80},
        recommended_scale_range=(0.75, 1.40),
        recommended_height_gain=1.0,
        min_relief_m=400.0,
    ),
    GalaxyStampSpec(
        planet_key="kharis",
        stamp_id="kharis_dunes_kelso_algodones",
        title="Great Sand Dunes Star Erg",
        location="Great Sand Dunes, CO (USA)",
        data_source="Mapzen Terrarium z15 (USGS 3DEP Lidar)",
        lat=37.7680,
        lon=-105.5520,
        zoom=15,
        target_span_m=3600.0,
        detrend_mode="disk",
        strata_dip_deg=4.0,
        strata_azimuth_deg=35.0,
        strata_wavelengths_m=(36.0, 14.0, 5.2),
        micro_facet_boost=0.0,
        biome_weights={"DesertDunes": 1.0},
        recommended_scale_range=(0.80, 1.55),
        recommended_height_gain=1.10,
        min_relief_m=120.0,
    ),
    GalaxyStampSpec(
        planet_key="kharis",
        stamp_id="kharis_mesa_canyonlands",
        title="Canyonlands Island in the Sky",
        location="Canyonlands / Monument Basin, UT (USA)",
        data_source="Mapzen Terrarium z15 (USGS 3DEP Lidar)",
        lat=38.3480,
        lon=-109.8550,
        zoom=15,
        target_span_m=4400.0,
        detrend_mode="disk",
        strata_dip_deg=1.6,
        strata_azimuth_deg=310.0,
        strata_wavelengths_m=(50.0, 18.0, 6.4),
        micro_facet_boost=0.0,
        biome_weights={"DesertMesa": 1.0, "RockyHighland": 0.70},
        recommended_scale_range=(0.80, 1.45),
        recommended_height_gain=1.0,
        min_relief_m=400.0,
    ),
    GalaxyStampSpec(
        planet_key="kharis",
        stamp_id="kharis_dunes_barchan_erg",
        title="Transverse & Barchan Dune Sea",
        location="Great Sand Dunes SW Erg, CO (USA)",
        data_source="Mapzen Terrarium z15 (USGS 3DEP Lidar)",
        lat=37.7420,
        lon=-105.5950,
        zoom=15,
        target_span_m=3600.0,
        detrend_mode="disk",
        strata_dip_deg=3.5,
        strata_azimuth_deg=65.0,
        strata_wavelengths_m=(32.0, 12.0, 4.5),
        micro_facet_boost=0.0,
        biome_weights={"DesertDunes": 1.0},
        recommended_scale_range=(0.85, 1.60),
        recommended_height_gain=1.15,
        min_relief_m=120.0,
    ),
    GalaxyStampSpec(
        planet_key="kharis",
        stamp_id="kharis_alluvial_death_valley",
        title="Panamint Desert Alluvial Fans",
        location="Death Valley / Panamint Range, CA (USA)",
        data_source="Mapzen Terrarium z15 (USGS 3DEP Lidar)",
        lat=36.2250,
        lon=-116.9550,
        zoom=15,
        target_span_m=4400.0,
        detrend_mode="disk",
        strata_dip_deg=10.0,
        strata_azimuth_deg=95.0,
        strata_wavelengths_m=(54.0, 19.0, 6.8),
        micro_facet_boost=0.0,
        biome_weights={"DesertDunes": 0.75, "DesertMesa": 0.85, "RockyHighland": 0.80},
        recommended_scale_range=(0.80, 1.50),
        recommended_height_gain=0.95,
        min_relief_m=400.0,
    ),
    GalaxyStampSpec(
        planet_key="kharis",
        stamp_id="kharis_playa_escarpment_badwater",
        title="Badwater Salt-Basin Escarpment",
        location="Death Valley / Black Mountains, CA (USA)",
        data_source="Mapzen Terrarium z15 (USGS 3DEP Lidar)",
        lat=36.3650,
        lon=-116.8050,
        zoom=15,
        target_span_m=4200.0,
        detrend_mode="disk",
        strata_dip_deg=12.0,
        strata_azimuth_deg=260.0,
        strata_wavelengths_m=(48.0, 17.0, 6.0),
        micro_facet_boost=0.0,
        biome_weights={"DesertMesa": 0.90, "RockyHighland": 0.95, "DesertDunes": 0.50},
        recommended_scale_range=(0.75, 1.40),
        recommended_height_gain=0.95,
        min_relief_m=400.0,
    ),
    GalaxyStampSpec(
        planet_key="kharis",
        stamp_id="kharis_hoodoos_bryce_amphitheater",
        title="Bryce Hoodoo Rim & Desert Fins",
        location="Bryce Canyon Amphitheater, UT (USA)",
        data_source="Mapzen Terrarium z15 (USGS 3DEP Lidar)",
        lat=37.6240,
        lon=-112.1420,
        zoom=15,
        target_span_m=4000.0,
        detrend_mode="disk",
        strata_dip_deg=2.0,
        strata_azimuth_deg=135.0,
        strata_wavelengths_m=(42.0, 15.0, 5.4),
        micro_facet_boost=0.0,
        biome_weights={"DesertMesa": 1.0, "RockyHighland": 0.85},
        recommended_scale_range=(0.75, 1.35),
        recommended_height_gain=1.0,
        min_relief_m=400.0,
    ),

    # =========================================================================
    # 2. VESPER (10 Stamps) — Alpine Horns, Fjords, Moraines, Tundra & Nunataks
    # =========================================================================
    GalaxyStampSpec(
        planet_key="vesper",
        stamp_id="vesper_peak_denali_ruth",
        title="Denali Ruth Gorge Granite Spires",
        location="Ruth Gorge / Moose's Tooth, AK (USA)",
        data_source="Mapzen Terrarium z15 (USGS 3DEP IfSAR)",
        lat=62.9680,
        lon=-150.6350,
        zoom=15,
        target_span_m=4400.0,
        detrend_mode="annulus",
        strata_dip_deg=16.0,
        strata_azimuth_deg=42.0,
        strata_wavelengths_m=(88.0, 31.0, 11.0),
        micro_facet_boost=0.0,
        biome_weights={"SnowPeak": 1.0, "GlacialIce": 0.95, "AlpineTundra": 0.80, "RockyHighland": 0.75},
        recommended_scale_range=(0.85, 1.50),
        recommended_height_gain=1.0,
        min_relief_m=400.0,
    ),
    GalaxyStampSpec(
        planet_key="vesper",
        stamp_id="vesper_fjord_kenai_glacier",
        title="Kenai Fjords Glacial Trough",
        location="Kenai Fjords / Harding Icefield, AK (USA)",
        data_source="Mapzen Terrarium z15 (USGS 3DEP IfSAR)",
        lat=60.1780,
        lon=-149.6850,
        zoom=15,
        target_span_m=4400.0,
        detrend_mode="disk",
        strata_dip_deg=13.0,
        strata_azimuth_deg=128.0,
        strata_wavelengths_m=(76.0, 27.0, 9.5),
        micro_facet_boost=0.0,
        biome_weights={"CoastalCliff": 1.0, "GlacialIce": 0.90, "SnowPeak": 0.85, "RockyHighland": 0.80},
        recommended_scale_range=(0.80, 1.45),
        recommended_height_gain=0.95,
        min_relief_m=400.0,
    ),
    GalaxyStampSpec(
        planet_key="vesper",
        stamp_id="vesper_cirque_jungfrau_eiger",
        title="Jungfrau & Aletsch Glacial Horns",
        location="Bernese Alps / Jungfrau-Eiger (Switzerland)",
        data_source="swisstopo swissALTI3D (2.0 m/px Airborne Lidar)",
        lat=46.5413,
        lon=7.9665,
        zoom=15,
        target_span_m=4000.0,
        detrend_mode="annulus",
        strata_dip_deg=17.5,
        strata_azimuth_deg=155.0,
        strata_wavelengths_m=(84.0, 30.0, 10.5),
        micro_facet_boost=0.0,
        biome_weights={"SnowPeak": 1.0, "GlacialIce": 1.0, "AlpineTundra": 0.85, "RockyHighland": 0.70},
        recommended_scale_range=(0.85, 1.50),
        recommended_height_gain=1.0,
        min_relief_m=400.0,
        provider="swissalti3d",
        lv95_center=(2640400.0, 1154600.0),
    ),
    GalaxyStampSpec(
        planet_key="vesper",
        stamp_id="vesper_ridge_grand_teton",
        title="Grand Teton Cathedral Spires",
        location="Teton Range / Cathedral Group, WY (USA)",
        data_source="Mapzen Terrarium z15 (USGS 3DEP Lidar)",
        lat=43.7412,
        lon=-110.8024,
        zoom=15,
        target_span_m=4100.0,
        detrend_mode="annulus",
        strata_dip_deg=12.0,
        strata_azimuth_deg=265.0,
        strata_wavelengths_m=(80.0, 28.0, 10.0),
        micro_facet_boost=0.0,
        biome_weights={"SnowPeak": 1.0, "AlpineTundra": 0.90, "RockyHighland": 0.85},
        recommended_scale_range=(0.80, 1.45),
        recommended_height_gain=1.0,
        min_relief_m=400.0,
    ),
    GalaxyStampSpec(
        planet_key="vesper",
        stamp_id="vesper_glacier_rainier",
        title="Mt. Rainier Willis Wall Cleavers",
        location="Mt. Rainier / Cascade Arc, WA (USA)",
        data_source="Mapzen Terrarium z15 (USGS 3DEP Lidar)",
        lat=46.8660,
        lon=-121.7580,
        zoom=15,
        target_span_m=4200.0,
        detrend_mode="annulus",
        strata_dip_deg=10.5,
        strata_azimuth_deg=20.0,
        strata_wavelengths_m=(72.0, 25.0, 9.0),
        micro_facet_boost=0.0,
        biome_weights={"SnowPeak": 1.0, "GlacialIce": 0.95, "AlpineTundra": 0.80, "RockyHighland": 0.70},
        recommended_scale_range=(0.85, 1.50),
        recommended_height_gain=1.0,
        min_relief_m=400.0,
    ),
    GalaxyStampSpec(
        planet_key="vesper",
        stamp_id="vesper_valley_glacier_np",
        title="Glacier NP Grinnell Cirque",
        location="Glacier National Park / Garden Wall, MT (USA)",
        data_source="Mapzen Terrarium z15 (USGS 3DEP Lidar)",
        lat=48.7520,
        lon=-113.7220,
        zoom=15,
        target_span_m=4200.0,
        detrend_mode="disk",
        strata_dip_deg=8.0,
        strata_azimuth_deg=225.0,
        strata_wavelengths_m=(66.0, 23.0, 8.2),
        micro_facet_boost=0.0,
        biome_weights={"AlpineTundra": 1.0, "BorealForest": 0.85, "SnowPeak": 0.85, "RockyHighland": 0.75},
        recommended_scale_range=(0.75, 1.40),
        recommended_height_gain=0.95,
        min_relief_m=400.0,
    ),
    GalaxyStampSpec(
        planet_key="vesper",
        stamp_id="vesper_moraine_aletsch_valley",
        title="Aletsch Braided Glacier Moraine",
        location="Great Aletsch Glacier / Valais (Switzerland)",
        data_source="swisstopo swissALTI3D (2.0 m/px Airborne Lidar)",
        lat=46.4384,
        lon=8.0485,
        zoom=15,
        target_span_m=4200.0,
        detrend_mode="disk",
        strata_dip_deg=15.0,
        strata_azimuth_deg=210.0,
        strata_wavelengths_m=(78.0, 27.0, 9.6),
        micro_facet_boost=0.0,
        biome_weights={"GlacialIce": 1.0, "AlpineTundra": 0.90, "SnowPeak": 0.80, "BorealForest": 0.55},
        recommended_scale_range=(0.80, 1.45),
        recommended_height_gain=0.95,
        min_relief_m=400.0,
        provider="swissalti3d",
        lv95_center=(2646800.0, 1143200.0),
    ),
    GalaxyStampSpec(
        planet_key="vesper",
        stamp_id="vesper_plateau_beartooth_tundra",
        title="Beartooth Arctic Tundra Plateau",
        location="Beartooth Plateau, MT/WY (USA)",
        data_source="Mapzen Terrarium z15 (USGS 3DEP Lidar)",
        lat=44.9780,
        lon=-109.4680,
        zoom=15,
        target_span_m=4400.0,
        detrend_mode="disk",
        strata_dip_deg=9.0,
        strata_azimuth_deg=70.0,
        strata_wavelengths_m=(74.0, 26.0, 9.2),
        micro_facet_boost=0.0,
        biome_weights={"AlpineTundra": 1.0, "RockyHighland": 0.85, "SnowPeak": 0.70, "BorealForest": 0.65},
        recommended_scale_range=(0.80, 1.45),
        recommended_height_gain=0.90,
        min_relief_m=400.0,
    ),
    GalaxyStampSpec(
        planet_key="vesper",
        stamp_id="vesper_coast_kenai_headland",
        title="Bear Glacier Coastal Headland",
        location="Kenai Fjords / Bear Glacier, AK (USA)",
        data_source="Mapzen Terrarium z15 (USGS 3DEP IfSAR)",
        lat=59.9550,
        lon=-149.6250,
        zoom=15,
        target_span_m=4400.0,
        detrend_mode="disk",
        strata_dip_deg=14.0,
        strata_azimuth_deg=315.0,
        strata_wavelengths_m=(70.0, 25.0, 8.8),
        micro_facet_boost=0.0,
        biome_weights={"CoastalCliff": 1.0, "GlacialIce": 0.90, "BorealForest": 0.70, "RockyHighland": 0.75},
        recommended_scale_range=(0.75, 1.40),
        recommended_height_gain=0.95,
        min_relief_m=400.0,
    ),
    GalaxyStampSpec(
        planet_key="vesper",
        stamp_id="vesper_nunatak_baker_glacier",
        title="Mt. Baker Icefield Nunataks",
        location="Mt. Baker / Coleman Glacier, WA (USA)",
        data_source="Mapzen Terrarium z15 (USGS 3DEP Lidar)",
        lat=48.7820,
        lon=-121.8250,
        zoom=15,
        target_span_m=4200.0,
        detrend_mode="annulus",
        strata_dip_deg=11.5,
        strata_azimuth_deg=105.0,
        strata_wavelengths_m=(76.0, 26.0, 9.2),
        micro_facet_boost=0.0,
        biome_weights={"GlacialIce": 1.0, "SnowPeak": 1.0, "RockyHighland": 0.80},
        recommended_scale_range=(0.85, 1.50),
        recommended_height_gain=1.0,
        min_relief_m=400.0,
    ),

    # =========================================================================
    # 3. CINDER (10 Stamps) — Calderas, Basalt Gorges, Obsidian, Faults & Craters
    # =========================================================================
    GalaxyStampSpec(
        planet_key="cinder",
        stamp_id="cinder_caldera_st_helens",
        title="Mt. St. Helens Blasted Caldera",
        location="Mount St. Helens, WA (USA)",
        data_source="Mapzen Terrarium z15 (USGS 3DEP Lidar)",
        lat=46.1990,
        lon=-122.1890,
        zoom=15,
        target_span_m=4400.0,
        detrend_mode="annulus",
        strata_dip_deg=6.5,
        strata_azimuth_deg=15.0,
        strata_wavelengths_m=(56.0, 20.0, 7.2),
        micro_facet_boost=0.0,
        biome_weights={"VolcanicBasalt": 1.0, "RockyHighland": 0.90},
        recommended_scale_range=(0.85, 1.55),
        recommended_height_gain=1.05,
        min_relief_m=400.0,
    ),
    GalaxyStampSpec(
        planet_key="cinder",
        stamp_id="cinder_caldera_crater_lake",
        title="Crater Lake Collapsed Rim",
        location="Crater Lake / Hillman & Watchman Rim, OR (USA)",
        data_source="Mapzen Terrarium z15 (USGS 3DEP Lidar)",
        lat=42.9480,
        lon=-122.1820,
        zoom=15,
        target_span_m=4200.0,
        detrend_mode="disk",
        strata_dip_deg=5.0,
        strata_azimuth_deg=95.0,
        strata_wavelengths_m=(52.0, 18.5, 6.5),
        micro_facet_boost=0.0,
        biome_weights={"VolcanicBasalt": 1.0, "RockyHighland": 0.85},
        recommended_scale_range=(0.80, 1.45),
        recommended_height_gain=1.0,
        min_relief_m=400.0,
    ),
    GalaxyStampSpec(
        planet_key="cinder",
        stamp_id="cinder_volcano_kilauea",
        title="Kilauea Halemaʻumaʻu Pit & Rift",
        location="Kilauea Summit Caldera, HI (USA)",
        data_source="Mapzen Terrarium z15 (USGS 3DEP Lidar)",
        lat=19.4060,
        lon=-155.2680,
        zoom=15,
        target_span_m=5600.0,
        detrend_mode="disk",
        strata_dip_deg=2.0,
        strata_azimuth_deg=140.0,
        strata_wavelengths_m=(38.0, 14.0, 5.2),
        micro_facet_boost=0.0,
        biome_weights={"VolcanicBasalt": 1.0, "RockyHighland": 0.70},
        recommended_scale_range=(0.80, 1.50),
        recommended_height_gain=1.15,
        min_relief_m=120.0,
    ),
    GalaxyStampSpec(
        planet_key="cinder",
        stamp_id="cinder_cones_craters_moon",
        title="Sunset Crater Cinder Cones",
        location="San Francisco Volcanic Field / Sunset Crater, AZ (USA)",
        data_source="Mapzen Terrarium z15 (USGS 3DEP Lidar)",
        lat=35.3820,
        lon=-111.5150,
        zoom=15,
        target_span_m=4400.0,
        detrend_mode="annulus",
        strata_dip_deg=4.5,
        strata_azimuth_deg=250.0,
        strata_wavelengths_m=(48.0, 17.5, 6.2),
        micro_facet_boost=0.0,
        biome_weights={"VolcanicBasalt": 1.0, "RockyHighland": 0.80},
        recommended_scale_range=(0.75, 1.40),
        recommended_height_gain=1.0,
        min_relief_m=400.0,
    ),
    GalaxyStampSpec(
        planet_key="cinder",
        stamp_id="cinder_basalt_canyon_rio",
        title="Rio Grande Basalt Rift Gorge",
        location="Rio Grande Gorge / Guadalupe Dome, NM (USA)",
        data_source="Mapzen Terrarium z15 (USGS 3DEP Lidar)",
        lat=36.7350,
        lon=-105.6850,
        zoom=15,
        target_span_m=4200.0,
        detrend_mode="disk",
        strata_dip_deg=2.4,
        strata_azimuth_deg=60.0,
        strata_wavelengths_m=(44.0, 16.0, 5.8),
        micro_facet_boost=0.0,
        biome_weights={"VolcanicBasalt": 1.0, "RockyHighland": 0.85},
        recommended_scale_range=(0.75, 1.40),
        recommended_height_gain=1.0,
        min_relief_m=400.0,
    ),
    GalaxyStampSpec(
        planet_key="cinder",
        stamp_id="cinder_crater_barringer",
        title="Barringer Impact Crater Rim",
        location="Meteor Crater (Barringer), AZ (USA)",
        data_source="Mapzen Terrarium z15 (USGS 3DEP Lidar)",
        lat=35.0275,
        lon=-111.0225,
        zoom=15,
        target_span_m=2600.0,
        detrend_mode="annulus",
        strata_dip_deg=3.0,
        strata_azimuth_deg=180.0,
        strata_wavelengths_m=(30.0, 11.5, 4.4),
        micro_facet_boost=0.0,
        biome_weights={"VolcanicBasalt": 0.90, "RockyHighland": 1.0},
        recommended_scale_range=(0.65, 1.40),
        recommended_height_gain=1.10,
        min_relief_m=120.0,
    ),
    GalaxyStampSpec(
        planet_key="cinder",
        stamp_id="cinder_plateau_newberry_obsidian",
        title="Newberry Obsidian Lava Plateau",
        location="Newberry Volcano / Big Obsidian Flow, OR (USA)",
        data_source="Mapzen Terrarium z15 (USGS 3DEP Lidar)",
        lat=43.6950,
        lon=-121.2550,
        zoom=15,
        target_span_m=4400.0,
        detrend_mode="disk",
        strata_dip_deg=3.2,
        strata_azimuth_deg=30.0,
        strata_wavelengths_m=(46.0, 16.5, 6.0),
        micro_facet_boost=0.0,
        biome_weights={"VolcanicBasalt": 1.0, "RockyHighland": 0.75},
        recommended_scale_range=(0.80, 1.45),
        recommended_height_gain=1.0,
        min_relief_m=400.0,
    ),
    GalaxyStampSpec(
        planet_key="cinder",
        stamp_id="cinder_fault_steens_scarp",
        title="Steens Basalt Fault-Block Scarp",
        location="Steens Mountain East Escarpment, OR (USA)",
        data_source="Mapzen Terrarium z15 (USGS 3DEP Lidar)",
        lat=42.6420,
        lon=-118.5650,
        zoom=15,
        target_span_m=4400.0,
        detrend_mode="disk",
        strata_dip_deg=4.0,
        strata_azimuth_deg=275.0,
        strata_wavelengths_m=(60.0, 21.0, 7.4),
        micro_facet_boost=0.0,
        biome_weights={"VolcanicBasalt": 1.0, "RockyHighland": 0.95},
        recommended_scale_range=(0.80, 1.50),
        recommended_height_gain=0.95,
        min_relief_m=400.0,
    ),
    GalaxyStampSpec(
        planet_key="cinder",
        stamp_id="cinder_ash_haleakala_rift",
        title="Haleakala Ash Cones & Rift Basin",
        location="Haleakala Volcanic Rift Crater, HI (USA)",
        data_source="Mapzen Terrarium z15 (USGS 3DEP Lidar)",
        lat=20.7150,
        lon=-156.2150,
        zoom=15,
        target_span_m=4400.0,
        detrend_mode="disk",
        strata_dip_deg=5.5,
        strata_azimuth_deg=115.0,
        strata_wavelengths_m=(50.0, 18.0, 6.4),
        micro_facet_boost=0.0,
        biome_weights={"VolcanicBasalt": 1.0, "RockyHighland": 0.85},
        recommended_scale_range=(0.80, 1.50),
        recommended_height_gain=1.0,
        min_relief_m=400.0,
    ),
    GalaxyStampSpec(
        planet_key="cinder",
        stamp_id="cinder_spur_shasta_lava",
        title="Shastina Volcanic Vent & Lava Spur",
        location="Mt. Shasta / Shastina Cone, CA (USA)",
        data_source="Mapzen Terrarium z15 (USGS 3DEP Lidar)",
        lat=41.4090,
        lon=-122.2200,
        zoom=15,
        target_span_m=4200.0,
        detrend_mode="annulus",
        strata_dip_deg=8.0,
        strata_azimuth_deg=200.0,
        strata_wavelengths_m=(68.0, 24.0, 8.6),
        micro_facet_boost=0.0,
        biome_weights={"VolcanicBasalt": 1.0, "RockyHighland": 0.95},
        recommended_scale_range=(0.85, 1.50),
        recommended_height_gain=1.0,
        min_relief_m=400.0,
    ),
]

ALL_MANAGED_STAMPS: list[GalaxyStampSpec] = ARDEN_EXPANSION_STAMPS + GALAXY_STAMPS


# ---------------------------------------------------------------------------
# Tile Caching & Multi-Year swisstopo swissALTI3D Fetching
# ---------------------------------------------------------------------------

def tile_cache_path(z: int, x: int, y: int) -> Path:
    return TILE_CACHE_DIR / f"z{z}_{x}_{y}.png"


def swiss_cache_path(e: int, n: int) -> Path:
    return TILE_CACHE_DIR / f"swissalti3d_{e}_{n}_2m.tif"


def download_terrarium_tile(z: int, x: int, y: int) -> tuple[Path, bool]:
    path = tile_cache_path(z, x, y)
    if path.is_file() and path.stat().st_size > 256:
        return path, False
    path.parent.mkdir(parents=True, exist_ok=True)
    url = TERRARIUM_URL.format(z=z, x=x, y=y)
    last_err: Exception | None = None
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "SpaceGame-GalaxyLidarStampBuilder/2.0"})
            with urllib.request.urlopen(req, timeout=20) as resp:
                raw = resp.read()
            Image.open(io.BytesIO(raw)).verify()
            tmp = path.with_suffix(".tmp")
            tmp.write_bytes(raw)
            os.replace(tmp, path)
            return path, True
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            last_err = exc
            time.sleep(0.5 * (attempt + 1))
    raise RuntimeError(f"Failed downloading {url}: {last_err}")


def download_swiss_tile_multiyear(e: int, n: int) -> tuple[Path, bool]:
    path = swiss_cache_path(e, n)
    if path.is_file() and path.stat().st_size > 1024:
        return path, False
    path.parent.mkdir(parents=True, exist_ok=True)
    last_err: Exception | None = None
    for yr in SWISS_SEARCH_YEARS:
        url = SWISSALTI3D_YEAR_URL.format(yr=yr, e=e, n=n)
        for attempt in range(2):
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "SpaceGame-GalaxyLidarStampBuilder/2.0"})
                with urllib.request.urlopen(req, timeout=25) as resp:
                    raw = resp.read()
                arr = np.asarray(Image.open(io.BytesIO(raw)), dtype=np.float32)
                if arr.shape != (500, 500):
                    raise ValueError(f"Unexpected swissALTI3D tile shape {arr.shape}")
                tmp = path.with_suffix(".tmp")
                tmp.write_bytes(raw)
                os.replace(tmp, path)
                return path, True
            except urllib.error.HTTPError as exc:
                last_err = exc
                if exc.code == 404:
                    break
                time.sleep(0.4 * (attempt + 1))
            except (urllib.error.URLError, TimeoutError, OSError, ValueError) as exc:
                last_err = exc
                time.sleep(0.5 * (attempt + 1))
    raise RuntimeError(f"Failed downloading swissALTI3D tile {e}-{n} across {SWISS_SEARCH_YEARS}: {last_err}")


def fetch_all_galaxy_tiles(stamps: list[GalaxyStampSpec]) -> None:
    TILE_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    terrarium_tiles: set[tuple[int, int, int]] = set()
    swiss_tiles: set[tuple[int, int]] = set()
    for gspec in stamps:
        aspec = gspec.to_arden_spec()
        if gspec.provider == "swissalti3d":
            stiles, _ = arden.required_swiss_tiles_for_stamp(aspec)
            swiss_tiles.update(stiles)
        else:
            tiles, _ = arden.required_tiles_for_stamp(aspec)
            terrarium_tiles.update(tiles)

    t0 = time.time()
    downloaded = 0
    cached = 0
    print(
        f"[fetch] Ensuring {len(terrarium_tiles)} Mapzen Terrarium z15 tiles + "
        f"{len(swiss_tiles)} swisstopo swissALTI3D 2m Lidar tiles across {len(stamps)} stamps..."
    )
    with concurrent.futures.ThreadPoolExecutor(max_workers=14) as pool:
        futs = [pool.submit(download_terrarium_tile, z, x, y) for (z, x, y) in sorted(terrarium_tiles)]
        futs.extend(pool.submit(download_swiss_tile_multiyear, e, n) for (e, n) in sorted(swiss_tiles))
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


def stitch_galaxy_dem_padded(
    gspec: GalaxyStampSpec,
    out_size: int,
    pad_px: int = 128,
) -> tuple[np.ndarray, float, dict[str, Any]]:
    aspec = gspec.to_arden_spec()
    if gspec.provider == "swissalti3d":
        _, meta = arden.required_swiss_tiles_for_stamp(aspec)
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
                ry = (n1 - tn) * 500
                rx = (te - e0) * 500
                mosaic[ry : ry + 500, rx : rx + 500] = tile
        if np.any(mosaic < -1000.0):
            invalid = mosaic < -1000.0
            _, nearest = ndimage.distance_transform_edt(invalid, return_indices=True)
            mosaic = mosaic[tuple(nearest)]
        raw_px_m = 2.0
        cx = (meta["ce"] - e0 * 1000.0) / raw_px_m
        cy = ((n1 + 1) * 1000.0 - meta["cn"]) / raw_px_m
    else:
        _, meta = arden.required_tiles_for_stamp(aspec)
        x0, x1 = meta["x0"], meta["x1"]
        y0, y1 = meta["y0"], meta["y1"]
        nx = x1 - x0 + 1
        ny = y1 - y0 + 1
        mosaic = np.empty((ny * 256, nx * 256), dtype=np.float64)
        for ty in range(y0, y1 + 1):
            for tx in range(x0, x1 + 1):
                p = tile_cache_path(gspec.zoom, tx, ty)
                if not p.is_file():
                    raise FileNotFoundError(f"Missing cached tile {p}. Run --fetch-only first.")
                rgb = np.asarray(Image.open(p).convert("RGB"), dtype=np.float64)
                h = (rgb[:, :, 0] * 256.0 + rgb[:, :, 1] + rgb[:, :, 2] / 256.0) - 32768.0
                ry = (ty - y0) * 256
                rx = (tx - x0) * 256
                mosaic[ry : ry + 256, rx : rx + 256] = h
        raw_px_m = meta["px_m"]
        cx = (meta["fx"] - x0) * 256.0
        cy = (meta["fy"] - y0) * 256.0

    out_px_m = gspec.target_span_m / float(out_size)
    padded_size = out_size + 2 * pad_px
    padded_span_raw_px = (padded_size * out_px_m) / raw_px_m

    src_mosaic = mosaic
    if out_px_m / raw_px_m > 1.35:
        src_mosaic = ndimage.gaussian_filter(mosaic, sigma=0.45 * (out_px_m / raw_px_m))

    coords_1d = np.linspace(-0.5 * padded_span_raw_px, 0.5 * padded_span_raw_px, padded_size, dtype=np.float64)
    gy, gx = np.meshgrid(cy + coords_1d, cx + coords_1d, indexing="ij")
    dem = ndimage.map_coordinates(src_mosaic, [gy, gx], order=3, mode="nearest")

    core = dem[pad_px:-pad_px, pad_px:-pad_px]
    raw_min = float(core.min())
    raw_max = float(core.max())
    raw_relief = raw_max - raw_min
    gy_c, gx_c = np.gradient(core, out_px_m)
    slope_deg = np.degrees(np.arctan(np.hypot(gx_c, gy_c)))
    flat_frac = float(np.mean(slope_deg < 0.20))
    sea_frac = float(np.mean(core <= 0.5))

    if raw_min < -150.0:
        raise ValueError(f"Stamp {gspec.stamp_id} contains bathymetry/nodata spike ({raw_min:.1f} m)!")
    if raw_relief < gspec.min_relief_m:
        raise ValueError(
            f"Stamp {gspec.stamp_id} has insufficient relief ({raw_relief:.1f} m < {gspec.min_relief_m:.1f} m)!"
        )
    if flat_frac > 0.16:
        raise ValueError(f"Stamp {gspec.stamp_id} has excessive flat-water/plain fraction ({flat_frac*100:.1f}% > 16%)!")

    steep = slope_deg > 10.0
    if np.sum(steep) > 500:
        d1 = np.abs(np.diff(core, axis=1))
        zero_step = float(np.mean(d1[steep[:, :-1]] < 1e-3))
        if zero_step > 0.08:
            raise ValueError(f"Stamp {gspec.stamp_id} shows stair-stepping ({zero_step*100:.1f}% zero steps)!")
    else:
        zero_step = 0.0

    dem = arden.apply_physical_sharpening(dem, out_px_m, gspec.micro_facet_boost, seed=arden.hash_str(gspec.stamp_id))

    stats = {
        "raw_px_m": round(raw_px_m, 3),
        "out_px_m": round(out_px_m, 3),
        "raw_min_m": round(raw_min, 2),
        "raw_max_m": round(raw_max, 2),
        "raw_relief_m": round(raw_relief, 2),
        "flat_fraction": round(flat_frac, 4),
        "sea_fraction": round(sea_frac, 4),
        "zero_step_ratio": round(zero_step, 5),
        "p95_slope_deg": round(float(np.percentile(slope_deg, 95)), 1),
        "tile_grid": [nx, ny],
    }
    return dem, out_px_m, stats


def encode_galaxy_biome_mask(biome_weights: dict[str, float]) -> int:
    mask = 0
    for name, w in biome_weights.items():
        if w > 0.0 and name in GALAXY_BIOME_BITS:
            mask |= GALAXY_BIOME_BITS[name]
    return mask


# ---------------------------------------------------------------------------
# Planet-Tinted Hillshade & 40-Stamp (4 Planets × 10 Stamps) Overview Sheet
# ---------------------------------------------------------------------------

def render_planet_hillshade_rgb(
    z: np.ndarray,
    px_m: float,
    window: np.ndarray,
    planet_key: str,
) -> np.ndarray:
    z_exag = 1.55 if (float(z.max() - z.min()) < 320.0) else 1.18
    shade, _, _ = arden.compute_hillshade(z, px_m, azimuth_deg=315.0, altitude_deg=31.0, z_exag=z_exag)
    pmeta = PLANET_META[planet_key]
    sun_tint = pmeta["hillshade_sun"]
    shd_tint = pmeta["hillshade_shd"]
    t = np.clip((shade - 0.14) / 0.86, 0.0, 1.0)[:, :, None]
    rgb = (shd_tint * (1.0 - t) + sun_tint * t) * (0.20 + 0.85 * shade[:, :, None])
    z_lo, z_hi = float(np.percentile(z, 5)), float(np.percentile(z, 98))
    zn = np.clip((z - z_lo) / max(z_hi - z_lo, 1.0), 0.0, 1.0)
    rgb *= (0.84 + 0.20 * zn)[:, :, None]
    ring_fade = 0.72 + 0.28 * arden.smoothstep(0.0, 0.12, window)
    rgb *= ring_fade[:, :, None]
    return np.round(np.clip(rgb, 0.0, 1.0) * 255.0).astype(np.uint8)


def build_overview_record_from_pstamp(
    planet_key: str,
    manifest_entry: dict[str, Any],
    pstamp_path: Path,
) -> dict[str, Any]:
    """Read an existing .pstamp cleanly from disk to render its overview card without modifying it."""
    hdr, delta_h, masks_u8 = arden.read_pstamp(pstamp_path)
    size = int(hdr["width"])
    span_m = float(hdr["physicalSpanM"])
    px_m = span_m / float(size)
    window = arden.quintic_radial_window(size, r0=0.68, r1=0.98)
    masks_f = {
        "flow": masks_u8[:, :, 0].astype(np.float64) / 255.0,
        "talus": masks_u8[:, :, 1].astype(np.float64) / 255.0,
        "wear": masks_u8[:, :, 2].astype(np.float64) / 255.0,
        "strata": masks_u8[:, :, 3].astype(np.float64) / 255.0,
    }
    hillshade_rgb = render_planet_hillshade_rgb(delta_h.astype(np.float64), px_m, window, planet_key)
    overlay_rgb = arden.render_erosion_overlay_rgb(delta_h.astype(np.float64), px_m, masks_f)
    return {
        "id": manifest_entry["id"],
        "title": manifest_entry["title"],
        "location": manifest_entry["provenance"]["location"],
        "source": manifest_entry["provenance"]["source"],
        "span_m": span_m,
        "out_px_m": float(manifest_entry["format"]["texel_size_m"]),
        "raw_relief_m": float(manifest_entry["provenance"]["raw_relief_m"]),
        "min_delta_m": float(manifest_entry["format"]["min_delta_m"]),
        "max_delta_m": float(manifest_entry["format"]["max_delta_m"]),
        "file_bytes": int(manifest_entry["format"]["file_bytes"]),
        "mask_p95": manifest_entry["format"]["mask_p95"],
        "hillshade_rgb": hillshade_rgb,
        "overlay_rgb": overlay_rgb,
    }


def build_40stamp_overview_sheet(
    records_by_planet: dict[str, list[dict[str, Any]]],
    out_path: Path,
) -> None:
    """Render 2400x2800 crisp 4-planet × 10-stamp (40 real-Lidar stamps) overview contact sheet."""
    W, H = 2400, 2800
    canvas = Image.new("RGB", (W, H), (11, 14, 20))
    draw = ImageDraw.Draw(canvas)

    f_title = arden.load_font(33, bold=True)
    f_sub = arden.load_font(17, bold=False)
    f_sec = arden.load_font(20, bold=True)
    f_sec_sub = arden.load_font(14, bold=False)
    f_card_t = arden.load_font(13, bold=True)
    f_card_m = arden.load_font(11, bold=False)
    f_badge = arden.load_font(9, bold=True)

    # Top Master Header (0..92)
    draw.rectangle([0, 0, W, 92], fill=(18, 23, 32))
    draw.line([0, 92, W, 92], fill=(56, 72, 96), width=2)
    draw.text(
        (28, 14),
        "SPACEGAME GALAXY REAL-LIDAR SPHERICAL STAMP BANK  —  40 BIOME STAMPS (10 PER PLANET • 240 MiB)",
        fill=(244, 248, 255),
        font=f_title,
    )
    draw.text(
        (28, 56),
        "PSTAMP01 Binary Format (1024×1024 uint16 Height + RGBA8 Erosion Masks, C2 Radially Feathered)   |   "
        "Left: Lidar Hillshade  •  Right: R=Cyan Flow, G=Amber Talus, B=White Wear, A=Strata",
        fill=(164, 184, 210),
        font=f_sub,
    )

    planet_order = ("arden", "kharis", "vesper", "cinder")
    top_y = 104
    band_gap = 14
    band_h = (H - top_y - 16 - 3 * band_gap) // 4  # 659 px per planet band
    margin_x = 20
    col_gap = 10
    row_gap = 10

    for p_idx, pkey in enumerate(planet_order):
        recs = records_by_planet[pkey]
        pmeta = PLANET_META[pkey]
        accent = pmeta["accent_rgb"]
        by0 = top_y + p_idx * (band_h + band_gap)

        draw.rounded_rectangle(
            [margin_x, by0, W - margin_x, by0 + band_h],
            radius=10,
            fill=(17, 21, 29),
            outline=accent,
            width=2,
        )

        hdr_h = 40
        draw.rounded_rectangle(
            [margin_x + 2, by0 + 2, W - margin_x - 2, by0 + hdr_h],
            radius=8,
            fill=pmeta["bg_tint"],
        )
        draw.line([margin_x + 2, by0 + hdr_h, W - margin_x - 2, by0 + hdr_h], fill=accent, width=2)

        total_mib = sum(r["file_bytes"] for r in recs) / (1024.0 * 1024.0)
        reliefs = [r["raw_relief_m"] for r in recs]
        draw.text(
            (margin_x + 14, by0 + 9),
            f"{p_idx + 1}. {pmeta['name'].upper()} ({pmeta['archetype']})  —  {pmeta['subtitle']}",
            fill=accent,
            font=f_sec,
        )
        summary_txt = f"{len(recs)} Stamps • {total_mib:.0f} MiB • Relief {min(reliefs):.0f}–{max(reliefs):.0f} m • Content/Terrain/Stamps/{pkey}/"
        bbox = draw.textbbox((0, 0), summary_txt, font=f_sec_sub)
        draw.text((W - margin_x - 14 - (bbox[2] - bbox[0]), by0 + 13), summary_txt, fill=(198, 212, 228), font=f_sec_sub)

        # 2 rows × 5 columns of stamp cards inside this planet band
        inner_x0 = margin_x + 10
        inner_y0 = by0 + hdr_h + 8
        inner_w = (W - 2 * margin_x) - 20
        inner_h = band_h - hdr_h - 16
        card_w = (inner_w - 4 * col_gap) // 5  # ~460 px
        card_h = (inner_h - row_gap) // 2      # ~296 px

        for s_idx, rec in enumerate(recs):
            r_i = s_idx // 5
            c_i = s_idx % 5
            cx0 = inner_x0 + c_i * (card_w + col_gap)
            cy0 = inner_y0 + r_i * (card_h + row_gap)

            draw.rounded_rectangle(
                [cx0, cy0, cx0 + card_w, cy0 + card_h],
                radius=7,
                fill=(23, 28, 39),
                outline=(50, 62, 82),
                width=1,
            )

            img_sz = min((card_w - 16 - 6) // 2, card_h - 76)  # ~219 px
            pair_w = img_sz * 2 + 6
            ix0 = cx0 + (card_w - pair_w) // 2
            iy0 = cy0 + 36

            draw.text((cx0 + 8, cy0 + 5), f"{s_idx + 1}. {rec['id']}", fill=(242, 246, 255), font=f_card_t)
            draw.text((cx0 + 8, cy0 + 20), f"{rec['title']}", fill=(154, 174, 200), font=f_card_m)

            hs_im = Image.fromarray(rec["hillshade_rgb"]).resize((img_sz, img_sz), Image.Resampling.LANCZOS)
            ov_im = Image.fromarray(rec["overlay_rgb"]).resize((img_sz, img_sz), Image.Resampling.LANCZOS)
            canvas.paste(hs_im, (ix0, iy0))
            canvas.paste(ov_im, (ix0 + img_sz + 6, iy0))

            draw.rectangle([ix0, iy0, ix0 + img_sz, iy0 + img_sz], outline=(66, 80, 102), width=1)
            draw.rectangle([ix0 + img_sz + 6, iy0, ix0 + 2 * img_sz + 6, iy0 + img_sz], outline=(66, 80, 102), width=1)

            draw.rectangle([ix0 + 3, iy0 + 3, ix0 + 72, iy0 + 16], fill=(12, 16, 22))
            draw.text((ix0 + 6, iy0 + 4), "LIDAR RELIEF", fill=(230, 236, 244), font=f_badge)
            draw.rectangle([ix0 + img_sz + 9, iy0 + 3, ix0 + img_sz + 86, iy0 + 16], fill=(12, 16, 22))
            draw.text((ix0 + img_sz + 12, iy0 + 4), "EROSION RGBA", fill=(104, 236, 246), font=f_badge)

            ty = iy0 + img_sz + 5
            mm = rec["mask_p95"]
            src_tag = "swissALTI3D 2m" if "swiss" in rec["source"].lower() else "USGS 3DEP z15"
            draw.text(
                (cx0 + 8, ty),
                f"{rec['span_m']/1000.0:.1f}km ({rec['out_px_m']:.1f}m/px) • Rel {rec['raw_relief_m']:.0f}m • Δ[{rec['min_delta_m']:+.0f},{rec['max_delta_m']:+.0f}]m",
                fill=(220, 230, 242),
                font=f_card_m,
            )
            draw.text(
                (cx0 + 8, ty + 15),
                f"{src_tag} | F={mm['flow']:.2f} T={mm['talus']:.2f} W={mm['wear']:.2f} S={mm['strata']:.2f}",
                fill=(146, 178, 198),
                font=f_card_m,
            )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path, quality=94, subsampling=0)
    print(f"[overview] Wrote {out_path.relative_to(REPO_ROOT)} ({W}x{H})")


def composite_3planet_showcase(
    kharis_png: Path,
    vesper_png: Path,
    cinder_png: Path,
    out_path: Path,
) -> None:
    """Composite three 800x900 Cycles OptiX renders into the 2400x900 Galaxy 3-Planet 3D Showcase."""
    W, H = 2400, 900
    panels = [
        (
            "KHARIS  —  ARID RED-ROCK CANYON & MESAS",
            "Hero Stamp: kharis_canyon_grand_canyon.pstamp (Grand Canyon USGS 3DEP Lidar, 1,291 m Relief • 10-Stamp Bank)",
            "• Erosion-Driven PBR: Red-sandstone strata ledges (A), desert wash silt (R), terracotta Talus scree (G), bleached rim Wear (B)",
            "• 3D Scatter: Desert sandstone boulders clustered on Talus scree fans & incised wash beds",
            kharis_png,
            (248, 166, 92),
            (28, 18, 14, 214),
        ),
        (
            "VESPER  —  ARCTIC ALPINE HORNS & GLACIAL CIRQUE",
            "Hero Stamp: vesper_cirque_jungfrau_eiger.pstamp (swisstopo 2.0m Airborne Lidar, 2,274 m Relief • 10-Stamp Bank)",
            "• Erosion-Driven PBR: Wind-scoured snow & blue glacial ice in Flow cirques (R), sheer granite strata (A), razor Wear arêtes (B)",
            "• 3D Scatter: Frost-shattered granite boulders on glacial Talus moraines + frost-dusted alpine conifers",
            vesper_png,
            (112, 224, 255),
            (12, 22, 32, 214),
        ),
        (
            "CINDER  —  SCORCHED VOLCANIC CALDERA & MAGMA RIFT",
            "Hero Stamp: cinder_caldera_st_helens.pstamp (Mt. St. Helens USGS 3DEP Lidar, 1,118 m Relief • 10-Stamp Bank)",
            "• Erosion-Driven PBR: Scorched basalt strata (A), incandescent magma glowing inside deep Flow fissures (R), ash/cinder scree (G)",
            "• 3D Scatter: Jagged volcanic obsidian/basalt blocks scattered across caldera Talus skirts",
            cinder_png,
            (255, 110, 68),
            (30, 14, 14, 214),
        ),
    ]

    canvas = Image.new("RGB", (W, H), (10, 13, 18))
    for i, (_, _, _, _, ppath, _, _) in enumerate(panels):
        im = Image.open(ppath).convert("RGB").resize((800, 900), Image.Resampling.LANCZOS)
        canvas.paste(im, (i * 800, 0))

    rgba = canvas.convert("RGBA")
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)

    od.rectangle([0, 0, W, 64], fill=(10, 14, 21, 204))
    od.line([0, 64, W, 64], fill=(82, 106, 138, 190), width=2)
    for xdiv in (800, 1600):
        od.rectangle([xdiv - 2, 65, xdiv + 2, H], fill=(230, 238, 248, 220))

    f_hdr = arden.load_font(23, bold=True)
    f_sub = arden.load_font(15, bold=False)
    f_tag = arden.load_font(17, bold=True)
    f_body = arden.load_font(12, bold=False)

    od.text(
        (26, 11),
        "SPACEGAME GALAXY REAL-LIDAR 3D SHOWCASE  —  KHARIS (DESERT)  •  VESPER (ALPINE)  •  CINDER (VOLCANIC)",
        fill=(246, 250, 255, 255),
        font=f_hdr,
    )
    od.text(
        (26, 40),
        "AWS NVIDIA L4 GPU Cycles OptiX Renders  •  Real Public-Domain Lidar (.pstamp, 10/Planet) + 4-Channel Physical Erosion Masks [Flow, Talus, Wear, Strata] + 2K Scanned PBR",
        fill=(176, 196, 222, 255),
        font=f_sub,
    )

    for i, (ptag, psub, l1, l2, _, accent, bg_rgba) in enumerate(panels):
        x0 = i * 800 + (2 if i > 0 else 0)
        x1 = (i + 1) * 800 - (2 if i < 2 else 0)
        od.rectangle([x0, H - 102, x1, H], fill=bg_rgba)
        od.line([x0, H - 102, x1, H - 102], fill=(*accent, 235), width=2)
        od.text((x0 + 18, H - 93), ptag, fill=(*accent, 255), font=f_tag)
        od.text((x0 + 18, H - 69), psub, fill=(230, 238, 248, 255), font=f_body)
        od.text((x0 + 18, H - 48), l1, fill=(202, 216, 228, 255), font=f_body)
        od.text((x0 + 18, H - 28), l2, fill=(182, 200, 216, 255), font=f_body)

    final = Image.alpha_composite(rgba, overlay).convert("RGB")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    final.save(out_path, quality=94, subsampling=0)
    print(f"[3d] Wrote {out_path.relative_to(REPO_ROOT)} ({W}x{H})")


# ---------------------------------------------------------------------------
# Main Galaxy Baking Pipeline (Cache-Aware + Preserves Original 6 Arden Stamps)
# ---------------------------------------------------------------------------

def load_existing_manifest_map(planet_key: str) -> dict[str, dict[str, Any]]:
    mpath = STAMPS_BASE_DIR / planet_key / f"{planet_key}_stamps_manifest.json"
    if not mpath.is_file():
        return {}
    data = json.loads(mpath.read_text(encoding="utf-8"))
    return {e["id"]: e for e in data.get("stamps", [])}


def build_manifest_entry(gspec: GalaxyStampSpec, resolution: int, stats: dict[str, Any], exp_info: dict[str, Any]) -> dict[str, Any]:
    placement_key = "arden_placement" if gspec.planet_key == "arden" else "placement"
    return {
        "id": gspec.stamp_id,
        "file": f"{gspec.stamp_id}.pstamp",
        "title": gspec.title,
        "provenance": {
            "location": gspec.location,
            "source": gspec.data_source,
            "license": (
                "Open Government Data / CC0-equivalent (swisstopo swissALTI3D)"
                if gspec.provider == "swissalti3d"
                else "Public Domain / Open Data (AWS Terrain Tiles — USGS 3DEP Lidar / IfSAR)"
            ),
            "lat": gspec.lat,
            "lon": gspec.lon,
            "zoom": gspec.zoom,
            "raw_px_m": stats["raw_px_m"],
            "raw_elevation_min_m": stats["raw_min_m"],
            "raw_elevation_max_m": stats["raw_max_m"],
            "raw_relief_m": stats["raw_relief_m"],
            "flat_fraction": stats["flat_fraction"],
            "p95_slope_deg": stats["p95_slope_deg"],
        },
        "format": {
            "magic": "PSTAMP01",
            "width": resolution,
            "height": resolution,
            "physical_span_m": gspec.target_span_m,
            "texel_size_m": stats["out_px_m"],
            "min_delta_m": exp_info["min_delta_m"],
            "max_delta_m": exp_info["max_delta_m"],
            "delta_relief_m": exp_info["delta_relief_m"],
            "quant_step_mm": exp_info["quant_step_mm"],
            "detrend_mode": gspec.detrend_mode,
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
        placement_key: {
            "biome_weights": gspec.biome_weights,
            "recommended_scale_range": list(gspec.recommended_scale_range),
            "recommended_height_gain": gspec.recommended_height_gain,
        },
    }


def process_all_stamps(stamps: list[GalaxyStampSpec], resolution: int, force: bool = False) -> None:
    GEN_OUT_DIR.mkdir(parents=True, exist_ok=True)
    t_total = time.time()
    pad_px = max(resolution // 8, 96)

    existing_manifests = {pk: load_existing_manifest_map(pk) for pk in ("arden", "kharis", "vesper", "cinder")}
    new_entries_by_planet: dict[str, dict[str, dict[str, Any]]] = {pk: {} for pk in ("arden", "kharis", "vesper", "cinder")}

    for gspec in stamps:
        assert gspec.stamp_id not in PROTECTED_ARDEN_IDS, f"Refusing to overwrite protected Arden stamp {gspec.stamp_id}"
        planet_dir = STAMPS_BASE_DIR / gspec.planet_key
        planet_dir.mkdir(parents=True, exist_ok=True)
        pstamp_path = planet_dir / f"{gspec.stamp_id}.pstamp"

        if (
            not force
            and pstamp_path.is_file()
            and pstamp_path.stat().st_size == 64 + resolution * resolution * 6
            and gspec.stamp_id in existing_manifests[gspec.planet_key]
        ):
            print(f"[skip] Reusing verified {pstamp_path.relative_to(REPO_ROOT)}")
            new_entries_by_planet[gspec.planet_key][gspec.stamp_id] = existing_manifests[gspec.planet_key][gspec.stamp_id]
            continue

        t0 = time.time()
        print(f"\n[build] === [{gspec.planet_key.upper()}] {gspec.stamp_id} ({gspec.title}) ===")
        dem_pad, px_m, stats = stitch_galaxy_dem_padded(gspec, out_size=resolution, pad_px=pad_px)
        print(
            f"  stitched {dem_pad.shape[0]}x{dem_pad.shape[1]} padded DEM @ {px_m:.2f} m/px "
            f"(relief={stats['raw_relief_m']:.1f} m, min={stats['raw_min_m']:.1f} m, max={stats['raw_max_m']:.1f} m, "
            f"flat={stats['flat_fraction']*100:.1f}%, slp95={stats['p95_slope_deg']}°, 0step={stats['zero_step_ratio']:.4f})"
        )

        aspec = gspec.to_arden_spec()
        masks_pad = arden.compute_erosion_masks(dem_pad, px_m, aspec)

        dem_core = dem_pad[pad_px : pad_px + resolution, pad_px : pad_px + resolution]
        masks_raw = {
            k: masks_pad[k][pad_px : pad_px + resolution, pad_px : pad_px + resolution]
            for k in ("flow", "talus", "wear", "strata")
        }

        delta_h, masks_feathered, _ = arden.detrend_and_feather(dem_core, masks_raw, gspec.detrend_mode)
        biome_mask = encode_galaxy_biome_mask(gspec.biome_weights)

        exp_info = arden.write_pstamp(
            pstamp_path,
            delta_h,
            masks_feathered,
            physical_span_m=gspec.target_span_m,
            biome_mask=biome_mask,
        )

        _, h_rt, _ = arden.read_pstamp(pstamp_path)
        max_err = float(np.max(np.abs(h_rt - delta_h)))
        assert max_err < 0.05, f"Quantization error too high on {gspec.stamp_id}: {max_err}"

        border_max = max(
            float(np.max(np.abs(delta_h[0, :]))),
            float(np.max(np.abs(delta_h[-1, :]))),
            float(np.max(np.abs(delta_h[:, 0]))),
            float(np.max(np.abs(delta_h[:, -1]))),
        )
        assert border_max < 1e-6, f"Non-zero border detected on {gspec.stamp_id}: {border_max}"

        elapsed = time.time() - t0
        print(
            f"  exported {pstamp_path.relative_to(REPO_ROOT)} ({exp_info['file_bytes']/(1024*1024):.2f} MiB, "
            f"delta=[{exp_info['min_delta_m']:+.1f}, {exp_info['max_delta_m']:+.1f}] m, "
            f"biome={exp_info['biome_mask_hex']}, err={max_err*1000:.1f} mm) in {elapsed:.1f}s"
        )

        new_entries_by_planet[gspec.planet_key][gspec.stamp_id] = build_manifest_entry(gspec, resolution, stats, exp_info)

    # Write/update all 4 planet manifests cleanly (preserving Arden's original 6 entries verbatim!)
    final_manifests: dict[str, list[dict[str, Any]]] = {}
    for pkey in ("arden", "kharis", "vesper", "cinder"):
        entries: list[dict[str, Any]] = []
        if pkey == "arden":
            # Keep the original 6 Arden manifest entries first, untouched!
            orig_order = [
                "arden_alpine_matterhorn",
                "arden_alpine_cascades",
                "arden_temperate_olympic",
                "arden_gorge_columbia",
                "arden_coastal_bigsur",
                "arden_highland_yosemite",
            ]
            for oid in orig_order:
                if oid in existing_manifests["arden"]:
                    entries.append(existing_manifests["arden"][oid])
            for gspec in ARDEN_EXPANSION_STAMPS:
                if gspec.stamp_id in new_entries_by_planet["arden"]:
                    entries.append(new_entries_by_planet["arden"][gspec.stamp_id])
        else:
            for gspec in [s for s in GALAXY_STAMPS if s.planet_key == pkey]:
                if gspec.stamp_id in new_entries_by_planet[pkey]:
                    entries.append(new_entries_by_planet[pkey][gspec.stamp_id])

        if not entries:
            continue

        pmeta = PLANET_META[pkey]
        total_bytes = sum(e["format"]["file_bytes"] for e in entries)
        manifest = {
            "schema_version": 1,
            "planet": pmeta["name"],
            "archetype": pmeta["archetype"],
            "stamp_count": len(entries),
            "resolution": resolution,
            "total_disk_bytes": total_bytes,
            "total_ram_base_mib": round(total_bytes / (1024 * 1024), 2),
            "total_ram_mipped_mib": round((total_bytes * 4.0 / 3.0) / (1024 * 1024), 2),
            "stamps": entries,
        }
        manifest_path = STAMPS_BASE_DIR / pkey / f"{pkey}_stamps_manifest.json"
        manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        print(
            f"[manifest] Wrote {manifest_path.relative_to(REPO_ROOT)} "
            f"({len(entries)} stamps, {manifest['total_ram_base_mib']:.2f} MiB base / "
            f"{manifest['total_ram_mipped_mib']:.2f} MiB mipped)"
        )
        final_manifests[pkey] = entries

    # Build the full 40-stamp (4 planets × 10 stamps) visual overview contact sheet!
    if all(len(final_manifests.get(pk, [])) == 10 for pk in ("arden", "kharis", "vesper", "cinder")):
        print("\n[overview] Rendering 40-stamp (4 planets × 10 stamps) overview contact sheet...")
        records_by_planet: dict[str, list[dict[str, Any]]] = {}
        for pk in ("arden", "kharis", "vesper", "cinder"):
            records_by_planet[pk] = [
                build_overview_record_from_pstamp(pk, entry, STAMPS_BASE_DIR / pk / entry["file"])
                for entry in final_manifests[pk]
            ]
        build_40stamp_overview_sheet(records_by_planet, GEN_OUT_DIR / "galaxy_lidar_stamps_overview.jpg")

    print(f"\n[done] Galaxy 40-stamp pipeline finished in {time.time() - t_total:.1f}s.")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Build 10-per-planet real-Lidar spherical geological stamps for Arden (+4), Kharis (10), Vesper (10) & Cinder (10)."
    )
    parser.add_argument("--fetch-only", action="store_true", help="Only download/cache raw Lidar/DEM tiles.")
    parser.add_argument("--process-only", action="store_true", help="Only bake cached tiles offline.")
    parser.add_argument("--force", action="store_true", help="Force re-baking non-protected stamps even if cached.")
    parser.add_argument(
        "--composite-3d",
        action="store_true",
        help="Composite kharis_panel.png + vesper_panel.png + cinder_panel.png into galaxy_3planet_3d_showcase.jpg.",
    )
    parser.add_argument(
        "--planet",
        choices=("all", "arden", "kharis", "vesper", "cinder"),
        default="all",
        help="Optionally filter to a single planet.",
    )
    parser.add_argument(
        "--resolution",
        type=int,
        default=1024,
        choices=(1024, 2048),
        help="Output stamp resolution in pixels (default: 1024 -> 6.00 MiB/stamp).",
    )
    args = parser.parse_args()

    if args.composite_3d:
        composite_3planet_showcase(
            GEN_OUT_DIR / "kharis_panel.png",
            GEN_OUT_DIR / "vesper_panel.png",
            GEN_OUT_DIR / "cinder_panel.png",
            GEN_OUT_DIR / "galaxy_3planet_3d_showcase.jpg",
        )
        return 0

    selected = ALL_MANAGED_STAMPS if args.planet == "all" else [s for s in ALL_MANAGED_STAMPS if s.planet_key == args.planet]
    if not args.process_only:
        fetch_all_galaxy_tiles(selected)
    if not args.fetch_only:
        process_all_stamps(selected, resolution=args.resolution, force=args.force)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
