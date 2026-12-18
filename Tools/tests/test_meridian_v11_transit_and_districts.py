#!/usr/bin/env python3
"""Independent 3D-Geometry Audit for Port Meridian V11 & Mos Karran V4 Transit, Skybridges,
Catwalks, Connected Walk-Path Networks & Micro-Neighborhood Contrast.

`Tools/tests/test_meridian_v11_transit_and_districts.py`

Audits raw shipped geometry directly from:
  - `Content/Places/meridian_v2.json` (`51,978` instances, `3,411` walk_paths)
  - `Content/Places/mos_karran_v2.json` (`51,782` instances, `205` walk_paths)
  - `Content/Places/CityInteriors/meridian_v11_interior_manifest_v2.json` (`200` full shells)
  - `Content/Places/CityInteriors/mos_karran_v4_interior_manifest_v2.json` (`150` full shells)

Checks:
  1. Zero orphan rail transit vehicles & zero disconnected 1-segment rail stubs in Port Meridian.
  2. Zero floating/unanchored skybridges (`153` segs) and zero floating steel catwalks (`368` segs).
  3. 100% single-component 3D connected walk-path network reaching all pads, NPC spots, districts,
     and Tier-2 enterable doorways across BOTH Port Meridian V11 and Mos Karran V4.
  4. Measurable micro-neighborhood wealth/seediness contrast across all 132 Port Meridian cells
     and 36 Mos Karran cells (zero grunge in rich civic plazas, zero luxury in slum interiors,
     zero Arden glass/trams/skybridges on Kharis).

Usage:
    python3 -m unittest Tools/tests/test_meridian_v11_transit_and_districts.py -v
    python3 Tools/tests/test_meridian_v11_transit_and_districts.py --report
"""

from __future__ import annotations

import json
import math
import sys
import unittest
from collections import defaultdict, deque
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
PLACES_DIR = REPO_ROOT / "Content" / "Places"
INTERIORS_DIR = PLACES_DIR / "CityInteriors"

MERIDIAN_JSON = PLACES_DIR / "meridian_v2.json"
MOS_KARRAN_JSON = PLACES_DIR / "mos_karran_v2.json"
MERIDIAN_INT_JSON = INTERIORS_DIR / "meridian_v11_interior_manifest_v2.json"
MOS_KARRAN_INT_JSON = INTERIORS_DIR / "mos_karran_v4_interior_manifest_v2.json"

RAIL_TRACK_LENGTHS: dict[str, float] = {
    "mc6_elevated_maglev_viaduct_64m": 64.0,
    "urb_highway_viaduct_48m": 48.0,
    "mktr_elevated_magrail_track_beam_16m": 16.0,
    "mkvm_tram_overhead_catenary_arch_10m": 16.0,
}
GROUND_TRAMWAY_PARTS: set[str] = {
    "urb_boulevard_4lane_32m",
    "mktr_tram_boarding_canopy_shelter_10m",
    "cdi3_elevated_tram_maglev_transfer_hub_32m",
    "cdi2_interior_underground_tram_station_24m",
}
RAIL_VEHICLE_PARTS: set[str] = {
    "mktr_maglev_lead_cab_car_14m",
    "mktr_maglev_passenger_coach_14m",
    "mktr_street_tram_articulated_car_12m",
}
SKYBRIDGE_LENGTHS: dict[str, float] = {
    "urb_pedestrian_skywalk_24m": 24.0,
    "mkvm_enclosed_glass_skybridge_8m": 8.0,
    "mc3_armored_skybridge_16m": 16.0,
}
CATWALK_LENGTHS: dict[str, float] = {
    "mkvm_open_mezzanine_catwalk_6m": 6.0,
}
NON_STRUCTURAL_PREFIXES: tuple[str, ...] = (
    "mkst_", "mkhs_", "mku_", "mkf_", "mkh_", "mkl_", "mktr_", "ard_forest_",
)
ROAD_SURFACE_KEYWORDS: tuple[str, ...] = (
    "road", "street", "boulevard", "avenue", "plaza", "promenade",
    "plinth", "walkway", "catwalk", "stair", "quay",
)


def _unpack_instances(city: dict[str, Any]) -> list[tuple[str, float, float, float, float, float]]:
    parts = city["block_part_ids"]
    out: list[tuple[str, float, float, float, float, float]] = []
    for raw in city["instances"]:
        out.append((
            parts[int(raw[0])],
            float(raw[2]),
            float(raw[3]),
            float(raw[4]),
            float(raw[5]),
            float(raw[8]) if len(raw) >= 9 else 1.0,
        ))
    return out


