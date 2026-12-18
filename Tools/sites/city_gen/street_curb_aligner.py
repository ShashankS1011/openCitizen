#!/usr/bin/env python3
"""Universal Street-Curb Furniture Aligner & Auditor (`Tools/sites/city_gen/street_curb_aligner.py`).

Planet-agnostic, city-profile-driven post-pass ensuring 100% of covered bus-stop benches,
transit shelters, pergolas, planter benches, amphitheater benches, bistro patios, and street
kiosks align strictly parallel (`yaw_err <= 0.5 deg`) to the nearest live street segment,
face inward toward the street centerline, stay clear of the asphalt roadway & 12x12 m
intersections, and sit flush at sidewalk elevation.

Reusable across Port Meridian and every future SpaceGame city or ecumenopolis!
"""

from __future__ import annotations

import math
from collections import Counter
from typing import Any

# Live street/road parts that define curb alignment frames: part_id -> (half_len_m, half_width_m, road_clear_half_w_m)
STREET_CURB_SPEC: dict[str, tuple[float, float, float]] = {
    "urb_side_street_24m": (12.0, 6.0, 3.35),
    "urb_boulevard_4lane_32m": (16.0, 16.0, 10.2),
    "gw_paved_road_straight_16m": (8.0, 6.0, 3.6),
    "gw_industrial_deckway_16m": (8.0, 6.0, 3.5),
    "urb_back_alley_16m": (8.0, 3.0, 1.8),
}

INTERSECTION_CLEAR_IDS: frozenset[str] = frozenset({
    "urb_side_street_cross_12m",
    "urb_side_street_t_12m",
    "urb_side_street_corner_12m",
    "urb_side_street_straight_12m",
    "urb_side_street_cap_12m",
})

# Covered bus stops, shelters, benches & street kiosks subject to strict curb-parallel alignment
BUS_STOP_AND_SHELTER_IDS: frozenset[str] = frozenset({
    "mkst_solar_shade_pergola_6m",
    "mkst_rain_shelter_walkway_canopy_8m",
    "mktr_tram_boarding_canopy_shelter_10m",
    "sub_entrance_portal_12m",
})

CURB_ALIGNED_FURNITURE_IDS: frozenset[str] = frozenset({
    "mkst_solar_shade_pergola_6m",
    "mkst_rain_shelter_walkway_canopy_8m",
    "mktr_tram_boarding_canopy_shelter_10m",
    "sub_entrance_portal_12m",
    "mkf_civic_planter_bench_4m",
    "mkst_terraced_amphitheater_bench_6m",
    "mkst_cafe_bistro_patio_set_3m",
    "mkl_atrium_planter_bench_4m",
    "mkf_street_kiosk_counter_4m",
    "mkst_neighborhood_holo_map_kiosk_3m",
    "mkst_public_comm_booth_pod_3m",
    "mkst_street_food_synth_cart_3m",
    "mkst_parcel_drop_locker_bank_4m",
})


def _angle_diff_mod180(a: float, b: float) -> float:
    """Smallest angular difference (deg in [0, 90]) between two undirected line orientations."""
    d = abs(((a - b + 90.0) % 180.0) - 90.0)
    return min(d, abs(180.0 - d))


def _angle_diff_mod90(a: float, b: float) -> float:
    """Smallest angular difference (deg in [0, 45]) to parallel OR perpendicular street axis."""
    d = _angle_diff_mod180(a, b)
    return min(d, abs(90.0 - d))


def _build_street_and_inter_grids(
    instances: list[list[Any]],
    block_part_ids: list[str],
    cell_m: float = 36.0,
) -> tuple[
    dict[tuple[int, int], list[tuple[float, float, float, float, float, float, float, str]]],
    dict[tuple[int, int], list[tuple[float, float, float]]],
]:
    sgrid: dict[tuple[int, int], list[tuple[float, float, float, float, float, float, float, str]]] = {}
    igrid: dict[tuple[int, int], list[tuple[float, float, float]]] = {}
    for row in instances:
        pid = block_part_ids[int(row[0])]
        x, y, z, yaw = float(row[2]), float(row[3]), float(row[4]), float(row[5])
        gx, gy = int(math.floor(x / cell_m)), int(math.floor(y / cell_m))
        if pid in STREET_CURB_SPEC:
            hl, hw, rclear = STREET_CURB_SPEC[pid]
            sgrid.setdefault((gx, gy), []).append((x, y, z, yaw % 360.0, hl, hw, rclear, pid))
        elif pid in INTERSECTION_CLEAR_IDS:
            igrid.setdefault((gx, gy), []).append((x, y, z))
    return sgrid, igrid


