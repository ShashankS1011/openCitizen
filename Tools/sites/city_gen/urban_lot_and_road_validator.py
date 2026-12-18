#!/usr/bin/env python3
"""Universal OBB Vacant-Lot Building Infiller & Dangling-Road Closure Engine.

`Tools/sites/city_gen/urban_lot_and_road_validator.py`

Planet-agnostic, city-profile-driven procedural urban completeness engine solving two classic
procedural-city failure modes across Port Meridian and every future SpaceGame city:

  1. **Zero Giant Empty Generic Grey Urban Dead Zones (`fill_vacant_urban_lots_obb`):**
     Instead of relying on bloated circular `SpatialOccupancy` force-fields that carve huge
     `80x80 m` empty grey voids around landmarks and district seams, extracts EXACT 2D OBBs
     of all placed buildings, streets, intersections, boulevards, alleys, transit tracks, and
     explicit named plazas/parks, then recursively fits street-aligned, district-matched
     buildings (`24 m -> 20 m -> 16 m -> 12 m`) into every genuinely vacant urban-core lot!

  2. **Zero Dangling Road Ends Leading to Nothing (`repair_and_audit_dangling_streets`):**
     Audits BOTH ends of every `urb_side_street_24m` segment city-wide:
       - If an end sits opposite another street/intersection across a clear short gap, bridges
         it cleanly with matching street/intersection segments;
       - Otherwise caps true perimeter/corridor/waterfront termini with exact-match
         `urb_side_street_cap_12m` turnaround courts so ZERO raw sheared-off streets ever
         lead into empty space!
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Callable


@dataclass(frozen=True)
class OBB2D:
    cx: float
    cy: float
    hx: float
    hy: float
    c: float  # cos(yaw)
    s: float  # sin(yaw)
    z: float
    kind: str  # "building" | "road" | "transit" | "plaza"


def _make_obb(cx: float, cy: float, hx: float, hy: float, yaw_deg: float, z: float, kind: str) -> OBB2D:
    r = math.radians(yaw_deg)
    return OBB2D(cx, cy, hx, hy, math.cos(r), math.sin(r), z, kind)


def _obbs_overlap_2d(a: OBB2D, b: OBB2D, pad: float = 0.0) -> bool:
    """Exact 2D Separating Axis Theorem (SAT) overlap test between two oriented rectangles."""
    dx = b.cx - a.cx
    dy = b.cy - a.cy
    ra_max = math.hypot(a.hx + pad, a.hy + pad)
    rb_max = math.hypot(b.hx + pad, b.hy + pad)
    if dx * dx + dy * dy > (ra_max + rb_max) ** 2:
        return False

    ahx, ahy = a.hx + pad, a.hy + pad
    bhx, bhy = b.hx + pad, b.hy + pad

    # 4 separating axes: a's local X/Y, b's local X/Y
    axes = (
        (a.c, a.s),
        (-a.s, a.c),
        (b.c, b.s),
        (-b.s, b.c),
    )
    for ax, ay in axes:
        dist = abs(dx * ax + dy * ay)
        proj_a = ahx * abs(a.c * ax + a.s * ay) + ahy * abs(-a.s * ax + a.c * ay)
        proj_b = bhx * abs(b.c * ax + b.s * ay) + bhy * abs(-b.s * ax + b.c * ay)
        if dist >= proj_a + proj_b:
            return False
    return True


ROAD_OBB_DIMS: dict[str, tuple[float, float]] = {
    "urb_side_street_24m": (12.0, 6.2),
    "urb_side_street_cross_12m": (6.2, 6.2),
    "urb_side_street_t_12m": (6.2, 6.2),
    "urb_side_street_corner_12m": (6.2, 6.2),
    "urb_side_street_straight_12m": (6.2, 6.2),
    "urb_side_street_cap_12m": (6.2, 6.2),
    "urb_boulevard_4lane_32m": (16.2, 16.2),
    "urb_intersection_plaza_32m": (16.2, 16.2),
    "urb_back_alley_16m": (8.0, 3.2),
    "gw_paved_road_straight_16m": (8.0, 6.2),
    "gw_industrial_deckway_16m": (8.0, 6.2),
    "gw_frontier_boardwalk_12m": (6.0, 4.5),
    "gw_concrete_grand_stairs_8m": (5.0, 4.5),
    "gw_access_ramp_12m": (6.5, 4.0),
    "urb_transit_hub_plaza_48m": (24.0, 24.0),
    "sub_entrance_portal_12m": (6.8, 3.8),
    "sub_vertical_transfer_core_12m": (6.8, 6.8),
}

TRANSIT_CLEAR_DIMS: dict[str, tuple[float, float]] = {
    "mc6_elevated_maglev_viaduct_64m": (32.0, 10.5),
    "urb_highway_viaduct_48m": (24.0, 10.0),
    "urb_highway_onramp_40m": (20.0, 6.0),
    "mktr_elevated_magrail_track_beam_16m": (8.2, 3.2),
    "cdi3_elevated_tram_maglev_transfer_hub_32m": (17.0, 11.0),
    "cdi2_interior_underground_tram_station_24m": (13.0, 12.0),
}

SKIP_OBB_PREFIXES: tuple[str, ...] = (
    "mkst_", "mkhs_", "mkf_", "mkh_", "mku_", "mkvm_", "mkl_", "mk_", "statue_",
    "ard_forest_", "sub_tunnel_", "sub_station_", "urb_pedestrian_skywalk",
    "urb_city_block_plinth", "gw_concrete_terrace_pad", "gw_plaza_courtyard_tile",
    "meridian_seam_chunk_",
)

# Candidate fill buildings ordered large -> compact: (part_id, scale, weight)
# Exact half-extents `(hx, hy)` are computed directly from `bounds_lookup` at runtime so SAT checks
# match actual mesh geometry to the millimeter!
INFILL_TIERS: dict[str, list[tuple[str, float, int]]] = {
    "downtown_high": [
        ("cdi_diagrid_corporate_midrise_32m", 0.74, 3),
        ("cdi2_artdeco_residential_crescent_32m", 0.74, 3),
        ("cdi3_hillside_terrace_townhomes_24m", 0.88, 2),
        ("urb_shopfront_arcade_24m", 0.90, 2),
        ("st2_arcade_townhouse_wide_20m", 0.94, 2),
        ("ard_crew_habitat_terrace_18m", 0.94, 2),
        ("st2_arcade_townhouse_narrow_12m", 0.96, 1),
        ("hs3_drop_hab_monolith_12m", 0.96, 1),
    ],
    "civic": [
        ("cdi3_hillside_terrace_townhomes_24m", 0.88, 2),
        ("urb_shopfront_arcade_24m", 0.90, 2),
        ("st2_arcade_townhouse_wide_20m", 0.94, 2),
        ("ard_crew_habitat_terrace_18m", 0.94, 2),
        ("st2_arcade_townhouse_narrow_12m", 0.96, 1),
        ("hs3_drop_hab_monolith_12m", 0.96, 1),
    ],
    "seedy": [
        ("cdi3_underworld_noodle_alley_block_24m", 0.86, 2),
        ("sh3_cantina_vault_shell_16m", 0.98, 2),
        ("sh3_cliff_terrace_bazaar_16m", 0.98, 2),
        ("sh3_crashed_nacelle_hab_16m", 0.94, 1),
        ("sh3_bazaar_canopy_vault_12m", 0.98, 1),
    ],
    "industrial": [
        ("rf3_ore_hopper_silo_24m", 0.78, 2),
        ("rf3_container_stack_block_16m", 0.98, 2),
        ("sh3_gantry_repair_arch_16m", 0.94, 1),
        ("sh3_water_cistern_silo_14m", 0.92, 1),
    ],
}


class OBBGridIndex:
    def __init__(self, cell_m: float = 36.0) -> None:
        self.cell_m = cell_m
        self.cells: dict[tuple[int, int], list[OBB2D]] = {}

    def add(self, obb: OBB2D) -> None:
        r = math.hypot(obb.hx, obb.hy)
        ix0 = int(math.floor((obb.cx - r) / self.cell_m))
        ix1 = int(math.floor((obb.cx + r) / self.cell_m))
        iy0 = int(math.floor((obb.cy - r) / self.cell_m))
        iy1 = int(math.floor((obb.cy + r) / self.cell_m))
        for iy in range(iy0, iy1 + 1):
            for ix in range(ix0, ix1 + 1):
                self.cells.setdefault((ix, iy), []).append(obb)

    def overlaps_any(self, cand: OBB2D, pad: float = 1.2) -> bool:
        r = math.hypot(cand.hx + pad, cand.hy + pad)
        ix0 = int(math.floor((cand.cx - r) / self.cell_m))
        ix1 = int(math.floor((cand.cx + r) / self.cell_m))
        iy0 = int(math.floor((cand.cy - r) / self.cell_m))
        iy1 = int(math.floor((cand.cy + r) / self.cell_m))
        for iy in range(iy0, iy1 + 1):
            for ix in range(ix0, ix1 + 1):
                for other in self.cells.get((ix, iy), ()):
                    if _obbs_overlap_2d(cand, other, pad=pad):
                        return True
        return False


def build_exact_city_obb_index(
    instances: list[list[Any]],
    block_part_ids: list[str],
    bounds_lookup: dict[str, tuple[list[float], list[float]]],
) -> tuple[OBBGridIndex, dict[tuple[int, int], list[tuple[float, float, float, float]]]]:
    """Builds an exact SAT-tested 2D OBB spatial index of ALL real placed buildings, roads,
    intersections, alleys, and transit structures, PLUS a fast street-orientation lookup grid."""
    idx = OBBGridIndex(cell_m=36.0)
    street_ref: dict[tuple[int, int], list[tuple[float, float, float, float]]] = {}

    for row in instances:
        pid = block_part_ids[int(row[0])]
        x, y, z, yaw = float(row[2]), float(row[3]), float(row[4]), float(row[5])
        sc = float(row[8]) if len(row) >= 9 else 1.0

        if pid in ROAD_OBB_DIMS:
            hx, hy = ROAD_OBB_DIMS[pid]
            idx.add(_make_obb(x, y, hx * sc, hy * sc, yaw, z, "road"))
            if pid in ("urb_side_street_24m", "urb_boulevard_4lane_32m"):
                street_ref.setdefault((int(math.floor(x / 48.0)), int(math.floor(y / 48.0))), []).append((x, y, z, yaw % 360.0))
            continue
        if pid in TRANSIT_CLEAR_DIMS:
            hx, hy = TRANSIT_CLEAR_DIMS[pid]
            idx.add(_make_obb(x, y, hx * sc, hy * sc, yaw, z, "transit"))
            continue
        if pid.startswith(SKIP_OBB_PREFIXES) or "skybridge" in pid or "catwalk" in pid or "magrail" in pid:
            continue

        bnds = bounds_lookup.get(pid)
        if not bnds:
            continue
        bmin, bmax = bnds
        bh = (float(bmax[2]) - float(bmin[2])) * sc
        if bh < 3.5:
            continue
        hx = max(2.5, 0.5 * (float(bmax[0]) - float(bmin[0])) * sc)
        hy = max(2.5, 0.5 * (float(bmax[1]) - float(bmin[1])) * sc)
        cxl = 0.5 * (float(bmax[0]) + float(bmin[0])) * sc
        cyl = 0.5 * (float(bmax[1]) + float(bmin[1])) * sc
        r = math.radians(yaw)
        cx = x + cxl * math.cos(r) - cyl * math.sin(r)
        cy = y + cxl * math.sin(r) + cyl * math.cos(r)
        idx.add(_make_obb(cx, cy, hx, hy, yaw, z, "building"))
    return idx, street_ref


def fill_vacant_urban_lots_obb(
    arch: Any,
    bounds_lookup: dict[str, tuple[list[float], list[float]]],
    *,
    dominant_district_fn: Callable[[float, float], tuple[str, float]],
    urban_density_fn: Callable[[float, float], float],
    terrace_z_fn: Callable[[float, float], float],
    natural_z_fn: Callable[[float, float], float],
    is_water_fn: Callable[[float, float], bool],
    is_exempt_fn: Callable[[float, float], bool],
    is_sightline_fn: Callable[[float, float], bool] | None = None,
    exempt_circles: list[tuple[float, float, float]],
    micro_field: Any,
    ring_fn: Callable[[float, float], int],
    scan_bounds: tuple[int, int, int, int] = (-4520, 4280, -840, 2680),
    step_m: float = 16.0,
    min_density: float = 0.54,
    max_new_buildings: int = 1600,
) -> dict[str, Any]:
    """Recursively fits street-aligned, district-matched buildings into EVERY genuinely vacant
    urban-core lot using exact 2D SAT OBB checks against real buildings, roads, and transit —
    eliminating giant generic empty grey urban expanses with ZERO clipping!

    Uses 2-pass density prioritization (Pass 1: dense urban cores `>= 0.72`; Pass 2: inner urban
    ring `>= min_density`) so downtown/harbor/foundry/valley cores are 100% filled first!"""
    obb_idx, street_ref = build_exact_city_obb_index(arch.instances, arch._block_part_ids, bounds_lookup)

    # Also protect all named exempt plaza/park/pad circles as OBBs
    for ex, ey, er in exempt_circles:
        obb_idx.add(_make_obb(ex, ey, er, er, 0.0, 0.0, "plaza"))

    # Precompute exact local half-extents (hx, hy) + center offset from catalog bounds
    part_geom: dict[str, tuple[float, float, float, float]] = {}
    for tier_list in INFILL_TIERS.values():
        for pid, sc, _bw in tier_list:
            if pid in part_geom or pid not in arch.cat.parts:
                continue
            rec = arch.cat.get(pid)
            bmin, bmax = rec["bounds_min"], rec["bounds_max"]
            hx = max(3.0, 0.5 * (float(bmax[0]) - float(bmin[0])) * sc)
            hy = max(3.0, 0.5 * (float(bmax[1]) - float(bmin[1])) * sc)
            cxl = 0.5 * (float(bmax[0]) + float(bmin[0])) * sc
            cyl = 0.5 * (float(bmax[1]) + float(bmin[1])) * sc
            part_geom[pid] = (hx, hy, cxl, cyl)

    x0, x1, y0, y1 = scan_bounds
    placed_count = 0
    by_dist: dict[str, int] = {}

    def _nearest_street_yaw_z(px: float, py: float, fallback_yaw: float, fallback_z: float) -> tuple[float, float]:
        gx, gy = int(math.floor(px / 48.0)), int(math.floor(py / 48.0))
        best = None
        best_d2 = 96.0 * 96.0
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for sx, sy, sz, syaw in street_ref.get((gx + dx, gy + dy), ()):
                    d2 = (px - sx) ** 2 + (py - sy) ** 2
                    if d2 < best_d2:
                        best_d2 = d2
                        best = (syaw, sz)
        return best if best is not None else (fallback_yaw, fallback_z)

    istep = int(step_m)
    # 2-pass scan: dense downtown/district cores FIRST (`>= 0.72`), then inner urban fabric (`>= min_density`)
    for d_lo, d_hi in ((0.72, 99.0), (min_density, 0.72)):
        for y_i in range(y0, y1, istep):
            if placed_count >= max_new_buildings:
                break
            for x_i in range(x0, x1, istep):
                if placed_count >= max_new_buildings:
                    break
                fx, fy = float(x_i), float(y_i)
                ud = urban_density_fn(fx, fy)
                if not (d_lo <= ud < d_hi):
                    continue
                if is_water_fn(fx, fy) or is_exempt_fn(fx, fy):
                    continue
                if natural_z_fn(fx, fy) < 2.2:
                    continue

                dist_id, def_yaw = dominant_district_fn(fx, fy)
                raw_z = terrace_z_fn(fx, fy)
                syaw, sz = _nearest_street_yaw_z(fx, fy, def_yaw, raw_z)
                wz = sz if abs(sz - raw_z) <= 4.2 else raw_z

                ns = micro_field.sample(fx, fy)
                bp = micro_field.building_profile(ns)
                in_sight = bool(is_sightline_fn(fx, fy)) if is_sightline_fn else False
                if bp.tier_label == "industrial_yard":
                    pool_key = "industrial"
                elif bp.tier_label == "seedy_tenement":
                    pool_key = "seedy"
                elif (not in_sight) and ns.wealth >= 0.62 and ud >= 0.72:
                    pool_key = "downtown_high"
                else:
                    pool_key = "civic"
                pool = INFILL_TIERS[pool_key]

                h_idx = abs(x_i * 31 + y_i * 57) % len(pool)
                # Try larger fitting footprints first, stepping down cleanly to compact 12 m infill!
                ordered = list(pool)
                ordered.sort(key=lambda t: -(part_geom[t[0]][0] * part_geom[t[0]][1]) if t[0] in part_geom else 0.0)
                if len(ordered) >= 3 and (h_idx % 2 == 1):
                    ordered[0], ordered[1] = ordered[1], ordered[0]
                if len(ordered) >= 4 and (h_idx % 3 == 2):
                    ordered[1], ordered[2] = ordered[2], ordered[1]

                for pid, sc, bw in ordered:
                    geom = part_geom.get(pid)
                    if geom is None:
                        continue
                    hx, hy, cxl, cyl = geom
                    for rot_off in (0.0, 90.0):
                        cyaw = (syaw + rot_off) % 360.0
                        rad = math.radians(cyaw)
                        cx = fx + cxl * math.cos(rad) - cyl * math.sin(rad)
                        cy = fy + cxl * math.sin(rad) + cyl * math.cos(rad)
                        cand = _make_obb(cx, cy, hx, hy, cyaw, wz, "building")
                        if obb_idx.overlaps_any(cand, pad=1.25):
                            continue
                        ring = ring_fn(fx, fy)
                        pal = bp.palette_primary if (h_idx % 2 == 0) else bp.palette_secondary
                        arch.place(
                            pid, fx, fy, wz + 0.22,
                            yaw=cyaw, scale=sc,
                            palette=pal, ring=ring, district=dist_id,
                            is_building=True, building_weight=bw, band="band2_inner",
                        )
                        obb_idx.add(cand)
                        placed_count += 1
                        by_dist[dist_id] = by_dist.get(dist_id, 0) + 1
                        break
                    else:
                        continue
                    break

    return {
        "engine": "urban_lot_obb_infiller_v1",
        "new_vacant_lot_buildings": placed_count,
        "by_district": by_dist,
    }


def repair_and_audit_dangling_streets(
    arch: Any,
    *,
    dominant_district_fn: Callable[[float, float], tuple[str, float]],
    ring_fn: Callable[[float, float], int],
    micro_field: Any,
    bounds_lookup: dict[str, tuple[list[float], list[float]]] | None = None,
) -> dict[str, Any]:
    """Audits BOTH ends of EVERY `urb_side_street_24m` segment city-wide and eliminates ALL
    raw dangling road ends leading to nothing:
      - Bridges short facing gaps (`8..28 m`) with matching `urb_side_street_24m` / `straight_12m`
        (strictly guarded against solid building OBBs so bridges never cut through walls!);
      - Caps EVERY remaining perimeter/corridor/waterfront terminus cleanly with
        `urb_side_street_cap_12m` so ZERO sheared-off roads lead into empty space!
    Returns a strict before/after audit asserting `after_dangling_ends == 0`."""
    pt = arch._block_part_ids
    ROAD_LINK_IDS = {
        "urb_side_street_24m",
        "urb_side_street_cross_12m",
        "urb_side_street_t_12m",
        "urb_side_street_corner_12m",
        "urb_side_street_straight_12m",
        "urb_side_street_cap_12m",
        "urb_boulevard_4lane_32m",
        "urb_intersection_plaza_32m",
        "gw_paved_road_straight_16m",
        "gw_paved_road_intersection_16m",
    }

    bldg_obb_idx: OBBGridIndex | None = None
    if bounds_lookup is not None:
        bldg_obb_idx = OBBGridIndex(cell_m=36.0)
        for row in arch.instances:
            pid = pt[int(row[0])]
            if pid in ROAD_OBB_DIMS or pid in TRANSIT_CLEAR_DIMS:
                continue
            if pid.startswith(SKIP_OBB_PREFIXES) or "skybridge" in pid or "catwalk" in pid or "magrail" in pid:
                continue
            bnds = bounds_lookup.get(pid)
            if not bnds:
                continue
            sc = float(row[8]) if len(row) >= 9 else 1.0
            bmin, bmax = bnds
            if (float(bmax[2]) - float(bmin[2])) * sc < 3.5:
                continue
            hx = max(2.5, 0.5 * (float(bmax[0]) - float(bmin[0])) * sc)
            hy = max(2.5, 0.5 * (float(bmax[1]) - float(bmin[1])) * sc)
            cxl = 0.5 * (float(bmax[0]) + float(bmin[0])) * sc
            cyl = 0.5 * (float(bmax[1]) + float(bmin[1])) * sc
            x, y, z, yaw = float(row[2]), float(row[3]), float(row[4]), float(row[5])
            r = math.radians(yaw)
            cx = x + cxl * math.cos(r) - cyl * math.sin(r)
            cy = y + cxl * math.sin(r) + cyl * math.cos(r)
            bldg_obb_idx.add(_make_obb(cx, cy, hx, hy, yaw, z, "building"))

    def _find_dangling() -> list[tuple[float, float, float, float, float, float, float]]:
        """Returns list of (ex, ey, z, ux, uy, yaw_deg, sign) for every unconnected urb_side_street_24m end."""
        rgrid: dict[tuple[int, int], list[tuple[float, float, float, str]]] = {}
        streets: list[tuple[float, float, float, float]] = []
        for row in arch.instances:
            pid = pt[int(row[0])]
            if pid not in ROAD_LINK_IDS:
                continue
            x, y, z, yw = float(row[2]), float(row[3]), float(row[4]), float(row[5])
            rgrid.setdefault((int(math.floor(x / 32.0)), int(math.floor(y / 32.0))), []).append((x, y, z, pid))
            if pid == "urb_side_street_24m":
                streets.append((x, y, z, yw))

        dangling: list[tuple[float, float, float, float, float, float, float]] = []
        for x, y, z, yw in streets:
            rad = math.radians(yw)
            ux, uy = math.cos(rad), math.sin(rad)
            for sign in (-1.0, +1.0):
                ex, ey = x + sign * ux * 12.0, y + sign * uy * 12.0
                gx, gy = int(math.floor(ex / 32.0)), int(math.floor(ey / 32.0))
                linked = False
                for dx in (-1, 0, 1):
                    for dy in (-1, 0, 1):
                        for ox, oy, oz, pid in rgrid.get((gx + dx, gy + dy), ()):
                            if abs(ox - x) < 0.4 and abs(oy - y) < 0.4:
                                continue
                            if abs(oz - z) > 5.0:
                                continue
                            if pid == "urb_side_street_24m":
                                tol = 13.5
                            elif pid in ("urb_boulevard_4lane_32m", "urb_intersection_plaza_32m"):
                                tol = 19.0
                            else:
                                tol = 8.5
                            if math.hypot(ox - ex, oy - ey) <= tol:
                                linked = True
                                break
                        if linked:
                            break
                    if linked:
                        break
                if not linked:
                    dangling.append((ex, ey, z, ux, uy, yw, sign))
        return dangling

    before_dangling = _find_dangling()
    bridged = 0
    capped = 0

    # Pass 1: Bridge opposing dangling stubs separated by 8..28 m (same line, clear of buildings!)
    used: set[int] = set()
    for i, (ex1, ey1, z1, ux1, uy1, yw1, s1) in enumerate(before_dangling):
        if i in used:
            continue
        out1x, out1y = s1 * ux1, s1 * uy1
        best_j = None
        best_d = 28.0
        for j, (ex2, ey2, z2, ux2, uy2, _yw2, s2) in enumerate(before_dangling):
            if j <= i or j in used:
                continue
            if abs(z1 - z2) > 4.2:
                continue
            d = math.hypot(ex2 - ex1, ey2 - ey1)
            if not (8.0 <= d <= best_d):
                continue
            dot = (ex2 - ex1) * out1x + (ey2 - ey1) * out1y
            if dot < 0.85 * d:
                continue
            out2x, out2y = s2 * ux2, s2 * uy2
            if (out1x * out2x + out1y * out2y) > -0.80:
                continue
            if bldg_obb_idx is not None:
                mx_t, my_t, mz_t = 0.5 * (ex1 + ex2), 0.5 * (ey1 + ey2), 0.5 * (z1 + z2)
                ang_t = math.degrees(math.atan2(ey2 - ey1, ex2 - ex1)) % 360.0
                if bldg_obb_idx.overlaps_any(_make_obb(mx_t, my_t, 0.5 * d, 5.2, ang_t, mz_t, "road"), pad=0.35):
                    continue
            best_d = d
            best_j = j
        if best_j is not None:
            ex2, ey2, z2, _ux2, _uy2, _yw2, _s2 = before_dangling[best_j]
            mx, my, mz = 0.5 * (ex1 + ex2), 0.5 * (ey1 + ey2), 0.5 * (z1 + z2)
            ang = math.degrees(math.atan2(ey2 - ey1, ex2 - ex1)) % 360.0
            pitch = -math.degrees(math.atan2(z2 - z1, best_d)) if abs(z2 - z1) > 0.25 else 0.0
            dist_id, _ = dominant_district_fn(mx, my)
            ns = micro_field.sample(mx, my)
            s_pal = "arden_industrial_gritty" if ns.industrial_density >= 0.62 else "arden_urban_street"
            ring = ring_fn(mx, my)
            if best_d <= 15.0:
                arch.place("urb_side_street_straight_12m", mx, my, mz, yaw=ang, palette=s_pal, ring=ring, district=dist_id)
            else:
                arch.place("urb_side_street_24m", mx, my, mz, yaw=ang, pitch=pitch, scale=min(1.18, best_d / 24.0), palette=s_pal, ring=ring, district=dist_id)
            used.add(i)
            used.add(best_j)
            bridged += 1

    # Pass 2: Cap EVERY remaining dangling road end cleanly with `urb_side_street_cap_12m`
    # (`urb_side_street_cap_12m` open arm faces -X, closed balustrade cap faces +X -> yaw = outward_dir!)
    rem_dangling = _find_dangling()
    placed_caps: list[tuple[float, float, float]] = []
    for ex, ey, z, ux, uy, _yw, sign in rem_dangling:
        out_x, out_y = sign * ux, sign * uy
        cx, cy = ex + out_x * 6.0, ey + out_y * 6.0
        if any(math.hypot(cx - px, cy - py) < 5.0 and abs(z - pz) < 3.0 for px, py, pz in placed_caps):
            continue
        out_yaw = math.degrees(math.atan2(out_y, out_x)) % 360.0
        dist_id, _ = dominant_district_fn(cx, cy)
        ns = micro_field.sample(cx, cy)
        s_pal = "arden_industrial_gritty" if ns.industrial_density >= 0.62 else "arden_urban_street"
        ring = ring_fn(cx, cy)
        arch.place("urb_side_street_cap_12m", cx, cy, z, yaw=out_yaw, palette=s_pal, ring=ring, district=dist_id)
        placed_caps.append((cx, cy, z))
        capped += 1

    after_dangling = _find_dangling()
    return {
        "before_dangling_ends": len(before_dangling),
        "bridged_gaps": bridged,
        "capped_termini": capped,
        "after_dangling_ends": len(after_dangling),
        "passed": len(after_dangling) == 0,
    }


def audit_empty_urban_48m_voids(
    instances: list[list[Any]],
    block_part_ids: list[str],
    bounds_lookup: dict[str, tuple[list[float], list[float]]],
    *,
    urban_density_fn: Callable[[float, float], float],
    is_water_fn: Callable[[float, float], bool],
    is_exempt_fn: Callable[[float, float], bool],
    natural_z_fn: Callable[[float, float], float] | None = None,
    exempt_circles: list[tuple[float, float, float]],
    dominant_district_fn: Callable[[float, float], tuple[str, float]],
    scan_bounds: tuple[int, int, int, int] = (-4400, 4200, -700, 2600),
    cell_m: int = 48,
    min_density: float = 0.58,
) -> dict[str, Any]:
    """Independent CI auditor using EXACT 2D SAT OBB coverage (`build_exact_city_obb_index`) to
    detect any remaining `48x48 m` urban-core dead zone where an `18x18 m` building footprint
    could sit completely empty (excluding water, hero zones, starport aprons, and named plazas/pads/hubs)."""
    obb_idx, _ = build_exact_city_obb_index(instances, block_part_ids, bounds_lookup)
    for ex, ey, er in exempt_circles:
        obb_idx.add(_make_obb(ex, ey, er, er, 0.0, 0.0, "plaza"))

    x0, x1, y0, y1 = scan_bounds
    empty_cells: list[tuple[int, int, str]] = []
    by_dist: dict[str, int] = {}
    panel1_empty = 0
    for y in range(y0, y1, cell_m):
        for x in range(x0, x1, cell_m):
            fx, fy = float(x), float(y)
            if urban_density_fn(fx, fy) < min_density:
                continue
            if is_water_fn(fx, fy) or is_exempt_fn(fx, fy):
                continue
            if natural_z_fn is not None and natural_z_fn(fx, fy) < 2.2:
                continue
            # True SAT check: is there an unobstructed >= 18x18 m bare urban dead zone centered here?
            if not obb_idx.overlaps_any(_make_obb(fx, fy, 8.0, 8.0, 0.0, 0.0, "building"), pad=1.0):
                dist_id, _ = dominant_district_fn(fx, fy)
                empty_cells.append((x, y, dist_id))
                by_dist[dist_id] = by_dist.get(dist_id, 0) + 1
                if 450 <= x <= 630 and 380 <= y <= 560:
                    panel1_empty += 1
    return {
        "empty_48m_urban_cells": len(empty_cells),
        "panel1_downtown_empty_cells": panel1_empty,
        "by_district": by_dist,
        "samples": [[x, y, d] for x, y, d in empty_cells[:15]],
    }


VIADUCT_TERMINAL_IDS: frozenset[str] = frozenset({
    "urb_highway_onramp_40m",
    "urb_transit_hub_plaza_48m",
    "cdi3_elevated_tram_maglev_transfer_hub_32m",
    "cg1_customs_inspection_arch_28m",
    "mc6_maglev_switch_junction_48m",
})


def _find_dangling_viaduct_ends(
    instances: list[list[Any]],
    block_part_ids: list[str],
) -> list[tuple[str, float, float, float, float, float, float]]:
    """Returns list of (pid, ex, ey, z, out_x, out_y, out_yaw) for every mid-air unconnected
    `urb_highway_viaduct_48m` or `mc6_elevated_maglev_viaduct_64m` end."""
    segs: list[tuple[str, float, float, float, float, float]] = []
    terms: list[tuple[str, float, float, float]] = []
    for row in instances:
        pid = block_part_ids[int(row[0])]
        x, y, z, yw = float(row[2]), float(row[3]), float(row[4]), float(row[5])
        if pid in ("urb_highway_viaduct_48m", "mc6_elevated_maglev_viaduct_64m"):
            hl = 24.0 if "48m" in pid else 32.0
            segs.append((pid, x, y, z, yw, hl))
        elif pid in VIADUCT_TERMINAL_IDS:
            terms.append((pid, x, y, z))

    dangling: list[tuple[str, float, float, float, float, float, float]] = []
    for i, (pid, x, y, z, yw, hl) in enumerate(segs):
        r = math.radians(yw)
        ux, uy = math.cos(r), math.sin(r)
        for sgn in (-1.0, +1.0):
            out_x, out_y = sgn * ux, sgn * uy
            ex, ey = x + out_x * hl, y + out_y * hl
            linked = False
            for j, (_opid, ox, oy, oz, _oyw, ohl) in enumerate(segs):
                if i == j:
                    continue
                if math.hypot(ox - ex, oy - ey) <= ohl + 14.0 and abs(oz - z) <= 9.0:
                    linked = True
                    break
            if not linked:
                deck_z = z + (20.0 if "maglev" in pid else 14.0)
                for tpid, tx, ty, tz in terms:
                    tol = 28.0 if "onramp" in tpid or "plaza_48m" in tpid else 26.0
                    if math.hypot(tx - ex, ty - ey) <= tol and (abs(tz - z) <= 18.0 or abs(tz - deck_z) <= 18.0):
                        linked = True
                        break
            if not linked:
                out_yaw = math.degrees(math.atan2(out_y, out_x)) % 360.0
                dangling.append((pid, ex, ey, z, out_x, out_y, out_yaw))
    return dangling


def repair_and_audit_dangling_viaducts(
    arch: Any,
    *,
    dominant_district_fn: Callable[[float, float], tuple[str, float]],
    ring_fn: Callable[[float, float], int],
    terrace_z_fn: Callable[[float, float], float],
) -> dict[str, Any]:
    """Eliminates 100% of elevated highway & maglev viaduct ends hanging in mid-air:
      - If an existing transit hub sits within 15..110 m along the viaduct axis, extends
        viaduct spans smoothly right into the hub;
      - Otherwise attaches a flush descending `urb_highway_onramp_40m` (for highway viaducts,
        bridging Z=+14 m -> ground) OR an aligned `cdi3_elevated_tram_maglev_transfer_hub_32m`
        elevated station terminal (for maglev viaducts)!"""
    pt = arch._block_part_ids
    before = _find_dangling_viaduct_ends(arch.instances, pt)

    hubs: list[tuple[str, float, float, float]] = []
    for row in arch.instances:
        pid = pt[int(row[0])]
        if pid in ("urb_transit_hub_plaza_48m", "cdi3_elevated_tram_maglev_transfer_hub_32m"):
            hubs.append((pid, float(row[2]), float(row[3]), float(row[4])))

    extended = 0
    ramped = 0
    stationed = 0

    for pid, ex, ey, z, out_x, out_y, out_yaw in before:
        # 1. Check if a transit hub sits directly ahead within 110 m -> bridge right into it!
        best_h = None
        best_d = 110.0
        for hpid, hx, hy, hz in hubs:
            dx, dy = hx - ex, hy - ey
            d = math.hypot(dx, dy)
            if 12.0 <= d <= best_d and (dx * out_x + dy * out_y) >= 0.45 * d:
                best_d = d
                best_h = (hpid, hx, hy, hz)
        if best_h is not None:
            _hpid, hx, hy, _hz = best_h
            hl = 24.0 if "48m" in pid else 32.0
            step = 44.0 if "48m" in pid else 58.0
            dx_h, dy_h = hx - ex, hy - ey
            d_h = max(1.0, math.hypot(dx_h, dy_h))
            ux_h, uy_h = dx_h / d_h, dy_h / d_h
            ang = math.degrees(math.atan2(uy_h, ux_h)) % 360.0
            pal = "arden_civic_slate_tower" if "maglev" in pid else "arden_urban_street"
            # Place flush overlapping spans starting RIGHT at (ex, ey, z) (`gap = 0.00 m <= 0.15 m`)
            # so every extension joins the exact same continuous rail component with 0 stubs!
            if d_h <= hl + 18.0:
                # Single-span dock directly into the hub (near end overlaps bridge, far end sits inside hub!)
                dist_c = max(2.0, min(hl - 2.0, d_h - hl + 10.0))
                mx = ex + ux_h * dist_c
                my = ey + uy_h * dist_c
                dist_id, _ = dominant_district_fn(mx, my)
                arch.place(pid, mx, my, z, yaw=ang, palette=pal, ring=ring_fn(mx, my), district=dist_id)
            else:
                n_spans = max(2, int(math.ceil(max(1.0, d_h - 14.0) / step)))
                for k in range(n_spans):
                    dist_c = min((hl - 2.0) + k * step, d_h - hl + 10.0)
                    mx = ex + ux_h * dist_c
                    my = ey + uy_h * dist_c
                    dist_id, _ = dominant_district_fn(mx, my)
                    arch.place(pid, mx, my, z, yaw=ang, palette=pal, ring=ring_fn(mx, my), district=dist_id)
            extended += 1
            continue

        # 2. Otherwise cap cleanly: descending 40 m onramp for highway viaducts, elevated station for maglev!
        dist_id, _ = dominant_district_fn(ex, ey)
        if pid == "urb_highway_viaduct_48m" and "urb_highway_onramp_40m" in arch.cat.parts:
            rx = ex + out_x * 19.0
            ry = ey + out_y * 19.0
            arch.place(
                "urb_highway_onramp_40m", rx, ry, z,
                yaw=out_yaw, palette="arden_urban_street",
                ring=ring_fn(rx, ry), district=dist_id,
            )
            ramped += 1
        else:
            sx = ex + out_x * 14.0
            sy = ey + out_y * 14.0
            sz = max(terrace_z_fn(sx, sy), z - 4.0)
            arch.place(
                "cdi3_elevated_tram_maglev_transfer_hub_32m", sx, sy, sz,
                yaw=out_yaw, palette="arden_civic_slate_tower",
                ring=ring_fn(sx, sy), district=dist_id,
                is_building=True, building_weight=2, band="band2_inner",
            )
            stationed += 1

    after = _find_dangling_viaduct_ends(arch.instances, pt)
    return {
        "before_dangling_viaduct_ends": len(before),
        "extended_into_hubs": extended,
        "attached_onramps": ramped,
        "attached_terminal_hubs": stationed,
        "after_dangling_viaduct_ends": len(after),
        "samples": [[p, round(x, 1), round(y, 1), round(z, 1)] for p, x, y, z, _, _, _ in after[:10]],
        "passed": len(after) == 0,
    }


def audit_dangling_viaducts_standalone(
    instances: list[list[Any]],
    block_part_ids: list[str],
) -> dict[str, Any]:
    """Independent CI auditor asserting ZERO mid-air unconnected viaduct endpoints city-wide."""
    rem = _find_dangling_viaduct_ends(instances, block_part_ids)
    return {
        "dangling_viaduct_ends": len(rem),
        "samples": [[p, round(x, 1), round(y, 1), round(z, 1)] for p, x, y, z, _, _, _ in rem[:10]],
        "passed": len(rem) == 0,
    }


def audit_dangling_streets_standalone(
    instances: list[list[Any]],
    block_part_ids: list[str],
) -> dict[str, Any]:
    """Independent CI auditor asserting ZERO raw dangling `urb_side_street_24m` ends city-wide."""
    ROAD_LINK_IDS = {
        "urb_side_street_24m",
        "urb_side_street_cross_12m",
        "urb_side_street_t_12m",
        "urb_side_street_corner_12m",
        "urb_side_street_straight_12m",
        "urb_side_street_cap_12m",
        "urb_boulevard_4lane_32m",
        "urb_intersection_plaza_32m",
        "gw_paved_road_straight_16m",
        "gw_paved_road_intersection_16m",
    }
    rgrid: dict[tuple[int, int], list[tuple[float, float, float, str]]] = {}
    streets: list[tuple[float, float, float, float]] = []
    for row in instances:
        pid = block_part_ids[int(row[0])]
        if pid not in ROAD_LINK_IDS:
            continue
        x, y, z, yw = float(row[2]), float(row[3]), float(row[4]), float(row[5])
        rgrid.setdefault((int(math.floor(x / 32.0)), int(math.floor(y / 32.0))), []).append((x, y, z, pid))
        if pid == "urb_side_street_24m":
            streets.append((x, y, z, yw))

    dangling = []
    for x, y, z, yw in streets:
        rad = math.radians(yw)
        ux, uy = math.cos(rad), math.sin(rad)
        for sign in (-1.0, +1.0):
            ex, ey = x + sign * ux * 12.0, y + sign * uy * 12.0
            gx, gy = int(math.floor(ex / 32.0)), int(math.floor(ey / 32.0))
            linked = False
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    for ox, oy, oz, pid in rgrid.get((gx + dx, gy + dy), ()):
                        if abs(ox - x) < 0.4 and abs(oy - y) < 0.4:
                            continue
                        if abs(oz - z) > 5.0:
                            continue
                        tol = 13.5 if pid == "urb_side_street_24m" else (19.0 if pid in ("urb_boulevard_4lane_32m", "urb_intersection_plaza_32m") else 8.5)
                        if math.hypot(ox - ex, oy - ey) <= tol:
                            linked = True
                            break
                    if linked:
                        break
                if linked:
                    break
            if not linked:
                dangling.append([round(ex, 1), round(ey, 1), round(z, 1)])
    return {
        "total_side_street_segments": len(streets),
        "dangling_ends": len(dangling),
        "samples": dangling[:10],
        "passed": len(dangling) == 0,
    }