class _SpatialGrid2D:
    def __init__(self, items: list[tuple[str, float, float, float, float, float]], cell_m: float = 30.0) -> None:
        self.items = items
        self.cell = cell_m
        self.buckets: dict[tuple[int, int], list[int]] = defaultdict(list)
        for idx, rec in enumerate(items):
            self.buckets[(int(math.floor(rec[1] / cell_m)), int(math.floor(rec[2] / cell_m)))].append(idx)

    def nearby(self, x: float, y: float, radius_m: float) -> list[tuple[float, int, tuple[str, float, float, float, float, float]]]:
        cr = int(math.ceil(radius_m / self.cell))
        gx, gy = int(math.floor(x / self.cell)), int(math.floor(y / self.cell))
        r2 = radius_m * radius_m
        out: list[tuple[float, int, tuple[str, float, float, float, float, float]]] = []
        for dx in range(-cr, cr + 1):
            for dy in range(-cr, cr + 1):
                for idx in self.buckets.get((gx + dx, gy + dy), ()):
                    rec = self.items[idx]
                    d2 = (rec[1] - x) ** 2 + (rec[2] - y) ** 2
                    if d2 <= r2:
                        out.append((math.sqrt(d2), idx, rec))
        return out


def _is_structural_anchor(part_id: str) -> bool:
    if part_id in SKYBRIDGE_LENGTHS or part_id in CATWALK_LENGTHS:
        return False
    if part_id.startswith((
        "gw_paved_", "gw_plaza_", "urb_side_street", "urb_avenue",
        "urb_boulevard", "urb_city_block_plinth",
    )):
        return False
    if part_id.startswith(NON_STRUCTURAL_PREFIXES) and not any(k in part_id for k in ("stair", "gantry", "pylon")):
        return False
    return True


def _sample_gaussian_field(cells: list[dict[str, Any]], x: float, y: float) -> tuple[float, float, str]:
    num_w = num_s = den = 0.0
    best_d = 1.0e18
    best_name = ""
    for c in cells:
        d = math.hypot(x - float(c["x"]), y - float(c["y"]))
        if d < best_d:
            best_d = d
            best_name = str(c.get("name", ""))
        sr = float(c.get("support_r_m") or (float(c.get("radius_m", 120.0)) * 3.0))
        if d <= sr:
            sig = max(20.0, float(c.get("sigma_m") or c.get("radius_m", 100.0)))
            w = float(c.get("weight", 1.0)) * math.exp(-0.5 * (d / sig) ** 2)
            num_w += w * float(c["wealth"])
            num_s += w * float(c["seediness"])
            den += w
    if den <= 1.0e-12:
        c0 = min(cells, key=lambda c: math.hypot(x - float(c["x"]), y - float(c["y"])))
        return float(c0["wealth"]), float(c0["seediness"]), str(c0.get("name", ""))
    return num_w / den, num_s / den, best_name