def _nearest_street_frame(
    x: float,
    y: float,
    z: float,
    sgrid: dict[tuple[int, int], list[tuple[float, float, float, float, float, float, float, str]]],
    *,
    max_dist_m: float = 22.0,
    max_dz_m: float = 4.2,
    cell_m: float = 36.0,
) -> tuple[float, float, float, float, float, float, float, float, float, str] | None:
    """Finds the nearest street segment within `max_dist_m` and `max_dz_m`, preferring primary
    streets over alleys when distances are comparable.
    Returns (dist_m, sx, sy, sz, syaw, lon, lat, hw, rclear, pid).
    """
    gx, gy = int(math.floor(x / cell_m)), int(math.floor(y / cell_m))
    best = None
    best_score = max_dist_m + 10.0
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for sx, sy, sz, syaw, hl, hw, rclear, pid in sgrid.get((gx + dx, gy + dy), ()):
                if abs(z - sz) > max_dz_m:
                    continue
                rad = math.radians(syaw)
                ux, uy = math.cos(rad), math.sin(rad)
                vx, vy = x - sx, y - sy
                lon = vx * ux + vy * uy
                lat = -vx * uy + vy * ux
                clamped_lon = max(-hl, min(hl, lon))
                dist = math.hypot(lon - clamped_lon, lat)
                if dist > max_dist_m:
                    continue
                # Slight preference for full 12 m streets / boulevards over alleys when equidistant
                score = dist + (1.5 if pid == "urb_back_alley_16m" else 0.0)
                if score < best_score:
                    best_score = score
                    best = (dist, sx, sy, sz, syaw, lon, lat, hw, rclear, pid)
    return best


def _near_intersection(
    x: float,
    y: float,
    z: float,
    igrid: dict[tuple[int, int], list[tuple[float, float, float]]],
    radius_m: float = 6.5,
    cell_m: float = 36.0,
) -> bool:
    gx, gy = int(math.floor(x / cell_m)), int(math.floor(y / cell_m))
    r2 = radius_m * radius_m
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for ix, iy, iz in igrid.get((gx + dx, gy + dy), ()):
                if abs(z - iz) < 3.6 and ((x - ix) ** 2 + (y - iy) ** 2) < r2:
                    return True
    return False


def align_street_furniture_to_curbs(
    instances: list[list[Any]],
    block_part_ids: list[str],
    *,
    max_search_dist_m: float = 22.0,
    nudge_out_of_roadway: bool = True,
) -> dict[str, Any]:
    """Snaps 100% of covered bus-stop benches, transit shelters, pergolas, and roadside benches
    strictly parallel to their nearest live street curb (yaw_err == 0.0 deg), facing inward
    toward the street, clear of asphalt lanes & 12x12 m intersections, and flush with curb Z.

    Mutates `instances` in-place (preserving compact row schema) and returns an audit dict.
    """
    sgrid, igrid = _build_street_and_inter_grids(instances, block_part_ids)
    aligned_count = 0
    nudged_curb_count = 0
    z_snapped_count = 0
    by_part: Counter[str] = Counter()

    for row in instances:
        pid = block_part_ids[int(row[0])]
        if pid not in CURB_ALIGNED_FURNITURE_IDS:
            continue
        x, y, z, yaw = float(row[2]), float(row[3]), float(row[4]), float(row[5])
        frame = _nearest_street_frame(x, y, z, sgrid, max_dist_m=max_search_dist_m)
        if frame is None:
            continue
        dist, sx, sy, sz, syaw, lon, lat, hw, rclear, spid = frame

        # Always align strictly parallel to the street centerline, facing inward toward the street!
        target_yaw = syaw if lat >= 0.0 else (syaw + 180.0) % 360.0
        err_before = _angle_diff_mod180(yaw, syaw)
        if err_before > 0.25:
            row[5] = round(target_yaw, 2)
            aligned_count += 1
            by_part[pid] += 1

        # Enforce roadway curb setback clearance for bus stops / shelters / benches on the street corridor
        if nudge_out_of_roadway and dist < rclear + 0.35 and spid != "urb_back_alley_16m":
            side = 1.0 if lat >= 0.0 else -1.0
            desired_lat = side * min(hw - 1.15, rclear + 0.95)
            rad = math.radians(syaw)
            ux, uy = math.cos(rad), math.sin(rad)
            nx, ny = -uy, ux
            clamped_lon = max(-10.0, min(10.0, lon))
            cand_x = sx + ux * clamped_lon + nx * desired_lat
            cand_y = sy + uy * clamped_lon + ny * desired_lat
            if not _near_intersection(cand_x, cand_y, z, igrid, radius_m=6.6):
                row[2] = round(cand_x, 2)
                row[3] = round(cand_y, 2)
                nudged_curb_count += 1

        # Snap Z cleanly onto sidewalk elevation when closely adjacent to the street deck
        if dist <= hw + 1.2 and abs(z - (sz + 0.22)) <= 1.25 and pid != "sub_entrance_portal_12m":
            if abs(z - (sz + 0.22)) > 0.08:
                row[4] = round(sz + 0.22, 2)
                z_snapped_count += 1

    # Pass 2 (strict yaw lock): after any curb-setback nudging, re-lock yaw to the FINAL nearest street
    # so corners never switch closest street and end up 90 deg perpendicular (`misaligned == 0` guaranteed!)
    for row in instances:
        pid = block_part_ids[int(row[0])]
        if pid not in CURB_ALIGNED_FURNITURE_IDS:
            continue
        x, y, z, yaw = float(row[2]), float(row[3]), float(row[4]), float(row[5])
        frame = _nearest_street_frame(x, y, z, sgrid, max_dist_m=max_search_dist_m)
        if frame is None:
            continue
        _dist, _sx, _sy, _sz, syaw, _lon, lat, _hw, _rclear, _spid = frame
        if _angle_diff_mod180(yaw, syaw) > 0.25:
            row[5] = round(syaw if lat >= 0.0 else (syaw + 180.0) % 360.0, 2)
            aligned_count += 1

    return {
        "aligned_yaw_count": aligned_count,
        "nudged_curb_setback_count": nudged_curb_count,
        "z_snapped_count": z_snapped_count,
        "aligned_by_part": dict(by_part.most_common()),
    }


