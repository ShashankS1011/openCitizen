#!/usr/bin/env python3
"""SpaceGame Ecumenopolis ("CORUSCANT") Phase 4 Shared-Atlas 4K Orbital Planetary Map Generator.

Emits & consumes the single deterministic **Shared Spherical Macro-District Atlas**
(`Content/Places/coruscant_macro_atlas.json`) shared 1-to-1 with `Tools/sites/ecumenopolis_gen.py`:

  - 48 Metropolitan Sector Hubs (`senate_ring`, `polygonal_core`, `conurbation_sprawl`, `civic_nexus`)
  - 12 Major Industrial Works Basins (`industrial_foundry_basin` — dark charcoal soot depressions w/ amber foundry embers)
  - 6 Orbital Tether Spaceports (`intermodal_orbital_tether_port` — blazing ice-cyan double-ring tether hubs)
  - Curved Geodesic Super-Artery Splines (`gold_civic_express`, `cyan_orbital_tether`, `amber_works_freight`)

Bakes 5 photorealistic 4096 x 2048 equirectangular planetary maps directly from the atlas JSON:
  1. `coruscant_albedo_4k.png`   — Pearl-titanium & warm-steel megacity relief vs. dark soot Works basins
  2. `coruscant_emission_4k.png` — Millions of razor-fine 1-2 px pinpoint building-cluster lights,
                                   48 Hubs, 6 blazing cyan Tether Spaceports, 12 ember-flecked Works basins,
                                   and razor-thin 1-2.5 px curved super-arteries (ZERO waffle grids!)
  3. `coruscant_orm_4k.png`      — R: Canyon AO, G: Roughness, B: Metallic
  4. `coruscant_height_4k.png`   — Ultra-fine megaspire cluster relief, hub crowns & depressed Works basins
  5. `coruscant_clouds_4k.png`   — Delicate wispy high-altitude Coriolis weather streaks

Usage (on live NVIDIA L4 workstation via cloud_gpu.py):
    python3 Tools/cloud_gpu.py py Tools/assets/generate_ecumenopolis_orbital_maps.py \\
      --sync-out Content/Places \\
      --sync-out SourceAssets/generated/cities/ecumenopolis_proto/maps \\
      -- --regenerate-atlas
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import time
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
DEFAULT_OUT_DIR = REPO_ROOT / "SourceAssets" / "generated" / "cities" / "ecumenopolis_proto" / "maps"
DEFAULT_ATLAS_PATH = REPO_ROOT / "Content" / "Places" / "coruscant_macro_atlas.json"
PLANET_RADIUS_M = 637_100.0

# Canonical light tint & styling metadata per archetype (shared 1-to-1 with ecumenopolis_gen.py)
ARCHETYPE_ATLAS_META: dict[str, dict[str, Any]] = {
    "imperial_senate_core": {
        "display_name": "Imperial Senate Core",
        "culture": "core_luxury",
        "wealth_range": (0.88, 0.99),
        "height_scale_range": (1.15, 1.42),
        "light_tint": [1.00, 0.88, 0.62],  # Champagne-gold & pearl-white
    },
    "financial_spire_belt": {
        "display_name": "Financial Spire Belt",
        "culture": "core_luxury",
        "wealth_range": (0.80, 0.94),
        "height_scale_range": (1.05, 1.32),
        "light_tint": [0.84, 0.92, 1.00],  # Cool silver-white & pale ice
    },
    "commercial_grand_concourse": {
        "display_name": "Commercial Grand Concourse",
        "culture": "core_luxury",
        "wealth_range": (0.76, 0.90),
        "height_scale_range": (0.95, 1.18),
        "light_tint": [1.00, 0.80, 0.48],  # Warm golden-amber civic
    },
    "residential_arcology_terrace": {
        "display_name": "Residential Arcology Terrace",
        "culture": "core_luxury",
        "wealth_range": (0.60, 0.78),
        "height_scale_range": (0.78, 1.02),
        "light_tint": [1.00, 0.74, 0.42],  # Soft warm residential amber
    },
    "old_quarter_bazaar_canyon": {
        "display_name": "Old-Quarter Bazaar Canyon",
        "culture": "frontier_salvage",
        "wealth_range": (0.28, 0.50),
        "height_scale_range": (0.62, 0.86),
        "light_tint": [1.00, 0.58, 0.28],  # Warm bazaar ochre & lantern orange
    },
    "military_defense_bastion": {
        "display_name": "Military Defense Bastion",
        "culture": "military_heavy",
        "wealth_range": (0.68, 0.84),
        "height_scale_range": (0.84, 1.06),
        "light_tint": [0.76, 0.88, 0.96],  # Crisp tactical steel-white
    },
    "industrial_foundry_basin": {
        "display_name": "Industrial Foundry Basin (The Works)",
        "culture": "industrial_heavy",
        "wealth_range": (0.18, 0.42),
        "height_scale_range": (0.65, 0.96),
        "light_tint": [1.00, 0.42, 0.14],  # Deep furnace smelter ember
    },
    "intermodal_orbital_tether_port": {
        "display_name": "Intermodal Orbital-Tether Spaceport",
        "culture": "industrial_heavy",
        "wealth_range": (0.58, 0.82),
        "height_scale_range": (1.02, 1.28),
        "light_tint": [0.24, 0.90, 1.00],  # Aerospace ice-cyan & landing beacons
    },
}

HUB_NAME_PREFIXES = (
    "Concord", "Aurelia", "Valorum", "Meridian", "Veridian", "Solstice",
    "Kestrel", "Calypso", "Vesper", "Helios", "Cinder", "Chancery",
    "Aldera", "Boreal", "Sovereign", "Zenith", "Arcturus", "Nadir",
    "Onyx", "Vanguard", "Elysian", "Halcyon", "Tarsis", "Coronet",
)
HUB_NAME_SUFFIXES = (
    "Senate Ring", "Spire Plaza", "Grand Concourse", "Arcology", "Exchange",
    "Citadel", "Bazaar Quarter", "Promenade", "Sector Core", "Heights",
)
WORKS_BASIN_NAMES = (
    "The Works Prime Basin", "Ironhearth Smelter Trench", "Vulcan Deep-Core Refinery",
    "Blackstack Foundry Gorge", "Slag-Vault Processing Basin", "Bessemer Thermal Abyss",
    "Crucible Freight Trench", "Furnace-9 Heavy Works", "Cinder-Kiln Industrial Sink",
    "Anvil Orbital Smeltery", "Pyre Catalytic Basin", "Magma-Vent Extraction Works",
)
TETHER_PORT_NAMES = (
    "Orbital Tether Alpha (Equatorial Prime)",
    "Orbital Tether Beta (Eastern Starport)",
    "Orbital Tether Gamma (Western Logistics)",
    "Orbital Tether Delta (Northern Sky-Anchor)",
    "Orbital Tether Epsilon (Southern Bulk Hub)",
    "Orbital Tether Zeta (Antipodal Gateway)",
)


# ---------------------------------------------------------------------------
# Spherical Coordinate & Geodesic Helpers
# ---------------------------------------------------------------------------
def _lat_lon_to_unit_dir(lat_deg: float, lon_deg: float) -> np.ndarray:
    lat = math.radians(lat_deg)
    lon = math.radians(lon_deg)
    cl = math.cos(lat)
    return np.array([cl * math.cos(lon), cl * math.sin(lon), math.sin(lat)], dtype=np.float64)


def _unit_dir_to_lat_lon(p: np.ndarray) -> tuple[float, float]:
    pn = p / max(float(np.linalg.norm(p)), 1e-12)
    lat_deg = math.degrees(math.asin(max(-1.0, min(1.0, float(pn[2])))))
    lon_deg = math.degrees(math.atan2(float(pn[1]), float(pn[0])))
    return lat_deg, lon_deg


def _curved_geodesic_points(
    p0: np.ndarray,
    p1: np.ndarray,
    n_steps: int,
    bend_dir: np.ndarray,
    bend_amt: float,
    s_curve_amt: float = 0.0,
) -> np.ndarray:
    """Delicate organically curved great-circle transit filament on the unit sphere."""
    dot = float(np.clip(np.dot(p0, p1), -1.0, 1.0))
    omega = math.acos(dot)
    t = np.linspace(0.0, 1.0, n_steps, dtype=np.float64)[:, None]
    if omega < 1e-5:
        pts = np.repeat(p0[None, :], n_steps, axis=0)
    else:
        so = math.sin(omega)
        pts = (np.sin((1.0 - t) * omega) / so) * p0[None, :] + (np.sin(t * omega) / so) * p1[None, :]
    arch = np.sin(t * math.pi) * bend_amt + np.sin(t * 2.0 * math.pi) * s_curve_amt
    pts = pts + arch * bend_dir[None, :]
    norms = np.linalg.norm(pts, axis=1, keepdims=True)
    return pts / np.maximum(norms, 1e-9)


def _dir_to_uv(pts: np.ndarray, width: int, height: int) -> tuple[np.ndarray, np.ndarray]:
    lon = np.arctan2(pts[:, 1], pts[:, 0])
    lat = np.arcsin(np.clip(pts[:, 2], -1.0, 1.0))
    u = ((lon / (2.0 * math.pi)) + 0.5) * width
    v = (0.5 - (lat / math.pi)) * height
    return u, v


def _draw_wrapped_polyline(
    draw: ImageDraw.ImageDraw,
    u: np.ndarray,
    v: np.ndarray,
    width: int,
    fill: int,
    line_w: int,
) -> None:
    """Draws a razor-thin equirectangular polyline wrapping seamlessly across lon = +-180 deg."""
    seg: list[tuple[float, float]] = [(float(u[0]), float(v[0]))]
    for i in range(1, len(u)):
        du = float(u[i] - u[i - 1])
        if abs(du) > width * 0.45:
            if len(seg) >= 2:
                draw.line(seg, fill=fill, width=line_w, joint="curve")
            seg = [(float(u[i]), float(v[i]))]
        else:
            seg.append((float(u[i]), float(v[i])))
    if len(seg) >= 2:
        draw.line(seg, fill=fill, width=line_w, joint="curve")


# ---------------------------------------------------------------------------
# Phase 4 Shared Spherical Macro-District Atlas Builder (Single Source of Truth!)
# ---------------------------------------------------------------------------
def build_shared_macro_atlas(seed: int = 42019) -> dict[str, Any]:
    """Deterministically synthesizes `coruscant_macro_atlas.json`:
      - 6 Orbital Tether Spaceports (spaced cleanly around the equatorial/sub-tropical belt)
      - 12 Major Industrial Works Basins (broad soot-and-ember foundry depressions between hubs)
      - 48 Metropolitan Sector Hubs (covering all civic, financial, residential, bazaar & military archetypes)
      - Curved Geodesic Super-Artery Splines linking hubs, spaceports & freight basins

    Every feature stores exact `(lat_deg, lon_deg, unit_dir, radius_deg, archetype, height_scale,
    wealth, light_tint)` so BOTH the 4K orbital planetary maps AND ground-level `ecumenopolis_gen.py`
    blocks are 100% 1-to-1 coupled!
    """
    rng = np.random.default_rng(seed + 9011)

    # ------------------------------------------------------------------
    # 1. 6 Orbital Tether Spaceports (Equatorial & Sub-Tropical Anchor Ring)
    # ------------------------------------------------------------------
    tether_spaceports: list[dict[str, Any]] = []
    tether_dirs: list[np.ndarray] = []
    tether_base_lats = [6.5, -11.0, 14.5, 28.0, -26.5, -4.0]
    tether_base_lons = [-14.0, 48.0, 108.0, -78.0, -138.0, 166.0]
    for i in range(6):
        lat_d = float(np.clip(tether_base_lats[i] + rng.uniform(-3.2, 3.2), -36.0, 36.0))
        lon_d = float(((tether_base_lons[i] + rng.uniform(-5.5, 5.5) + 180.0) % 360.0) - 180.0)
        p = _lat_lon_to_unit_dir(lat_d, lon_d)
        tether_dirs.append(p)
        rad_deg = float(rng.uniform(4.2, 5.6))
        meta = ARCHETYPE_ATLAS_META["intermodal_orbital_tether_port"]
        tether_spaceports.append({
            "id": f"tether_{i + 1:02d}",
            "name": TETHER_PORT_NAMES[i],
            "category": "orbital_tether_spaceport",
            "lat_deg": round(lat_d, 4),
            "lon_deg": round(lon_d, 4),
            "unit_dir": [round(float(x), 6) for x in p],
            "radius_deg": round(rad_deg, 3),
            "radius_rad": round(math.radians(rad_deg), 6),
            "archetype": "intermodal_orbital_tether_port",
            "hub_style": "orbital_cyan",
            "poly_sides": 6,
            "height_scale": round(float(rng.uniform(*meta["height_scale_range"])), 3),
            "wealth": round(float(rng.uniform(*meta["wealth_range"])), 3),
            "light_tint": list(meta["light_tint"]),
            "tether_altitude_km": round(float(rng.uniform(220.0, 340.0)), 1),
        })

    # ------------------------------------------------------------------
    # 2. 12 Major Industrial Works Basins (Non-overlapping broad dark depressions!)
    # ------------------------------------------------------------------
    works_basins: list[dict[str, Any]] = []
    works_dirs: list[np.ndarray] = []
    golden_angle = math.pi * (3.0 - math.sqrt(5.0))
    for i in range(12):
        # Pick well-spaced candidate well separated from tether ports & existing Works basins
        best_p: np.ndarray | None = None
        best_clearance = -1.0
        for attempt in range(48):
            z = (1.0 - (i + 0.5) / 12.0 * 2.0) * 0.78 + float(rng.uniform(-0.12, 0.12))
            z = max(-0.80, min(0.80, z))
            r = math.sqrt(max(0.0, 1.0 - z * z))
            theta = golden_angle * (i * 3 + 7) + attempt * 0.41 + float(rng.uniform(-0.22, 0.22))
            cand = np.array([math.cos(theta) * r, math.sin(theta) * r, z], dtype=np.float64)
            cand /= np.linalg.norm(cand)
            min_ang = 10.0
            for td in tether_dirs:
                min_ang = min(min_ang, math.acos(float(np.clip(np.dot(cand, td), -1.0, 1.0))))
            for wd in works_dirs:
                min_ang = min(min_ang, math.acos(float(np.clip(np.dot(cand, wd), -1.0, 1.0))))
            if min_ang > best_clearance:
                best_clearance = min_ang
                best_p = cand
            if min_ang > math.radians(24.0):
                break
        assert best_p is not None
        works_dirs.append(best_p)
        lat_d, lon_d = _unit_dir_to_lat_lon(best_p)
        rad_deg = float(rng.uniform(6.8, 10.4))
        meta = ARCHETYPE_ATLAS_META["industrial_foundry_basin"]
        works_basins.append({
            "id": f"works_{i + 1:02d}",
            "name": WORKS_BASIN_NAMES[i],
            "category": "industrial_works_basin",
            "lat_deg": round(lat_d, 4),
            "lon_deg": round(lon_d, 4),
            "unit_dir": [round(float(x), 6) for x in best_p],
            "radius_deg": round(rad_deg, 3),
            "radius_rad": round(math.radians(rad_deg), 6),
            "archetype": "industrial_foundry_basin",
            "hub_style": "works_basin",
            "poly_sides": int(rng.integers(5, 8)),
            "height_scale": round(float(rng.uniform(*meta["height_scale_range"])), 3),
            "wealth": round(float(rng.uniform(*meta["wealth_range"])), 3),
            "light_tint": list(meta["light_tint"]),
            "basin_depth_factor": round(float(rng.uniform(0.72, 0.94)), 3),
        })

    # ------------------------------------------------------------------
    # 3. 48 Metropolitan Sector Hubs (Rich polycentric civilization spread!)
    # ------------------------------------------------------------------
    # Balanced schedule covering ALL non-Works/non-Tether civic archetypes richly!
    hub_archetype_schedule: list[tuple[str, str]] = [
        ("imperial_senate_core", "senate_ring"),
        ("financial_spire_belt", "polygonal_core"),
        ("commercial_grand_concourse", "senate_ring"),
        ("residential_arcology_terrace", "conurbation_sprawl"),
        ("old_quarter_bazaar_canyon", "conurbation_sprawl"),
        ("military_defense_bastion", "polygonal_core"),
        ("commercial_grand_concourse", "polygonal_core"),
        ("residential_arcology_terrace", "conurbation_sprawl"),
    ]

    metropolitan_hubs: list[dict[str, Any]] = []
    hub_dirs: list[np.ndarray] = []
    for i in range(48):
        z = (1.0 - (i + 0.5) / 48.0 * 2.0) * 0.88
        r = math.sqrt(max(0.0, 1.0 - z * z))
        theta = golden_angle * i + float(rng.uniform(-0.22, 0.22))
        p = np.array([math.cos(theta) * r, math.sin(theta) * r, z], dtype=np.float64)
        p += rng.uniform(-0.08, 0.08, size=3)
        p /= np.linalg.norm(p)

        # Gently repel from Works basin centers & Tether centers so hubs never swallow them!
        for _ in range(4):
            for other in tether_dirs + works_dirs:
                dot_o = float(np.clip(np.dot(p, other), -1.0, 1.0))
                ang_o = math.acos(dot_o)
                min_sep = math.radians(11.5)
                if ang_o < min_sep:
                    tang = p - other * dot_o
                    tn = float(np.linalg.norm(tang))
                    tang = tang / tn if tn > 1e-6 else np.array([0.0, 0.0, 1.0])
                    p = other * math.cos(min_sep) + tang * math.sin(min_sep)
                    p /= np.linalg.norm(p)

        hub_dirs.append(p)
        lat_d, lon_d = _unit_dir_to_lat_lon(p)
        arch_id, h_style = hub_archetype_schedule[i % len(hub_archetype_schedule)]
        meta = ARCHETYPE_ATLAS_META[arch_id]

        if h_style == "senate_ring":
            rad_deg = float(rng.uniform(3.4, 5.4))
            poly_n = 0
        elif h_style == "polygonal_core":
            rad_deg = float(rng.uniform(3.2, 5.6))
            poly_n = int(rng.integers(5, 8))
        else:
            rad_deg = float(rng.uniform(3.6, 5.8))
            poly_n = int(rng.integers(3, 6))

        name = f"{HUB_NAME_PREFIXES[i % len(HUB_NAME_PREFIXES)]} {HUB_NAME_SUFFIXES[(i * 3) % len(HUB_NAME_SUFFIXES)]} {i + 1:02d}"
        metropolitan_hubs.append({
            "id": f"hub_{i + 1:02d}",
            "name": name,
            "category": "metropolitan_hub",
            "lat_deg": round(lat_d, 4),
            "lon_deg": round(lon_d, 4),
            "unit_dir": [round(float(x), 6) for x in p],
            "radius_deg": round(rad_deg, 3),
            "radius_rad": round(math.radians(rad_deg), 6),
            "archetype": arch_id,
            "hub_style": h_style,
            "poly_sides": poly_n,
            "height_scale": round(float(rng.uniform(*meta["height_scale_range"])), 3),
            "wealth": round(float(rng.uniform(*meta["wealth_range"])), 3),
            "light_tint": list(meta["light_tint"]),
        })

    # ------------------------------------------------------------------
    # 4. Curved Geodesic Super-Artery Splines (Linking Hubs, Tether Ports & Works)
    # ------------------------------------------------------------------
    all_nodes = metropolitan_hubs + tether_spaceports
    all_dirs = [np.array(n["unit_dir"], dtype=np.float64) for n in all_nodes]
    drawn_edges: set[tuple[int, int]] = set()
    super_artery_splines: list[dict[str, Any]] = []

    for i, node_i in enumerate(all_nodes):
        p0 = all_dirs[i]
        dists = []
        for j in range(len(all_nodes)):
            if i == j:
                continue
            d = math.acos(float(np.clip(np.dot(p0, all_dirs[j]), -1.0, 1.0)))
            dists.append((d, j))
        dists.sort()

        max_links = 5 if node_i["category"] == "orbital_tether_spaceport" else 4
        for rank, (ang, j) in enumerate(dists[:max_links]):
            if ang > 0.78:
                continue
            key = (min(i, j), max(i, j))
            if key in drawn_edges:
                continue
            drawn_edges.add(key)

            node_j = all_nodes[j]
            p1 = all_dirs[j]
            cross = np.cross(p0, p1)
            cn = float(np.linalg.norm(cross))
            bend_dir = cross / cn if cn > 1e-6 else np.array([0.0, 0.0, 1.0])
            bend_amt = float(rng.uniform(-0.052, 0.052))
            s_amt = float(rng.uniform(-0.020, 0.020))

            is_cyan = (
                node_i["category"] == "orbital_tether_spaceport"
                or node_j["category"] == "orbital_tether_spaceport"
            )
            artery_type = "cyan_orbital_tether" if is_cyan else "gold_civic_express"
            line_w = 2 if (rank <= 1 or is_cyan) else 1

            # Sample 12 waypoints along the exact curved geodesic for compact JSON + ground queries!
            sample_pts = _curved_geodesic_points(p0, p1, 12, bend_dir, bend_amt, s_amt)
            waypoints = []
            for sp in sample_pts:
                wlat, wlon = _unit_dir_to_lat_lon(sp)
                waypoints.append([round(wlat, 3), round(wlon, 3)])

            super_artery_splines.append({
                "id": f"artery_{len(super_artery_splines) + 1:03d}",
                "from_id": node_i["id"],
                "to_id": node_j["id"],
                "artery_type": artery_type,
                "rank": rank,
                "great_circle_km": round(ang * PLANET_RADIUS_M / 1000.0, 1),
                "bend_dir": [round(float(x), 6) for x in bend_dir],
                "bend_amt": round(bend_amt, 5),
                "s_curve_amt": round(s_amt, 5),
                "line_width_px": line_w,
                "waypoints_lat_lon": waypoints,
            })

    # Connect each Industrial Works Basin to its 2 nearest metropolitan/tether freight interchanges!
    for wb in works_basins:
        p0 = np.array(wb["unit_dir"], dtype=np.float64)
        dists = []
        for j, nd in enumerate(all_nodes):
            d = math.acos(float(np.clip(np.dot(p0, all_dirs[j]), -1.0, 1.0)))
            dists.append((d, j))
        dists.sort()
        for rank, (ang, j) in enumerate(dists[:2]):
            p1 = all_dirs[j]
            cross = np.cross(p0, p1)
            cn = float(np.linalg.norm(cross))
            bend_dir = cross / cn if cn > 1e-6 else np.array([0.0, 0.0, 1.0])
            bend_amt = float(rng.uniform(-0.040, 0.040))
            s_amt = float(rng.uniform(-0.015, 0.015))
            sample_pts = _curved_geodesic_points(p0, p1, 10, bend_dir, bend_amt, s_amt)
            waypoints = [[round(wlat, 3), round(wlon, 3)] for wlat, wlon in (_unit_dir_to_lat_lon(sp) for sp in sample_pts)]
            super_artery_splines.append({
                "id": f"artery_{len(super_artery_splines) + 1:03d}",
                "from_id": wb["id"],
                "to_id": all_nodes[j]["id"],
                "artery_type": "amber_works_freight",
                "rank": rank,
                "great_circle_km": round(ang * PLANET_RADIUS_M / 1000.0, 1),
                "bend_dir": [round(float(x), 6) for x in bend_dir],
                "bend_amt": round(bend_amt, 5),
                "s_curve_amt": round(s_amt, 5),
                "line_width_px": 1,
                "waypoints_lat_lon": waypoints,
            })

    atlas: dict[str, Any] = {
        "schema": "spacegame_ecumenopolis_macro_atlas_v1",
        "phase": 4,
        "planet_id": "coruscant",
        "planet_seed": seed,
        "planet_radius_m": PLANET_RADIUS_M,
        "counts": {
            "metropolitan_hubs": len(metropolitan_hubs),
            "industrial_works_basins": len(works_basins),
            "orbital_tether_spaceports": len(tether_spaceports),
            "total_macro_regions": len(metropolitan_hubs) + len(works_basins) + len(tether_spaceports),
            "super_artery_splines": len(super_artery_splines),
        },
        "archetype_catalog": ARCHETYPE_ATLAS_META,
        "metropolitan_hubs": metropolitan_hubs,
        "industrial_works_basins": works_basins,
        "orbital_tether_spaceports": tether_spaceports,
        "super_artery_splines": super_artery_splines,
    }
    return atlas


def compute_atlas_sha256(atlas: dict[str, Any]) -> str:
    payload = json.dumps(atlas, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def ensure_shared_macro_atlas(atlas_path: Path, seed: int = 42019, regenerate: bool = False) -> tuple[dict[str, Any], str]:
    if regenerate or not atlas_path.exists():
        atlas = build_shared_macro_atlas(seed=seed)
        atlas_path.parent.mkdir(parents=True, exist_ok=True)
        with atlas_path.open("w", encoding="utf-8") as fh:
            json.dump(atlas, fh, indent=2, allow_nan=False)
        sha = compute_atlas_sha256(atlas)
        print(
            f"[orbital_maps_v4] Wrote shared macro atlas -> {atlas_path} "
            f"(48 hubs, 12 Works basins, 6 tether ports, {len(atlas['super_artery_splines'])} splines | sha256={sha[:12]})",
            flush=True,
        )
        return atlas, sha

    with atlas_path.open("r", encoding="utf-8") as fh:
        atlas = json.load(fh)
    sha = compute_atlas_sha256(atlas)
    print(
        f"[orbital_maps_v4] Loaded shared macro atlas <- {atlas_path} "
        f"({atlas['counts']['metropolitan_hubs']} hubs, {atlas['counts']['industrial_works_basins']} Works basins, "
        f"{atlas['counts']['orbital_tether_spaceports']} tether ports | sha256={sha[:12]})",
        flush=True,
    )
    return atlas, sha


# ---------------------------------------------------------------------------
# Fast Vectorized 3D Value Noise, FBM & Pixel-Scale Hashing on S^2 (100% Seamless!)
# ---------------------------------------------------------------------------
def _hash3(ix: np.ndarray, iy: np.ndarray, iz: np.ndarray, seed: int) -> np.ndarray:
    h = (
        (ix.astype(np.int64) * 374761393)
        ^ (iy.astype(np.int64) * 668265263)
        ^ (iz.astype(np.int64) * 2147483647)
        ^ (int(seed) * 1274126177)
    ) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    h = (h ^ (h >> 16)) & 0xFFFFFF
    return h.astype(np.float32) * (1.0 / 16777215.0)


def _hash2(ix: np.ndarray, iy: np.ndarray, seed: int) -> np.ndarray:
    h = (
        (ix.astype(np.int64) * 73856093)
        ^ (iy.astype(np.int64) * 19349663)
        ^ (int(seed) * 83492791)
    ) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    h = (h ^ (h >> 16)) & 0xFFFFFF
    return h.astype(np.float32) * (1.0 / 16777215.0)


def value_noise_3d(x: np.ndarray, y: np.ndarray, z: np.ndarray, seed: int) -> np.ndarray:
    ix = np.floor(x).astype(np.int32)
    iy = np.floor(y).astype(np.int32)
    iz = np.floor(z).astype(np.int32)
    fx = (x - ix).astype(np.float32)
    fy = (y - iy).astype(np.float32)
    fz = (z - iz).astype(np.float32)

    ux = fx * fx * (3.0 - 2.0 * fx)
    uy = fy * fy * (3.0 - 2.0 * fy)
    uz = fz * fz * (3.0 - 2.0 * fz)

    c000 = _hash3(ix, iy, iz, seed)
    c100 = _hash3(ix + 1, iy, iz, seed)
    c010 = _hash3(ix, iy + 1, iz, seed)
    c110 = _hash3(ix + 1, iy + 1, iz, seed)
    c001 = _hash3(ix, iy, iz + 1, seed)
    c101 = _hash3(ix + 1, iy, iz + 1, seed)
    c011 = _hash3(ix, iy + 1, iz + 1, seed)
    c111 = _hash3(ix + 1, iy + 1, iz + 1, seed)

    x00 = c000 + (c100 - c000) * ux
    x10 = c010 + (c110 - c010) * ux
    x01 = c001 + (c101 - c001) * ux
    x11 = c011 + (c111 - c011) * ux

    y0 = x00 + (x10 - x00) * uy
    y1 = x01 + (x11 - x01) * uy
    return y0 + (y1 - y0) * uz


def fbm_3d(
    sx: np.ndarray,
    sy: np.ndarray,
    sz: np.ndarray,
    freq: float,
    octaves: int,
    seed: int,
    gain: float = 0.52,
    lacunarity: float = 2.06,
) -> np.ndarray:
    acc = np.zeros_like(sx, dtype=np.float32)
    amp = 1.0
    norm = 0.0
    f = float(freq)
    for o in range(octaves):
        acc += amp * value_noise_3d(sx * f, sy * f, sz * f, seed + o * 1019)
        norm += amp
        f *= lacunarity
        amp *= gain
    return acc / max(norm, 1e-6)


def smoothstep(edge0: float, edge1: float, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - edge0) / max(edge1 - edge0, 1e-6), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


# ---------------------------------------------------------------------------
# Atlas-Driven Rasterization (100% 1-to-1 Coupled to coruscant_macro_atlas.json!)
# ---------------------------------------------------------------------------
def bake_atlas_features(
    atlas: dict[str, Any],
    width: int,
    height: int,
    sx: np.ndarray,
    sy: np.ndarray,
    sz: np.ndarray,
) -> dict[str, Any]:
    """Bakes EVERY hub, Works basin, tether spaceport & curved spline directly from
    `coruscant_macro_atlas.json` onto the 4096x2048 spherical equirectangular canvas."""
    seed = int(atlas.get("planet_seed", 42019))
    rng = np.random.default_rng(seed + 1777)

    hubs = atlas["metropolitan_hubs"]
    works = atlas["industrial_works_basins"]
    tethers = atlas["orbital_tether_spaceports"]
    splines = atlas["super_artery_splines"]

    node_by_id: dict[str, dict[str, Any]] = {}
    for item in hubs + works + tethers:
        node_by_id[item["id"]] = item

    img_art_gold = Image.new("L", (width, height), 0)
    img_art_cyan = Image.new("L", (width, height), 0)
    img_art_amber = Image.new("L", (width, height), 0)
    img_sprawl_density = Image.new("L", (width, height), 0)
    draw_ag = ImageDraw.Draw(img_art_gold)
    draw_ac = ImageDraw.Draw(img_art_cyan)
    draw_aa = ImageDraw.Draw(img_art_amber)
    draw_sp = ImageDraw.Draw(img_sprawl_density)

    # 1. Rasterize ALL exact curved super-artery splines from the shared atlas JSON
    for sp in splines:
        n0 = node_by_id[sp["from_id"]]
        n1 = node_by_id[sp["to_id"]]
        p0 = np.array(n0["unit_dir"], dtype=np.float64)
        p1 = np.array(n1["unit_dir"], dtype=np.float64)
        bend_dir = np.array(sp["bend_dir"], dtype=np.float64)
        pts = _curved_geodesic_points(p0, p1, 160, bend_dir, float(sp["bend_amt"]), float(sp["s_curve_amt"]))
        u, v = _dir_to_uv(pts, width, height)
        atype = sp["artery_type"]
        lw = int(sp.get("line_width_px", 1))
        rank = int(sp.get("rank", 1))

        if atype == "cyan_orbital_tether":
            _draw_wrapped_polyline(draw_ac, u, v, width, fill=245, line_w=lw)
            _draw_wrapped_polyline(draw_sp, u, v, width, fill=175, line_w=max(10, width // 220))
        elif atype == "amber_works_freight":
            _draw_wrapped_polyline(draw_aa, u, v, width, fill=215, line_w=1)
            _draw_wrapped_polyline(draw_sp, u, v, width, fill=90, line_w=max(8, width // 300))
        else:
            bright = 245 if rank == 0 else (205 if rank <= 2 else 150)
            _draw_wrapped_polyline(draw_ag, u, v, width, fill=bright, line_w=lw)
            _draw_wrapped_polyline(draw_sp, u, v, width, fill=225 if rank <= 1 else 150, line_w=max(14, width // 180))
            if rank == 0:
                pts2 = _curved_geodesic_points(p0, p1, 120, bend_dir, float(sp["bend_amt"]) + 0.017, float(sp["s_curve_amt"]) * 0.6)
                u2, v2 = _dir_to_uv(pts2, width, height)
                _draw_wrapped_polyline(draw_ag, u2, v2, width, fill=148, line_w=1)

    # 2. Delicate 1-px radial spiderweb feeder filaments fanning outward from every Hub & Tether Port
    feeder_count = 0
    for idx, node in enumerate(hubs + tethers):
        p0 = np.array(node["unit_dir"], dtype=np.float64)
        rad = float(node["radius_rad"])
        ref = np.array([0.0, 0.0, 1.0]) if abs(p0[2]) < 0.9 else np.array([1.0, 0.0, 0.0])
        ex = np.cross(ref, p0)
        ex /= np.linalg.norm(ex)
        ey = np.cross(p0, ex)

        n_feeders = int(rng.integers(6, 11))
        base_ang = float(rng.uniform(0.0, 2.0 * math.pi))
        is_tether = node["category"] == "orbital_tether_spaceport"
        for fi in range(n_feeders):
            ang_f = base_ang + (2.0 * math.pi * fi / n_feeders) + float(rng.uniform(-0.18, 0.18))
            reach = rad * float(rng.uniform(1.8, 3.6))
            tangent = math.cos(ang_f) * ex + math.sin(ang_f) * ey
            p_end = p0 * math.cos(reach) + tangent * math.sin(reach)
            p_end /= np.linalg.norm(p_end)
            perp = -math.sin(ang_f) * ex + math.cos(ang_f) * ey
            pts_f = _curved_geodesic_points(
                p0, p_end, 60, perp,
                bend_amt=float(rng.uniform(-0.022, 0.022)),
                s_curve_amt=float(rng.uniform(-0.010, 0.010)),
            )
            uf, vf = _dir_to_uv(pts_f, width, height)
            if is_tether and fi % 2 == 0:
                _draw_wrapped_polyline(draw_ac, uf, vf, width, fill=210, line_w=1)
            else:
                _draw_wrapped_polyline(draw_ag, uf, vf, width, fill=175, line_w=1)
            _draw_wrapped_polyline(draw_sp, uf, vf, width, fill=135, line_w=max(8, width // 320))
            feeder_count += 1

    art_gold_aa = img_art_gold.filter(ImageFilter.GaussianBlur(radius=0.65))
    art_cyan_aa = img_art_cyan.filter(ImageFilter.GaussianBlur(radius=0.70))
    art_amber_aa = img_art_amber.filter(ImageFilter.GaussianBlur(radius=0.70))
    sprawl_blur = img_sprawl_density.filter(ImageFilter.GaussianBlur(radius=max(12.0, width / 160.0)))

    hw_gold = np.maximum(
        np.asarray(img_art_gold, dtype=np.float32) * (0.95 / 255.0),
        np.asarray(art_gold_aa, dtype=np.float32) * (1.10 / 255.0),
    )
    hw_cyan = np.maximum(
        np.asarray(img_art_cyan, dtype=np.float32) * (0.98 / 255.0),
        np.asarray(art_cyan_aa, dtype=np.float32) * (1.15 / 255.0),
    )
    hw_amber = np.maximum(
        np.asarray(img_art_amber, dtype=np.float32) * (0.95 / 255.0),
        np.asarray(art_amber_aa, dtype=np.float32) * (1.10 / 255.0),
    )
    hw_sprawl = np.asarray(sprawl_blur, dtype=np.float32) * (1.0 / 255.0)

    # 3. Evaluate all 48 Metropolitan Hubs + 6 Orbital Tether Spaceports directly from atlas coords
    hub_gold_ring = np.zeros((height, width), dtype=np.float32)
    hub_white_core = np.zeros((height, width), dtype=np.float32)
    hub_cyan_ring = np.zeros((height, width), dtype=np.float32)
    hub_height = np.zeros((height, width), dtype=np.float32)
    hub_density = np.zeros((height, width), dtype=np.float32)
    hub_tint_r = np.zeros((height, width), dtype=np.float32)
    hub_tint_g = np.zeros((height, width), dtype=np.float32)
    hub_tint_b = np.zeros((height, width), dtype=np.float32)
    hub_tint_w = np.zeros((height, width), dtype=np.float32)

    for idx, node in enumerate(hubs + tethers):
        hd = np.array(node["unit_dir"], dtype=np.float64)
        rad = float(node["radius_rad"])
        style = node["hub_style"]
        pn = int(node.get("poly_sides", 0))
        h_scale = float(node.get("height_scale", 1.0))
        wealth = float(node.get("wealth", 0.75))
        tint = node.get("light_tint", [1.0, 0.85, 0.55])

        dot = sx * float(hd[0]) + sy * float(hd[1]) + sz * float(hd[2])
        cos_lim = math.cos(min(math.pi * 0.48, rad * 3.2))
        near = dot > cos_lim
        if not np.any(near):
            continue

        ref = np.array([0.0, 0.0, 1.0]) if abs(hd[2]) < 0.9 else np.array([1.0, 0.0, 0.0])
        ex = np.cross(ref, hd)
        ex /= np.linalg.norm(ex)
        ey = np.cross(hd, ex)

        nx_, ny_, nz_ = sx[near], sy[near], sz[near]
        ang = np.arccos(np.clip(dot[near], -1.0, 1.0)).astype(np.float32)
        lx = nx_ * float(ex[0]) + ny_ * float(ex[1]) + nz_ * float(ex[2])
        ly = nx_ * float(ey[0]) + ny_ * float(ey[1]) + nz_ * float(ey[2])
        phi = np.arctan2(ly, lx)

        if style == "senate_ring":
            shape_mod = 1.0 + 0.03 * np.cos(4.0 * phi + idx)
        elif style == "orbital_cyan":
            shape_mod = 1.0 + 0.03 * np.cos(6.0 * phi - idx)
        elif style == "polygonal_core":
            shape_mod = 1.0 + 0.13 * np.cos(float(max(3, pn)) * phi + idx * 0.9) + 0.06 * np.sin(2.0 * phi - idx * 0.5)
        else:
            shape_mod = 1.0 + 0.18 * np.cos(2.0 * phi + idx * 1.3) + 0.11 * np.sin(3.0 * phi + idx * 0.4)

        rn = (ang / max(rad, 1e-4)) * shape_mod
        envelope = np.exp(-0.5 * (rn * 0.78) ** 2).astype(np.float32)

        if style == "senate_ring":
            r1 = np.exp(-((rn - 0.34) / 0.017) ** 2)
            r2 = np.exp(-((rn - 0.68) / 0.015) ** 2)
            r3 = np.exp(-((rn - 1.06) / 0.014) ** 2)
            r4 = np.exp(-((rn - 1.44) / 0.014) ** 2) * 0.55
            spokes = np.power(0.5 + 0.5 * np.cos(8.0 * phi + idx), 28.0) * smoothstep(0.14, 0.30, rn) * (1.0 - smoothstep(1.05, 1.50, rn))
            core = np.exp(-(rn / 0.14) ** 2)
            rings = np.clip(r1 * 0.92 + r2 * 0.78 + r3 * 0.58 + r4 + spokes * 0.65, 0.0, 1.1)
            hub_gold_ring[near] = np.maximum(hub_gold_ring[near], rings * (0.75 + 0.25 * wealth))
            hub_white_core[near] = np.maximum(hub_white_core[near], core * 0.96)
            hub_cyan_ring[near] = np.maximum(hub_cyan_ring[near], r2 * 0.22)
            hub_height[near] = np.maximum(hub_height[near], np.clip((core * 0.95 + r1 * 0.58 + envelope * 0.42) * min(1.15, h_scale), 0.0, 1.0))
        elif style == "orbital_cyan":
            # Blazing Orbital Tether Spaceport double cyan ring + docking arms + luminous tether core!
            r1 = np.exp(-((rn - 0.36) / 0.017) ** 2)
            r2 = np.exp(-((rn - 0.74) / 0.015) ** 2)
            r3 = np.exp(-((rn - 1.10) / 0.014) ** 2) * 0.65
            spokes = np.power(0.5 + 0.5 * np.cos(6.0 * phi + idx), 24.0) * smoothstep(0.10, 0.28, rn) * (1.0 - smoothstep(0.95, 1.24, rn))
            core = np.exp(-(rn / 0.15) ** 2)
            hub_cyan_ring[near] = np.maximum(hub_cyan_ring[near], np.clip(core * 1.15 + r1 * 1.05 + r2 * 0.85 + r3 + spokes * 0.72, 0.0, 1.25))
            hub_white_core[near] = np.maximum(hub_white_core[near], core * 0.92)
            hub_height[near] = np.maximum(hub_height[near], np.clip((core * 1.00 + r1 * 0.66 + envelope * 0.40) * min(1.15, h_scale), 0.0, 1.0))
        elif style == "polygonal_core":
            belt1 = np.exp(-((rn - 0.52) / 0.018) ** 2) * 0.70
            belt2 = np.exp(-((rn - 0.94) / 0.016) ** 2) * 0.48
            core = np.exp(-(rn / 0.22) ** 2) * 0.76
            hub_gold_ring[near] = np.maximum(hub_gold_ring[near], np.clip(belt1 + belt2, 0.0, 0.95))
            hub_white_core[near] = np.maximum(hub_white_core[near], core * (0.55 + 0.35 * wealth))
            hub_height[near] = np.maximum(hub_height[near], np.clip((core * 0.86 + envelope * 0.45) * min(1.12, h_scale), 0.0, 1.0))
        else:
            belt = np.exp(-((rn - 0.72) / 0.020) ** 2) * 0.38
            core = np.exp(-(rn / 0.26) ** 2) * 0.52
            hub_gold_ring[near] = np.maximum(hub_gold_ring[near], belt)
            hub_white_core[near] = np.maximum(hub_white_core[near], core * (0.35 + 0.35 * wealth))
            hub_height[near] = np.maximum(hub_height[near], np.clip((core * 0.70 + envelope * 0.38) * min(1.05, h_scale), 0.0, 1.0))

        hub_density[near] = np.maximum(hub_density[near], envelope * (0.65 + 0.35 * wealth))
        hub_tint_r[near] += envelope * float(tint[0])
        hub_tint_g[near] += envelope * float(tint[1])
        hub_tint_b[near] += envelope * float(tint[2])
        hub_tint_w[near] += envelope

    # 4. Evaluate all 12 Major Industrial Works Basins directly from atlas coordinates!
    atlas_works_mask = np.zeros((height, width), dtype=np.float32)
    works_furnace_ring = np.zeros((height, width), dtype=np.float32)
    for idx, wb in enumerate(works):
        wd = np.array(wb["unit_dir"], dtype=np.float64)
        rad = float(wb["radius_rad"])
        depth = float(wb.get("basin_depth_factor", 0.84))
        pn = int(wb.get("poly_sides", 6))

        dot = sx * float(wd[0]) + sy * float(wd[1]) + sz * float(wd[2])
        cos_lim = math.cos(min(math.pi * 0.48, rad * 2.2))
        near = dot > cos_lim
        if not np.any(near):
            continue

        ref = np.array([0.0, 0.0, 1.0]) if abs(wd[2]) < 0.9 else np.array([1.0, 0.0, 0.0])
        ex = np.cross(ref, wd)
        ex /= np.linalg.norm(ex)
        ey = np.cross(wd, ex)

        nx_, ny_, nz_ = sx[near], sy[near], sz[near]
        ang = np.arccos(np.clip(dot[near], -1.0, 1.0)).astype(np.float32)
        lx = nx_ * float(ex[0]) + ny_ * float(ex[1]) + nz_ * float(ex[2])
        ly = nx_ * float(ey[0]) + ny_ * float(ey[1]) + nz_ * float(ey[2])
        phi = np.arctan2(ly, lx)

        # Organic industrial trench polygon outline
        shape_mod = 1.0 + 0.16 * np.cos(float(pn) * phi + idx * 1.1) + 0.10 * np.sin(2.0 * phi - idx * 0.7)
        rn = (ang / max(rad, 1e-4)) * shape_mod
        basin = (1.0 - smoothstep(0.62, 1.18, rn)) * depth
        # Subtle glowing orange smelter core / catalytic ring inside each Works basin!
        furnace = np.exp(-((rn - 0.32) / 0.08) ** 2) * 0.55 + np.exp(-(rn / 0.18) ** 2) * 0.75
        atlas_works_mask[near] = np.maximum(atlas_works_mask[near], basin)
        works_furnace_ring[near] = np.maximum(works_furnace_ring[near], furnace * basin)

    inv_w = 1.0 / np.maximum(hub_tint_w, 1e-4)
    tint_blend = np.clip(hub_tint_w, 0.0, 1.0)
    region_tint_r = 1.0 * (1.0 - tint_blend) + (hub_tint_r * inv_w) * tint_blend
    region_tint_g = 0.84 * (1.0 - tint_blend) + (hub_tint_g * inv_w) * tint_blend
    region_tint_b = 0.54 * (1.0 - tint_blend) + (hub_tint_b * inv_w) * tint_blend

    return {
        "hw_gold": hw_gold,
        "hw_cyan": hw_cyan,
        "hw_amber": hw_amber,
        "hw_sprawl": hw_sprawl,
        "hub_gold_ring": hub_gold_ring,
        "hub_white_core": hub_white_core,
        "hub_cyan_ring": hub_cyan_ring,
        "hub_height": hub_height,
        "hub_density": hub_density,
        "atlas_works_mask": atlas_works_mask,
        "works_furnace_ring": works_furnace_ring,
        "region_tint_r": region_tint_r,
        "region_tint_g": region_tint_g,
        "region_tint_b": region_tint_b,
        "hub_count": len(hubs),
        "works_basin_count": len(works),
        "tether_port_count": len(tethers),
        "highway_count": len(splines),
        "feeder_count": feeder_count,
    }


# ---------------------------------------------------------------------------
# True Multi-Scale Film-Grade Pinpoint Urban Fabric (ZERO Waffle Grid!)
# ---------------------------------------------------------------------------
def build_pinpoint_metropolis_fields(
    width: int,
    height: int,
    lon: np.ndarray,
    lat: np.ndarray,
    sx: np.ndarray,
    sy: np.ndarray,
    sz: np.ndarray,
    seed: int = 42019,
) -> dict[str, np.ndarray]:
    warp_x = fbm_3d(sx + 1.7, sy - 0.8, sz + 2.3, freq=2.2, octaves=3, seed=seed + 111) - 0.5
    warp_y = fbm_3d(sx - 2.1, sy + 1.4, sz - 0.6, freq=2.2, octaves=3, seed=seed + 222) - 0.5
    warp_z = fbm_3d(sx + 0.5, sy + 2.6, sz - 1.9, freq=2.2, octaves=3, seed=seed + 333) - 0.5

    wsx = sx + warp_x * 0.40
    wsy = sy + warp_y * 0.40
    wsz = sz + warp_z * 0.40

    continent = fbm_3d(wsx, wsy, wsz, freq=2.9, octaves=5, seed=seed + 501)
    metro_clusters = fbm_3d(wsx, wsy, wsz, freq=8.5, octaves=4, seed=seed + 601)
    neighborhoods = fbm_3d(sx, sy, sz, freq=24.0, octaves=4, seed=seed + 677)
    micro_patches = fbm_3d(sx, sy, sz, freq=62.0, octaves=3, seed=seed + 733)

    bg_works = (1.0 - smoothstep(0.24, 0.44, continent)) * 0.55
    trench_a = fbm_3d(wsx, wsy, wsz, freq=4.6, octaves=4, seed=seed + 701)
    chasm_mask = (1.0 - smoothstep(0.004, 0.022, np.abs(trench_a - 0.50))) * 0.55
    district_temp = fbm_3d(sx, sy, sz, freq=5.2, octaves=3, seed=seed + 809)

    ax, ay, az = np.abs(sx), np.abs(sy), np.abs(sz)
    wx, wy, wz = np.power(ax, 6.0), np.power(ay, 6.0), np.power(az, 6.0)
    wsum = wx + wy + wz + 1e-6
    wx /= wsum
    wy /= wsum
    wz /= wsum

    orient_n = fbm_3d(sx, sy, sz, freq=4.2, octaves=3, seed=seed + 401)
    m0 = smoothstep(0.28, 0.44, 1.0 - orient_n)
    m2 = smoothstep(0.56, 0.72, orient_n)
    m1 = np.clip(1.0 - m0 - m2, 0.0, 1.0)

    def _micro_block_fabric(p: np.ndarray, q: np.ndarray, angle_rad: float, freq: float, cell_seed: int):
        ca, sa = math.cos(angle_rad), math.sin(angle_rad)
        u = (p * ca - q * sa) * freq
        v = (p * sa + q * ca) * freq
        iu = np.floor(u).astype(np.int32)
        iv = np.floor(v).astype(np.int32)
        fu = np.abs((u - iu) - 0.5) * 2.0
        fv = np.abs((v - iv) - 0.5) * 2.0

        in_block = (1.0 - smoothstep(0.64, 0.88, fu)) * (1.0 - smoothstep(0.64, 0.88, fv))
        h1 = _hash2(iu, iv, cell_seed)
        h2 = _hash2(iu + 73, iv - 41, cell_seed + 19)
        lit_block = in_block * np.power(h1, 2.2) * (h2 > 0.22).astype(np.float32)
        blk_height = in_block * (0.20 + 0.80 * np.power(h2, 1.45))
        return lit_block, blk_height

    angles = (math.radians(11.0), math.radians(43.0), math.radians(-27.0))
    freqs = (235.0, 275.0, 205.0)
    masks = (m0, m1, m2)

    micro_blocks = np.zeros((height, width), dtype=np.float32)
    block_height = np.zeros((height, width), dtype=np.float32)
    for g_idx in range(3):
        ang = angles[g_idx]
        fr = freqs[g_idx]
        gm = masks[g_idx]
        bx, hx = _micro_block_fabric(sy, sz, ang, fr, seed + g_idx * 37 + 1)
        by, hy = _micro_block_fabric(sx, sz, ang, fr, seed + g_idx * 37 + 2)
        bz, hz = _micro_block_fabric(sx, sy, ang, fr, seed + g_idx * 37 + 3)
        micro_blocks += gm * (wx * bx + wy * by + wz * bz)
        block_height += gm * (wx * hx + wy * hy + wz * hz)

    y_idx = np.arange(height, dtype=np.int32)[:, None]
    x_idx = np.arange(width, dtype=np.int32)[None, :]
    cos_lat_1d = np.maximum(0.14, np.cos((0.5 - (np.arange(height, dtype=np.float32) + 0.5) / height) * math.pi))
    cols_1px = np.maximum(8, np.round(width * cos_lat_1d).astype(np.int32))[:, None]
    cols_2px = np.maximum(4, np.round((width * 0.5) * cos_lat_1d).astype(np.int32))[:, None]

    gx1 = (x_idx * cols_1px // width) % cols_1px
    gy1 = y_idx
    gx2 = (x_idx * cols_2px // width) % cols_2px
    gy2 = y_idx // 2

    r1_a = _hash2(gx1, gy1, seed + 3001)
    r1_b = _hash2(gx1 + 19, gy1 + 37, seed + 3019)
    r1_c = _hash2(gx1 - 53, gy1 + 11, seed + 3041)
    r2_a = _hash2(gx2, gy2, seed + 4001)
    r2_b = _hash2(gx2 + 29, gy2 - 17, seed + 4027)

    pin_warm_1px = np.power(r1_a, 3.0) * (r1_b > 0.24).astype(np.float32)
    pin_cluster_2px = np.power(r2_a, 2.4) * (0.45 + 0.55 * r1_b) * (r2_b > 0.20).astype(np.float32)
    pin_white_1px = np.power(r1_c, 6.2) * (r1_a > 0.58).astype(np.float32)
    pin_cool_1px = np.power(_hash2(gx1 + 101, gy1 - 89, seed + 5003), 7.5) * (r1_b > 0.62).astype(np.float32)

    spire_micro = value_noise_3d(sx * 460.0, sy * 460.0, sz * 460.0, seed + 6101)
    spire_fine = value_noise_3d(sx * 820.0, sy * 820.0, sz * 820.0, seed + 6203)
    spire_relief = smoothstep(0.35, 0.92, spire_micro) * 0.62 + smoothstep(0.45, 0.96, spire_fine) * 0.38

    return {
        "continent": continent,
        "metro_clusters": metro_clusters,
        "neighborhoods": neighborhoods,
        "micro_patches": micro_patches,
        "bg_works": bg_works,
        "chasm_mask": chasm_mask,
        "district_temp": district_temp,
        "micro_blocks": micro_blocks,
        "block_height": block_height,
        "pin_warm_1px": pin_warm_1px,
        "pin_cluster_2px": pin_cluster_2px,
        "pin_white_1px": pin_white_1px,
        "pin_cool_1px": pin_cool_1px,
        "spire_relief": spire_relief,
    }


def generate_maps(
    out_dir: Path,
    atlas_path: Path = DEFAULT_ATLAS_PATH,
    width: int = 4096,
    height: int = 2048,
    seed: int = 42019,
    regenerate_atlas: bool = False,
) -> dict[str, Any]:
    t0 = time.perf_counter()
    out_dir.mkdir(parents=True, exist_ok=True)
    atlas, atlas_sha = ensure_shared_macro_atlas(atlas_path, seed=seed, regenerate=regenerate_atlas)
    seed = int(atlas.get("planet_seed", seed))

    print(f"[orbital_maps_v4] Baking {width}x{height} 4K Coruscant maps 1-to-1 from {atlas_path.name}...", flush=True)

    u_lin = (np.arange(width, dtype=np.float32) + 0.5) / float(width)
    v_lin = (np.arange(height, dtype=np.float32) + 0.5) / float(height)
    lon_1d = (u_lin - 0.5) * (2.0 * math.pi)
    lat_1d = (0.5 - v_lin) * math.pi

    lon = np.broadcast_to(lon_1d[None, :], (height, width))
    lat = np.broadcast_to(lat_1d[:, None], (height, width))

    clat = np.cos(lat)
    sx = (clat * np.cos(lon)).astype(np.float32)
    sy = (clat * np.sin(lon)).astype(np.float32)
    sz = np.sin(lat).astype(np.float32)

    print("[orbital_maps_v4]   1/4 Rasterizing 48 Hubs, 12 Works Basins, 6 Tether Ports & Splines from Atlas...", flush=True)
    hw = bake_atlas_features(atlas, width, height, sx, sy, sz)

    print("[orbital_maps_v4]   2/4 Synthesizing multi-scale 1-2 px pinpoint urban fabric...", flush=True)
    gr = build_pinpoint_metropolis_fields(width, height, lon, lat, sx, sy, sz, seed=seed)

    print("[orbital_maps_v4]   3/4 Compositing 4K Albedo, Pinpoint Emission, ORM, Height & Cloud maps...", flush=True)
    abs_lat_deg = np.abs(lat) * (180.0 / math.pi)
    polar_fade = 1.0 - smoothstep(72.0, 87.0, abs_lat_deg)

    # True 1-to-1 Atlas-coupled Works Basin field (dominated by the 12 exact Atlas Works Basins!)
    works_basin = np.clip(np.maximum(hw["atlas_works_mask"], gr["bg_works"] * (1.0 - np.clip(hw["hub_density"] * 1.4, 0.0, 1.0))), 0.0, 1.0)

    macro_urban = np.clip(
        smoothstep(0.32, 0.72, gr["continent"]) * 0.65
        + smoothstep(0.38, 0.76, gr["metro_clusters"]) * 0.38
        + hw["hw_sprawl"] * 0.58
        + hw["hub_density"] * 0.94,
        0.0,
        1.25,
    )
    urban_modulation = (0.42 + 0.58 * smoothstep(0.24, 0.76, gr["neighborhoods"])) * (
        0.55 + 0.45 * smoothstep(0.22, 0.78, gr["micro_patches"])
    )
    works_cut = (1.0 - 0.88 * works_basin) * (1.0 - 0.70 * gr["chasm_mask"] * (1.0 - np.clip(hw["hub_density"] * 1.3, 0.0, 1.0)))
    urban_density = np.clip(macro_urban * urban_modulation * works_cut * (0.24 + 0.76 * polar_fade), 0.0, 1.20)

    # --- A. EMISSION MAP ---
    pinpoint_warm = (
        gr["pin_warm_1px"] * 1.65
        + gr["pin_cluster_2px"] * 1.15
        + gr["micro_blocks"] * 0.82
    ) * np.power(np.clip(urban_density, 0.0, 1.0), 0.92)

    ambient_city_glow = np.power(np.clip(urban_density, 0.0, 1.0), 2.1) * 0.24 + hw["hub_white_core"] * 0.34

    # Deep smelter ember pinpoints & fiery foundry cores inside the 12 exact Atlas Industrial Works Basins!
    works_embers = (
        (gr["pin_warm_1px"] * 0.72 + hw["works_furnace_ring"] * (0.45 + 0.85 * gr["pin_cluster_2px"]))
        * works_basin
        * polar_fade
    )

    artery_shimmer = 0.76 + 0.44 * gr["pin_cluster_2px"] + 0.28 * gr["pin_warm_1px"]
    artery_gold = (hw["hw_gold"] * 1.48 + hw["hub_gold_ring"] * 1.35) * artery_shimmer
    artery_cyan = (hw["hw_cyan"] * 1.65 + hw["hub_cyan_ring"] * 1.50) * artery_shimmer
    artery_amber = (hw["hw_amber"] * 1.30) * artery_shimmer

    core_density = np.clip(urban_density * 0.78 + hw["hub_density"] * 0.72 + hw["hub_white_core"] * 0.62, 0.0, 1.25)
    white_pinpoints = (
        gr["pin_white_1px"] * 2.55 * core_density
        + hw["hub_white_core"] * (0.52 + 0.88 * gr["pin_warm_1px"] + 0.68 * gr["pin_cluster_2px"])
    )

    cyan_district = smoothstep(0.60, 0.84, gr["district_temp"]) * smoothstep(0.32, 0.76, urban_density)
    cyan_pinpoints = (
        artery_cyan
        + cyan_district * (gr["pin_warm_1px"] * 0.72 + gr["pin_cool_1px"] * 2.10)
        + gr["pin_cool_1px"] * 1.55 * core_density
    )

    # Modulate pinpoint light color subtly by each Atlas hub's exact `light_tint`!
    em_r = (
        pinpoint_warm * (0.98 * hw["region_tint_r"] + 0.10)
        + ambient_city_glow * 0.96
        + artery_gold * 1.06
        + artery_amber * 1.10
        + white_pinpoints * 1.00
        + works_embers * 1.12
        + cyan_pinpoints * 0.24
    )
    em_g = (
        pinpoint_warm * (0.76 * hw["region_tint_g"])
        + ambient_city_glow * 0.52
        + artery_gold * 0.72
        + artery_amber * 0.44
        + white_pinpoints * 0.92
        + works_embers * 0.36
        + cyan_pinpoints * 0.88
    )
    em_b = (
        pinpoint_warm * (0.42 * hw["region_tint_b"])
        + ambient_city_glow * 0.14
        + artery_gold * 0.28
        + artery_amber * 0.10
        + white_pinpoints * 0.78
        + works_embers * 0.07
        + cyan_pinpoints * 1.06
    )

    def _tonemap_u8(ch: np.ndarray) -> np.ndarray:
        mapped = ch / (1.0 + 0.52 * ch)
        mapped = np.power(np.clip(mapped, 0.0, 1.0), 1.0 / 1.12)
        return np.clip(mapped * 255.0 + 0.5, 0.0, 255.0).astype(np.uint8)

    em_rgb = np.stack([_tonemap_u8(em_r), _tonemap_u8(em_g), _tonemap_u8(em_b)], axis=-1)

    # --- B. ALBEDO MAP (Pearl-silver luxury hubs vs dark soot-charcoal Works basins!) ---
    albedo_var = fbm_3d(sx, sy, sz, freq=18.0, octaves=4, seed=seed + 1201)
    plate_macro = fbm_3d(sx, sy, sz, freq=42.0, octaves=3, seed=seed + 1289)
    polar_ice = smoothstep(77.0, 88.5, abs_lat_deg)

    day_plate_tex = np.clip(0.52 * gr["block_height"] + 0.48 * gr["spire_relief"], 0.0, 1.0)
    base_lum = (
        0.21
        + 0.14 * np.clip(macro_urban * (1.0 - 0.65 * works_basin), 0.0, 1.0)
        + 0.22 * day_plate_tex * (0.45 + 0.55 * urban_density)
        + 0.20 * hw["hub_height"]
        + 0.07 * hw["hub_gold_ring"]
        + 0.05 * albedo_var
        + 0.04 * (plate_macro - 0.5)
        - 0.13 * works_basin
        - 0.02 * gr["chasm_mask"]
    )
    warm_steel = smoothstep(0.42, 0.85, urban_density) * (1.0 - 0.55 * cyan_district)
    alb_r = base_lum * (0.93 + 0.12 * warm_steel + 0.08 * works_basin) + 0.06 * hw["hw_gold"] + 0.30 * polar_ice
    alb_g = base_lum * (0.97 + 0.06 * warm_steel - 0.04 * works_basin) + 0.05 * hw["hw_gold"] + 0.06 * hw["hw_cyan"] + 0.33 * polar_ice
    alb_b = base_lum * (1.07 - 0.04 * warm_steel + 0.14 * cyan_district - 0.12 * works_basin) + 0.10 * hw["hw_cyan"] + 0.38 * polar_ice

    alb_rgb = np.stack(
        [
            np.clip(alb_r * 255.0, 0.0, 255.0).astype(np.uint8),
            np.clip(alb_g * 255.0, 0.0, 255.0).astype(np.uint8),
            np.clip(alb_b * 255.0, 0.0, 255.0).astype(np.uint8),
        ],
        axis=-1,
    )

    # --- C. HEIGHT / ULTRA-FINE MEGASPIRE RELIEF BUMP MAP ---
    height_f = np.clip(
        0.20
        + 0.20 * np.clip(macro_urban * (1.0 - 0.68 * works_basin), 0.0, 1.0)
        + 0.32 * gr["block_height"] * (0.35 + 0.65 * urban_density)
        + 0.28 * gr["spire_relief"] * (0.40 + 0.60 * urban_density)
        + 0.26 * hw["hub_height"]
        + 0.12 * hw["hub_gold_ring"]
        - 0.06 * gr["chasm_mask"]
        - 0.14 * works_basin,
        0.0,
        1.0,
    )
    height_u8 = np.clip(height_f * 255.0, 0.0, 255.0).astype(np.uint8)

    # --- D. ORM MAP (R = Canyon AO, G = Roughness, B = Metallic) ---
    ao_f = np.clip(0.52 + 0.48 * height_f - 0.16 * works_basin - 0.08 * gr["chasm_mask"], 0.20, 1.0)
    rough_f = np.clip(
        0.56 - 0.24 * urban_density - 0.18 * hw["hub_density"] + 0.18 * works_basin - 0.12 * gr["spire_relief"],
        0.16,
        0.88,
    )
    metal_f = np.clip(
        0.44 + 0.32 * day_plate_tex * (0.40 + 0.60 * urban_density) + 0.22 * hw["hub_density"] - 0.14 * works_basin - 0.18 * polar_ice,
        0.18,
        0.92,
    )
    orm_rgb = np.stack(
        [
            np.clip(ao_f * 255.0, 0.0, 255.0).astype(np.uint8),
            np.clip(rough_f * 255.0, 0.0, 255.0).astype(np.uint8),
            np.clip(metal_f * 255.0, 0.0, 255.0).astype(np.uint8),
        ],
        axis=-1,
    )

    # --- E. SUBTLE TRANSLUCENT HIGH-ALTITUDE CLOUD WISPS ---
    cw_x = fbm_3d(sx * 1.4, sy * 1.4, sz * 2.8, freq=2.8, octaves=4, seed=seed + 1501) - 0.5
    cw_y = fbm_3d(sx * 1.4 + 3.1, sy * 1.4, sz * 2.8, freq=2.8, octaves=4, seed=seed + 1601) - 0.5
    clouds_raw = fbm_3d(sx + cw_x * 0.48, sy + cw_y * 0.48, sz * 1.95, freq=4.6, octaves=5, seed=seed + 1701)
    clouds_fine = fbm_3d(sx + cw_x * 0.32, sy + cw_y * 0.32, sz * 1.65, freq=15.0, octaves=3, seed=seed + 1801)
    clouds_f = smoothstep(0.54, 0.81, clouds_raw * 0.72 + clouds_fine * 0.28)
    clouds_u8 = np.clip(clouds_f * 255.0, 0.0, 255.0).astype(np.uint8)

    print("[orbital_maps_v4]   4/4 Saving 4K PNG textures & manifest...", flush=True)
    paths: dict[str, Path] = {
        "albedo": out_dir / "coruscant_albedo_4k.png",
        "emission": out_dir / "coruscant_emission_4k.png",
        "orm": out_dir / "coruscant_orm_4k.png",
        "height": out_dir / "coruscant_height_4k.png",
        "clouds": out_dir / "coruscant_clouds_4k.png",
    }
    Image.fromarray(alb_rgb, mode="RGB").save(paths["albedo"], optimize=True)
    Image.fromarray(em_rgb, mode="RGB").save(paths["emission"], optimize=True)
    Image.fromarray(orm_rgb, mode="RGB").save(paths["orm"], optimize=True)
    Image.fromarray(height_u8, mode="L").save(paths["height"], optimize=True)
    Image.fromarray(clouds_u8, mode="L").save(paths["clouds"], optimize=True)

    cx, cy = width // 2 - 512, height // 2 - 256
    crop_em = Image.fromarray(em_rgb[cy : cy + 512, cx : cx + 1024], mode="RGB")
    crop_path = out_dir / "coruscant_emission_1to1_crop.png"
    crop_em.save(crop_path)

    dt = time.perf_counter() - t0
    manifest = {
        "phase": 4,
        "resolution": [width, height],
        "seed": seed,
        "macro_atlas_path": str(atlas_path.relative_to(REPO_ROOT)),
        "macro_atlas_sha256": atlas_sha,
        "metropolitan_hubs": hw["hub_count"],
        "industrial_works_basins": hw["works_basin_count"],
        "orbital_tether_spaceports": hw["tether_port_count"],
        "super_artery_splines": hw["highway_count"],
        "radial_spiderweb_feeders": hw["feeder_count"],
        "orbit_ground_atlas_coupled": True,
        "waffle_grid_eliminated": True,
        "generation_sec": round(dt, 2),
        "maps": {
            k: {
                "path": str(p.relative_to(REPO_ROOT)),
                "size_kb": round(p.stat().st_size / 1024.0, 1),
            }
            for k, p in paths.items()
        },
        "inspection_crop": str(crop_path.relative_to(REPO_ROOT)),
    }
    manifest_path = out_dir / "orbital_maps_manifest.json"
    with manifest_path.open("w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=2)
    print(f"[orbital_maps_v4] DONE in {dt:.2f}s -> {out_dir}", flush=True)
    for k, info in manifest["maps"].items():
        print(f"   {k:10s}: {info['path']} ({info['size_kb']} KB)", flush=True)
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate Phase 4 Shared-Atlas 4K Coruscant Orbital Maps")
    parser.add_argument("--out-dir", type=str, default=str(DEFAULT_OUT_DIR))
    parser.add_argument("--atlas-path", type=str, default=str(DEFAULT_ATLAS_PATH))
    parser.add_argument("--regenerate-atlas", action="store_true", help="Rebuild coruscant_macro_atlas.json before baking")
    parser.add_argument("--atlas-only", action="store_true", help="Only emit/refresh coruscant_macro_atlas.json")
    parser.add_argument("--width", type=int, default=4096)
    parser.add_argument("--height", type=int, default=2048)
    parser.add_argument("--seed", type=int, default=42019)
    args = parser.parse_args()

    if args.atlas_only:
        ensure_shared_macro_atlas(Path(args.atlas_path), seed=args.seed, regenerate=True)
        return 0

    generate_maps(
        Path(args.out_dir),
        atlas_path=Path(args.atlas_path),
        width=args.width,
        height=args.height,
        seed=args.seed,
        regenerate_atlas=args.regenerate_atlas,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