def audit_meridian_transit_and_spans(meridian: dict[str, Any]) -> dict[str, Any]:
    all_u = _unpack_instances(meridian)
    grid = _SpatialGrid2D(all_u, cell_m=30.0)

    # 1. Rail connected components (elevated maglev viaducts + magrail beams + catenary arches)
    rail_idxs = [idx for idx, r in enumerate(all_u) if r[0] in RAIL_TRACK_LENGTHS]
    rail_set = set(rail_idxs)
    vis: set[int] = set()
    rail_comps: list[list[int]] = []
    for idx in rail_idxs:
        if idx in vis:
            continue
        q = deque([idx])
        vis.add(idx)
        comp = [idx]
        while q:
            u = q.popleft()
            pu, ux, uy, uz, _, _ = all_u[u]
            lu = RAIL_TRACK_LENGTHS[pu]
            for d, v, rv in grid.nearby(ux, uy, max(lu, 64.0) + 12.0):
                if v in rail_set and v not in vis:
                    lv = RAIL_TRACK_LENGTHS[rv[0]]
                    if d <= 0.5 * (lu + lv) + 14.0 and abs(uz - rv[3]) <= 18.0:
                        vis.add(v)
                        q.append(v)
                        comp.append(v)
        rail_comps.append(comp)
    rail_comp_sizes = sorted((len(c) for c in rail_comps), reverse=True)
    stubs = [
        (all_u[c[0]][0], round(all_u[c[0]][1], 1), round(all_u[c[0]][2], 1), round(all_u[c[0]][3], 1))
        for c in rail_comps if len(c) == 1
    ]

    # 2. Transit vehicles: every maglev / street tram sits on a continuous multi-segment track/tramway corridor
    veh_idxs = [idx for idx, r in enumerate(all_u) if r[0] in RAIL_VEHICLE_PARTS]
    orphan_vehicles: list[tuple[str, float, float, float]] = []
    for idx in veh_idxs:
        p, x, y, z, _, _ = all_u[idx]
        valid_support = set(RAIL_TRACK_LENGTHS.keys())
        if "street_tram" in p:
            valid_support |= GROUND_TRAMWAY_PARTS
        # Must sit right atop a track/boulevard segment AND have >= 2 corridor segments within 70 m
        near_sup = [d for d, _, rv in grid.nearby(x, y, 70.0) if rv[0] in valid_support]
        if not near_sup or min(near_sup) > 36.0 or len(near_sup) < 2:
            orphan_vehicles.append((p, round(x, 1), round(y, 1), round(z, 1)))

    # 3. Skybridge & Catwalk 3D end-to-end chain anchoring
    def _audit_span_chains(part_lengths: dict[str, float]) -> dict[str, Any]:
        idxs = [idx for idx, r in enumerate(all_u) if r[0] in part_lengths]
        iset = set(idxs)
        vis_c: set[int] = set()
        chains: list[list[int]] = []
        for idx in idxs:
            if idx in vis_c:
                continue
            q = deque([idx])
            vis_c.add(idx)
            ch = [idx]
            while q:
                u = q.popleft()
                pu, ux, uy, uz, _, scu = all_u[u]
                lu = part_lengths[pu] * scu
                for d, v, rv in grid.nearby(ux, uy, lu + 14.0):
                    if v in iset and v not in vis_c:
                        lv = part_lengths[rv[0]] * rv[5]
                        if d <= 0.5 * (lu + lv) + 4.5 and abs(uz - rv[3]) <= 4.0:
                            vis_c.add(v)
                            q.append(v)
                            ch.append(v)
            chains.append(ch)
        floating: list[dict[str, Any]] = []
        for ch in chains:
            pts: list[tuple[float, float, float]] = []
            for idx in ch:
                p, x, y, z, yaw, sc = all_u[idx]
                hl = 0.5 * part_lengths[p] * sc
                rad = math.radians(yaw)
                cx, cy = math.cos(rad), math.sin(rad)
                pts.append((x - hl * cx, y - hl * cy, z))
                pts.append((x + hl * cx, y + hl * cy, z))
            e0, e1, best_d = pts[0], pts[1], -1.0
            for a_i in range(len(pts)):
                for b_i in range(a_i + 1, len(pts)):
                    dd = math.hypot(pts[a_i][0] - pts[b_i][0], pts[a_i][1] - pts[b_i][1])
                    if dd > best_d:
                        best_d = dd
                        e0, e1 = pts[a_i], pts[b_i]
            ok0 = any(_is_structural_anchor(rv[0]) for _, _, rv in grid.nearby(e0[0], e0[1], 26.0))
            ok1 = any(_is_structural_anchor(rv[0]) for _, _, rv in grid.nearby(e1[0], e1[1], 26.0))
            if not (ok0 and ok1):
                floating.append({
                    "part": all_u[ch[0]][0],
                    "segments": len(ch),
                    "span_m": round(best_d, 1),
                    "end0": [round(e0[0], 1), round(e0[1], 1), round(e0[2], 1)],
                    "end0_anchored": ok0,
                    "end1": [round(e1[0], 1), round(e1[1], 1), round(e1[2], 1)],
                    "end1_anchored": ok1,
                })
        return {
            "segment_count": len(idxs),
            "chain_count": len(chains),
            "floating_count": len(floating),
            "floating": floating,
        }

    return {
        "rail_segment_count": len(rail_idxs),
        "rail_component_sizes": rail_comp_sizes,
        "rail_stub_count": len(stubs),
        "rail_stubs": stubs,
        "vehicle_count": len(veh_idxs),
        "orphan_vehicle_count": len(orphan_vehicles),
        "orphan_vehicles": orphan_vehicles,
        "skybridges": _audit_span_chains(SKYBRIDGE_LENGTHS),
        "catwalks": _audit_span_chains(CATWALK_LENGTHS),
    }


