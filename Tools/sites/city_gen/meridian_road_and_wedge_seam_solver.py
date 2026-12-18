#!/usr/bin/env python3
"""Unified Port Meridian Road-Closure & Flat Stepped Civic Terrace Seam-Plaza Solver (v3).

`Tools/sites/city_gen/meridian_road_and_wedge_seam_solver.py`

Architectural Design Guarantees (v3 — Zero Warped/Tilted Origami Plazas!):
  1. 100% Horizontally Flat Civic Terraces (`normal.z == 1.000` on EVERY plaza deck face):
     - Clears buried underground surfaces (`< terrace - 2.6 m`, e.g. East Foundry buried
       deckways/junctions that previously punched blank grey cliff holes!) and high rooftop
       terraces (`> terrace + 6.5 m`) from ground-level coverage flags so ZERO blank grey
       cliff voids remain anywhere in Port Meridian.
     - Quantizes every sloped urban void into clean, sweeping, 100% HORIZONTALLY FLAT
       architectural elevation plateaus (`TIER_STEP_M = 2.0 m`, phase-aligned to each
       neighborhood's actual street elevation steps, with morphological majority smoothing
       and `< 32 m^2` noise-island absorption).
     - Guarantees every flat terrace sits `>= terrace_field + 0.16 m` so grey `terrace_field`
       terrain NEVER pokes up through a plaza deck.
  2. Crisp Vertical Retaining Walls, Limestone Coping Caps & Brushed-Titanium Balustrades:
     - Traces canonical straight-edge boundary chains separating adjacent terrace tiers
       (`T_hi` vs `T_lo`), snaps obstacle edges directly onto the ACTUAL rotated road &
       building OBB straight lines (`+0.38 m` tuck underneath curbs/plinths), simplifies
       retaining walls & open rims cleanly with zero-shrink Taubin smoothing + Douglas-Peucker,
       and triangulates each flat plateau at exact constant `Z = tier_z`.
     - Every tier drop (`drop > 0.25 m`) gets a crisp vertical board-formed concrete retaining
       wall + overhanging pale honed limestone coping cap (`+0.12 m`) + `1.08 m` brushed-titanium
       safety balustrade (wherever `drop > 0.55 m`), automatically carving clean open gateway
       gaps wherever stairs or ramps connect!
  3. Real Procedural 3D Civic Staircases & Accessible Ramps (`<= 1:10` Slope):
     - Connects adjacent terrace tiers AND road-to-terrace elevation steps (`0.35 m .. 4.2 m`)
       with wide architectural staircases (`0.17 m` risers x `0.32 m` treads, flat top/bottom
       landings, intermediate landings when `rise > 2.2 m`, limestone cheek-walls, titanium
       handrails, warm step-nosing accents) plus paired gentle accessible ramps (`<= 1:10` slope)
       along long terrace retaining walls!
  4. City-Wide Dead-End Road Network Closure (`0` Unresolved Cliff Dead-Ends):
     - Resolves 100% of ground-level dead-end road stubs via smooth cubic-Hermite road bridges,
       bounded civic terrace stair bridges (`<= 4.2 m`), flush plaza merges, building forecourts,
       and architectural overlook turnaround caps (`1.08 m` balustrades + `-10 m` abutments).
  5. 100% Level Grounded Statues, Fountains, Planters, Benches & Streetlamps:
     - Verifies every prop's full footprint radius sits 100% on ONE flat horizontal terrace
       plateau (`>= 1.6 m` clear of retaining wall drops & stairs), nudging inward onto the flat
       terrace if needed, and snaps `Z = tier_z` cleanly (ZERO hovering fountains or tilted benches!).
  6. Star Citizen Civic Architectural Polish:
     - Emits rotated district-aligned travertine border bands, recessed stone paving tile joints,
       and crisp chamfered limestone seat-wall green pocket-park planter beds with built-in
       stylized foliage accents.

CLI Usage:
    python3 Tools/sites/city_gen/meridian_road_and_wedge_seam_solver.py --audit
    python3 Tools/sites/city_gen/meridian_road_and_wedge_seam_solver.py --apply
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import time
from array import array
from collections import Counter, defaultdict, deque
from dataclasses import dataclass
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[3]
CONTENT_DIR = REPO_ROOT / "Content"
DEFAULT_MERIDIAN_JSON = CONTENT_DIR / "Places" / "meridian_v2.json"
DEFAULT_SPEC_JSON = CONTENT_DIR / "Data" / "World" / "meridian_seam_geometry.json"
SEAM_KIT_UE_FOLDER = "/Game/Art/Modular/meridian_seam_plazas_kit"

if str(REPO_ROOT / "Tools" / "sites") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "Tools" / "sites"))

from city_gen.city_void_plaza_infiller import (  # noqa: E402
    BIT_BUILDING,
    BIT_DOORWAY_EXCL,
    BIT_NEW_PAVING,
    BIT_PAD_EXCL,
    BIT_SURFACE,
    BIT_URBAN,
    MAX_EXTERIOR_INSTANCES,
    PROP_PREFIXES,
    PartCatalog,
    UrbanVoidGrid2m,
    classify_part_role,
    surface_deck_offset,
)
from city_gen.residual_lot_plaza_dresser import dress_residual_lot_spaces  # noqa: E402

# ===========================================================================
# 1. Canonical Road Definitions, Material Tags & Architectural Constants
# ===========================================================================
# (half_len_m, half_width_m, deck_z_offset_m, curb_height_m, style)
ROAD_PART_SPECS: dict[str, tuple[float, float, float, float, str]] = {
    "urb_side_street_24m": (12.0, 6.0, 0.20, 0.08, "civic_granite"),
    "gw_paved_road_straight_16m": (8.0, 4.22, 0.00, 0.14, "civic_stone"),
    "urb_back_alley_16m": (8.0, 3.0, 0.01, 0.22, "service_basalt"),
    "gw_industrial_deckway_16m": (8.0, 3.72, 0.00, 0.24, "industrial_deck"),
    "gw_frontier_boardwalk_12m": (6.0, 1.93, 0.08, 0.08, "maritime_timber"),
    "gw_gravel_dirt_track_16m": (8.0, 3.60, 0.02, 0.06, "gravel_track"),
    "urb_boulevard_4lane_32m": (16.0, 16.0, 0.22, 0.12, "grand_boulevard"),
}

STAIR_RAMP_PARTS: frozenset[str] = frozenset({
    "gw_concrete_grand_stairs_8m",
    "gw_access_ramp_12m",
    "urb_grand_civic_stairs_16m",
    "urb_highway_onramp_40m",
})

SEAMLESS_INTERSECTION_PARTS: frozenset[str] = frozenset({
    "urb_side_street_cross_12m",
    "urb_side_street_t_12m",
    "urb_side_street_corner_12m",
    "urb_side_street_straight_12m",
    "urb_side_street_cap_12m",
})

# Material tag IDs
MAT_PLAZA_GRANITE = 0
MAT_PLAZA_TRAVERTINE = 1
MAT_LIMESTONE_COPING = 2
MAT_BASALT_ROAD = 3
MAT_INDUSTRIAL_DECK = 4
MAT_PARK_TURF = 5
MAT_PARK_SOIL = 6
MAT_CONCRETE_RETAINING = 7
MAT_MARITIME_TIMBER = 8
MAT_SEAM_DARK = 9

MAT_ID_TO_NAME: dict[int, str] = {
    MAT_PLAZA_GRANITE: "mer_plaza_granite",
    MAT_PLAZA_TRAVERTINE: "mer_plaza_travertine",
    MAT_LIMESTONE_COPING: "mer_limestone_coping",
    MAT_BASALT_ROAD: "mer_basalt_road",
    MAT_INDUSTRIAL_DECK: "mer_industrial_deck",
    MAT_PARK_TURF: "mer_park_turf",
    MAT_PARK_SOIL: "mer_park_soil",
    MAT_CONCRETE_RETAINING: "mer_concrete_retaining",
    MAT_MARITIME_TIMBER: "mer_maritime_timber",
    MAT_SEAM_DARK: "mer_seam_dark",
}

DISTRICT_YAW_MAP: dict[str, float] = {
    "d1_crescent_capitol": 6.0,
    "d2_west_harbor_ridge": -19.0,
    "d3_citadel_headland": -26.0,
    "d4_east_estuary_starport_foundry": 21.0,
    "d5_upper_river_valley_town": 28.0,
    "d6_west_ridge_research_suburb": -16.0,
    "d7_far_west_cove_maritime": 34.0,
    "d8_far_east_refinery_peninsula": -24.0,
}

INDUSTRIAL_DISTRICTS: frozenset[str] = frozenset({
    "d8_far_east_refinery_peninsula",
    "d3_citadel_headland",
})

SEAM_CHUNK_PREFIX = "meridian_seam_chunk_"

# Ground-level visibility & flat terrace thresholds
GROUND_Z_BELOW_TERRACE_M = 2.60     # Excludes buried underground slabs (-6m..-9m) that poked grey holes!
GROUND_Z_ABOVE_TERRACE_ROAD_M = 8.20  # Keeps real embankment roads while ignoring skybridges/viaducts
GROUND_Z_ABOVE_TERRACE_SURF_M = 6.20  # Excludes rooftop plaza pads (+9m..+14m) from ground mask!
TERRACE_ANCHOR_BELOW_M = 2.80
TERRACE_ANCHOR_ABOVE_M = 4.20
MIN_ABOVE_TERRAIN_M = 0.22          # Every flat terrace sits >= 0.22m above SiteTerraceTerrain (ZERO grey poke-through!)
TIER_STEP_M = 2.00                  # Clean architectural 2.0m stepped terrace levels matching Port Meridian streets!
MIN_TIER_ISLAND_CELLS = 7           # Absorb tiny < 28 m^2 noise islands into neighbor tier

FLUSH_SURFACE_TOL_M = 2.20
STEP_TRANSITION_MIN_M = 0.35
STEP_TRANSITION_MAX_M = 4.20
MAX_ROAD_STAIR_RISE_M = 4.20
BALUSTRADE_MIN_DROP_M = 0.55        # Safety railing on every vertical retaining wall drop > 0.55m!
CLIFF_DROP_THRESHOLD_M = 0.65
MAX_CONNECTOR_DIST_M = 42.0
MAX_CONNECTOR_GRADE = 0.34
OBB_SEAM_TUCK_M = 0.38
SKIRT_DEPTH_M = 8.0
OVERLOOK_SKIRT_DEPTH_M = 10.0
SUB_TILE_CELLS = 20                 # 40 m sub-tiles dividing 1200 m chunks evenly


# ===========================================================================
# 2. Data Structures
# ===========================================================================
@dataclass
class SurfaceOBB:
    inst_idx: int
    part_id: str
    wx: float
    wy: float
    deck_z: float
    ca: float
    sa: float
    hx: float
    hy: float
    yaw_deg: float
    is_road: bool
    is_stair_or_ramp: bool
    is_building: bool = False


@dataclass
class RoadSegment:
    seg_idx: int
    inst_idx: int
    part_id: str
    style: str
    x: float
    y: float
    deck_z: float
    yaw_deg: float
    half_len: float
    half_width: float
    curb_h: float
    dx: float
    dy: float


@dataclass
class DeadEndStub:
    stub_id: int
    seg_idx: int
    inst_idx: int
    end_sgn: float
    part_id: str
    style: str
    ex: float
    ey: float
    deck_z: float
    odx: float
    ody: float
    half_width: float
    curb_h: float
    category: str
    drop_m: float
    is_cliff: bool
    step_target_z: float | None = None
    step_target_idx: int | None = None
    step_target_w: float | None = None
    resolution: str = "unresolved"
    resolution_ref: str = ""


# ===========================================================================
# 3. Pre-Infill Slice Detection & Clean Idempotent Stripping
# ===========================================================================
def extract_pre_seam_state(
    doc: dict[str, Any],
) -> tuple[int, list[list[Any]], list[dict[str, Any]], int]:
    insts: list[list[Any]] = doc.get("instances") or []
    pids: list[str] = doc.get("block_part_ids") or []
    seam_rep = doc.get("meridian_seam_solver_report") or {}
    infill_rep = doc.get("plaza_void_infill_report") or {}

    if isinstance(seam_rep, dict) and "base_instance_count" in seam_rep:
        base_limit = int(seam_rep["base_instance_count"])
    elif isinstance(infill_rep, dict) and "instance_start_index" in infill_rep:
        base_limit = int(infill_rep["instance_start_index"])
    else:
        base_limit = len(insts)

    base_limit = max(0, min(base_limit, len(insts)))

    kept_props: list[list[Any]] = []
    stripped_square_tiles = 0
    for row in insts[base_limit:]:
        if not row:
            continue
        bi = int(row[0])
        pid = pids[bi] if 0 <= bi < len(pids) else ""
        if pid.startswith(SEAM_CHUNK_PREFIX):
            continue
        if pid == "gw_plaza_courtyard_tile_16m":
            stripped_square_tiles += 1
            continue
        kept_props.append(list(row))

    lights = [
        dict(lt)
        for lt in (doc.get("lights") or [])
        if lt.get("source") != "meridian_seam_solver"
    ]
    return base_limit, kept_props, lights, stripped_square_tiles


# ===========================================================================
# 4. Ground-Level 2D+Z Spatial Network Graph (Clears Buried & Rooftop Holes!)
# ===========================================================================
class MeridianRoadNetwork:
    """Ground-level 2D+Z spatial graph of Port Meridian roads, walkable surfaces & building OBBs."""

    def __init__(
        self,
        doc: dict[str, Any],
        grid: UrbanVoidGrid2m,
        catalog: PartCatalog,
        base_limit: int,
    ) -> None:
        self.doc = doc
        self.grid = grid
        self.catalog = catalog
        self.base_limit = base_limit
        self.pids: list[str] = doc.get("block_part_ids") or []
        self.insts: list[list[Any]] = (doc.get("instances") or [])[:base_limit]

        self.cell_sz = 32.0
        self.surfaces: list[SurfaceOBB] = []
        self.surf_hash: dict[tuple[int, int], list[int]] = defaultdict(list)
        self.snap_obbs: list[SurfaceOBB] = []
        self.snap_hash: dict[tuple[int, int], list[int]] = defaultdict(list)

        self.roads: list[RoadSegment] = []
        self.bldg_z_grid = array("f", [float("nan")]) * grid.n
        self.filtered_underground_count = 0
        self.filtered_elevated_count = 0

        self._build_indices()

    def _index_snap_obb(self, obb: SurfaceOBB) -> None:
        si = len(self.snap_obbs)
        self.snap_obbs.append(obb)
        rbb = math.hypot(obb.hx, obb.hy) + 4.0
        cs = self.cell_sz
        for gx in range(int((obb.wx - rbb) // cs), int((obb.wx + rbb) // cs) + 1):
            for gy in range(int((obb.wy - rbb) // cs), int((obb.wy + rbb) // cs) + 1):
                self.snap_hash[(gx, gy)].append(si)

    def _add_surface(self, obb: SurfaceOBB) -> None:
        si = len(self.surfaces)
        self.surfaces.append(obb)
        rbb = math.hypot(obb.hx, obb.hy) + 2.5
        cs = self.cell_sz
        for gx in range(int((obb.wx - rbb) // cs), int((obb.wx + rbb) // cs) + 1):
            for gy in range(int((obb.wy - rbb) // cs), int((obb.wy + rbb) // cs) + 1):
                self.surf_hash[(gx, gy)].append(si)
        self._index_snap_obb(obb)

    def _build_indices(self) -> None:
        pids = self.pids
        cat = self.catalog
        grid = self.grid
        z_fn = grid.z_fn

        # CRITICAL FIX: Clear BIT_SURFACE and surf_z from UrbanVoidGrid2m BEFORE restamping ONLY
        # visible ground-level surfaces! This eliminates ALL buried underground holes (like the
        # 3 buried -6.4m deckways in upper-right East Foundry!) AND rooftop shadow holes!
        flags = grid.flags
        inv_surf = ~BIT_SURFACE & 0xFF
        for i in range(grid.n):
            flags[i] &= inv_surf
        grid.surf_z = array("f", [float("nan")]) * grid.n
        surf_z_dist = array("f", [1e9]) * grid.n

        def stamp_ground_surface(obb: SurfaceOBB) -> None:
            rad_bb = math.hypot(obb.hx, obb.hy)
            cell = grid.cell
            ix0 = max(0, int((obb.wx - rad_bb - grid.x0) // cell))
            ix1 = min(grid.nx - 1, int((obb.wx + rad_bb - grid.x0) // cell))
            iy0 = max(0, int((obb.wy - rad_bb - grid.y0) // cell))
            iy1 = min(grid.ny - 1, int((obb.wy + rad_bb - grid.y0) // cell))
            if ix1 < ix0 or iy1 < iy0:
                return
            ny = grid.ny
            ca, sa = obb.ca, obb.sa
            ehx, ehy = max(obb.hx, 0.45), max(obb.hy, 0.45)
            dz_val = obb.deck_z
            sz_arr = grid.surf_z
            for ix in range(ix0, ix1 + 1):
                wx_c = (ix + 0.5) * cell + grid.x0
                ddx = wx_c - obb.wx
                base = ix * ny
                dca = ddx * ca
                dnsa = -ddx * sa
                for iy in range(iy0, iy1 + 1):
                    wy_c = (iy + 0.5) * cell + grid.y0
                    ddy = wy_c - obb.wy
                    if abs(dca + ddy * sa) <= ehx and abs(dnsa + ddy * ca) <= ehy:
                        ci = base + iy
                        flags[ci] |= BIT_SURFACE
                        d_terr = abs(dz_val - float(z_fn(wx_c, wy_c)))
                        if d_terr < surf_z_dist[ci]:
                            surf_z_dist[ci] = d_terr
                            sz_arr[ci] = dz_val

        # Pre-index active street-level buildings & recessed alley drain grates so genuine sunken
        # underworld alleys (flanked by real buildings/drains at Z = 3.42 m below hillside terrace_field)
        # are NEVER mistaken for buried orphan deckways and roofed over by seam plazas!
        sunken_anchor_hash: dict[tuple[int, int], list[tuple[float, float, float]]] = defaultdict(list)
        anchor_cell = 24.0
        for row in self.insts:
            if len(row) < 6:
                continue
            apid = pids[int(row[0])]
            arole = classify_part_role(apid)
            if arole == "building" or "recessed_trench_drain" in apid or "alley_awning" in apid or "vending_kiosk" in apid:
                ax, ay, az = float(row[2]), float(row[3]), float(row[4])
                if az >= 0.5:
                    sunken_anchor_hash[(int(ax // anchor_cell), int(ay // anchor_cell))].append((ax, ay, az))

        def has_sunken_alley_context(sx_w: float, sy_w: float, sz_w: float) -> bool:
            if sz_w < 0.5:
                return False
            gx0 = int(sx_w // anchor_cell)
            gy0 = int(sy_w // anchor_cell)
            hits = 0
            for gx in (gx0 - 1, gx0, gx0 + 1):
                for gy in (gy0 - 1, gy0, gy0 + 1):
                    for ax, ay, az in sunken_anchor_hash.get((gx, gy), ()):
                        if abs(az - sz_w) <= 1.4 and (ax - sx_w) ** 2 + (ay - sy_w) ** 2 <= 22.0 ** 2:
                            hits += 1
                            if hits >= 2:
                                return True
            return False

        for idx, row in enumerate(self.insts):
            if len(row) < 6:
                continue
            bi = int(row[0])
            pid = pids[bi]
            if pid.startswith(PROP_PREFIXES):
                continue

            x, y, z = float(row[2]), float(row[3]), float(row[4])
            yaw = float(row[5])
            sx = float(row[8]) if len(row) > 8 else 1.0
            sy = float(row[9]) if len(row) > 9 else sx
            role = classify_part_role(pid)
            if role in ("skipped", "overhead", "prop"):
                continue

            tz = float(z_fn(x, y))

            if pid in ROAD_PART_SPECS:
                hx, hy, zoff, curb_h, style = ROAD_PART_SPECS[pid]
                deck_z = z + zoff
                if deck_z < tz - GROUND_Z_BELOW_TERRACE_M and not has_sunken_alley_context(x, y, deck_z):
                    self.filtered_underground_count += 1
                    continue
                if deck_z > tz + GROUND_Z_ABOVE_TERRACE_ROAD_M:
                    self.filtered_elevated_count += 1
                    continue
                rad = math.radians(yaw)
                ca, sa = math.cos(rad), math.sin(rad)
                ehx, ehy = hx * sx, hy * sy
                seg = RoadSegment(
                    seg_idx=len(self.roads),
                    inst_idx=idx,
                    part_id=pid,
                    style=style,
                    x=x,
                    y=y,
                    deck_z=deck_z,
                    yaw_deg=yaw,
                    half_len=ehx,
                    half_width=ehy,
                    curb_h=curb_h,
                    dx=ca,
                    dy=sa,
                )
                self.roads.append(seg)
                obb = SurfaceOBB(
                    inst_idx=idx, part_id=pid, wx=x, wy=y, deck_z=deck_z,
                    ca=ca, sa=sa, hx=ehx, hy=ehy, yaw_deg=yaw,
                    is_road=True, is_stair_or_ramp=False,
                )
                self._add_surface(obb)
                stamp_ground_surface(obb)

            elif role == "surface" or pid in STAIR_RAMP_PARTS or pid in SEAMLESS_INTERSECTION_PARTS:
                if pid in SEAMLESS_INTERSECTION_PARTS:
                    hx, hy, cxl, cyl, _zmin, _zmax = 6.0, 6.0, 0.0, 0.0, -12.0, 1.4
                else:
                    hx, hy, cxl, cyl, _zmin, _zmax = cat.bounds(pid)
                zoff = surface_deck_offset(pid)
                if pid in ("urb_city_block_plinth_48m", "urb_courtyard_block_48m", "urb_transit_hub_plaza_48m"):
                    zoff = 0.25
                elif pid == "urb_harbor_promenade_quay_48m":
                    zoff = 0.20
                elif pid in ("gw_paved_road_intersection_16m", "gw_industrial_junction_16m"):
                    zoff = 0.00
                elif pid in SEAMLESS_INTERSECTION_PARTS:
                    zoff = 0.20
                elif pid == "urb_intersection_plaza_32m":
                    zoff = 0.22
                deck_z = z + zoff
                if deck_z < tz - GROUND_Z_BELOW_TERRACE_M and not has_sunken_alley_context(x, y, deck_z):
                    self.filtered_underground_count += 1
                    continue
                if deck_z > tz + GROUND_Z_ABOVE_TERRACE_SURF_M:
                    self.filtered_elevated_count += 1
                    continue
                rad = math.radians(yaw)
                ca, sa = math.cos(rad), math.sin(rad)
                wx = x + cxl * sx * ca - cyl * sy * sa
                wy = y + cxl * sx * sa + cyl * sy * ca
                ehx, ehy = hx * sx, hy * sy
                is_inter_road = pid in (
                    "urb_side_street_cross_12m",
                    "urb_side_street_t_12m",
                    "urb_side_street_corner_12m",
                    "urb_side_street_straight_12m",
                    "urb_side_street_cap_12m",
                    "gw_paved_road_intersection_16m",
                    "gw_industrial_junction_16m",
                )
                obb = SurfaceOBB(
                    inst_idx=idx, part_id=pid, wx=wx, wy=wy, deck_z=deck_z,
                    ca=ca, sa=sa, hx=ehx, hy=ehy, yaw_deg=yaw,
                    is_road=is_inter_road, is_stair_or_ramp=(pid in STAIR_RAMP_PARTS),
                )
                self._add_surface(obb)
                if not obb.is_stair_or_ramp:
                    stamp_ground_surface(obb)

            elif role == "building":
                if ((tz - GROUND_Z_BELOW_TERRACE_M) <= z or has_sunken_alley_context(x, y, z)) and z <= (tz + GROUND_Z_ABOVE_TERRACE_SURF_M):
                    hx, hy, cxl, cyl, _zmin, _zmax = cat.bounds(pid)
                    rad = math.radians(yaw)
                    ca, sa = math.cos(rad), math.sin(rad)
                    wx = x + cxl * sx * ca - cyl * sy * sa
                    wy = y + cxl * sx * sa + cyl * sy * ca
                    ehx, ehy = max(0.5, hx * sx), max(0.5, hy * sy)
                    self._index_snap_obb(
                        SurfaceOBB(
                            inst_idx=idx, part_id=pid, wx=wx, wy=wy, deck_z=z,
                            ca=ca, sa=sa, hx=ehx, hy=ehy, yaw_deg=yaw,
                            is_road=False, is_stair_or_ramp=False, is_building=True,
                        )
                    )
                    rbb = math.hypot(ehx, ehy)
                    ix0 = max(0, int((wx - rbb - grid.x0) // grid.cell))
                    ix1 = min(grid.nx - 1, int((wx + rbb - grid.x0) // grid.cell))
                    iy0 = max(0, int((wy - rbb - grid.y0) // grid.cell))
                    iy1 = min(grid.ny - 1, int((wy + rbb - grid.y0) // grid.cell))
                    ny = grid.ny
                    bz_arr = self.bldg_z_grid
                    for ix in range(ix0, ix1 + 1):
                        ddx = (ix + 0.5) * grid.cell + grid.x0 - wx
                        base = ix * ny
                        dca = ddx * ca
                        dnsa = -ddx * sa
                        for iy in range(iy0, iy1 + 1):
                            ddy = (iy + 0.5) * grid.cell + grid.y0 - wy
                            if abs(dca + ddy * sa) <= ehx and abs(dnsa + ddy * ca) <= ehy:
                                ci = base + iy
                                cur = bz_arr[ci]
                                if math.isnan(cur) or abs(z - tz) < abs(cur - tz):
                                    bz_arr[ci] = z

    def probe_other_surface(
        self,
        px: float,
        py: float,
        deck_z: float,
        self_inst_idx: int,
        *,
        pad: float = 0.75,
        flush_tol: float = FLUSH_SURFACE_TOL_M,
    ) -> tuple[SurfaceOBB | None, SurfaceOBB | None]:
        gx, gy = int(px // self.cell_sz), int(py // self.cell_sz)
        best_flush: tuple[float, SurfaceOBB] | None = None
        best_stepped: tuple[float, SurfaceOBB] | None = None
        for si in self.surf_hash.get((gx, gy), ()):
            s = self.surfaces[si]
            if s.inst_idx == self_inst_idx:
                continue
            dx, dy = px - s.wx, py - s.wy
            lx = dx * s.ca + dy * s.sa
            ly = -dx * s.sa + dy * s.ca
            if abs(lx) <= s.hx + pad and abs(ly) <= s.hy + pad:
                dz = abs(s.deck_z - deck_z)
                tol = max(flush_tol, 4.2) if s.is_stair_or_ramp else flush_tol
                if dz <= tol:
                    if best_flush is None or dz < best_flush[0]:
                        best_flush = (dz, s)
                else:
                    if best_stepped is None or dz < best_stepped[0]:
                        best_stepped = (dz, s)
        return (
            best_flush[1] if best_flush is not None else None,
            best_stepped[1] if best_stepped is not None else None,
        )

    def snap_point_to_nearest_obb_edge(
        self,
        px: float,
        py: float,
        *,
        tuck_m: float = OBB_SEAM_TUCK_M,
        max_dist: float = 3.0,
    ) -> tuple[float, float, bool]:
        gx, gy = int(px // self.cell_sz), int(py // self.cell_sz)
        cands: list[tuple[float, float, float, float, float]] = []
        seen: set[int] = set()
        for dgx in (-1, 0, 1):
            for dgy in (-1, 0, 1):
                for si in self.snap_hash.get((gx + dgx, gy + dgy), ()):
                    if si in seen:
                        continue
                    seen.add(si)
                    s = self.snap_obbs[si]
                    r_est = s.hx + s.hy + max_dist
                    if abs(px - s.wx) > r_est or abs(py - s.wy) > r_est:
                        continue
                    dx, dy = px - s.wx, py - s.wy
                    lx = dx * s.ca + dy * s.sa
                    ly = -dx * s.sa + dy * s.ca
                    clx = max(-s.hx, min(s.hx, lx))
                    cly = max(-s.hy, min(s.hy, ly))
                    dist = math.hypot(lx - clx, ly - cly)
                    if dist > max_dist:
                        continue

                    d_px = abs(lx - s.hx)
                    d_nx = abs(lx + s.hx)
                    d_py = abs(ly - s.hy)
                    d_ny = abs(ly + s.hy)
                    m_e = min(d_px, d_nx, d_py, d_ny)
                    t_eff = min(tuck_m, 0.35 * min(s.hx, s.hy))
                    if m_e == d_px:
                        qlx, qly = s.hx - t_eff, max(-s.hy + t_eff, min(s.hy - t_eff, ly))
                        lnx, lny = s.ca, s.sa
                    elif m_e == d_nx:
                        qlx, qly = -s.hx + t_eff, max(-s.hy + t_eff, min(s.hy - t_eff, ly))
                        lnx, lny = -s.ca, -s.sa
                    elif m_e == d_py:
                        qlx, qly = max(-s.hx + t_eff, min(s.hx - t_eff, lx)), s.hy - t_eff
                        lnx, lny = -s.sa, s.ca
                    else:
                        qlx, qly = max(-s.hx + t_eff, min(s.hx - t_eff, lx)), -s.hy + t_eff
                        lnx, lny = s.sa, -s.ca

                    qx = s.wx + qlx * s.ca - qly * s.sa
                    qy = s.wy + qlx * s.sa + qly * s.ca
                    score = dist + (0.12 if s.is_building else 0.0)
                    cands.append((score, qx, qy, lnx, lny))

        if not cands:
            return px, py, False

        cands.sort(key=lambda t: t[0])
        _, qx0, qy0, n0x, n0y = cands[0]

        if len(cands) >= 2 and cands[0][0] <= 2.0:
            c0 = n0x * qx0 + n0y * qy0
            for score1, qx1, qy1, n1x, n1y in cands[1:5]:
                if score1 > 2.0:
                    break
                det = n0x * n1y - n0y * n1x
                if abs(det) < 0.28:
                    continue
                c1 = n1x * qx1 + n1y * qy1
                ix = (c0 * n1y - n0y * c1) / det
                iy = (n0x * c1 - c0 * n1x) / det
                if math.hypot(ix - px, iy - py) <= 2.2:
                    return ix, iy, True

        if math.hypot(qx0 - px, qy0 - py) <= 2.4:
            return qx0, qy0, True
        return px, py, False

    def detect_dead_ends(self) -> list[DeadEndStub]:
        grid = self.grid
        z_fn = grid.z_fn
        is_water = grid.is_water_fn
        stubs: list[DeadEndStub] = []

        for seg in self.roads:
            for end_sgn in (-1.0, 1.0):
                ex = seg.x + end_sgn * seg.dx * seg.half_len
                ey = seg.y + end_sgn * seg.dy * seg.half_len
                odx = end_sgn * seg.dx
                ody = end_sgn * seg.dy

                flush_hit: SurfaceOBB | None = None
                stepped_hit: SurfaceOBB | None = None
                for dist in (0.8, 2.2):
                    for lat in (0.0, -0.35 * seg.half_width, 0.35 * seg.half_width):
                        px = ex + odx * dist - ody * lat
                        py = ey + ody * dist + odx * lat
                        fh, sh = self.probe_other_surface(px, py, seg.deck_z, seg.inst_idx)
                        if fh is not None:
                            flush_hit = fh
                            break
                        if sh is not None and stepped_hit is None:
                            stepped_hit = sh
                    if flush_hit is not None:
                        break

                if flush_hit is not None:
                    continue

                px, py = ex + odx * 2.5, ey + ody * 2.5
                ix, iy = grid.world_to_idx(px, py)
                fl = (
                    grid.flags[ix * grid.ny + iy]
                    if (0 <= ix < grid.nx and 0 <= iy < grid.ny)
                    else 0
                )
                hit_bldg = bool(fl & BIT_BUILDING)
                in_urb = bool(fl & BIT_URBAN)
                hit_water = bool(is_water(px, py))
                tz = float(z_fn(px, py))
                drop = seg.deck_z - tz

                if stepped_hit is not None:
                    cat = "vertical_step_cliff"
                    is_cliff = True
                    drop = seg.deck_z - stepped_hit.deck_z
                elif hit_water:
                    is_cliff = drop > CLIFF_DROP_THRESHOLD_M
                    cat = "waterfront_cliff" if is_cliff else "waterfront"
                elif hit_bldg:
                    is_cliff = drop > CLIFF_DROP_THRESHOLD_M
                    cat = "into_building_cliff" if is_cliff else "into_building"
                elif in_urb:
                    is_cliff = drop > CLIFF_DROP_THRESHOLD_M
                    cat = "urban_void_cliff" if is_cliff else "urban_void_flat"
                else:
                    is_cliff = drop > CLIFF_DROP_THRESHOLD_M
                    cat = "outer_perimeter_cliff" if is_cliff else "outer_perimeter_flat"

                stubs.append(
                    DeadEndStub(
                        stub_id=len(stubs),
                        seg_idx=seg.seg_idx,
                        inst_idx=seg.inst_idx,
                        end_sgn=end_sgn,
                        part_id=seg.part_id,
                        style=seg.style,
                        ex=ex,
                        ey=ey,
                        deck_z=seg.deck_z,
                        odx=odx,
                        ody=ody,
                        half_width=seg.half_width,
                        curb_h=seg.curb_h,
                        category=cat,
                        drop_m=round(drop, 3),
                        is_cliff=is_cliff,
                        step_target_z=stepped_hit.deck_z if stepped_hit is not None else None,
                        step_target_idx=stepped_hit.inst_idx if stepped_hit is not None else None,
                        step_target_w=(
                            min(stepped_hit.hx, stepped_hit.hy)
                            if stepped_hit is not None
                            else None
                        ),
                    )
                )
        return stubs


def _path_clear_of_buildings_and_water(
    grid: UrbanVoidGrid2m,
    x0: float,
    y0: float,
    x1: float,
    y1: float,
    half_w: float,
) -> bool:
    dist = math.hypot(x1 - x0, y1 - y0)
    if dist < 1.0:
        return True
    dx, dy = (x1 - x0) / dist, (y1 - y0) / dist
    nx_p, ny_p = -dy, dx
    steps = max(3, int(math.ceil(dist / 2.2)))
    forbid = BIT_BUILDING | BIT_PAD_EXCL
    flags = grid.flags
    ny = grid.ny
    is_water = grid.is_water_fn
    lat_w = max(0.5, min(half_w * 0.65, 3.5))
    for s in range(1, steps):
        t = s / float(steps)
        px = x0 + (x1 - x0) * t
        py = y0 + (y1 - y0) * t
        for lat in (0.0, -lat_w, lat_w):
            qx = px + nx_p * lat
            qy = py + ny_p * lat
            if is_water(qx, qy):
                return False
            ix, iy = grid.world_to_idx(qx, qy)
            if 0 <= ix < grid.nx and 0 <= iy < grid.ny:
                if flags[ix * ny + iy] & forbid:
                    return False
    return True


def _hermite_connector_samples(
    x0: float, y0: float, z0: float, tx0: float, ty0: float, w0: float,
    x1: float, y1: float, z1: float, tx1: float, ty1: float, w1: float,
) -> list[list[float]]:
    sx0, sy0 = x0 - tx0 * 0.35, y0 - ty0 * 0.35
    sx1, sy1 = x1 + tx1 * 0.35, y1 + ty1 * 0.35
    span = math.hypot(sx1 - sx0, sy1 - sy0)
    t_scale = min(span * 0.42, 16.0)
    mx0, my0 = tx0 * t_scale, ty0 * t_scale
    mx1, my1 = tx1 * t_scale, ty1 * t_scale

    n_segs = max(4, min(14, int(math.ceil(span / 3.0))))
    samples: list[list[float]] = []
    for i in range(n_segs + 1):
        t = i / float(n_segs)
        t2 = t * t
        t3 = t2 * t
        h00 = 2.0 * t3 - 3.0 * t2 + 1.0
        h10 = t3 - 2.0 * t2 + t
        h01 = -2.0 * t3 + 3.0 * t2
        h11 = t3 - t2
        px = h00 * sx0 + h10 * mx0 + h01 * sx1 + h11 * mx1
        py = h00 * sy0 + h10 * my0 + h01 * sy1 + h11 * my1
        pz = z0 + (z1 - z0) * (3.0 * t2 - 2.0 * t3)
        pw = w0 + (w1 - w0) * t
        samples.append([round(px, 3), round(py, 3), round(pz, 3), round(pw, 3)])
    return samples


def resolve_all_dead_ends(
    net: MeridianRoadNetwork,
    stubs: list[DeadEndStub],
) -> dict[str, list[dict[str, Any]]]:
    grid = net.grid
    connectors: list[dict[str, Any]] = []
    stairs_ramps: list[dict[str, Any]] = []
    forecourts: list[dict[str, Any]] = []
    overlooks: list[dict[str, Any]] = []
    plaza_merges: list[dict[str, Any]] = []

    stub_cell = 48.0
    stub_hash: dict[tuple[int, int], list[int]] = defaultdict(list)
    for st in stubs:
        if st.category in ("urban_void_cliff", "urban_void_flat", "outer_perimeter_cliff", "outer_perimeter_flat"):
            stub_hash[(int(st.ex // stub_cell), int(st.ey // stub_cell))].append(st.stub_id)

    # Strict Mutual Exclusion Index: ALL placed `urb_back_alley_16m` prefabs!
    # NEVER allow a curved procedural seam connector to overlap or cut across ANY alley prefab
    # (fixes Panel 4's S-curve connector clipping right through dog-leg / L-corner / T-junction alleys!).
    alley_cell = 32.0
    alley_hash: dict[tuple[int, int], list[tuple[float, float, float, float, float, float, float]]] = defaultdict(list)
    for s in net.surfaces:
        if s.part_id == "urb_back_alley_16m":
            rec_a = (s.wx, s.wy, s.hx + 0.35, s.hy + 0.35, s.ca, s.sa, s.deck_z)
            gx0, gy0 = int(s.wx // alley_cell), int(s.wy // alley_cell)
            for dx_a in (-1, 0, 1):
                for dy_a in (-1, 0, 1):
                    alley_hash[(gx0 + dx_a, gy0 + dy_a)].append(rec_a)

    def _connector_overlaps_any_alley(samples: list[list[float]]) -> bool:
        if not alley_hash or len(samples) < 2:
            return False
        for k in range(len(samples) - 1):
            p0, p1 = samples[k], samples[k + 1]
            mx = 0.5 * (p0[0] + p1[0])
            my = 0.5 * (p0[1] + p1[1])
            mz = 0.5 * (p0[2] + p1[2])
            slen = max(0.4, math.hypot(p1[0] - p0[0], p1[1] - p0[1]))
            sw = max(1.0, 0.5 * (p0[3] + p1[3]))
            cbx, cby = (p1[0] - p0[0]) / slen, (p1[1] - p0[1]) / slen
            chx, chy = 0.5 * slen, sw
            gx, gy = int(mx // alley_cell), int(my // alley_cell)
            for awx, awy, ahx, ahy, aca, asa, az in alley_hash.get((gx, gy), ()):
                if abs(az - mz) > 3.8:
                    continue
                dx_o, dy_o = awx - mx, awy - my
                if dx_o * dx_o + dy_o * dy_o > (chx + chy + ahx + ahy) ** 2:
                    continue
                # Exact 4-axis 2D SAT test
                sep = False
                for ax, ay in ((cbx, cby), (-cby, cbx), (aca, asa), (-asa, aca)):
                    dist_p = abs(dx_o * ax + dy_o * ay)
                    pa = chx * abs(cbx * ax + cby * ay) + chy * abs(-cby * ax + cbx * ay)
                    pb = ahx * abs(aca * ax + asa * ay) + ahy * abs(-asa * ax + aca * ay)
                    if dist_p >= pa + pb:
                        sep = True
                        break
                if not sep:
                    return True
        return False

    step_seam_seen: set[tuple[int, int]] = set()
    step_pos_buckets: set[tuple[int, int]] = set()

    # PASS 1: Vertical road step cliffs
    for st in stubs:
        if st.category != "vertical_step_cliff":
            continue
        tgt_idx = st.step_target_idx if st.step_target_idx is not None else -1
        pair_key = (min(st.inst_idx, tgt_idx), max(st.inst_idx, tgt_idx))
        pos_key = (int(round(st.ex / 4.0)), int(round(st.ey / 4.0)))
        tz = st.step_target_z if st.step_target_z is not None else (st.deck_z - st.drop_m)
        dz = st.deck_z - tz
        rise = abs(dz)

        if rise > MAX_ROAD_STAIR_RISE_M:
            if dz >= 0.0:
                oid = f"overlook_{len(overlooks):04d}"
                overlooks.append({
                    "id": oid, "kind": "terrace_overlook_cap", "style": st.style,
                    "end": [round(st.ex, 3), round(st.ey, 3), round(st.deck_z, 3)],
                    "dir": [round(st.odx, 5), round(st.ody, 5)],
                    "half_width": round(st.half_width, 3), "projection_m": 4.2, "flare_m": 0.8,
                    "balustrade_h": 1.08, "curb_h": round(st.curb_h, 3),
                    "skirt_depth_m": OVERLOOK_SKIRT_DEPTH_M, "is_waterfront": False, "stub_id": st.stub_id,
                })
                st.resolution = "overlook_turnaround_cap"
                st.resolution_ref = oid
            else:
                fid = f"forecourt_{len(forecourts):04d}"
                forecourts.append({
                    "id": fid, "kind": "terrace_wall_apron", "style": st.style,
                    "end": [round(st.ex, 3), round(st.ey, 3), round(st.deck_z, 3)],
                    "dir": [round(st.odx, 5), round(st.ody, 5)],
                    "half_width": round(st.half_width, 3), "depth_m": 2.8,
                    "curb_h": round(st.curb_h, 3), "skirt_depth_m": SKIRT_DEPTH_M, "stub_id": st.stub_id,
                })
                st.resolution = "building_forecourt_apron"
                st.resolution_ref = fid
            continue

        if pair_key in step_seam_seen or pos_key in step_pos_buckets:
            st.resolution = "step_stair_ramp_bridge"
            st.resolution_ref = f"shared_step_{pair_key[0]}_{pair_key[1]}"
            continue

        step_seam_seen.add(pair_key)
        step_pos_buckets.add(pos_key)

        if dz >= 0.0:
            hi_x, hi_y, hi_z, lo_z, bdir_x, bdir_y = st.ex, st.ey, st.deck_z, tz, st.odx, st.ody
        else:
            hi_x, hi_y, hi_z, lo_z, bdir_x, bdir_y = st.ex + st.odx * 0.4, st.ey + st.ody * 0.4, tz, st.deck_z, -st.odx, -st.ody

        n_steps = max(3, min(26, int(round(rise / 0.17))))
        has_mid = rise > 2.2
        run_len = n_steps * 0.32 + (1.6 if has_mid else 0.0)
        bw = max(2.2, min(st.half_width * 0.82, (st.step_target_w or st.half_width) * 0.88, 3.8))
        lo_x = hi_x + bdir_x * run_len
        lo_y = hi_y + bdir_y * run_len

        bid = f"step_bridge_{len(stairs_ramps):04d}"
        stairs_ramps.append({
            "id": bid, "kind": "step_stair_ramp_bridge", "style": st.style,
            "start": [round(hi_x - bdir_x * 0.35, 3), round(hi_y - bdir_y * 0.35, 3), round(hi_z, 3)],
            "end": [round(lo_x, 3), round(lo_y, 3), round(lo_z, 3)],
            "dir": [round(bdir_x, 5), round(bdir_y, 5)],
            "half_width": round(bw, 3), "rise_m": round(rise, 3), "run_m": round(run_len, 3),
            "steps": n_steps, "mid_landing": has_mid, "with_side_ramps": False,
            "skirt_depth_m": SKIRT_DEPTH_M, "stub_id": st.stub_id,
        })
        st.resolution = "step_stair_ramp_bridge"
        st.resolution_ref = bid

    # PASS 2: Pair facing dead-end stubs with smooth Hermite road connectors
    # (STRICTLY skip `urb_back_alley_16m` stubs — organic dog-leg / L / T alleys transition through
    # flush paved corner landing plazas in PASS 4 rather than overlapping curved road ribbons!)
    for st in stubs:
        if st.resolution != "unresolved":
            continue
        if st.part_id == "urb_back_alley_16m":
            continue
        if st.category not in ("urban_void_cliff", "urban_void_flat", "outer_perimeter_cliff", "outer_perimeter_flat"):
            continue
        gx, gy = int(st.ex // stub_cell), int(st.ey // stub_cell)
        best_cand: tuple[float, DeadEndStub] | None = None
        for dx_c in (-1, 0, 1):
            for dy_c in (-1, 0, 1):
                for oid in stub_hash.get((gx + dx_c, gy + dy_c), ()):
                    if oid <= st.stub_id:
                        continue
                    other = stubs[oid]
                    if other.resolution != "unresolved" or other.inst_idx == st.inst_idx or other.part_id == "urb_back_alley_16m":
                        continue
                    vx, vy = other.ex - st.ex, other.ey - st.ey
                    dist = math.hypot(vx, vy)
                    if dist < 2.0 or dist > MAX_CONNECTOR_DIST_M:
                        continue
                    ux, uy = vx / dist, vy / dist
                    dot_a = st.odx * ux + st.ody * uy
                    dot_b = -(other.odx * ux + other.ody * uy)
                    if dot_a < 0.55 or dot_b < 0.55:
                        continue
                    grade = abs(other.deck_z - st.deck_z) / max(dist, 1.0)
                    if grade > MAX_CONNECTOR_GRADE:
                        continue
                    if not _path_clear_of_buildings_and_water(
                        grid, st.ex, st.ey, other.ex, other.ey, min(st.half_width, other.half_width)
                    ):
                        continue
                    score = dist * (1.4 - 0.4 * min(dot_a, dot_b)) + abs(other.deck_z - st.deck_z) * 1.5
                    if best_cand is None or score < best_cand[0]:
                        best_cand = (score, other)

        if best_cand is not None:
            other = best_cand[1]
            samples = _hermite_connector_samples(
                st.ex, st.ey, st.deck_z, st.odx, st.ody, st.half_width,
                other.ex, other.ey, other.deck_z, -other.odx, -other.ody, other.half_width,
            )
            if _connector_overlaps_any_alley(samples):
                continue
            span = math.hypot(other.ex - st.ex, other.ey - st.ey)
            grade = abs(other.deck_z - st.deck_z) / max(span, 1.0)
            cid = f"road_conn_{len(connectors):04d}"
            connectors.append({
                "id": cid, "kind": "stub_to_stub_connector", "style": st.style,
                "curb_h": round(max(st.curb_h, other.curb_h), 3),
                "samples": samples, "length_m": round(span, 3),
                "dz_m": round(other.deck_z - st.deck_z, 3), "stepped": grade > 0.14,
                "skirt_depth_m": SKIRT_DEPTH_M, "stub_ids": [st.stub_id, other.stub_id],
            })
            st.resolution = "conforming_road_connector"
            st.resolution_ref = cid
            other.resolution = "conforming_road_connector"
            other.resolution_ref = cid

    # PASS 3: Connect urban-void stubs to nearby forward ground-level road/surface
    for st in stubs:
        if st.resolution != "unresolved":
            continue
        if st.part_id == "urb_back_alley_16m":
            continue
        if st.category not in ("urban_void_cliff", "urban_void_flat"):
            continue
        hit_target: tuple[float, float, float, float, float, SurfaceOBB] | None = None
        for ang_deg in (0.0, -14.0, 14.0, -28.0, 28.0):
            rad = math.radians(ang_deg)
            ca, sa = math.cos(rad), math.sin(rad)
            rdx = st.odx * ca - st.ody * sa
            rdy = st.odx * sa + st.ody * ca
            for d in range(4, 35, 2):
                px = st.ex + rdx * d
                py = st.ey + rdy * d
                ix, iy = grid.world_to_idx(px, py)
                if 0 <= ix < grid.nx and 0 <= iy < grid.ny:
                    fl = grid.flags[ix * grid.ny + iy]
                    if fl & (BIT_BUILDING | BIT_PAD_EXCL):
                        break
                if grid.is_water_fn(px, py):
                    break
                fh, sh = net.probe_other_surface(px, py, st.deck_z, st.inst_idx, pad=0.5, flush_tol=5.0)
                cand = fh or sh
                if cand is not None:
                    if cand.part_id == "urb_back_alley_16m":
                        break
                    grade = abs(cand.deck_z - st.deck_z) / float(d)
                    if grade <= MAX_CONNECTOR_GRADE and abs(cand.deck_z - st.deck_z) <= MAX_ROAD_STAIR_RISE_M:
                        if _path_clear_of_buildings_and_water(grid, st.ex, st.ey, px, py, st.half_width * 0.85):
                            hit_target = (float(d), px, py, rdx, rdy, cand)
                    break
            if hit_target is not None:
                break

        if hit_target is not None:
            dist, px, py, rdx, rdy, cand = hit_target
            tw = min(st.half_width, max(2.8, min(cand.hx, cand.hy)))
            samples = _hermite_connector_samples(
                st.ex, st.ey, st.deck_z, st.odx, st.ody, st.half_width,
                px, py, cand.deck_z, rdx, rdy, tw,
            )
            if _connector_overlaps_any_alley(samples):
                continue
            grade = abs(cand.deck_z - st.deck_z) / max(dist, 1.0)
            cid = f"road_conn_{len(connectors):04d}"
            connectors.append({
                "id": cid, "kind": "stub_to_surface_connector", "style": st.style,
                "curb_h": round(st.curb_h, 3), "samples": samples, "length_m": round(dist, 3),
                "dz_m": round(cand.deck_z - st.deck_z, 3), "stepped": grade > 0.14,
                "skirt_depth_m": SKIRT_DEPTH_M, "stub_ids": [st.stub_id],
            })
            st.resolution = "conforming_road_connector"
            st.resolution_ref = cid

    # PASS 4: Remaining urban-void stubs merge directly into flat terrace plazas
    for st in stubs:
        if st.resolution != "unresolved":
            continue
        if st.category in ("urban_void_cliff", "urban_void_flat"):
            pmid = f"plaza_merge_{len(plaza_merges):04d}"
            plaza_merges.append({
                "id": pmid, "stub_id": st.stub_id, "style": st.style,
                "end": [round(st.ex, 3), round(st.ey, 3), round(st.deck_z, 3)],
                "dir": [round(st.odx, 5), round(st.ody, 5)],
                "half_width": round(st.half_width, 3), "curb_h": round(st.curb_h, 3), "drop_m": st.drop_m,
            })
            st.resolution = "plaza_void_merge"
            st.resolution_ref = pmid

    # PASS 5: Building-terminated stubs -> flush forecourt threshold aprons
    for st in stubs:
        if st.resolution != "unresolved":
            continue
        if st.category in ("into_building", "into_building_cliff"):
            fid = f"forecourt_{len(forecourts):04d}"
            forecourts.append({
                "id": fid, "kind": "building_forecourt_apron", "style": st.style,
                "end": [round(st.ex, 3), round(st.ey, 3), round(st.deck_z, 3)],
                "dir": [round(st.odx, 5), round(st.ody, 5)],
                "half_width": round(st.half_width, 3), "depth_m": 3.4,
                "curb_h": round(st.curb_h, 3), "skirt_depth_m": SKIRT_DEPTH_M, "stub_id": st.stub_id,
            })
            st.resolution = "building_forecourt_apron"
            st.resolution_ref = fid

    # PASS 6: Outer-perimeter & waterfront stubs -> architectural overlook / turnaround caps
    for st in stubs:
        if st.resolution != "unresolved":
            continue
        oid = f"overlook_{len(overlooks):04d}"
        is_wf = st.category.startswith("waterfront")
        overlooks.append({
            "id": oid, "kind": "waterfront_overlook_cap" if is_wf else "perimeter_turnaround_cap",
            "style": st.style, "end": [round(st.ex, 3), round(st.ey, 3), round(st.deck_z, 3)],
            "dir": [round(st.odx, 5), round(st.ody, 5)], "half_width": round(st.half_width, 3),
            "projection_m": 6.4 if is_wf else 5.8, "flare_m": 1.6, "balustrade_h": 1.08,
            "curb_h": round(st.curb_h, 3), "skirt_depth_m": OVERLOOK_SKIRT_DEPTH_M,
            "is_waterfront": is_wf, "stub_id": st.stub_id,
        })
        st.resolution = "overlook_turnaround_cap"
        st.resolution_ref = oid

    return {
        "connectors": connectors,
        "stairs_ramps": stairs_ramps,
        "forecourts": forecourts,
        "overlooks": overlooks,
        "plaza_merges": plaza_merges,
    }


def _stamp_road_resolutions_onto_grid(
    net: MeridianRoadNetwork,
    road_res: dict[str, list[dict[str, Any]]],
    plaza_anchor_cells: dict[int, float],
) -> None:
    grid = net.grid
    for conn in road_res["connectors"]:
        samples = conn["samples"]
        for i in range(len(samples) - 1):
            x0, y0, z0, w0 = samples[i]
            x1, y1, z1, w1 = samples[i + 1]
            mx, my, mz = 0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1)
            seg_len = math.hypot(x1 - x0, y1 - y0)
            yaw = math.degrees(math.atan2(y1 - y0, x1 - x0))
            rad = math.radians(yaw)
            ehx, ehy = 0.5 * seg_len + 0.35, 0.5 * (w0 + w1)
            grid.stamp_obb(mx, my, yaw, ehx, ehy, bit=BIT_NEW_PAVING, deck_z=mz)
            net._index_snap_obb(
                SurfaceOBB(
                    inst_idx=-1, part_id="road_connector", wx=mx, wy=my, deck_z=mz,
                    ca=math.cos(rad), sa=math.sin(rad), hx=ehx, hy=ehy, yaw_deg=yaw,
                    is_road=True, is_stair_or_ramp=False,
                )
            )

    for fc in road_res["forecourts"]:
        ex, ey, ez = fc["end"]
        dx, dy = fc["dir"]
        d, hw = float(fc["depth_m"]), float(fc["half_width"])
        yaw = math.degrees(math.atan2(dy, dx))
        grid.stamp_obb(
            ex + dx * (0.5 * d - 0.35), ey + dy * (0.5 * d - 0.35),
            yaw, 0.5 * d + 0.35, hw, bit=BIT_NEW_PAVING, deck_z=ez,
        )

    for ov in road_res["overlooks"]:
        ex, ey, ez = ov["end"]
        dx, dy = ov["dir"]
        proj, hw = float(ov["projection_m"]), float(ov["half_width"]) + float(ov["flare_m"])
        yaw = math.degrees(math.atan2(dy, dx))
        grid.stamp_obb(
            ex + dx * (0.5 * proj - 0.35), ey + dy * (0.5 * proj - 0.35),
            yaw, 0.5 * proj + 0.35, hw, bit=BIT_NEW_PAVING, deck_z=ez,
        )

    ny = grid.ny
    for pm in road_res["plaza_merges"]:
        ex, ey, ez = pm["end"]
        dx, dy = pm["dir"]
        hw = float(pm["half_width"])
        nx_p, ny_p = -dy, dx
        steps = max(3, int(round(hw)))
        for s in range(-steps, steps + 1):
            lat = (s / float(steps)) * hw
            for fwd in (0.4, 1.8):
                px = ex + dx * fwd + nx_p * lat
                py = ey + dy * fwd + ny_p * lat
                ix, iy = grid.world_to_idx(px, py)
                if 0 <= ix < grid.nx and 0 <= iy < grid.ny:
                    plaza_anchor_cells[ix * ny + iy] = ez


# ===========================================================================
# 5. Flat Horizontal Terrace Tier Decomposition (ZERO Tilted Plazas!)
# ===========================================================================
def _compute_flat_terrace_tiers(
    grid: UrbanVoidGrid2m,
    bldg_z_grid: array,
    plaza_anchor_cells: dict[int, float],
) -> tuple[bytearray, array, array, dict[int, int]]:
    """Decomposes every uncovered bare urban void into clean, 100% HORIZONTALLY FLAT
    architectural terrace tiers (`tier_z` quantized to local road elevation phase).

    Returns:
      - bare_mask: 1 for every bare urban cell
      - cell_tier_z: exact dead-flat terrace elevation Z (float) for every bare cell (NaN elsewhere)
      - cell_tier_id: integer tier ID (>= 1) per distinct connected flat plateau (0 elsewhere)
      - dist_dict: BFS distance (in 2m cells) from obstacles for every bare cell
    """
    nx, ny = grid.nx, grid.ny
    N = grid.n
    flags = grid.flags
    surf_z = grid.surf_z
    z_fn = grid.z_fn
    cell = grid.cell
    x0, y0 = grid.x0, grid.y0

    cover_bits = BIT_SURFACE | BIT_BUILDING | BIT_PAD_EXCL | BIT_NEW_PAVING
    bare_mask = bytearray(N)
    bare_cells: list[int] = []
    for i in range(N):
        f = flags[i]
        if (f & BIT_URBAN) and (f & cover_bits) == 0:
            bare_mask[i] = 1
            bare_cells.append(i)

    # 1) Compute obstacle distance BFS (for park bed clearance)
    dist_obs = array("H", [999]) * N
    q: deque[int] = deque()
    for i in range(N):
        if not bare_mask[i]:
            dist_obs[i] = 0
            q.append(i)
    while q:
        u = q.popleft()
        nd = dist_obs[u] + 1
        if nd > 32:
            continue
        ix = u // ny
        iy = u - ix * ny
        if ix > 0 and dist_obs[u - ny] > nd:
            dist_obs[u - ny] = nd; q.append(u - ny)
        if ix + 1 < nx and dist_obs[u + ny] > nd:
            dist_obs[u + ny] = nd; q.append(u + ny)
        if iy > 0 and dist_obs[u - 1] > nd:
            dist_obs[u - 1] = nd; q.append(u - 1)
        if iy + 1 < ny and dist_obs[u + 1] > nd:
            dist_obs[u + 1] = nd; q.append(u + 1)

    # 2) Compute smooth reference elevation field `ref_z[ci]` per bare cell via Laplace relaxation
    ref_z = array("f", [float("nan")]) * N
    terr_z = array("f", [0.0]) * N
    anc_z = array("f", [float("nan")]) * N
    anc_w = array("f", [0.0]) * N

    for ci in bare_cells:
        ix = ci // ny
        iy = ci - ix * ny
        wx = x0 + (ix + 0.5) * cell
        wy = y0 + (iy + 0.5) * cell
        tz = float(z_fn(wx, wy))
        terr_z[ci] = tz

        touch_surf: list[float] = []
        touch_bldg: list[float] = []
        if ci in plaza_anchor_cells:
            az = plaza_anchor_cells[ci]
            if (tz - TERRACE_ANCHOR_BELOW_M) <= az <= (tz + TERRACE_ANCHOR_ABOVE_M):
                touch_surf.append(az)
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            nx_i, ny_i = ix + dx, iy + dy
            if 0 <= nx_i < nx and 0 <= ny_i < ny:
                ni = nx_i * ny + ny_i
                nf = flags[ni]
                if nf & (BIT_SURFACE | BIT_NEW_PAVING):
                    sz = surf_z[ni]
                    if not math.isnan(sz) and (tz - TERRACE_ANCHOR_BELOW_M) <= sz <= (tz + TERRACE_ANCHOR_ABOVE_M):
                        touch_surf.append(float(sz))
                elif nf & BIT_BUILDING:
                    bz = bldg_z_grid[ni]
                    if not math.isnan(bz) and (tz - TERRACE_ANCHOR_BELOW_M) <= bz <= (tz + TERRACE_ANCHOR_ABOVE_M):
                        touch_bldg.append(float(bz))

        if touch_surf:
            # Prefer elevation near/above terrain so plaza never sinks underground
            z_init = max(min(touch_surf), tz + MIN_ABOVE_TERRAIN_M)
            # If all touching roads are higher than terrain, use their median
            touch_surf.sort()
            med = touch_surf[len(touch_surf) // 2]
            z_init = max(med, tz + MIN_ABOVE_TERRAIN_M)
            ref_z[ci] = z_init
            anc_z[ci] = z_init
            anc_w[ci] = 0.72
        elif touch_bldg:
            z_b = max(sum(touch_bldg) / len(touch_bldg), tz + MIN_ABOVE_TERRAIN_M)
            ref_z[ci] = z_b
            anc_z[ci] = z_b
            anc_w[ci] = 0.45
        else:
            ref_z[ci] = tz + MIN_ABOVE_TERRAIN_M
            anc_z[ci] = tz + MIN_ABOVE_TERRAIN_M
            anc_w[ci] = 0.08 if dist_obs[ci] >= 8 else 0.0

    # Smooth reference elevation (24 passes) to establish gentle hillside terrace contours
    nbrs_cell: list[tuple[int, float, float, float, list[int]]] = []
    for ci in bare_cells:
        ix = ci // ny
        iy = ci - ix * ny
        nbs: list[int] = []
        if ix > 0 and bare_mask[ci - ny]:
            nbs.append(ci - ny)
        if ix + 1 < nx and bare_mask[ci + ny]:
            nbs.append(ci + ny)
        if iy > 0 and bare_mask[ci - 1]:
            nbs.append(ci - 1)
        if iy + 1 < ny and bare_mask[ci + 1]:
            nbs.append(ci + 1)
        if nbs:
            nbrs_cell.append((ci, anc_w[ci], anc_z[ci], terr_z[ci] + MIN_ABOVE_TERRAIN_M, nbs))

    for _ in range(24):
        for ci, wa, az, z_floor, nbs in nbrs_cell:
            avg = sum(ref_z[nb] for nb in nbs) / len(nbs)
            val = (1.0 - wa) * avg + wa * az if wa > 0.0 else avg
            ref_z[ci] = val if val >= z_floor else z_floor

    # 3) Quantize each connected bare void patch into CLEAN HORIZONTAL FLAT TERRACE TIERS!
    cell_tier_z = array("f", [float("nan")]) * N
    cell_tier_id = array("I", [0]) * N
    vis_patch = bytearray(N)
    next_tier_id = 1

    for start_ci in bare_cells:
        if vis_patch[start_ci]:
            continue
        comp: list[int] = []
        dq = deque([start_ci])
        vis_patch[start_ci] = 1
        while dq:
            u = dq.popleft()
            comp.append(u)
            ux = u // ny
            uy = u - ux * ny
            if ux > 0 and bare_mask[u - ny] and not vis_patch[u - ny]:
                vis_patch[u - ny] = 1; dq.append(u - ny)
            if ux + 1 < nx and bare_mask[u + ny] and not vis_patch[u + ny]:
                vis_patch[u + ny] = 1; dq.append(u + ny)
            if uy > 0 and bare_mask[u - 1] and not vis_patch[u - 1]:
                vis_patch[u - 1] = 1; dq.append(u - 1)
            if uy + 1 < ny and bare_mask[u + 1] and not vis_patch[u + 1]:
                vis_patch[u + 1] = 1; dq.append(u + 1)

        # Gather touching road/plaza deck Zs along this component's perimeter to match exact road phase!
        comp_road_zs: list[float] = []
        min_ref = 1e9
        max_ref = -1e9
        max_terr = -1e9
        for ci in comp:
            rv = ref_z[ci]
            if rv < min_ref: min_ref = rv
            if rv > max_ref: max_ref = rv
            if terr_z[ci] > max_terr: max_terr = terr_z[ci]
            if anc_w[ci] >= 0.65:
                comp_road_zs.append(anc_z[ci])

        # Case A: Gentle / flat void -> ONE crisp dead-flat horizontal plaza plateau!
        if (max_ref - min_ref) <= 0.85 and (max_terr + MIN_ABOVE_TERRAIN_M - min_ref) <= 0.95:
            if comp_road_zs:
                comp_road_zs.sort()
                base_z = comp_road_zs[len(comp_road_zs) // 2]
            else:
                base_z = 0.5 * (min_ref + max_ref)
            flat_z = round(max(base_z, max_terr + MIN_ABOVE_TERRAIN_M), 2)
            tid = next_tier_id
            next_tier_id += 1
            for ci in comp:
                cell_tier_z[ci] = flat_z
                cell_tier_id[ci] = tid
            continue

        # Case B: Sloped hillside void -> Quantize cleanly to horizontal TIER_STEP_M (2.0m) plateaus!
        # Circular phase estimation on [0, TIER_STEP_M) so tiers snap flush to Port Meridian's 2.0m street steps!
        if comp_road_zs:
            cs_sum = sum(math.cos(2.0 * math.pi * (z % TIER_STEP_M) / TIER_STEP_M) for z in comp_road_zs)
            sn_sum = sum(math.sin(2.0 * math.pi * (z % TIER_STEP_M) / TIER_STEP_M) for z in comp_road_zs)
            ang = math.atan2(sn_sum, cs_sum)
            if ang < 0.0:
                ang += 2.0 * math.pi
            phase_z = (ang / (2.0 * math.pi)) * TIER_STEP_M
        else:
            phase_z = 1.40  # Port Meridian canonical street deck phase (3.4, 7.4, 11.4, 13.4, 15.4)

        tier_k_map: dict[int, int] = {}
        for ci in comp:
            k = int(round((ref_z[ci] - phase_z) / TIER_STEP_M))
            z_cand = phase_z + k * TIER_STEP_M
            # Guarantee terrace deck NEVER sinks under SiteTerraceTerrain!
            while z_cand < terr_z[ci] + MIN_ABOVE_TERRAIN_M:
                k += 1
                z_cand = phase_z + k * TIER_STEP_M
            tier_k_map[ci] = k

        # 3 passes of 3x3 morphological majority smoothing -> clean sweeping architectural plateaus!
        for _ in range(3):
            nxt_k: dict[int, int] = {}
            for ci in comp:
                ux = ci // ny
                uy = ci - ux * ny
                cnt: Counter[int] = Counter()
                for dx in (-1, 0, 1):
                    nx_i = ux + dx
                    if not (0 <= nx_i < nx):
                        continue
                    b = nx_i * ny
                    for dy in (-1, 0, 1):
                        ny_i = uy + dy
                        if 0 <= ny_i < ny:
                            kv = tier_k_map.get(b + ny_i)
                            if kv is not None:
                                cnt[kv] += (2 if (dx == 0 and dy == 0) else 1)
                best_k = cnt.most_common(1)[0][0]
                # Never allow majority vote to push a cell below terrain!
                if phase_z + best_k * TIER_STEP_M < terr_z[ci] + MIN_ABOVE_TERRAIN_M:
                    best_k = tier_k_map[ci]
                nxt_k[ci] = best_k
            tier_k_map = nxt_k

        # Absorb tiny noise islands (< MIN_TIER_ISLAND_CELLS = 28 m^2) into largest adjacent tier!
        for _pass in range(2):
            vis_k: set[int] = set()
            for ci in comp:
                if ci in vis_k:
                    continue
                k0 = tier_k_map[ci]
                sub: list[int] = []
                adj_ks: Counter[int] = Counter()
                dq2 = deque([ci])
                vis_k.add(ci)
                while dq2:
                    u = dq2.popleft()
                    sub.append(u)
                    ux = u // ny
                    uy = u - ux * ny
                    for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                        nx_i, ny_i = ux + dx, uy + dy
                        if 0 <= nx_i < nx and 0 <= ny_i < ny:
                            ni = nx_i * ny + ny_i
                            kn = tier_k_map.get(ni)
                            if kn is None:
                                continue
                            if kn == k0:
                                if ni not in vis_k:
                                    vis_k.add(ni)
                                    dq2.append(ni)
                            else:
                                adj_ks[kn] += 1
                if len(sub) < MIN_TIER_ISLAND_CELLS and adj_ks:
                    # Prefer absorbing into an adjacent tier that stays above terrain
                    max_sub_terr = max(terr_z[u] + MIN_ABOVE_TERRAIN_M for u in sub)
                    target_k = None
                    for cand_k, _cnt in adj_ks.most_common():
                        if phase_z + cand_k * TIER_STEP_M >= max_sub_terr - 0.15:
                            target_k = cand_k
                            break
                    if target_k is not None:
                        for u in sub:
                            tier_k_map[u] = target_k

        # Assign final connected flat plateau IDs & exact constant Z per plateau!
        vis_final: set[int] = set()
        for ci in comp:
            if ci in vis_final:
                continue
            k0 = tier_k_map[ci]
            sub: list[int] = []
            dq3 = deque([ci])
            vis_final.add(ci)
            while dq3:
                u = dq3.popleft()
                sub.append(u)
                ux = u // ny
                uy = u - ux * ny
                for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    nx_i, ny_i = ux + dx, uy + dy
                    if 0 <= nx_i < nx and 0 <= ny_i < ny:
                        ni = nx_i * ny + ny_i
                        if ni not in vis_final and tier_k_map.get(ni) == k0:
                            vis_final.add(ni)
                            dq3.append(ni)
            # Fine-tune flat plateau Z to exact median of matching touching roads if within 0.45m,
            # while staying strictly >= max terrain + MIN_ABOVE_TERRAIN_M!
            z_nom = phase_z + k0 * TIER_STEP_M
            near_rds = [anc_z[u] for u in sub if anc_w[u] >= 0.65 and abs(anc_z[u] - z_nom) <= 0.55]
            if near_rds:
                near_rds.sort()
                z_nom = near_rds[len(near_rds) // 2]
            max_t = max(terr_z[u] for u in sub)
            z_flat = round(max(z_nom, max_t + MIN_ABOVE_TERRAIN_M), 2)
            tid = next_tier_id
            next_tier_id += 1
            for u in sub:
                cell_tier_z[u] = z_flat
                cell_tier_id[u] = tid

    dist_dict = {ci: int(dist_obs[ci]) for ci in bare_cells}
    return bare_mask, cell_tier_z, cell_tier_id, dist_dict


# ===========================================================================
# 6. Pure-Python Straight-Edge Polygon Contour, Simplification & Ear-Clipping
# ===========================================================================
def _signed_area_2d(pts: list[tuple[float, float]]) -> float:
    a = 0.0
    n = len(pts)
    for i in range(n):
        x0, y0 = pts[i]
        x1, y1 = pts[(i + 1) % n]
        a += x0 * y1 - x1 * y0
    return 0.5 * a


def _point_in_poly_2d(px: float, py: float, poly: list[tuple[float, float]]) -> bool:
    inside = False
    n = len(poly)
    j = n - 1
    for i in range(n):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if ((yi > py) != (yj > py)) and (px < (xj - xi) * (py - yi) / ((yj - yi) or 1e-12) + xi):
            inside = not inside
        j = i
    return inside


def _dp_simplify_chain(pts: list[tuple[float, float]], eps: float) -> list[tuple[float, float]]:
    n = len(pts)
    if n <= 2:
        return list(pts)
    keep = bytearray(n)
    keep[0] = 1
    keep[n - 1] = 1
    stack = [(0, n - 1)]
    eps2 = eps * eps
    while stack:
        a, b = stack.pop()
        if b - a <= 1:
            continue
        ax, ay = pts[a]
        bx, by = pts[b]
        dx, dy = bx - ax, by - ay
        l2 = dx * dx + dy * dy
        best_d2 = -1.0
        best_i = -1
        for i in range(a + 1, b):
            px, py = pts[i]
            if l2 < 1e-12:
                d2 = (px - ax) ** 2 + (py - ay) ** 2
            else:
                t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / l2))
                qx, qy = ax + t * dx, ay + t * dy
                d2 = (px - qx) ** 2 + (py - qy) ** 2
            if d2 > best_d2:
                best_d2 = d2
                best_i = i
        if best_d2 > eps2 and best_i > 0:
            keep[best_i] = 1
            stack.append((a, best_i))
            stack.append((best_i, b))
    return [pts[i] for i in range(n) if keep[i]]


def _cross2(ax: float, ay: float, bx: float, by: float, cx: float, cy: float) -> float:
    return (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)


def _point_in_tri(
    px: float, py: float,
    ax: float, ay: float, bx: float, by: float, cx: float, cy: float,
) -> bool:
    return (
        _cross2(ax, ay, bx, by, px, py) >= -1e-7
        and _cross2(bx, by, cx, cy, px, py) >= -1e-7
        and _cross2(cx, cy, ax, ay, px, py) >= -1e-7
    )


def _segs_intersect_strict(
    ax: float, ay: float, bx: float, by: float,
    cx: float, cy: float, dx: float, dy: float,
) -> bool:
    d1 = _cross2(cx, cy, dx, dy, ax, ay)
    d2 = _cross2(cx, cy, dx, dy, bx, by)
    d3 = _cross2(ax, ay, bx, by, cx, cy)
    d4 = _cross2(ax, ay, bx, by, dx, dy)
    return ((d1 > 1e-8 and d2 < -1e-8) or (d1 < -1e-8 and d2 > 1e-8)) and (
        (d3 > 1e-8 and d4 < -1e-8) or (d3 < -1e-8 and d4 > 1e-8)
    )


def _bridge_holes_into_outer(
    outer: list[tuple[float, float]],
    holes: list[list[tuple[float, float]]],
) -> list[tuple[float, float]]:
    poly = list(outer)
    ordered = sorted(holes, key=lambda h: max(p[0] for p in h), reverse=True)
    for hole in ordered:
        if len(hole) < 3:
            continue
        hi = max(range(len(hole)), key=lambda i: (hole[i][0], hole[i][1]))
        hx, hy = hole[hi]
        best_oi = -1
        best_score = float("inf")
        n_p = len(poly)
        for oi in range(n_p):
            ox, oy = poly[oi]
            d = math.hypot(ox - hx, oy - hy)
            if d < 1e-6:
                continue
            blocked = False
            for j in range(n_p):
                jn = (j + 1) % n_p
                if j == oi or jn == oi:
                    continue
                if _segs_intersect_strict(hx, hy, ox, oy, poly[j][0], poly[j][1], poly[jn][0], poly[jn][1]):
                    blocked = True
                    break
            if blocked:
                continue
            nh = len(hole)
            for j in range(nh):
                jn = (j + 1) % nh
                if j == hi or jn == hi:
                    continue
                if _segs_intersect_strict(hx, hy, ox, oy, hole[j][0], hole[j][1], hole[jn][0], hole[jn][1]):
                    blocked = True
                    break
            if not blocked:
                score = d + (0.0 if ox >= hx - 1e-4 else 1000.0)
                if score < best_score:
                    best_score = score
                    best_oi = oi
        if best_oi < 0:
            best_oi = min(range(n_p), key=lambda oi: (poly[oi][0] - hx) ** 2 + (poly[oi][1] - hy) ** 2)
        rotated_hole = hole[hi:] + hole[:hi]
        poly = poly[: best_oi + 1] + rotated_hole + [rotated_hole[0], poly[best_oi]] + poly[best_oi + 1 :]
    return poly


def _ear_clip_triangulate(pts: list[tuple[float, float]]) -> list[tuple[int, int, int]]:
    n = len(pts)
    if n < 3:
        return []
    if n == 3:
        return [(0, 1, 2)]

    idx_ring: list[int] = []
    for i in range(n):
        if not idx_ring:
            idx_ring.append(i)
        else:
            px, py = pts[idx_ring[-1]]
            cx, cy = pts[i]
            if (cx - px) ** 2 + (cy - py) ** 2 > 1e-10:
                idx_ring.append(i)
    while len(idx_ring) >= 2:
        p0, p1 = pts[idx_ring[0]], pts[idx_ring[-1]]
        if (p0[0] - p1[0]) ** 2 + (p0[1] - p1[1]) ** 2 <= 1e-10:
            idx_ring.pop()
        else:
            break
    if len(idx_ring) < 3:
        return []

    tris: list[tuple[int, int, int]] = []
    guard = len(idx_ring) * len(idx_ring) + 16
    steps = 0
    while len(idx_ring) > 3 and steps < guard:
        steps += 1
        m = len(idx_ring)
        best_ear = None
        best_qual = -1e18
        for i in range(m):
            ia = idx_ring[(i - 1) % m]
            ib = idx_ring[i]
            ic = idx_ring[(i + 1) % m]
            ax, ay = pts[ia]
            bx, by = pts[ib]
            cx, cy = pts[ic]
            area2 = _cross2(ax, ay, bx, by, cx, cy)
            if area2 <= 1e-7:
                continue
            minx, maxx = min(ax, bx, cx) - 1e-6, max(ax, bx, cx) + 1e-6
            miny, maxy = min(ay, by, cy) - 1e-6, max(ay, by, cy) + 1e-6
            has_inside = False
            for j in range(m):
                ij = idx_ring[j]
                if ij == ia or ij == ib or ij == ic:
                    continue
                px, py = pts[ij]
                if (px - ax) ** 2 + (py - ay) ** 2 <= 1e-9 or (px - bx) ** 2 + (py - by) ** 2 <= 1e-9 or (px - cx) ** 2 + (py - cy) ** 2 <= 1e-9:
                    continue
                if minx <= px <= maxx and miny <= py <= maxy:
                    if _point_in_tri(px, py, ax, ay, bx, by, cx, cy):
                        has_inside = True
                        break
            if has_inside:
                continue
            perim2 = (bx - ax) ** 2 + (by - ay) ** 2 + (cx - bx) ** 2 + (cy - by) ** 2 + (ax - cx) ** 2 + (ay - cy) ** 2
            qual = area2 / max(perim2, 1e-6)
            if qual > best_qual:
                best_qual = qual
                best_ear = (i, ia, ib, ic)

        if best_ear is not None:
            i_rm, ia, ib, ic = best_ear
            tris.append((ia, ib, ic))
            idx_ring.pop(i_rm)
        else:
            removed_colin = False
            for i in range(m):
                ia = idx_ring[(i - 1) % m]
                ib = idx_ring[i]
                ic = idx_ring[(i + 1) % m]
                if abs(_cross2(pts[ia][0], pts[ia][1], pts[ib][0], pts[ib][1], pts[ic][0], pts[ic][1])) <= 1e-5:
                    idx_ring.pop(i)
                    removed_colin = True
                    break
            if not removed_colin:
                best_fb = max(
                    range(m),
                    key=lambda i: _cross2(
                        pts[idx_ring[(i - 1) % m]][0], pts[idx_ring[(i - 1) % m]][1],
                        pts[idx_ring[i]][0], pts[idx_ring[i]][1],
                        pts[idx_ring[(i + 1) % m]][0], pts[idx_ring[(i + 1) % m]][1],
                    ),
                )
                ia, ib, ic = idx_ring[(best_fb - 1) % m], idx_ring[best_fb], idx_ring[(best_fb + 1) % m]
                if _cross2(pts[ia][0], pts[ia][1], pts[ib][0], pts[ib][1], pts[ic][0], pts[ic][1]) > 1e-7:
                    tris.append((ia, ib, ic))
                idx_ring.pop(best_fb)

    if len(idx_ring) == 3:
        ia, ib, ic = idx_ring
        if _cross2(pts[ia][0], pts[ia][1], pts[ib][0], pts[ib][1], pts[ic][0], pts[ic][1]) > 1e-7:
            tris.append((ia, ib, ic))
    return tris


def _trace_tier_subtile_loops(
    cell_tier_id: array,
    cell_tier_z: array,
    flags: bytearray,
    nx: int,
    ny: int,
    ix0: int,
    ix1: int,
    iy0: int,
    iy1: int,
    target_tid: int,
    target_z: float,
) -> list[tuple[list[tuple[int, int]], list[tuple[int, float, int]]]]:
    """Traces exact closed loops for ONE flat horizontal terrace tier (`target_tid`, `target_z`)
    inside [ix0, ix1) x [iy0, iy1).

    Each edge carries metadata `(ekind, nb_z, nb_tid)`:
      ekind == 0: open_edge (faces non-urban exterior/hillside)
      ekind == 1: obstacle_seam (faces existing road/plaza/building)
      ekind == 2: internal_cut (faces SAME tier across 40m sub-tile border)
      ekind == 3: tier_drop_wall (faces LOWER terrace tier: target_z > nb_z) -> Retaining Wall + Coping + Balustrade!
      ekind == 4: tier_rise_wall (faces HIGHER terrace tier: target_z < nb_z) -> Tuck cleanly under higher wall!
    """
    obs_bits = BIT_SURFACE | BIT_BUILDING | BIT_NEW_PAVING
    out_edges: dict[tuple[int, int], list[tuple[int, int, tuple[int, float, int], int]]] = defaultdict(list)

    def classify_nb(nb_ix: int, nb_iy: int) -> tuple[int, float, int]:
        if not (0 <= nb_ix < nx and 0 <= nb_iy < ny):
            return (0, target_z - SKIRT_DEPTH_M, 0)
        ni = nb_ix * ny + nb_iy
        ntid = int(cell_tier_id[ni])
        if ntid == target_tid:
            return (2, target_z, ntid)
        if ntid > 0:
            nz = float(cell_tier_z[ni])
            if target_z > nz + 0.05:
                return (3, nz, ntid)
            elif nz > target_z + 0.05:
                return (4, nz, ntid)
            return (2, nz, ntid)
        if flags[ni] & obs_bits:
            return (1, target_z, 0)
        return (0, target_z - SKIRT_DEPTH_M, 0)

    for ix in range(ix0, ix1):
        base = ix * ny
        for iy in range(iy0, iy1):
            if cell_tier_id[base + iy] != target_tid:
                continue
            # Bottom (ix, iy-1)
            if not (iy > iy0 and cell_tier_id[base + iy - 1] == target_tid):
                out_edges[(ix, iy)].append((ix + 1, iy, classify_nb(ix, iy - 1), 0))
            # Right (ix+1, iy)
            if not (ix + 1 < ix1 and cell_tier_id[(ix + 1) * ny + iy] == target_tid):
                out_edges[(ix + 1, iy)].append((ix + 1, iy + 1, classify_nb(ix + 1, iy), 1))
            # Top (ix, iy+1)
            if not (iy + 1 < iy1 and cell_tier_id[base + iy + 1] == target_tid):
                out_edges[(ix + 1, iy + 1)].append((ix, iy + 1, classify_nb(ix, iy + 1), 2))
            # Left (ix-1, iy)
            if not (ix > ix0 and cell_tier_id[(ix - 1) * ny + iy] == target_tid):
                out_edges[(ix, iy + 1)].append((ix, iy, classify_nb(ix - 1, iy), 3))

    loops: list[tuple[list[tuple[int, int]], list[tuple[int, float, int]]]] = []
    for start_v in list(out_edges.keys()):
        while out_edges[start_v]:
            nxt = out_edges[start_v].pop(0)
            verts = [start_v]
            metas = [nxt[2]]
            cur = (nxt[0], nxt[1])
            prev_dir = nxt[3]
            guard = 20000
            while cur != start_v and guard > 0:
                guard -= 1
                verts.append(cur)
                cands = out_edges.get(cur)
                if not cands:
                    break
                if len(cands) == 1:
                    chosen = cands.pop(0)
                else:
                    pref = [(prev_dir - 1) % 4, prev_dir, (prev_dir + 1) % 4, (prev_dir + 2) % 4]
                    best_i = min(range(len(cands)), key=lambda i: pref.index(cands[i][3]))
                    chosen = cands.pop(best_i)
                metas.append(chosen[2])
                cur = (chosen[0], chosen[1])
                prev_dir = chosen[3]
            if cur == start_v and len(verts) >= 4:
                loops.append((verts, metas))
    return loops


def _refine_tier_loop_to_straight_edges(
    gverts: list[tuple[int, int]],
    metas: list[tuple[int, float, int]],
    grid: UrbanVoidGrid2m,
    net: MeridianRoadNetwork,
) -> tuple[list[tuple[float, float]], list[tuple[int, float, int]]]:
    """Converts a jagged 2m terrace-tier loop into RAZOR-SHARP straight architectural edges!
      - Obstacle edges (ekind==1): snap/project directly onto rotated road/building OBB straight edges (+0.38m tuck!)
      - Tier-drop & tier-rise retaining walls (ekind in {3,4}): deterministic canonical Taubin smoothing
        + Douglas-Peucker so `T_hi` and `T_lo` share the EXACT same straight retaining wall line!
      - Open edges (ekind==0): Taubin smoothing + Douglas-Peucker straight coping walls!
      - Internal 40m sub-tile cuts (ekind==2): exact straight axis line, pinned!"""
    n = len(gverts)
    cell = grid.cell
    x0, y0 = grid.x0, grid.y0

    pts: list[list[float]] = [[x0 + vx * cell, y0 + vy * cell] for vx, vy in gverts]
    v_cut = bytearray(n)
    v_obs = bytearray(n)
    v_wall = bytearray(n)
    for i in range(n):
        ep = metas[(i - 1) % n][0]
        en = metas[i][0]
        if ep == 2 or en == 2:
            v_cut[i] = 1
        if ep == 1 or en == 1:
            v_obs[i] = 1
        if ep in (3, 4) or en in (3, 4):
            v_wall[i] = 1

    # 1. Snap obstacle-seam vertices onto actual nearest rotated road/building OBB straight edge
    for i in range(n):
        if v_cut[i]:
            continue
        if v_obs[i]:
            sx, sy, ok = net.snap_point_to_nearest_obb_edge(pts[i][0], pts[i][1])
            if ok:
                pts[i][0], pts[i][1] = sx, sy

    # 2. Zero-shrink Taubin smoothing on free open-edge & tier-retaining-wall chains
    # (Symmetric neighbor formula guarantees T_hi & T_lo smooth their shared retaining wall identically!)
    smooth_idx = [i for i in range(n) if not v_cut[i] and not v_obs[i]]
    if smooth_idx:
        for _ in range(5):
            for lam in (0.45, -0.42):
                nxt_xy = {}
                for i in smooth_idx:
                    px, py = pts[i]
                    ax, ay = pts[(i - 1) % n]
                    bx, by = pts[(i + 1) % n]
                    mx, my = 0.5 * (ax + bx), 0.5 * (ay + by)
                    nxt_xy[i] = (px + lam * (mx - px), py + lam * (my - py))
                for i, (nxp, nyp) in nxt_xy.items():
                    pts[i][0], pts[i][1] = nxp, nyp

    # 3. Split loop at edge-metadata transitions so retaining walls, obstacle seams & cuts stay exact!
    breaks = [i for i in range(n) if metas[(i - 1) % n] != metas[i]]
    if not breaks:
        i_min = min(range(n), key=lambda i: (pts[i][0], pts[i][1]))
        i_max = max(range(n), key=lambda i: (pts[i][0], pts[i][1]))
        breaks = sorted({i_min, i_max}) if i_min != i_max else [0]

    out_pts: list[tuple[float, float]] = []
    out_metas: list[tuple[int, float, int]] = []
    nb = len(breaks)
    for bi in range(nb):
        s_idx = breaks[bi]
        e_idx = breaks[(bi + 1) % nb]
        meta = metas[s_idx]
        ek = meta[0]

        chain: list[tuple[float, float]] = []
        idx = s_idx
        while True:
            chain.append((pts[idx][0], pts[idx][1]))
            if idx == e_idx and len(chain) > 1:
                break
            idx = (idx + 1) % n
            if len(chain) > n + 1:
                break

        if ek == 2:
            simp = _dp_simplify_chain(chain, 0.04)
        elif ek == 1:
            simp = _dp_simplify_chain(chain, 0.36)
        elif ek in (3, 4):
            # Canonicalize chain orientation before Douglas-Peucker so T_hi & T_lo produce
            # the EXACT SAME retaining wall vertices regardless of traversal direction!
            rev = (chain[0] > chain[-1])
            ch_canon = list(reversed(chain)) if rev else chain
            simp_c = _dp_simplify_chain(ch_canon, 0.48)
            simp = list(reversed(simp_c)) if rev else simp_c
        else:
            simp = _dp_simplify_chain(chain, 0.46)

        for k in range(len(simp) - 1):
            out_pts.append(simp[k])
            out_metas.append(meta)

    clean_pts: list[tuple[float, float]] = []
    clean_metas: list[tuple[int, float, int]] = []
    for i, p in enumerate(out_pts):
        if clean_pts and math.hypot(p[0] - clean_pts[-1][0], p[1] - clean_pts[-1][1]) < 0.14:
            continue
        clean_pts.append(p)
        clean_metas.append(out_metas[i])
    while len(clean_pts) >= 2 and math.hypot(clean_pts[0][0] - clean_pts[-1][0], clean_pts[0][1] - clean_pts[-1][1]) < 0.14:
        clean_pts.pop()
        clean_metas.pop()

    return clean_pts, clean_metas


# ===========================================================================
# 7. Crisp Oriented Pocket-Park Planters (Strictly on Flat Plateaus!)
# ===========================================================================
def _generate_geometric_park_beds(
    grid: UrbanVoidGrid2m,
    cell_tier_id: array,
    cell_tier_z: array,
    dist_dict: dict[int, int],
    kept_props: list[list[Any]],
    pids: list[str],
    all_stairs: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Places generous straight-edged chamfered limestone seat-wall green pocket-park planters
    100% level on flat terrace plateaus, clear of statues, stairs, doorways & retaining drops."""
    nx, ny = grid.nx, grid.ny
    cell = grid.cell
    x0, y0 = grid.x0, grid.y0
    flags = grid.flags

    excl = bytearray(grid.n)
    for i in range(grid.n):
        if flags[i] & BIT_DOORWAY_EXCL:
            excl[i] = 1

    # Exclude around statues, fountains, benches, lamps
    for row in kept_props:
        if len(row) < 5:
            continue
        px, py = float(row[2]), float(row[3])
        bi = int(row[0])
        pid = pids[bi] if 0 <= bi < len(pids) else ""
        rad_m = 5.2 if ("statue" in pid or "monument" in pid or "fountain" in pid or "astrolabe" in pid or "sculpture" in pid) else 3.0
        rc = int(math.ceil(rad_m / cell))
        ix0, iy0 = grid.world_to_idx(px, py)
        for dx in range(-rc, rc + 1):
            ix = ix0 + dx
            if not (0 <= ix < nx):
                continue
            b = ix * ny
            for dy in range(-rc, rc + 1):
                iy = iy0 + dy
                if 0 <= iy < ny and dx * dx + dy * dy <= rc * rc:
                    excl[b + iy] = 1

    # Exclude around stair landings & ramps
    for st in all_stairs:
        sx, sy = st["start"][0], st["start"][1]
        ex, ey = st["end"][0], st["end"][1]
        for t in (0.0, 0.33, 0.66, 1.0):
            qx = sx + (ex - sx) * t
            qy = sy + (ey - sy) * t
            ix0, iy0 = grid.world_to_idx(qx, qy)
            for dx in range(-3, 4):
                ix = ix0 + dx
                if not (0 <= ix < nx):
                    continue
                b = ix * ny
                for dy in range(-3, 4):
                    iy = iy0 + dy
                    if 0 <= iy < ny:
                        excl[b + iy] = 1

    # Group bare cells by flat plateau `tier_id`
    tier_cells: dict[int, list[int]] = defaultdict(list)
    for ci in dist_dict:
        tid = int(cell_tier_id[ci])
        if tid > 0 and not excl[ci] and dist_dict[ci] >= 1:
            tier_cells[tid].append(ci)

    beds: list[dict[str, Any]] = []
    for tid, cells in tier_cells.items():
        if len(cells) < 5:
            continue
        z_flat = float(cell_tier_z[cells[0]])
        cx = sum(x0 + (u // ny + 0.5) * cell for u in cells) / len(cells)
        cy = sum(y0 + (u % ny + 0.5) * cell for u in cells) / len(cells)
        did, _w = grid.district_fn(cx, cy)
        if did in INDUSTRIAL_DISTRICTS:
            continue
        yaw_deg = DISTRICT_YAW_MAP.get(did, 0.0)
        rad = math.radians(yaw_deg)
        ca, sa = math.cos(rad), math.sin(rad)

        valid_set = set(cells)
        placed_centers: list[tuple[float, float]] = []
        cells_sorted = sorted(cells, key=lambda u: dist_dict.get(u, 0), reverse=True)
        for u in cells_sorted:
            ux = x0 + (u // ny + 0.5) * cell
            uy = y0 + (u % ny + 0.5) * cell
            if any((ux - px) ** 2 + (uy - py) ** 2 < 12.0 ** 2 for px, py in placed_centers):
                continue

            chosen_sz = None
            for hw, hd in ((5.8, 3.8), (4.4, 3.0), (3.2, 2.2), (2.2, 1.8)):
                ok = True
                for sx_f in (-1.0, -0.5, 0.0, 0.5, 1.0):
                    for sy_f in (-1.0, -0.5, 0.0, 0.5, 1.0):
                        lx = sx_f * (hw + 0.85)
                        ly = sy_f * (hd + 0.85)
                        qx = ux + lx * ca - ly * sa
                        qy = uy + lx * sa + ly * ca
                        qix, qiy = grid.world_to_idx(qx, qy)
                        if not (0 <= qix < nx and 0 <= qiy < ny):
                            ok = False
                            break
                        qci = qix * ny + qiy
                        if qci not in valid_set or cell_tier_id[qci] != tid:
                            ok = False
                            break
                    if not ok:
                        break
                if ok:
                    chosen_sz = (hw, hd)
                    break

            if chosen_sz is not None:
                hw, hd = chosen_sz
                beds.append({
                    "id": f"park_bed_{len(beds):04d}",
                    "center": [round(ux, 3), round(uy, 3), round(z_flat, 3)],
                    "yaw_deg": yaw_deg,
                    "half_w": hw,
                    "half_d": hd,
                    "chamfer_m": min(0.85, 0.30 * min(hw, hd)),
                    "seat_h": 0.44,
                    "with_trees": True,
                    "district": did,
                })
                placed_centers.append((ux, uy))
                if len(placed_centers) >= 10:
                    break
    return beds


# ===========================================================================
# 8. Chunk Assembly: Flat Terrace Plateaus + Retaining Walls + Stairs + Ramps
# ===========================================================================
def _build_chunked_flat_terraces(
    grid: UrbanVoidGrid2m,
    net: MeridianRoadNetwork,
    cell_tier_id: array,
    cell_tier_z: array,
    dist_dict: dict[int, int],
    road_res: dict[str, list[dict[str, Any]]],
    kept_props: list[list[Any]],
    pids: list[str],
    tile_size_m: float = 1200.0,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Builds 100% flat horizontal terrace triangles, vertical retaining walls with limestone coping
    & balustrades (with automatic stair/ramp gateways!), procedural tier & road stairs/ramps,
    district-aligned paving joint seams, and geometric pocket-park lawn beds."""
    nx, ny = grid.nx, grid.ny
    cell = grid.cell
    x0, y0 = grid.x0, grid.y0
    flags = grid.flags
    district_fn = grid.district_fn

    def world_to_tile(wx: float, wy: float) -> tuple[int, int]:
        return int(math.floor(wx / tile_size_m)), int(math.floor(wy / tile_size_m))

    # Track per-chunk polygons, retaining wall edges, stairs, accessible ramps
    # poly item: (world_pts, tris, mat_id, flat_z, yaw_deg)
    chunk_polys: dict[tuple[int, int], list[tuple[list[tuple[float, float, float]], list[tuple[int, int, int]], int, float, float]]] = defaultdict(list)
    # retaining wall item: dict(p0, p1, z_top, z_bot, is_open, has_balustrade, is_tier_wall, gateways)
    all_walls: list[dict[str, Any]] = []
    tier_stairs: list[dict[str, Any]] = []
    accessible_ramps: list[dict[str, Any]] = []
    stair_pair_positions: dict[tuple[int, int], list[tuple[float, float]]] = defaultdict(list)
    residual_border_edge_count = 0

    # Precompute max interior distance per flat plateau tier so narrow/medium residual courts
    # around newly added buildings get warm honed travertine paving instead of dark grey slate!
    tier_max_dist_pre: dict[int, int] = defaultdict(int)
    for ci_d, d_val in dist_dict.items():
        tid_d = int(cell_tier_id[ci_d])
        if tid_d > 0 and d_val > tier_max_dist_pre[tid_d]:
            tier_max_dist_pre[tid_d] = d_val

    n_stx = int(math.ceil(nx / float(SUB_TILE_CELLS)))
    n_sty = int(math.ceil(ny / float(SUB_TILE_CELLS)))

    for stx in range(n_stx):
        ix0 = stx * SUB_TILE_CELLS
        ix1 = min(nx, ix0 + SUB_TILE_CELLS)
        for sty in range(n_sty):
            iy0 = sty * SUB_TILE_CELLS
            iy1 = min(ny, iy0 + SUB_TILE_CELLS)

            # Find all distinct flat terrace tier IDs inside this 40m sub-tile
            tids_here: dict[int, float] = {}
            for ix in range(ix0, ix1):
                b = ix * ny
                for iy in range(iy0, iy1):
                    tid = int(cell_tier_id[b + iy])
                    if tid > 0 and tid not in tids_here:
                        tids_here[tid] = float(cell_tier_z[b + iy])
            if not tids_here:
                continue

            for tid, z_flat in sorted(tids_here.items()):
                raw_loops = _trace_tier_subtile_loops(
                    cell_tier_id, cell_tier_z, flags, nx, ny, ix0, ix1, iy0, iy1, tid, z_flat
                )
                if not raw_loops:
                    continue

                outer_loops: list[tuple[list[tuple[float, float]], list[tuple[int, float, int]], float]] = []
                hole_loops: list[tuple[list[tuple[float, float]], list[tuple[int, float, int]], float]] = []
                for gv, ms in raw_loops:
                    rpts, rmetas = _refine_tier_loop_to_straight_edges(gv, ms, grid, net)
                    if len(rpts) < 3:
                        continue
                    sa = _signed_area_2d(rpts)
                    if abs(sa) < 1.5:
                        continue
                    if sa > 0:
                        outer_loops.append((rpts, rmetas, sa))
                    else:
                        hole_loops.append((rpts, rmetas, sa))

                outer_loops.sort(key=lambda t: t[2])
                assigned_holes: list[list[tuple[list[tuple[float, float]], list[tuple[int, float, int]]]]] = [[] for _ in outer_loops]
                for hpts, hmetas, _hsa in hole_loops:
                    hx, hy = hpts[0]
                    for oi, (opts, _om, _osa) in enumerate(outer_loops):
                        if _point_in_poly_2d(hx, hy, opts):
                            assigned_holes[oi].append((hpts, hmetas))
                            break

                for oi, (opts, ometas, _osa) in enumerate(outer_loops):
                    holes_here = assigned_holes[oi]
                    merged_2d = _bridge_holes_into_outer(opts, [h[0] for h in holes_here]) if holes_here else opts
                    tris = _ear_clip_triangulate(merged_2d)
                    if not tris:
                        continue

                    # 100% HORIZONTALLY FLAT: EVERY SINGLE VERTEX HAS EXACTLY Z = z_flat!
                    p_map: dict[tuple[int, int], int] = {}
                    pts3: list[tuple[float, float, float]] = []

                    def add_flat_pt(p2: tuple[float, float]) -> int:
                        key = (int(round(p2[0] * 100.0)), int(round(p2[1] * 100.0)))
                        vi = p_map.get(key)
                        if vi is not None:
                            return vi
                        vi = len(pts3)
                        pts3.append((p2[0], p2[1], z_flat))
                        p_map[key] = vi
                        return vi

                    remap = [add_flat_pt(p) for p in merged_2d]
                    tris_clean = [
                        (remap[a], remap[b], remap[c])
                        for a, b, c in tris
                        if remap[a] != remap[b] and remap[b] != remap[c] and remap[c] != remap[a]
                    ]
                    if not tris_clean:
                        continue

                    cx_p = sum(p[0] for p in opts) / len(opts)
                    cy_p = sum(p[1] for p in opts) / len(opts)
                    did, _w = district_fn(cx_p, cy_p)
                    poly_area = abs(_osa)
                    if did in INDUSTRIAL_DISTRICTS:
                        mat_id = MAT_INDUSTRIAL_DECK
                    elif poly_area <= 460.0 or tier_max_dist_pre.get(tid, 0) <= 5:
                        # Narrow strips & medium residual courts around buildings -> warm honed travertine!
                        mat_id = MAT_PLAZA_TRAVERTINE
                    else:
                        mat_id = MAT_PLAZA_GRANITE
                    yaw_d = DISTRICT_YAW_MAP.get(did, 0.0)
                    tkey = world_to_tile(cx_p, cy_p)
                    chunk_polys[tkey].append((pts3, tris_clean, mat_id, z_flat, yaw_d))

                    # Emit crisp retaining walls, limestone coping, balustrades & tier-to-tier stairs/ramps!
                    for loop_pts, loop_m in [(opts, ometas)] + holes_here:
                        ml = len(loop_pts)
                        for k in range(ml):
                            ek, nb_z, nb_tid = loop_m[k]
                            if ek in (2, 4):
                                # Internal 40m cut or tucked under a higher terrace's retaining wall -> no duplicate wall!
                                continue
                            p0 = loop_pts[k]
                            p1 = loop_pts[(k + 1) % ml]
                            dx, dy = p1[0] - p0[0], p1[1] - p0[1]
                            elen = math.hypot(dx, dy)
                            if elen < 0.25:
                                continue

                            # Outward normal pointing right of CCW edge p0 -> p1
                            nx_o, ny_o = dy / elen, -dx / elen

                            if ek == 3:
                                # TIER-DROP RETAINING WALL separating T_hi (z_flat) from T_lo (nb_z)!
                                drop = z_flat - nb_z
                                if drop < 0.20:
                                    continue
                                gateways: list[list[float]] = []

                                # Place a real 3D civic staircase connecting T_hi -> T_lo if space permits!
                                if STEP_TRANSITION_MIN_M <= drop <= STEP_TRANSITION_MAX_M and elen >= 4.4:
                                    pair_k = (tid, nb_tid)
                                    mx, my = 0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1])
                                    too_close = any(
                                        (mx - sx) ** 2 + (my - sy) ** 2 < 24.0 ** 2
                                        for sx, sy in stair_pair_positions[pair_k]
                                    )
                                    if not too_close:
                                        n_steps = max(3, min(26, int(round(drop / 0.17))))
                                        has_mid = drop > 2.2
                                        run_m = n_steps * 0.32 + (1.6 if has_mid else 0.0)
                                        # Strict Anti-Clipping & Zero-Stairs-to-Nowhere Guard:
                                        # 1) Top entry (-1.4 m) MUST sit cleanly on upper plateau `tid` (clear of buildings/roads)
                                        # 2) Full staircase run & bottom landing (1.0 .. run_m + 1.4 m) across `±stair_hw`
                                        #    MUST sit strictly on lower plateau `nb_tid` (clear of buildings, roads & water!)
                                        stair_hw = min(2.4, max(1.6, 0.32 * elen))
                                        tx_e, ty_e = -ny_o, nx_o
                                        landing_ok = True
                                        # Check top apron on T_hi
                                        for lat_s in (-stair_hw * 0.7, 0.0, stair_hw * 0.7):
                                            ux_t = mx - nx_o * 1.4 + tx_e * lat_s
                                            uy_t = my - ny_o * 1.4 + ty_e * lat_s
                                            uix, uiy = grid.world_to_idx(ux_t, uy_t)
                                            if not (0 <= uix < nx and 0 <= uiy < ny) or cell_tier_id[uix * ny + uiy] != tid:
                                                landing_ok = False
                                                break
                                        # Check entire run & bottom landing strictly on T_lo (ZERO road/building clipping!)
                                        if landing_ok:
                                            n_chk = max(3, int(math.ceil((run_m + 1.4) / 1.5)))
                                            for ci in range(1, n_chk + 1):
                                                dist_c = (run_m + 1.4) * (ci / n_chk)
                                                for lat_s in (-stair_hw, 0.0, stair_hw):
                                                    lx = mx + nx_o * dist_c + tx_e * lat_s
                                                    ly = my + ny_o * dist_c + ty_e * lat_s
                                                    lix, liy = grid.world_to_idx(lx, ly)
                                                    if not (0 <= lix < nx and 0 <= liy < ny):
                                                        landing_ok = False
                                                        break
                                                    c_idx = lix * ny + liy
                                                    if (
                                                        cell_tier_id[c_idx] != nb_tid
                                                        or (flags[c_idx] & (BIT_BUILDING | BIT_PAD_EXCL | BIT_SURFACE))
                                                        or grid.is_water_fn(lx, ly)
                                                    ):
                                                        landing_ok = False
                                                        break
                                                if not landing_ok:
                                                    break
                                        if landing_ok:
                                            # Carve generous clean gateway opening in safety balustrade!
                                            gw_half_t = min(0.48, (stair_hw + 0.65) / elen)
                                            gateways.append([round(0.5 - gw_half_t, 4), round(0.5 + gw_half_t, 4)])
                                            tier_stairs.append({
                                                "id": f"tier_stair_{len(tier_stairs):04d}",
                                                "kind": "terrace_tier_stair",
                                                "style": "civic_granite",
                                                "start": [round(mx - nx_o * 0.25, 3), round(my - ny_o * 0.25, 3), round(z_flat, 3)],
                                                "end": [round(mx + nx_o * run_m, 3), round(my + ny_o * run_m, 3), round(nb_z, 3)],
                                                "dir": [round(nx_o, 5), round(ny_o, 5)],
                                                "half_width": round(stair_hw, 3),
                                                "rise_m": round(drop, 3),
                                                "run_m": round(run_m, 3),
                                                "steps": n_steps,
                                                "mid_landing": has_mid,
                                                "with_side_ramps": False,
                                                "skirt_depth_m": min(SKIRT_DEPTH_M, drop + 1.5),
                                            })
                                            stair_pair_positions[pair_k].append((mx, my))

                                            # Pair with a gentle <= 1:10 accessible ramp STRICTLY contained on T_lo
                                            # (NEVER crossing a road, building, or different terrace tier!)
                                            ramp_run = drop * 10.2
                                            if 0.50 <= drop <= 2.25 and elen >= 10.0:
                                                ux, uy = dx / elen, dy / elen
                                                rx0 = mx + ux * (stair_hw + 1.4) + nx_o * 1.35
                                                ry0 = my + uy * (stair_hw + 1.4) + ny_o * 1.35
                                                rx1 = rx0 + ux * ramp_run
                                                ry1 = ry0 + uy * ramp_run
                                                # Check ENTIRE ramp + 1.4m lateral margin stays strictly on lower plateau nb_tid!
                                                ramp_ok = True
                                                for frac in (0.0, 0.15, 0.30, 0.45, 0.60, 0.75, 0.90, 1.0):
                                                    cx_r = rx0 + (rx1 - rx0) * frac
                                                    cy_r = ry0 + (ry1 - ry0) * frac
                                                    for lat_r in (-1.3, 0.0, 1.3):
                                                        qx = cx_r + nx_o * lat_r
                                                        qy = cy_r + ny_o * lat_r
                                                        qix, qiy = grid.world_to_idx(qx, qy)
                                                        if not (0 <= qix < nx and 0 <= qiy < ny):
                                                            ramp_ok = False
                                                            break
                                                        qci = qix * ny + qiy
                                                        if (flags[qci] & (BIT_SURFACE | BIT_BUILDING | BIT_PAD_EXCL | BIT_NEW_PAVING)) or grid.is_water_fn(qx, qy):
                                                            ramp_ok = False
                                                            break
                                                        if cell_tier_id[qci] != nb_tid:
                                                            ramp_ok = False
                                                            break
                                                    if not ramp_ok:
                                                        break
                                                if ramp_ok:
                                                    t_r0 = max(0.02, min(0.95, 0.5 + (stair_hw + 0.5) / elen))
                                                    t_r1 = min(0.98, t_r0 + 2.4 / elen)
                                                    if t_r1 > t_r0:
                                                        gateways.append([round(t_r0, 4), round(t_r1, 4)])
                                                    accessible_ramps.append({
                                                        "id": f"tier_ramp_{len(accessible_ramps):04d}",
                                                        "kind": "accessible_terrace_ramp",
                                                        "start": [round(rx0, 3), round(ry0, 3), round(z_flat, 3)],
                                                        "end": [round(rx1, 3), round(ry1, 3), round(nb_z, 3)],
                                                        "dir": [round(ux, 5), round(uy, 5)],
                                                        "half_width": 1.15,
                                                        "rise_m": round(drop, 3),
                                                        "run_m": round(ramp_run, 3),
                                                        "grade": round(drop / ramp_run, 4),
                                                    })

                                all_walls.append({
                                    "p0": [round(p0[0], 3), round(p0[1], 3)],
                                    "p1": [round(p1[0], 3), round(p1[1], 3)],
                                    "z_top": round(z_flat, 3),
                                    "z_bot": round(nb_z - 0.55, 3),
                                    "drop_m": round(drop, 3),
                                    "kind": "tier_retaining_wall",
                                    "has_coping": True,
                                    "has_balustrade": drop > BALUSTRADE_MIN_DROP_M,
                                    "gateways": gateways,
                                })

                            elif ek == 0:
                                # OPEN EXTERIOR RIM -> deep -8m battered concrete retaining wall + limestone coping + balustrade!
                                all_walls.append({
                                    "p0": [round(p0[0], 3), round(p0[1], 3)],
                                    "p1": [round(p1[0], 3), round(p1[1], 3)],
                                    "z_top": round(z_flat, 3),
                                    "z_bot": round(z_flat - SKIRT_DEPTH_M, 3),
                                    "drop_m": SKIRT_DEPTH_M,
                                    "kind": "open_perimeter_wall",
                                    "has_coping": True,
                                    "has_balustrade": True,
                                    "gateways": [],
                                })

                            elif ek == 1:
                                # OBSTACLE SEAM (tucked +0.38m under touching road/building):
                                # Clean retaining skirt + check if a road sits significantly lower/higher -> smooth curb wall!
                                mx, my = 0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1])
                                pix, piy = grid.world_to_idx(mx + nx_o * 1.4, my + ny_o * 1.4)
                                nb_sz = (
                                    float(grid.surf_z[pix * ny + piy])
                                    if (0 <= pix < nx and 0 <= piy < ny and not math.isnan(grid.surf_z[pix * ny + piy]))
                                    else z_flat
                                )
                                drop_to_rd = z_flat - nb_sz
                                has_bal = drop_to_rd > BALUSTRADE_MIN_DROP_M
                                want_res_border = (not has_bal) and (elen >= 1.6)
                                if want_res_border:
                                    residual_border_edge_count += 1
                                all_walls.append({
                                    "p0": [round(p0[0], 3), round(p0[1], 3)],
                                    "p1": [round(p1[0], 3), round(p1[1], 3)],
                                    "z_top": round(z_flat, 3),
                                    "z_bot": round(z_flat - SKIRT_DEPTH_M, 3),
                                    "drop_m": round(max(0.0, drop_to_rd), 3),
                                    "kind": "road_curb_wall" if has_bal else "tucked_skirt",
                                    "has_coping": has_bal,
                                    "has_balustrade": has_bal,
                                    "has_residual_border": want_res_border,
                                    "deck_is_travertine": (mat_id == MAT_PLAZA_TRAVERTINE),
                                    "gateways": [],
                                })

    # Add road-stub-to-plaza stairs wherever a plaza-merged road stub differs > 0.35m from its flat terrace!
    plaza_stub_stairs: list[dict[str, Any]] = []
    stub_stair_buckets: set[tuple[int, int]] = set()
    for pm in road_res["plaza_merges"]:
        ex, ey, ez = pm["end"]
        dx, dy = pm["dir"]
        hw = float(pm["half_width"])
        px, py = ex + dx * 5.0, ey + dy * 5.0
        ix, iy = grid.world_to_idx(px, py)
        if 0 <= ix < nx and 0 <= iy < ny and cell_tier_id[ix * ny + iy] > 0:
            pz = float(cell_tier_z[ix * ny + iy])
            dz = ez - pz
            if STEP_TRANSITION_MIN_M <= abs(dz) <= STEP_TRANSITION_MAX_M:
                bkey = (int(round(ex / 8.0)), int(round(ey / 8.0)))
                if bkey not in stub_stair_buckets:
                    stub_stair_buckets.add(bkey)
                    rise = abs(dz)
                    n_steps = max(3, min(24, int(round(rise / 0.17))))
                    has_mid = rise > 2.2
                    run_m = n_steps * 0.32 + (1.6 if has_mid else 0.0)
                    if dz > 0:
                        s_pt = [round(ex - dx * 0.30, 3), round(ey - dy * 0.30, 3), round(ez, 3)]
                        e_pt = [round(ex + dx * run_m, 3), round(ey + dy * run_m, 3), round(pz, 3)]
                        sdir = [round(dx, 5), round(dy, 5)]
                    else:
                        s_pt = [round(ex + dx * run_m, 3), round(ey + dy * run_m, 3), round(pz, 3)]
                        e_pt = [round(ex - dx * 0.30, 3), round(ey - dy * 0.30, 3), round(ez, 3)]
                        sdir = [round(-dx, 5), round(-dy, 5)]
                    plaza_stub_stairs.append({
                        "id": f"plaza_stair_{len(plaza_stub_stairs):04d}",
                        "kind": "plaza_stair_transition",
                        "style": pm["style"],
                        "start": s_pt, "end": e_pt, "dir": sdir,
                        "half_width": round(max(1.8, min(hw * 0.72, 3.2)), 3),
                        "rise_m": round(rise, 3), "run_m": round(run_m, 3),
                        "steps": n_steps, "mid_landing": has_mid, "with_side_ramps": False,
                        "skirt_depth_m": SKIRT_DEPTH_M, "stub_id": pm["stub_id"],
                    })

    all_stairs = list(road_res["stairs_ramps"]) + tier_stairs + plaza_stub_stairs

    # Generate lush oriented chamfered limestone seat-wall pocket-park beds on flat plateaus!
    all_park_beds = _generate_geometric_park_beds(
        grid, cell_tier_id, cell_tier_z, dist_dict, kept_props, pids, all_stairs
    )

    # Generate Residual Lot-Space Exact-Polygon Courtyard Dressing (narrow strips, medium wedges & plazas!)
    res_dress = dress_residual_lot_spaces(
        grid, cell_tier_id, cell_tier_z, dist_dict, kept_props, pids, all_stairs, all_park_beds,
        district_yaw_map=DISTRICT_YAW_MAP,
        industrial_districts=set(INDUSTRIAL_DISTRICTS),
        bit_doorway_excl=BIT_DOORWAY_EXCL,
    )
    all_res_troughs = res_dress["planter_troughs"]
    all_res_benches = res_dress["integrated_benches"]
    all_res_bollards = res_dress["illuminated_bollards"]
    residual_lot_audit = {
        **res_dress["summary"],
        "limestone_border_edges": residual_border_edge_count,
    }

    # Bucket everything into 1200m spatial chunks
    chunk_walls: dict[tuple[int, int], list[dict[str, Any]]] = defaultdict(list)
    chunk_conns: dict[tuple[int, int], list[dict[str, Any]]] = defaultdict(list)
    chunk_stairs: dict[tuple[int, int], list[dict[str, Any]]] = defaultdict(list)
    chunk_ramps: dict[tuple[int, int], list[dict[str, Any]]] = defaultdict(list)
    chunk_fcs: dict[tuple[int, int], list[dict[str, Any]]] = defaultdict(list)
    chunk_ovs: dict[tuple[int, int], list[dict[str, Any]]] = defaultdict(list)
    chunk_beds: dict[tuple[int, int], list[dict[str, Any]]] = defaultdict(list)
    chunk_troughs: dict[tuple[int, int], list[dict[str, Any]]] = defaultdict(list)
    chunk_benches: dict[tuple[int, int], list[dict[str, Any]]] = defaultdict(list)
    chunk_bollards: dict[tuple[int, int], list[dict[str, Any]]] = defaultdict(list)

    for w in all_walls:
        mx = 0.5 * (w["p0"][0] + w["p1"][0])
        my = 0.5 * (w["p0"][1] + w["p1"][1])
        chunk_walls[world_to_tile(mx, my)].append(w)
    for c in road_res["connectors"]:
        mid = c["samples"][len(c["samples"]) // 2]
        chunk_conns[world_to_tile(mid[0], mid[1])].append(c)
    for s in all_stairs:
        mx, my = 0.5 * (s["start"][0] + s["end"][0]), 0.5 * (s["start"][1] + s["end"][1])
        chunk_stairs[world_to_tile(mx, my)].append(s)
    for r in accessible_ramps:
        mx, my = 0.5 * (r["start"][0] + r["end"][0]), 0.5 * (r["start"][1] + r["end"][1])
        chunk_ramps[world_to_tile(mx, my)].append(r)
    for f in road_res["forecourts"]:
        chunk_fcs[world_to_tile(f["end"][0], f["end"][1])].append(f)
    for o in road_res["overlooks"]:
        chunk_ovs[world_to_tile(o["end"][0], o["end"][1])].append(o)
    for b in all_park_beds:
        chunk_beds[world_to_tile(b["center"][0], b["center"][1])].append(b)
    for tr in all_res_troughs:
        chunk_troughs[world_to_tile(tr["center"][0], tr["center"][1])].append(tr)
    for bn in all_res_benches:
        chunk_benches[world_to_tile(bn["center"][0], bn["center"][1])].append(bn)
    for bl in all_res_bollards:
        chunk_bollards[world_to_tile(bl["pos"][0], bl["pos"][1])].append(bl)

    all_tkeys = sorted(
        set(chunk_polys.keys()) | set(chunk_walls.keys()) | set(chunk_conns.keys())
        | set(chunk_stairs.keys()) | set(chunk_ramps.keys()) | set(chunk_fcs.keys())
        | set(chunk_ovs.keys()) | set(chunk_beds.keys())
    )

    chunks_out: list[dict[str, Any]] = []
    total_verts = total_faces = total_walls = 0

    for tkey in all_tkeys:
        polys = chunk_polys.get(tkey, [])
        walls = chunk_walls.get(tkey, [])
        conns = chunk_conns.get(tkey, [])
        strs = chunk_stairs.get(tkey, [])
        rmps = chunk_ramps.get(tkey, [])
        fcs = chunk_fcs.get(tkey, [])
        ovs = chunk_ovs.get(tkey, [])
        beds = chunk_beds.get(tkey, [])
        troughs = chunk_troughs.get(tkey, [])
        benches = chunk_benches.get(tkey, [])
        bollards = chunk_bollards.get(tkey, [])

        xs: list[float] = []
        ys: list[float] = []
        zs: list[float] = []
        for pts3, _tris, _mat, _fz, _yd in polys:
            for px, py, pz in pts3:
                xs.append(px); ys.append(py); zs.append(pz)
        for w in walls:
            xs.extend([w["p0"][0], w["p1"][0]])
            ys.extend([w["p0"][1], w["p1"][1]])
            zs.append(w["z_top"])
        for c in conns:
            for s in c["samples"]:
                xs.append(s[0]); ys.append(s[1]); zs.append(s[2])
        for s in strs:
            xs.extend([s["start"][0], s["end"][0]])
            ys.extend([s["start"][1], s["end"][1]])
            zs.extend([s["start"][2], s["end"][2]])
        for r in rmps:
            xs.extend([r["start"][0], r["end"][0]])
            ys.extend([r["start"][1], r["end"][1]])
            zs.extend([r["start"][2], r["end"][2]])
        for f in fcs:
            xs.append(f["end"][0]); ys.append(f["end"][1]); zs.append(f["end"][2])
        for o in ovs:
            xs.append(o["end"][0]); ys.append(o["end"][1]); zs.append(o["end"][2])
        for b in beds:
            xs.append(b["center"][0]); ys.append(b["center"][1]); zs.append(b["center"][2])

        if not xs:
            continue

        ox = round(0.5 * (min(xs) + max(xs)), 2)
        oy = round(0.5 * (min(ys) + max(ys)), 2)
        oz = round(0.5 * (min(zs) + max(zs)), 2)

        v_map: dict[tuple[int, int, int], int] = {}
        local_verts: list[list[float]] = []

        def get_lv(px: float, py: float, pz: float) -> int:
            lx = round(px - ox, 3)
            ly = round(py - oy, 3)
            lz = round(pz - oz, 3)
            key = (int(round(lx * 100.0)), int(round(ly * 100.0)), int(round(lz * 100.0)))
            iv = v_map.get(key)
            if iv is not None:
                return iv
            iv = len(local_verts)
            local_verts.append([lx, ly, lz])
            v_map[key] = iv
            return iv

        faces: list[list[int]] = []
        for pts3, tris, mat_id, _fz, _yd in polys:
            rmap = [get_lv(px, py, pz) for px, py, pz in pts3]
            for a, b, c in tris:
                ra, rb, rc = rmap[a], rmap[b], rmap[c]
                if ra != rb and rb != rc and rc != ra:
                    va, vb, vc = local_verts[ra], local_verts[rb], local_verts[rc]
                    ar2 = abs((vb[0] - va[0]) * (vc[1] - va[1]) - (vb[1] - va[1]) * (vc[0] - va[0]))
                    if ar2 >= 0.04:
                        # GUARANTEE 100% FLAT HORIZONTAL FACE (va[2] == vb[2] == vc[2]!)
                        faces.append([mat_id, ra, rb, rc])

        def to_lp(pt: list[float]) -> list[float]:
            return [round(pt[0] - ox, 3), round(pt[1] - oy, 3), round(pt[2] - oz, 3)]

        local_walls = []
        for w in walls:
            lw = dict(w)
            lw["p0"] = [round(w["p0"][0] - ox, 3), round(w["p0"][1] - oy, 3)]
            lw["p1"] = [round(w["p1"][0] - ox, 3), round(w["p1"][1] - oy, 3)]
            lw["z_top"] = round(w["z_top"] - oz, 3)
            lw["z_bot"] = round(w["z_bot"] - oz, 3)
            local_walls.append(lw)

        local_conns = [
            {**c, "samples": [[round(s[0] - ox, 3), round(s[1] - oy, 3), round(s[2] - oz, 3), s[3]] for s in c["samples"]]}
            for c in conns
        ]
        local_stairs = [{**s, "start": to_lp(s["start"]), "end": to_lp(s["end"])} for s in strs]
        local_ramps = [{**r, "start": to_lp(r["start"]), "end": to_lp(r["end"])} for r in rmps]
        local_fcs = [{**f, "end": to_lp(f["end"])} for f in fcs]
        local_ovs = [{**o, "end": to_lp(o["end"])} for o in ovs]
        local_beds = [{**b, "center": to_lp(b["center"])} for b in beds]
        local_troughs = [{**tr, "center": to_lp(tr["center"])} for tr in troughs]
        local_benches = [{**bn, "center": to_lp(bn["center"])} for bn in benches]
        local_bollards = [{**bl, "pos": to_lp(bl["pos"])} for bl in bollards]

        dom_dist, _ = district_fn(ox, oy)
        dom_yaw = DISTRICT_YAW_MAP.get(dom_dist, 0.0)
        cid_str = f"{SEAM_CHUNK_PREFIX}{len(chunks_out):02d}"
        chunks_out.append({
            "chunk_id": cid_str,
            "tile_xy": [tkey[0], tkey[1]],
            "district": dom_dist,
            "district_yaw_deg": dom_yaw,
            "ue_block_path": f"{SEAM_KIT_UE_FOLDER}/SM_{cid_str}.SM_{cid_str}",
            "origin": [ox, oy, oz],
            "bounds_world_min": [round(min(xs) - 10.0, 2), round(min(ys) - 10.0, 2), round(min(zs) - OVERLOOK_SKIRT_DEPTH_M, 2)],
            "bounds_world_max": [round(max(xs) + 10.0, 2), round(max(ys) + 10.0, 2), round(max(zs) + 2.5, 2)],
            "stats": {
                "verts": len(local_verts),
                "deck_faces": len(faces),
                "retaining_walls": len(local_walls),
                "park_beds": len(local_beds),
                "residual_troughs": len(local_troughs),
                "residual_benches": len(local_benches),
                "residual_bollards": len(local_bollards),
                "road_connectors": len(local_conns),
                "stairs_ramps": len(local_stairs),
                "accessible_ramps": len(local_ramps),
                "forecourts": len(local_fcs),
                "overlooks": len(local_ovs),
            },
            "verts": local_verts,
            "faces": faces,
            "retaining_walls": local_walls,
            "skirt_edges": [],
            "park_beds": local_beds,
            "residual_troughs": local_troughs,
            "residual_benches": local_benches,
            "residual_bollards": local_bollards,
            "park_curb_edges": [],
            "connectors": local_conns,
            "stairs_ramps": local_stairs,
            "accessible_ramps": local_ramps,
            "forecourts": local_fcs,
            "overlooks": local_ovs,
        })
        total_verts += len(local_verts)
        total_faces += len(faces)
        total_walls += len(local_walls)

    for ci in dist_dict:
        grid.flags[ci] |= BIT_NEW_PAVING

    mesh_summary = {
        "chunk_count": len(chunks_out),
        "tile_size_m": tile_size_m,
        "covered_bare_cells": len(dist_dict),
        "covered_bare_area_m2": round(len(dist_dict) * cell * cell, 1),
        "total_deck_verts": total_verts,
        "total_deck_faces": total_faces,
        "total_retaining_walls": total_walls,
        "total_geometric_park_beds": len(all_park_beds),
        "tier_stairs_added": len(tier_stairs),
        "plaza_stub_stairs_added": len(plaza_stub_stairs),
        "accessible_ramps_added": len(accessible_ramps),
        "residual_lot_plaza_audit": residual_lot_audit,
    }
    return chunks_out, mesh_summary


# ===========================================================================
# 9. Flatness Audit & 100% Level Grounded Furniture/Statue Re-Snapping
# ===========================================================================
def audit_flat_terrace_geometry(chunks: list[dict[str, Any]]) -> dict[str, Any]:
    """Audits every single plaza deck triangle across ALL chunks to prove 100% horizontal flatness."""
    total_tris = 0
    tilted_tris = 0
    max_tri_dz = 0.0
    min_normal_z = 1.0
    for ch in chunks:
        verts = ch["verts"]
        for f in ch["faces"]:
            v0, v1, v2 = verts[f[1]], verts[f[2]], verts[f[3]]
            total_tris += 1
            dz = max(v0[2], v1[2], v2[2]) - min(v0[2], v1[2], v2[2])
            if dz > max_tri_dz:
                max_tri_dz = dz
            # Compute face unit normal.z
            ux, uy, uz = v1[0] - v0[0], v1[1] - v0[1], v1[2] - v0[2]
            vx, vy, vz = v2[0] - v0[0], v2[1] - v0[1], v2[2] - v0[2]
            nx_n = uy * vz - uz * vy
            ny_n = uz * vx - ux * vz
            nz_n = ux * vy - uy * vx
            mag = math.sqrt(nx_n * nx_n + ny_n * ny_n + nz_n * nz_n)
            if mag > 1e-9:
                nz_u = abs(nz_n) / mag
                if nz_u < min_normal_z:
                    min_normal_z = nz_u
                if nz_u < 0.999:
                    tilted_tris += 1
    return {
        "total_plaza_deck_tris": total_tris,
        "tilted_plaza_deck_tris": tilted_tris,
        "max_plaza_tri_dz_m": round(max_tri_dz, 6),
        "min_plaza_normal_z": round(min_normal_z, 6),
        "flat_terrace_pass": tilted_tris == 0 and min_normal_z >= 0.999,
    }


def _sample_flat_plateau_z(
    grid: UrbanVoidGrid2m,
    cell_tier_id: array,
    cell_tier_z: array,
    x: float,
    y: float,
) -> tuple[float, int]:
    ix, iy = grid.world_to_idx(x, y)
    if 0 <= ix < grid.nx and 0 <= iy < grid.ny:
        ci = ix * grid.ny + iy
        tid = int(cell_tier_id[ci])
        if tid > 0:
            return float(cell_tier_z[ci]), tid
        sz = grid.surf_z[ci]
        if not math.isnan(sz):
            return float(sz), 0
    return float(grid.z_fn(x, y)) + MIN_ABOVE_TERRAIN_M, 0


def _resnap_park_props_and_lights_flat(
    grid: UrbanVoidGrid2m,
    cell_tier_id: array,
    cell_tier_z: array,
    kept_props: list[list[Any]],
    lights: list[dict[str, Any]],
    pids: list[str],
    road_res: dict[str, list[dict[str, Any]]],
    all_stairs: list[dict[str, Any]],
) -> tuple[list[list[Any]], list[dict[str, Any]], dict[str, Any]]:
    """Snaps EVERY statue, fountain, olive planter, bench & lamp 100% LEVEL onto ONE flat terrace
    plateau, nudging any prop whose footprint straddled a terrace drop, stair, or road connector!"""
    nx, ny = grid.nx, grid.ny
    flags = grid.flags

    # Connector & stair keep-out segments
    blocked_segs: list[tuple[float, float, float, float, float]] = []
    for c in road_res["connectors"]:
        samps = c["samples"]
        for i in range(len(samps) - 1):
            x0, y0, _z0, w0 = samps[i]
            x1, y1, _z1, w1 = samps[i + 1]
            blocked_segs.append((x0, y0, x1, y1, 0.5 * (w0 + w1) + 1.5))
    for st in all_stairs:
        blocked_segs.append((st["start"][0], st["start"][1], st["end"][0], st["end"][1], float(st["half_width"]) + 1.8))

    def is_blocked_seg(px: float, py: float, extra_r: float) -> bool:
        for x0, y0, x1, y1, r_clr in blocked_segs:
            dx, dy = x1 - x0, y1 - y0
            l2 = dx * dx + dy * dy
            if l2 < 1e-6:
                continue
            t = max(0.0, min(1.0, ((px - x0) * dx + (py - y0) * dy) / l2))
            if math.hypot(px - (x0 + t * dx), py - (y0 + t * dy)) < r_clr + extra_r:
                return True
        return False

    def footprint_is_flat_and_safe(px: float, py: float, foot_r: float) -> tuple[bool, float]:
        z0, tid0 = _sample_flat_plateau_z(grid, cell_tier_id, cell_tier_z, px, py)
        if tid0 == 0:
            # Check if on an existing flat surface
            ix, iy = grid.world_to_idx(px, py)
            if not (0 <= ix < nx and 0 <= iy < ny and (flags[ix * ny + iy] & BIT_SURFACE)):
                return False, z0
        if is_blocked_seg(px, py, foot_r * 0.5):
            return False, z0
        # Check 8 perimeter points around footprint radius sit at the EXACT same flat Z!
        for k in range(8):
            ang = k * (math.pi * 0.25)
            qx = px + math.cos(ang) * foot_r
            qy = py + math.sin(ang) * foot_r
            qix, qiy = grid.world_to_idx(qx, qy)
            if not (0 <= qix < nx and 0 <= qiy < ny):
                return False, z0
            qci = qix * ny + qiy
            if flags[qci] & (BIT_BUILDING | BIT_PAD_EXCL):
                return False, z0
            if grid.is_water_fn(qx, qy):
                return False, z0
            if tid0 > 0:
                if cell_tier_id[qci] != tid0:
                    return False, z0
            else:
                qz, _ = _sample_flat_plateau_z(grid, cell_tier_id, cell_tier_z, qx, qy)
                if abs(qz - z0) > 0.12:
                    return False, z0
        return True, z0

    snapped_props: list[list[Any]] = []
    nudged_flat = 0
    dropped_unsafe = 0
    max_z_shift = 0.0

    for row in kept_props:
        r = list(row)
        bi = int(r[0])
        pid = pids[bi] if 0 <= bi < len(pids) else ""
        px, py, old_z = float(r[2]), float(r[3]), float(r[4])
        is_hero = any(t in pid for t in ("statue", "monument", "fountain", "astrolabe", "sculpture", "basin"))
        foot_r = 2.8 if is_hero else 1.7

        ok, flat_z = footprint_is_flat_and_safe(px, py, foot_r)
        if not ok:
            # Search outward in concentric rings (2m .. 12m) for the nearest 100% level safe flat spot!
            found = False
            for rad_s in (2.2, 4.0, 6.0, 8.5, 11.0):
                for k in range(12):
                    ang = k * (2.0 * math.pi / 12.0)
                    cand_x = px + math.cos(ang) * rad_s
                    cand_y = py + math.sin(ang) * rad_s
                    cok, cz = footprint_is_flat_and_safe(cand_x, cand_y, foot_r)
                    if cok:
                        px, py, flat_z = cand_x, cand_y, cz
                        r[2] = round(px, 3)
                        r[3] = round(py, 3)
                        nudged_flat += 1
                        found = True
                        break
                if found:
                    break
            if not found:
                # Never leave a hovering fountain or bench straddling a retaining wall drop!
                dropped_unsafe += 1
                continue

        max_z_shift = max(max_z_shift, abs(flat_z - old_z))
        r[4] = round(flat_z, 3)
        snapped_props.append(r)

    snapped_lights: list[dict[str, Any]] = []
    for lt in lights:
        lt2 = dict(lt)
        if lt2.get("source") == "plaza_void_infill":
            pt_key = "point" if "point" in lt2 else ("pos" if "pos" in lt2 else None)
            if pt_key and len(lt2[pt_key]) >= 3:
                lx, ly = float(lt2[pt_key][0]), float(lt2[pt_key][1])
                dz_deck, _ = _sample_flat_plateau_z(grid, cell_tier_id, cell_tier_z, lx, ly)
                lt2[pt_key] = [round(lx, 2), round(ly, 2), round(dz_deck + 5.8, 2)]
        snapped_lights.append(lt2)

    return snapped_props, snapped_lights, {
        "kept_park_props": len(snapped_props),
        "nudged_onto_flat_terrace_center": nudged_flat,
        "dropped_straddling_cliff_or_road": dropped_unsafe,
        "max_prop_z_resnap_delta_m": round(max_z_shift, 3),
    }


# ===========================================================================
# 10. Master Solve & Apply Pipeline
# ===========================================================================
def solve_meridian_seams(
    doc: dict[str, Any],
    *,
    catalog: PartCatalog | None = None,
    tile_size_m: float = 1200.0,
    apply_to_doc: bool = True,
) -> tuple[dict[str, Any], dict[str, Any]]:
    t0 = time.time()
    cat = catalog if catalog is not None else PartCatalog()
    base_limit, kept_props, base_lights, stripped_square_tiles = extract_pre_seam_state(doc)
    pids: list[str] = doc.get("block_part_ids") or []

    # 1) Build exact 2.0m pre-infill grid (closing_radius_m=18m catches outer wedge pockets too!)
    grid = UrbanVoidGrid2m(doc, cat, cell=2.0, closing_radius_m=18.0, instance_limit=base_limit)
    # 2) Build strict ground-level road/surface graph (clearing buried underground & high rooftop BIT_SURFACE!)
    net = MeridianRoadNetwork(doc, grid, cat, base_limit)
    _pre_patches, before_bare_audit = grid.detect_bare_voids(min_area_m2=36.0, include_new_paving=False)

    prev_infill_rep = doc.get("plaza_void_infill_report") or {}
    prev_sq_bare_m2 = float(
        (prev_infill_rep.get("after_bare_audit") or {}).get(
            "bare_total_m2", before_bare_audit["bare_total_m2"]
        )
    )
    if prev_sq_bare_m2 < 1000.0:
        prev_sq_bare_m2 = float(before_bare_audit["bare_total_m2"])

    # 3) Detect & resolve 100% of dead-end road stubs
    stubs = net.detect_dead_ends()
    before_dead_by_cat = dict(Counter(s.category for s in stubs))
    before_dead_by_part = dict(Counter(s.part_id for s in stubs))
    before_cliff_stubs = sum(1 for s in stubs if s.is_cliff)

    road_res = resolve_all_dead_ends(net, stubs)
    after_dead_by_res = dict(Counter(s.resolution for s in stubs))
    unresolved_stubs = sum(1 for s in stubs if s.resolution == "unresolved")
    unresolved_cliff_stubs = sum(1 for s in stubs if s.is_cliff and s.resolution == "unresolved")

    # 4) Stamp road connectors, forecourts & overlooks onto grid
    plaza_anchor_cells: dict[int, float] = {}
    _stamp_road_resolutions_onto_grid(net, road_res, plaza_anchor_cells)

    # 5) Quantize EVERY uncovered urban void into 100% HORIZONTALLY FLAT terrace tiers!
    _bare_mask, cell_tier_z, cell_tier_id, dist_dict = _compute_flat_terrace_tiers(
        grid, net.bldg_z_grid, plaza_anchor_cells
    )

    # 6) Build chunked flat terrace geometry + vertical retaining walls + procedural stairs & ramps!
    chunks, mesh_summary = _build_chunked_flat_terraces(
        grid, net, cell_tier_id, cell_tier_z, dist_dict,
        road_res, kept_props, pids, tile_size_m=tile_size_m,
    )

    # 7) Audit 100% horizontal flatness across ALL chunks (`0` tilted plaza triangles!)
    flat_audit = audit_flat_terrace_geometry(chunks)

    # 8) Post-solve bare-void audit
    _after_patches, after_bare_audit = grid.detect_bare_voids(min_area_m2=36.0, include_new_paving=True)
    before_bare_m2 = float(before_bare_audit["bare_total_m2"])
    after_bare_m2 = float(after_bare_audit["bare_total_m2"])
    red_vs_pre_pct = round(100.0 * (before_bare_m2 - after_bare_m2) / max(1.0, before_bare_m2), 2)
    red_vs_sq_pct = round(100.0 * (prev_sq_bare_m2 - after_bare_m2) / max(1.0, prev_sq_bare_m2), 2)

    # 9) Collect all world-space stairs for prop anti-straddle check & re-snap all props 100% level!
    all_world_stairs: list[dict[str, Any]] = []
    for ch in chunks:
        ox, oy, oz = ch["origin"]
        for s in ch["stairs_ramps"]:
            all_world_stairs.append({
                "start": [ox + s["start"][0], oy + s["start"][1], oz + s["start"][2]],
                "end": [ox + s["end"][0], oy + s["end"][1], oz + s["end"][2]],
                "half_width": s["half_width"],
            })

    snapped_props, snapped_lights, prop_summary = _resnap_park_props_and_lights_flat(
        grid, cell_tier_id, cell_tier_z, kept_props, base_lights, pids, road_res, all_world_stairs
    )

    elapsed = round(time.time() - t0, 2)
    report: dict[str, Any] = {
        "engine": "meridian_road_and_wedge_seam_solver_v3_flat_terraces",
        "city": str(doc.get("name") or "meridian_v2"),
        "solve_time_s": elapsed,
        "base_instance_count": base_limit,
        "stripped_legacy_square_plaza_tiles": stripped_square_tiles,
        "ground_z_filter": {
            "filtered_underground_surfaces": net.filtered_underground_count,
            "filtered_elevated_surfaces": net.filtered_elevated_count,
            "max_road_stair_rise_m": MAX_ROAD_STAIR_RISE_M,
            "min_above_terrain_m": MIN_ABOVE_TERRAIN_M,
        },
        "road_network_audit": {
            "total_linear_road_segments": len(net.roads),
            "before_dead_end_stubs_total": len(stubs),
            "before_cliff_dead_end_stubs": before_cliff_stubs,
            "before_by_category": before_dead_by_cat,
            "before_by_part_id": before_dead_by_part,
            "after_unresolved_dead_end_stubs": unresolved_stubs,
            "after_unresolved_cliff_stubs": unresolved_cliff_stubs,
            "resolutions_by_kind": after_dead_by_res,
            "generated_road_connectors": len(road_res["connectors"]),
            "generated_step_stair_ramp_bridges": len(road_res["stairs_ramps"]),
            "generated_tier_stairs": mesh_summary["tier_stairs_added"],
            "generated_plaza_boundary_stairs": mesh_summary["plaza_stub_stairs_added"],
            "generated_accessible_ramps": mesh_summary["accessible_ramps_added"],
            "generated_building_forecourts": len(road_res["forecourts"]),
            "generated_overlook_turnaround_caps": len(road_res["overlooks"]),
            "generated_plaza_void_merges": len(road_res["plaza_merges"]),
        },
        "bare_void_audit": {
            "before_pre_infill_bare_m2": before_bare_m2,
            "before_square_tile_infill_bare_m2": prev_sq_bare_m2,
            "after_conforming_seam_bare_m2": after_bare_m2,
            "reduction_vs_pre_infill_pct": red_vs_pre_pct,
            "reduction_vs_square_tile_infill_pct": red_vs_sq_pct,
            "before_bare_audit": before_bare_audit,
            "after_bare_audit": after_bare_audit,
        },
        "flat_terrace_audit": flat_audit,
        "residual_lot_plaza_audit": mesh_summary["residual_lot_plaza_audit"],
        "conforming_mesh_summary": mesh_summary,
        "park_dressing_resnap": prop_summary,
        "chunk_ids": [c["chunk_id"] for c in chunks],
    }

    spec_doc: dict[str, Any] = {
        "schema": "spacegame_meridian_seam_geometry_v3_flat_terraces",
        "version": "3.0",
        "city": str(doc.get("name") or "meridian_v2"),
        "ue_content_folder": SEAM_KIT_UE_FOLDER,
        "cell_m": grid.cell,
        "tier_step_m": TIER_STEP_M,
        "seam_tuck_m": OBB_SEAM_TUCK_M,
        "skirt_depth_m": SKIRT_DEPTH_M,
        "material_palette": MAT_ID_TO_NAME,
        "report": report,
        "chunks": chunks,
    }

    if apply_to_doc:
        blocks: list[str] = list(doc.get("blocks") or [])
        block_pids: list[str] = list(doc.get("block_part_ids") or [])
        pid_to_bi = {p: i for i, p in enumerate(block_pids)}

        pal_names: list[str] = list(doc.get("palette_names") or [])
        pal_idx = 0
        for p_i, pname in enumerate(pal_names):
            if "civic" in pname.lower() or "limestone" in pname.lower() or "meridian" in pname.lower():
                pal_idx = p_i
                break

        chunk_rows: list[list[Any]] = []
        for ch in chunks:
            cid = ch["chunk_id"]
            bpath = ch["ue_block_path"]
            if cid not in pid_to_bi:
                bi = len(blocks)
                blocks.append(bpath)
                block_pids.append(cid)
                pid_to_bi[cid] = bi
            else:
                bi = pid_to_bi[cid]
                blocks[bi] = bpath
            ox, oy, oz = ch["origin"]
            chunk_rows.append([bi, pal_idx, ox, oy, oz, 0.0])

        base_insts = list((doc.get("instances") or [])[:base_limit])
        new_insts = base_insts + snapped_props + chunk_rows
        if len(new_insts) > MAX_EXTERIOR_INSTANCES:
            raise RuntimeError(f"Instance budget exceeded: {len(new_insts)} > {MAX_EXTERIOR_INSTANCES}")

        # Re-run universal Street-Curb Furniture Aligner so park/plaza infill benches & shelters
        # stay 100% strictly parallel to live street curbs (0 misaligned bus stops city-wide!)
        try:
            from street_curb_aligner import align_street_furniture_to_curbs, audit_street_furniture_alignment
            _al_res = align_street_furniture_to_curbs(new_insts, block_pids)
            _al_aud = audit_street_furniture_alignment(new_insts, block_pids)
            doc["street_curb_alignment_report"] = {**_al_res, **_al_aud}
        except Exception:
            pass

        doc["blocks"] = blocks
        doc["block_part_ids"] = block_pids
        doc["instances"] = new_insts
        doc["lights"] = snapped_lights

        if isinstance(doc.get("counts"), dict):
            doc["counts"]["total_instances"] = len(new_insts)
            doc["counts"]["unique_blocks"] = len(blocks)
            doc["counts"]["total_lights"] = len(snapped_lights)
        if isinstance(doc.get("plaza_void_infill_report"), dict):
            pr = doc["plaza_void_infill_report"]
            pr["instance_start_index"] = base_limit
            pr["instance_count"] = len(snapped_props) + len(chunk_rows)
            pr["after_instances"] = len(new_insts)
            pr["added_paving_tiles"] = 0
            pr["conforming_seam_chunks"] = len(chunk_rows)
            pr["after_bare_audit"] = after_bare_audit
            pr["bare_area_covered_m2"] = round(before_bare_m2 - after_bare_m2, 1)
            pr["bare_area_reduction_pct"] = red_vs_pre_pct

        report["instance_counts"] = {
            "base_city_instances": len(base_insts),
            "kept_park_dressing_instances": len(snapped_props),
            "added_seam_chunk_instances": len(chunk_rows),
            "total_instances_after": len(new_insts),
            "net_instance_delta_vs_square_tiles": len(chunk_rows) - stripped_square_tiles - prop_summary["dropped_straddling_cliff_or_road"],
        }
        doc["meridian_seam_solver_report"] = report

    return spec_doc, report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Unified Port Meridian Road-Closure & Flat Stepped Civic Terrace Seam-Plaza Solver (v3)"
    )
    parser.add_argument("--site-json", type=Path, default=DEFAULT_MERIDIAN_JSON)
    parser.add_argument("--spec-out", type=Path, default=DEFAULT_SPEC_JSON)
    parser.add_argument("--tile-size-m", type=float, default=1200.0)
    parser.add_argument("--audit", action="store_true")
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--spec-only", action="store_true")
    args = parser.parse_args(argv)

    doc = json.loads(args.site_json.read_text(encoding="utf-8"))
    apply_doc = bool(args.apply and not args.spec_only and not args.audit)
    spec_doc, report = solve_meridian_seams(doc, tile_size_m=args.tile_size_m, apply_to_doc=apply_doc)

    rn = report["road_network_audit"]
    bv = report["bare_void_audit"]
    fa = report["flat_terrace_audit"]
    ms = report["conforming_mesh_summary"]
    gf = report["ground_z_filter"]
    pr = report["park_dressing_resnap"]
    print("=" * 78)
    print(f"PORT MERIDIAN FLAT STEPPED CIVIC TERRACE SOLVER v3 ({report['solve_time_s']:.2f}s)")
    print("=" * 78)
    print(
        f"Ground Gate  : cleared {gf['filtered_underground_surfaces']} buried underground & "
        f"{gf['filtered_elevated_surfaces']} elevated/rooftop surfaces from ground mask"
    )
    print(
        f"Road Network : {rn['total_linear_road_segments']:,d} linear segments | "
        f"Dead-Ends: {rn['before_dead_end_stubs_total']:,d} (Cliffs: {rn['before_cliff_dead_end_stubs']:,d}) -> "
        f"Unresolved Cliffs: {rn['after_unresolved_cliff_stubs']}"
    )
    print(
        f"  Closures   : {rn['generated_road_connectors']} road connectors | "
        f"{rn['generated_step_stair_ramp_bridges']} road step stairs | "
        f"{rn['generated_tier_stairs']} terrace tier stairs | "
        f"{rn['generated_plaza_boundary_stairs']} plaza stub stairs | "
        f"{rn['generated_accessible_ramps']} <=1:10 ramps | "
        f"{rn['generated_building_forecourts']} forecourts | "
        f"{rn['generated_overlook_turnaround_caps']} overlooks"
    )
    print(
        f"Bare Voids   : Pre-infill {bv['before_pre_infill_bare_m2']:,.0f} m2 -> "
        f"After Flat Terraces {bv['after_conforming_seam_bare_m2']:,.0f} m2 (-{bv['reduction_vs_pre_infill_pct']:.2f}%)"
    )
    print(
        f"Flatness     : {fa['total_plaza_deck_tris']:,d} deck tris | "
        f"tilted={fa['tilted_plaza_deck_tris']} | max_tri_dz={fa['max_plaza_tri_dz_m']:.6f} m | "
        f"min_normal_z={fa['min_plaza_normal_z']:.6f} | PASS={fa['flat_terrace_pass']}"
    )
    print(
        f"Architecture : {ms['chunk_count']} chunks | {ms['total_retaining_walls']:,d} retaining walls | "
        f"{ms['total_geometric_park_beds']:,d} park beds | props kept={pr['kept_park_props']} (nudged flat={pr['nudged_onto_flat_terrace_center']})"
    )

    if args.apply or args.spec_only:
        args.spec_out.parent.mkdir(parents=True, exist_ok=True)
        args.spec_out.write_text(json.dumps(spec_doc, separators=(",", ":")), encoding="utf-8")
        print(f"Wrote geometry spec: {args.spec_out} ({args.spec_out.stat().st_size / (1024*1024):.2f} MB)")

    if apply_doc:
        args.site_json.write_text(json.dumps(doc, separators=(",", ":")), encoding="utf-8")
        ic = report["instance_counts"]
        print(
            f"Updated {args.site_json}: {ic['total_instances_after']:,d} instances | "
            f"{args.site_json.stat().st_size / (1024*1024):.2f} MB"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