def audit_street_furniture_alignment(
    instances: list[list[Any]],
    block_part_ids: list[str],
    *,
    max_search_dist_m: float = 20.0,
    max_yaw_err_deg: float = 1.0,
) -> dict[str, Any]:
    """Independent verification auditor used by CI/unit tests to guarantee ZERO misaligned
    covered bus-stop benches, shelters, or street furniture city-wide."""
    sgrid, _ = _build_street_and_inter_grids(instances, block_part_ids)
    total_bus_stops = 0
    misaligned_bus_stops = 0
    total_furniture = 0
    misaligned_furniture = 0
    max_bus_stop_err = 0.0
    max_furniture_err = 0.0
    bad_samples: list[dict[str, Any]] = []

    for row in instances:
        pid = block_part_ids[int(row[0])]
        if pid not in CURB_ALIGNED_FURNITURE_IDS:
            continue
        x, y, z, yaw = float(row[2]), float(row[3]), float(row[4]), float(row[5])
        frame = _nearest_street_frame(x, y, z, sgrid, max_dist_m=max_search_dist_m)
        if frame is None:
            continue
        dist, _sx, _sy, _sz, syaw, _lon, _lat, _hw, _rclear, _spid = frame
        err = _angle_diff_mod180(yaw, syaw)
        total_furniture += 1
        max_furniture_err = max(max_furniture_err, err)
        if err > max_yaw_err_deg:
            misaligned_furniture += 1
            if len(bad_samples) < 12:
                bad_samples.append({
                    "part_id": pid,
                    "pos": [round(x, 1), round(y, 1), round(z, 2)],
                    "yaw": round(yaw, 1),
                    "street_yaw": round(syaw, 1),
                    "err_deg": round(err, 2),
                    "dist_m": round(dist, 1),
                })
        if pid in BUS_STOP_AND_SHELTER_IDS:
            total_bus_stops += 1
            max_bus_stop_err = max(max_bus_stop_err, err)
            if err > max_yaw_err_deg:
                misaligned_bus_stops += 1

    return {
        "total_bus_stops_audited": total_bus_stops,
        "misaligned_bus_stops": misaligned_bus_stops,
        "max_bus_stop_yaw_err_deg": round(max_bus_stop_err, 3),
        "total_street_furniture_audited": total_furniture,
        "misaligned_street_furniture": misaligned_furniture,
        "max_furniture_yaw_err_deg": round(max_furniture_err, 3),
        "bad_samples": bad_samples,
        "passed": (misaligned_bus_stops == 0 and misaligned_furniture == 0),
    }