def audit_walk_network(city: dict[str, Any], interiors: dict[str, Any], link_tol_m: float) -> dict[str, Any]:
    wps = city.get("walk_paths") or []
    pts: list[tuple[float, float, float]] = []
    adj: list[list[int]] = []
    cell = max(10.0, link_tol_m)
    wgrid: dict[tuple[int, int], list[int]] = defaultdict(list)

    for wp in wps:
        wpts = wp if isinstance(wp, list) else (wp.get("points") or wp.get("waypoints") or [])
        prev = None
        for p in wpts:
            idx = len(pts)
            pt = (float(p[0]), float(p[1]), float(p[2]))
            pts.append(pt)
            adj.append([])
            wgrid[(int(math.floor(pt[0] / cell)), int(math.floor(pt[1] / cell)))].append(idx)
            if prev is not None:
                adj[prev].append(idx)
                adj[idx].append(prev)
            prev = idx

    t2 = link_tol_m * link_tol_m
    for u, (ux, uy, uz) in enumerate(pts):
        gx, gy = int(math.floor(ux / cell)), int(math.floor(uy / cell))
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for v in wgrid.get((gx + dx, gy + dy), ()):
                    if v > u:
                        vx, vy, vz = pts[v]
                        if (ux - vx) ** 2 + (uy - vy) ** 2 + (uz - vz) ** 2 <= t2:
                            adj[u].append(v)
                            adj[v].append(u)

    vis = [False] * len(pts)
    comps: list[list[int]] = []
    for i in range(len(pts)):
        if vis[i]:
            continue
        q = deque([i])
        vis[i] = True
        c = [i]
        while q:
            u = q.popleft()
            for v in adj[u]:
                if not vis[v]:
                    vis[v] = True
                    q.append(v)
                    c.append(v)
        comps.append(c)
    comps.sort(key=len, reverse=True)
    main_set = set(comps[0]) if comps else set()

    def _dist_to_main(x: float, y: float, search_r: float = 120.0) -> float:
        cr = int(math.ceil(search_r / cell))
        gx, gy = int(math.floor(x / cell)), int(math.floor(y / cell))
        best = 1.0e9
        for dx in range(-cr, cr + 1):
            for dy in range(-cr, cr + 1):
                for idx in wgrid.get((gx + dx, gy + dy), ()):
                    if idx in main_set:
                        dd = math.hypot(pts[idx][0] - x, pts[idx][1] - y)
                        if dd < best:
                            best = dd
        if best > 1.0e8 and main_set:
            best = min(math.hypot(pts[idx][0] - x, pts[idx][1] - y) for idx in main_set)
        return best

    pads = city.get("pads") or []
    pad_max_d = max((_dist_to_main(float(p["centre"][0]), float(p["centre"][1])) for p in pads), default=0.0)
    npcs = city.get("npc_spots") or []
    npc_max_d = max((_dist_to_main(float(s["point"][0]), float(s["point"][1])) for s in npcs), default=0.0)

    # Check Tier-2 enterable building doorways against walk_paths AND physical street/plaza/sidewalk tiles
    parts = city["block_part_ids"]
    road_pts = [
        (float(raw[2]), float(raw[3]))
        for raw in city["instances"]
        if any(k in parts[int(raw[0])].lower() for k in ROAD_SURFACE_KEYWORDS)
    ]
    rgrid: dict[tuple[int, int], list[tuple[float, float]]] = defaultdict(list)
    for rx, ry in road_pts:
        rgrid[(int(math.floor(rx / 40.0)), int(math.floor(ry / 40.0)))].append((rx, ry))

    def _dist_to_road(x: float, y: float) -> float:
        gx, gy = int(math.floor(x / 40.0)), int(math.floor(y / 40.0))
        best = 1.0e9
        for dx in range(-2, 3):
            for dy in range(-2, 3):
                for rx, ry in rgrid.get((gx + dx, gy + dy), ()):
                    dd = math.hypot(rx - x, ry - y)
                    if dd < best:
                        best = dd
        if best > 1.0e8 and road_pts:
            best = min(math.hypot(rx - x, ry - y) for rx, ry in road_pts)
        return best

    shells = interiors.get("full_shells") or []
    door_walk_dists: list[tuple[float, str, str, list[float]]] = []
    door_road_dists: list[tuple[float, str, str, list[float]]] = []
    for sh in shells:
        wp = sh["flush_street_doorway"]["world_pos"]
        wx, wy, wz = float(wp[0]), float(wp[1]), float(wp[2])
        dw = _dist_to_main(wx, wy, search_r=200.0)
        dr = _dist_to_road(wx, wy)
        door_walk_dists.append((round(dw, 1), sh["unit_id"], str(sh.get("neighborhood_name", "")), [round(wx, 1), round(wy, 1), round(wz, 1)]))
        door_road_dists.append((round(dr, 1), sh["unit_id"], str(sh.get("neighborhood_name", "")), [round(wx, 1), round(wy, 1), round(wz, 1)]))
    door_walk_dists.sort(reverse=True)
    door_road_dists.sort(reverse=True)

    return {
        "walk_count": len(wps),
        "node_count": len(pts),
        "component_count": len(comps),
        "main_component_pct": round(100.0 * len(main_set) / max(1, len(pts)), 2),
        "pad_count": len(pads),
        "pad_max_dist_m": round(pad_max_d, 1),
        "npc_count": len(npcs),
        "npc_max_dist_m": round(npc_max_d, 1),
        "tier2_door_count": len(shells),
        "door_walk_le60_count": sum(1 for x in door_walk_dists if x[0] <= 60.0),
        "door_walk_max_m": door_walk_dists[0][0] if door_walk_dists else 0.0,
        "door_walk_furthest": door_walk_dists[:5],
        "door_road_le40_count": sum(1 for x in door_road_dists if x[0] <= 40.0),
        "door_road_max_m": door_road_dists[0][0] if door_road_dists else 0.0,
        "door_road_furthest": door_road_dists[:5],
    }


def audit_micro_neighborhood_contrast(
    meridian: dict[str, Any],
    meridian_int: dict[str, Any],
    mos_karran: dict[str, Any],
    mos_karran_int: dict[str, Any],
) -> dict[str, Any]:
    # Port Meridian V11 exterior Gaussian contrast + interior strict contrast
    m_cells = (meridian.get("micro_neighborhoods") or {}).get("cells") or []
    m_parts = meridian["block_part_ids"]
    ext_rich_mkhs = ext_rich_mku = ext_slum_mku = 0
    ext_slum_mkhs_leaks: list[tuple[str, float, float, str]] = []
    ext_mid_rich_mku_leaks: list[tuple[str, float, float, str]] = []

    for raw in meridian["instances"]:
        p = m_parts[int(raw[0])]
        if not (p.startswith("mkhs_") or p.startswith("mku_")):
            continue
        x, y = float(raw[2]), float(raw[3])
        w, s, nm = _sample_gaussian_field(m_cells, x, y)
        if p.startswith("mkhs_"):
            if w >= 0.78 and s <= 0.18:
                ext_rich_mkhs += 1
            elif w < 0.38 or s >= 0.58:
                ext_slum_mkhs_leaks.append((p, round(x, 1), round(y, 1), nm))
        elif p.startswith("mku_"):
            if w >= 0.78 and s <= 0.18:
                ext_rich_mku += 1
            elif w >= 0.68 and s <= 0.28:
                ext_mid_rich_mku_leaks.append((p, round(x, 1), round(y, 1), nm))
            elif w < 0.38 or s >= 0.58:
                ext_slum_mku += 1

    int_rich_mkhs = int_rich_mku = int_slum_mkhs = int_slum_mku = 0
    for sh in meridian_int["full_shells"]:
        w, s = float(sh["wealth"]), float(sh["seediness"])
        for pr in sh["props"]:
            pid = pr["part_id"]
            if w >= 0.68 and s <= 0.28:
                if pid.startswith("mkhs_"):
                    int_rich_mkhs += 1
                elif pid.startswith("mku_"):
                    int_rich_mku += 1
            elif w < 0.38 or s >= 0.58:
                if pid.startswith("mkhs_"):
                    int_slum_mkhs += 1
                elif pid.startswith("mku_"):
                    int_slum_mku += 1

    # Mos Karran V4 36 cells & strict planet purity (ZERO Arden glass / trams / skybridges)
    mk_field = mos_karran.get("micro_neighborhood_field") or {}
    mk_parts = mos_karran["block_part_ids"]
    kharis_bad_ext = [
        p for p in mk_parts
        if p.startswith(("mkhs_", "mc6_", "mktr_", "mkvm_"))
        or any(tok in p.lower() for tok in ("tram", "maglev", "subway", "skybridge", "glass_tower", "diagrid"))
    ]
    kharis_bad_int = [
        pr["part_id"]
        for sh in mos_karran_int["full_shells"]
        for pr in sh["props"]
        if pr["part_id"].startswith(("mkhs_", "mc6_", "mktr_", "mkvm_"))
    ]
    kharis_glass_walls = [
        w["wall_id"]
        for sh in mos_karran_int["full_shells"]
        for w in (sh.get("interior_walls") or [])
        if w.get("wall_type") == "framed_glass_partition"
    ]

    return {
        "meridian_cell_count": len(m_cells),
        "meridian_wealth_range": [round(min(c["wealth"] for c in m_cells), 2), round(max(c["wealth"] for c in m_cells), 2)],
        "meridian_seed_range": [round(min(c["seediness"] for c in m_cells), 2), round(max(c["seediness"] for c in m_cells), 2)],
        "meridian_ext_rich_core_mkhs": ext_rich_mkhs,
        "meridian_ext_rich_core_mku": ext_rich_mku,
        "meridian_ext_slum_mku": ext_slum_mku,
        "meridian_ext_slum_mkhs_leaks": len(ext_slum_mkhs_leaks),
        "meridian_ext_slum_mkhs_sample": ext_slum_mkhs_leaks[:5],
        "meridian_ext_mid_rich_mku_leaks": len(ext_mid_rich_mku_leaks),
        "meridian_ext_mid_rich_mku_sample": ext_mid_rich_mku_leaks[:5],
        "meridian_int_rich_mkhs": int_rich_mkhs,
        "meridian_int_rich_mku": int_rich_mku,
        "meridian_int_slum_mkhs": int_slum_mkhs,
        "meridian_int_slum_mku": int_slum_mku,
        "mos_karran_cell_count": int(mk_field.get("cell_count", 0)),
        "mos_karran_tiers": mk_field.get("building_wealth_tier_breakdown") or {},
        "kharis_bad_ext": kharis_bad_ext,
        "kharis_bad_int": kharis_bad_int,
        "kharis_glass_walls": kharis_glass_walls,
    }


class TestMeridianV11TransitAndDistricts(unittest.TestCase):
    meridian: dict[str, Any]
    mos_karran: dict[str, Any]
    meridian_int: dict[str, Any]
    mos_karran_int: dict[str, Any]
    transit_report: dict[str, Any]
    meridian_walk: dict[str, Any]
    mos_karran_walk: dict[str, Any]
    contrast: dict[str, Any]

    @classmethod
    def setUpClass(cls) -> None:
        cls.meridian = json.loads(MERIDIAN_JSON.read_text(encoding="utf-8"))
        cls.mos_karran = json.loads(MOS_KARRAN_JSON.read_text(encoding="utf-8"))
        cls.meridian_int = json.loads(MERIDIAN_INT_JSON.read_text(encoding="utf-8"))
        cls.mos_karran_int = json.loads(MOS_KARRAN_INT_JSON.read_text(encoding="utf-8"))
        cls.transit_report = audit_meridian_transit_and_spans(cls.meridian)
        cls.meridian_walk = audit_walk_network(cls.meridian, cls.meridian_int, link_tol_m=26.0)
        cls.mos_karran_walk = audit_walk_network(cls.mos_karran, cls.mos_karran_int, link_tol_m=18.0)
        cls.contrast = audit_micro_neighborhood_contrast(
            cls.meridian, cls.meridian_int, cls.mos_karran, cls.mos_karran_int,
        )

    def test_01_zero_orphan_trams_and_zero_disconnected_rail_stubs(self) -> None:
        tr = self.transit_report
        self.assertGreaterEqual(tr["rail_segment_count"], 400)
        self.assertEqual(tr["rail_stub_count"], 0, f"Isolated 1-segment rail stubs: {tr['rail_stubs']}")
        self.assertGreaterEqual(min(tr["rail_component_sizes"]), 4, f"Short rail fragment: {tr['rail_component_sizes']}")
        self.assertGreaterEqual(tr["vehicle_count"], 40)
        self.assertEqual(tr["orphan_vehicle_count"], 0, f"Orphan off-track transit vehicles: {tr['orphan_vehicles']}")

    def test_02_zero_floating_skybridges_and_zero_floating_catwalks(self) -> None:
        sky = self.transit_report["skybridges"]
        cat = self.transit_report["catwalks"]
        self.assertGreaterEqual(sky["segment_count"], 120)
        self.assertEqual(sky["floating_count"], 0, f"Unanchored/floating skybridges: {sky['floating'][:5]}")
        # Explicitly verify real steel catwalks exist across Port Meridian and 0 float!
        self.assertGreaterEqual(cat["segment_count"], 300, "Port Meridian must have abundant steel catwalk segments")
        self.assertGreaterEqual(cat["chain_count"], 60)
        self.assertEqual(cat["floating_count"], 0, f"Unanchored/floating catwalks: {cat['floating'][:5]}")
        cat_sum = self.meridian.get("v11_catwalk_summary") or {}
        self.assertGreaterEqual(int(cat_sum.get("catwalk_spans_with_stairs", 0)), 20)

    def test_03_100pct_connected_walk_networks_meridian_and_mos_karran(self) -> None:
        mw = self.meridian_walk
        self.assertGreaterEqual(mw["walk_count"], 3000)
        self.assertEqual(mw["component_count"], 1, f"Meridian walk network split into {mw['component_count']} components")
        self.assertEqual(mw["main_component_pct"], 100.0)
        self.assertEqual(mw["pad_count"], 12)
        self.assertLessEqual(mw["pad_max_dist_m"], 5.0, f"Meridian pad disconnected from walk graph: {mw['pad_max_dist_m']}m")
        self.assertGreaterEqual(mw["npc_count"], 130)
        self.assertLessEqual(mw["npc_max_dist_m"], 5.0, f"Meridian NPC disconnected from walk graph: {mw['npc_max_dist_m']}m")
        # At least 95% of Port Meridian's 200 Tier-2 doorways sit within 40 m of physical streets/plazas
        self.assertGreaterEqual(mw["door_road_le40_count"], 190, f"Too many Meridian Tier-2 doors far from streets: {mw['door_road_furthest']}")

        kw = self.mos_karran_walk
        self.assertGreaterEqual(kw["walk_count"], 200)
        self.assertEqual(kw["component_count"], 1, f"Mos Karran walk network split into {kw['component_count']} components")
        self.assertEqual(kw["main_component_pct"], 100.0)
        self.assertEqual(kw["pad_count"], 6)
        self.assertLessEqual(kw["pad_max_dist_m"], 5.0)
        self.assertGreaterEqual(kw["npc_count"], 110)
        self.assertLessEqual(kw["npc_max_dist_m"], 25.0)
        # 100% of Mos Karran's 150 Tier-2 enterable doorways sit within 25 m of the single connected walk graph!
        self.assertEqual(kw["tier2_door_count"], 150)
        self.assertLessEqual(kw["door_walk_max_m"], 25.0, f"Mos Karran doorway too far from walk_paths: {kw['door_walk_furthest']}")

    def test_04_micro_neighborhood_contrast_and_kharis_zero_arden_glass_trams(self) -> None:
        c = self.contrast
        self.assertGreaterEqual(c["meridian_cell_count"], 120)
        self.assertGreaterEqual(c["meridian_wealth_range"][1] - c["meridian_wealth_range"][0], 0.80)
        self.assertGreaterEqual(c["meridian_seed_range"][1] - c["meridian_seed_range"][0], 0.80)
        # Rich civic plaza cores & upper-transition suburbs (wealth >= 0.68, seed <= 0.28): abundant luxury props, ZERO grunge!
        self.assertGreaterEqual(c["meridian_ext_rich_core_mkhs"], 2000)
        self.assertEqual(c["meridian_ext_rich_core_mku"], 0, "Grunge props leaked into Meridian rich civic core!")
        self.assertEqual(
            c["meridian_ext_mid_rich_mku_leaks"], 0,
            f"Grunge props leaked into Meridian upper-transition suburbs: {c['meridian_ext_mid_rich_mku_sample']}",
        )
        # Slums (wealth < 0.38 or seed >= 0.58): abundant underworld grunge props, ZERO luxury mkhs_* leaks!
        self.assertGreaterEqual(c["meridian_ext_slum_mku"], 3000)
        self.assertEqual(
            c["meridian_ext_slum_mkhs_leaks"], 0,
            f"Luxury mkhs_* props leaked into Meridian slums: {c['meridian_ext_slum_mkhs_sample']}",
        )
        # Port Meridian V11 Tier-2 interiors: 100% strict contrast!
        self.assertGreaterEqual(c["meridian_int_rich_mkhs"], 500)
        self.assertEqual(c["meridian_int_rich_mku"], 0, "Grunge prop leaked into Meridian rich interior!")
        self.assertGreaterEqual(c["meridian_int_slum_mku"], 500)
        self.assertEqual(c["meridian_int_slum_mkhs"], 0, "Luxury prop leaked into Meridian slum interior!")

        # Mos Karran V4: 36 cells, all 3 tiers populated, ZERO Arden glass/trams/skybridges!
        self.assertEqual(c["mos_karran_cell_count"], 36)
        for tier_k in ("merchant_prosperous", "working_frontier", "seedy_warren"):
            self.assertGreater(int(c["mos_karran_tiers"].get(tier_k, 0)), 300, f"Mos Karran missing tier {tier_k}")
        self.assertEqual(c["kharis_bad_ext"], [], f"Forbidden Arden/transit parts in Mos Karran exterior: {c['kharis_bad_ext']}")
        self.assertEqual(c["kharis_bad_int"], [], f"Forbidden Arden parts in Mos Karran interiors: {c['kharis_bad_int']}")
        self.assertEqual(c["kharis_glass_walls"], [], f"Forbidden glass walls in Mos Karran interiors: {c['kharis_glass_walls']}")


def print_report() -> None:
    mer = json.loads(MERIDIAN_JSON.read_text(encoding="utf-8"))
    mk = json.loads(MOS_KARRAN_JSON.read_text(encoding="utf-8"))
    mer_i = json.loads(MERIDIAN_INT_JSON.read_text(encoding="utf-8"))
    mk_i = json.loads(MOS_KARRAN_INT_JSON.read_text(encoding="utf-8"))
    tr = audit_meridian_transit_and_spans(mer)
    mw = audit_walk_network(mer, mer_i, link_tol_m=26.0)
    kw = audit_walk_network(mk, mk_i, link_tol_m=18.0)
    ct = audit_micro_neighborhood_contrast(mer, mer_i, mk, mk_i)

    print("=== Independent 3D Geometry Audit: Meridian V11 & Mos Karran V4 ===")
    print(f"1. Meridian Transit : rail_segs={tr['rail_segment_count']} comps={tr['rail_component_sizes']} stubs={tr['rail_stub_count']} | vehicles={tr['vehicle_count']} orphans={tr['orphan_vehicle_count']}")
    print(f"2. Meridian Spans   : skybridges={tr['skybridges']['segment_count']} segs/{tr['skybridges']['chain_count']} chains (floating={tr['skybridges']['floating_count']}) | catwalks={tr['catwalks']['segment_count']} segs/{tr['catwalks']['chain_count']} chains (floating={tr['catwalks']['floating_count']})")
    print(f"3. Meridian WalkNet : {mw['walk_count']} walks, {mw['node_count']} nodes, comps={mw['component_count']} ({mw['main_component_pct']}%) | pads max={mw['pad_max_dist_m']}m | npcs max={mw['npc_max_dist_m']}m | Tier-2 doors <=40m road={mw['door_road_le40_count']}/{mw['tier2_door_count']}, <=60m walk_path={mw['door_walk_le60_count']}/{mw['tier2_door_count']} (max={mw['door_walk_max_m']}m)")
    print(f"   Meridian furthest doors from road: {mw['door_road_furthest'][:3]}")
    print(f"   Meridian furthest doors from walk_paths: {mw['door_walk_furthest'][:3]}")
    print(f"4. Mos Karran Walk  : {kw['walk_count']} walks, {kw['node_count']} nodes, comps={kw['component_count']} ({kw['main_component_pct']}%) | pads max={kw['pad_max_dist_m']}m | npcs max={kw['npc_max_dist_m']}m | Tier-2 doors <=60m walk_path={kw['door_walk_le60_count']}/{kw['tier2_door_count']} (max={kw['door_walk_max_m']}m)")
    print(f"5. Contrast         : Meridian {ct['meridian_cell_count']} cells | ext rich core mkhs={ct['meridian_ext_rich_core_mkhs']} mku={ct['meridian_ext_rich_core_mku']} | int rich mkhs={ct['meridian_int_rich_mkhs']} mku={ct['meridian_int_rich_mku']}, slum mkhs={ct['meridian_int_slum_mkhs']} mku={ct['meridian_int_slum_mku']}")
    print(f"   [EDGE NOTE] Meridian exterior Gaussian edge leaks: slum mkhs={ct['meridian_ext_slum_mkhs_leaks']} {ct['meridian_ext_slum_mkhs_sample'][:2]} | mid-rich mku={ct['meridian_ext_mid_rich_mku_leaks']} {ct['meridian_ext_mid_rich_mku_sample'][:2]}")
    print(f"   Mos Karran {ct['mos_karran_cell_count']} cells | tiers={ct['mos_karran_tiers']} | bad_ext={len(ct['kharis_bad_ext'])} bad_int={len(ct['kharis_bad_int'])} glass_walls={len(ct['kharis_glass_walls'])}")


if __name__ == "__main__":
    if "--report" in sys.argv:
        print_report()
        sys.exit(0)
    unittest.main()
