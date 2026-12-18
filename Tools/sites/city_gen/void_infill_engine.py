#!/usr/bin/env python3
"""Procedural 2 m Rotated-OBB City Void-Infill & Urban Density Engine (UE 5.8.4).

`Tools/sites/city_gen/void_infill_engine.py`

Deterministic spatial-occupancy & dead-zone rasterizer + archetype-matched infill
engine for SpaceGame's hero cities:
  - Port Meridian V11 (`meridian_v2.json`): East Starport Apron freight/gantry &
    passenger concourse islands, Concord Spire & Capitol ceremonial olive-grove
    monument plazas, Midtown/Uptown/River pocket parks & night-food markets,
    Refinery pipe-rack/tanker yards (no foliage), West Cove maritime boatyards,
    and Citadel naval barricade/munitions staging courts.
  - Mos Karran V4 (`mos_karran_v2.json`, 100% desert-lore locked): Moisture-Guild
    Cistern Plaza sunken octagonal cistern & water-broker souk ring, ALL 6 inner
    gate caravanserai & customs plazas (preserving a strict 10 m central caravan
    lane), South Twin Freight Apron repair spine between Bays 12 & 14 (preserving
    >= 20 m pad radii), Curtain-Wall wedge shanties/salvage stalls, and wide
    bazaar center-island clusters (>= 3.5 m clear lanes on both sides).

Key Engineering Invariants:
  1. Pure Python stdlib core (zero numpy/scipy dependency; optional Pillow only
     for 2 m visual audit JPEG export).
  2. 100% verified UE 5.8.4 Nanite part IDs present in `modular_master_registry.json`
     and `Content/Art/Modular/` (caps transparent non-Nanite meshes strictly).
  3. 100% landing pad blast clearance zones (`pad_r + 12 m` in Port Meridian,
     `max(pad_r + 2 m, 20 m)` in Mos Karran) and doorway/NPC/rail protection.
  4. Strict UE 5.8 exterior instance budget enforcement (`<= 65,000` total HISM
     instances per city, leaving headroom under `test_ue58_performance_and_nanite_budget.py`).
  5. Emits structured `megascans_scatter_zones[]` referencing verified asset IDs
     from `Content/Art/Megascans/megascans_placeholder_registry.json`.
"""

from __future__ import annotations

import json
import math
import random
from array import array
from collections import Counter, deque
from pathlib import Path
from typing import Any, Callable

REPO_ROOT = Path(__file__).resolve().parents[3]
MEGASCANS_REGISTRY_PATH = (
    REPO_ROOT / "Content" / "Art" / "Megascans" / "megascans_placeholder_registry.json"
)

# ---------------------------------------------------------------------------
# Instance classification & surface deck height offsets
# ---------------------------------------------------------------------------
SURFACE_TOKENS: tuple[str, ...] = (
    "plinth",
    "terrace_pad",
    "paved_road",
    "boulevard",
    "side_street",
    "intersection_plaza",
    "plaza_courtyard_tile",
    "bazaar_plaza_tile",
    "deckway",
    "industrial_junction",
    "boardwalk",
    "gravel_dirt",
    "harbor_promenade_quay",
    "cargo_pad_apron",
    "landing_pad",
    "back_alley",
    "retaining_embankment",
    "dune_glacis",
    "apron",
)

OVERHEAD_TOKENS: tuple[str, ...] = (
    "skybridge",
    "skywalk",
    "viaduct",
    "magrail_track",
    "catenary_arch",
    "onramp",
    "catwalk",
    "overhead_lantern",
    "overhead_departure",
    "overhead_wayfinding",
)

BUILDING_TOKENS: tuple[str, ...] = (
    "fs_wall_",
    "fs_roof_",
    "fs_corner_",
    "fs_curved_",
    "fs_foundation_",
    "fs_pad_blast_wall",
    "sh2_wall_",
    "sh2_roof_",
    "sh2_salvage_dome",
    "sh2_shanty",
    "sh2_adobe",
    "sh2_hut",
    "sh3_medina",
    "sh3_tower",
    "sh3_cliff_terrace",
    "sh3_windcatcher",
    "sh3_dome",
    "sh3_fort",
    "kwg_",
    "cdi_",
    "cdi2_",
    "cdi3_",
    "urb_dense_",
    "urb_courtyard_",
    "urb_commercial_",
    "urb_shopfront_",
    "urb_transit_hub_",
    "urb_freight_rail_",
    "urb_grand_civic_stairs",
)

PROP_PREFIXES: tuple[str, ...] = (
    "mkst_",
    "mkhs_",
    "mkf_",
    "mkh_",
    "mku_",
    "mktr_",
    "mkvm_",
    "mkl_",
    "mk_",
)

GROUND_PROP_TOKENS: tuple[str, ...] = (
    "stall",
    "awning",
    "cistern",
    "vaporator",
    "crate",
    "cargo",
    "container",
    "monument",
    "fountain",
    "planter",
    "bench",
    "pergola",
    "kiosk",
    "lantern",
    "bollard",
    "barricade",
    "fuel_skid",
    "cradle",
    "gantry",
    "arch_8m",
    "arch_16m",
    "arch_24m",
    "derrick",
    "banner",
    "boat",
    "tree",
    "scrap_cargo",
    "comms_dish",
    "canopy",
    "silo",
    "tank",
    "conservatory_dome",
    "pod_cluster",
    "booth",
    "workbench",
    "cart",
    "hoist",
    "pipe_gantry",
    "pipe_manifold",
    "oil_drum",
    "dumpster",
    "vendor",
    "statue",
)

RAIL_AND_TRAM_PARTS: frozenset[str] = frozenset(
    {
        "mc6_elevated_maglev_viaduct_64m",
        "urb_highway_viaduct_48m",
        "mktr_elevated_magrail_track_beam_16m",
        "mkvm_tram_overhead_catenary_arch_10m",
        "mktr_maglev_lead_cab_car_14m",
        "mktr_maglev_passenger_coach_14m",
        "mktr_street_tram_articulated_car_12m",
        "mktr_tram_boarding_canopy_shelter_10m",
    }
)

# Grid bit flags
BIT_SURFACE = 1
BIT_BUILDING = 2
BIT_PROP = 4
BIT_PAD_EXCL = 8
BIT_DOMAIN = 16
BIT_PROTECTED = 32
BIT_INFILL_NEW = 64

# Verified Megascans scatter sets (validated against megascans_placeholder_registry.json)
MEGASCANS_SETS: dict[str, list[str]] = {
    "meridian_capitol_civic": [
        "ms_civic_sculpted_stone_planter",
        "ms_civic_terracotta_pot_large",
        "ms_cantina_potted_olive_plant",
        "ms_cantina_potted_fern_small",
        "ms_civic_ceramic_vase_tall",
    ],
    "meridian_starport_freight": [
        "ms_ind_pallet_totes_stack",
        "ms_ind_tarp_supply_stack",
        "ms_ind_cable_spool_wood",
        "ms_ind_gas_cylinder_rack",
        "ms_ind_metal_toolbox",
    ],
    "meridian_refinery_yard": [
        "ms_ind_oil_drum_rusty",
        "ms_ind_gas_cylinder_rack",
        "ms_ind_cable_spool_wood",
        "ms_ind_corrugated_metal_scrap",
        "ms_ind_concrete_rubble_pile",
    ],
    "meridian_pocket_park_market": [
        "ms_civic_sculpted_stone_planter",
        "ms_cantina_food_produce_crate",
        "ms_cantina_tabletop_lantern",
        "ms_street_wooden_shipping_crate",
        "ms_street_weathered_barrel_wood",
    ],
    "meridian_maritime_cove": [
        "ms_street_wooden_shipping_crate",
        "ms_street_weathered_barrel_wood",
        "ms_ind_cable_spool_wood",
        "ms_ind_tarp_supply_stack",
        "ms_nat_arden_mossy_boulder_small",
    ],
    "meridian_citadel_naval": [
        "ms_ind_sandbag_barricade",
        "ms_ind_pallet_totes_stack",
        "ms_ind_tarp_supply_stack",
        "ms_ind_metal_toolbox",
        "ms_ind_gas_cylinder_rack",
    ],
    "mos_karran_cistern_souk": [
        "ms_bazaar_terracotta_amphora_large",
        "ms_bazaar_clay_urn_medium",
        "ms_bazaar_woven_basket_wide",
        "ms_bazaar_spice_sack_open",
        "ms_bazaar_ceramic_crate_stack",
        "ms_street_rolled_market_carpet",
    ],
    "mos_karran_gate_caravanserai": [
        "ms_bazaar_grain_sacks_stack",
        "ms_bazaar_woven_basket_tall",
        "ms_bazaar_terracotta_amphora_large",
        "ms_street_wooden_shipping_crate",
        "ms_street_rolled_market_carpet",
        "ms_nat_kharis_pebble_debris_scatter",
    ],
    "mos_karran_freight_salvage": [
        "ms_ind_corrugated_metal_scrap",
        "ms_ind_oil_drum_rusty",
        "ms_ind_tarp_supply_stack",
        "ms_ind_concrete_rubble_pile",
        "ms_street_cinderblock_pile",
        "ms_nat_kharis_arid_boulder_cluster",
    ],
    "mos_karran_wall_wedge_alley": [
        "ms_ind_corrugated_metal_scrap",
        "ms_street_cinderblock_pile",
        "ms_bazaar_clay_urn_medium",
        "ms_nat_kharis_dry_scrub_bush",
        "ms_nat_kharis_pebble_debris_scatter",
    ],
}


def load_verified_megascans_ids() -> set[str]:
    if not MEGASCANS_REGISTRY_PATH.is_file():
        return set()
    reg = json.loads(MEGASCANS_REGISTRY_PATH.read_text(encoding="utf-8"))
    return {a["id"] for a in reg.get("assets", []) if isinstance(a, dict) and a.get("id")}


def classify_part(pid: str, bmin: list[float], bmax: list[float]) -> str:
    """Classifies a modular city part into surface | overhead | building | prop."""
    pl = pid.lower()
    if any(k in pl for k in SURFACE_TOKENS):
        return "surface"
    if any(k in pl for k in OVERHEAD_TOKENS):
        return "overhead"
    if pl.startswith(PROP_PREFIXES):
        return "prop"
    if any(k in pl for k in BUILDING_TOKENS):
        return "building"
    if any(k in pl for k in GROUND_PROP_TOKENS):
        return "prop"
    h = float(bmax[2] - bmin[2])
    w = max(float(bmax[0] - bmin[0]), float(bmax[1] - bmin[1]))
    if h >= 3.0 or w >= 4.0:
        return "building"
    return "prop"


def _surface_deck_z_offset(pid: str) -> float:
    """Walkable deck top Z offset relative to the surface instance's origin Z."""
    pl = pid.lower()
    if "bazaar_plaza_tile" in pl:
        return 0.04
    if "cargo_pad_apron" in pl:
        return 0.12
    if "plinth" in pl or "boulevard" in pl or "side_street" in pl or "intersection_plaza" in pl:
        return 0.22
    if "harbor_promenade_quay" in pl:
        return 0.22
    if "plaza_courtyard_tile" in pl or "concrete_terrace_pad" in pl or "paved_road" in pl:
        return 0.24
    return 0.15


def _pad_radius_m(pad: dict[str, Any]) -> float:
    if pad.get("radius_m"):
        return float(pad["radius_m"])
    sz = pad.get("size_m")
    if isinstance(sz, (list, tuple)) and sz:
        return 0.5 * max(float(v) for v in sz)
    return 0.5 * float(sz or 24.0)


# ---------------------------------------------------------------------------
# 2 m x 2 m Rotated-OBB Spatial Occupancy & Blank-Zone Grid
# ---------------------------------------------------------------------------
class CityGrid2m:
    """Fast pure-Python 2 m rotated-OBB spatial rasterizer & blank-zone analyzer."""

    def __init__(
        self,
        x0: float,
        x1: float,
        y0: float,
        y1: float,
        cell: float = 2.0,
    ) -> None:
        self.x0 = float(x0)
        self.y0 = float(y0)
        self.cell = float(cell)
        self.nx = max(1, int(round((x1 - x0) / cell)))
        self.ny = max(1, int(round((y1 - y0) / cell)))
        self.x1 = self.x0 + self.nx * self.cell
        self.y1 = self.y0 + self.ny * self.cell
        self.n = self.nx * self.ny
        self.flags = bytearray(self.n)
        self.surf_z = array("f", [float("nan")]) * self.n

    def world_to_idx(self, x: float, y: float) -> tuple[int, int]:
        ix = int(math.floor((x - self.x0) / self.cell))
        iy = int(math.floor((y - self.y0) / self.cell))
        return ix, iy

    def idx_to_world(self, ix: int, iy: int) -> tuple[float, float]:
        return (ix + 0.5) * self.cell + self.x0, (iy + 0.5) * self.cell + self.y0

    def rasterize_obb(
        self,
        x: float,
        y: float,
        yaw_deg: float,
        hx: float,
        hy: float,
        cxl: float,
        cyl: float,
        bit: int,
        *,
        deck_z: float | None = None,
        pad_margin: float = 0.0,
    ) -> None:
        hx_s = max(hx + pad_margin, 0.9)
        hy_s = max(hy + pad_margin, 0.9)
        rad = math.radians(yaw_deg)
        ca, sa = math.cos(rad), math.sin(rad)
        wx = x + cxl * ca - cyl * sa
        wy = y + cxl * sa + cyl * ca
        rbb = math.hypot(hx_s, hy_s)
        cell = self.cell
        ix0 = max(0, int((wx - rbb - self.x0) // cell))
        ix1 = min(self.nx - 1, int((wx + rbb - self.x0) // cell))
        iy0 = max(0, int((wy - rbb - self.y0) // cell))
        iy1 = min(self.ny - 1, int((wy + rbb - self.y0) // cell))
        if ix1 < ix0 or iy1 < iy0:
            return
        flags = self.flags
        surf_z = self.surf_z
        ny = self.ny
        x0, y0 = self.x0, self.y0
        for ix in range(ix0, ix1 + 1):
            dx = (ix + 0.5) * cell + x0 - wx
            base = ix * ny
            dca = dx * ca
            dnsa = -dx * sa
            for iy in range(iy0, iy1 + 1):
                dy = (iy + 0.5) * cell + y0 - wy
                if abs(dca + dy * sa) <= hx_s and abs(dnsa + dy * ca) <= hy_s:
                    idx = base + iy
                    flags[idx] |= bit
                    if deck_z is not None:
                        cur = surf_z[idx]
                        if math.isnan(cur) or deck_z > cur:
                            surf_z[idx] = deck_z

    def mark_circle(self, cx: float, cy: float, radius: float, bit: int) -> None:
        r2 = radius * radius
        cell = self.cell
        ix0 = max(0, int((cx - radius - self.x0) // cell))
        ix1 = min(self.nx - 1, int((cx + radius - self.x0) // cell))
        iy0 = max(0, int((cy - radius - self.y0) // cell))
        iy1 = min(self.ny - 1, int((cy + radius - self.y0) // cell))
        flags = self.flags
        ny = self.ny
        x0, y0 = self.x0, self.y0
        for ix in range(ix0, ix1 + 1):
            dx = (ix + 0.5) * cell + x0 - cx
            dx2 = dx * dx
            base = ix * ny
            for iy in range(iy0, iy1 + 1):
                dy = (iy + 0.5) * cell + y0 - cy
                if dx2 + dy * dy <= r2:
                    flags[base + iy] |= bit

    def mark_segment_capsule(
        self,
        ax: float,
        ay: float,
        bx: float,
        by: float,
        half_w: float,
        bit: int,
    ) -> None:
        dx, dy = bx - ax, by - ay
        seg_len2 = dx * dx + dy * dy
        if seg_len2 < 1e-6:
            self.mark_circle(ax, ay, half_w, bit)
            return
        r2 = half_w * half_w
        cell = self.cell
        minx = min(ax, bx) - half_w
        maxx = max(ax, bx) + half_w
        miny = min(ay, by) - half_w
        maxy = max(ay, by) + half_w
        ix0 = max(0, int((minx - self.x0) // cell))
        ix1 = min(self.nx - 1, int((maxx - self.x0) // cell))
        iy0 = max(0, int((miny - self.y0) // cell))
        iy1 = min(self.ny - 1, int((maxy - self.y0) // cell))
        flags = self.flags
        ny = self.ny
        x0, y0 = self.x0, self.y0
        inv_l2 = 1.0 / seg_len2
        for ix in range(ix0, ix1 + 1):
            px = (ix + 0.5) * cell + x0
            base = ix * ny
            for iy in range(iy0, iy1 + 1):
                py = (iy + 0.5) * cell + y0
                t = ((px - ax) * dx + (py - ay) * dy) * inv_l2
                if t < 0.0:
                    t = 0.0
                elif t > 1.0:
                    t = 1.0
                qx = ax + t * dx
                qy = ay + t * dy
                if (px - qx) ** 2 + (py - qy) ** 2 <= r2:
                    flags[base + iy] |= bit

    def obb_is_clear(
        self,
        x: float,
        y: float,
        yaw_deg: float,
        hx: float,
        hy: float,
        cxl: float = 0.0,
        cyl: float = 0.0,
        *,
        forbid_bits: int = BIT_BUILDING | BIT_PROP | BIT_PAD_EXCL | BIT_PROTECTED,
        require_bits: int = BIT_DOMAIN,
        margin: float = 0.6,
    ) -> bool:
        hx_s = max(hx + margin, 0.8)
        hy_s = max(hy + margin, 0.8)
        rad = math.radians(yaw_deg)
        ca, sa = math.cos(rad), math.sin(rad)
        wx = x + cxl * ca - cyl * sa
        wy = y + cxl * sa + cyl * ca
        rbb = math.hypot(hx_s, hy_s)
        cell = self.cell
        ix0 = int((wx - rbb - self.x0) // cell)
        ix1 = int((wx + rbb - self.x0) // cell)
        iy0 = int((wy - rbb - self.y0) // cell)
        iy1 = int((wy + rbb - self.y0) // cell)
        if ix0 < 0 or iy0 < 0 or ix1 >= self.nx or iy1 >= self.ny:
            return False
        flags = self.flags
        ny = self.ny
        x0, y0 = self.x0, self.y0
        checked = 0
        for ix in range(ix0, ix1 + 1):
            dx = (ix + 0.5) * cell + x0 - wx
            base = ix * ny
            dca = dx * ca
            dnsa = -dx * sa
            for iy in range(iy0, iy1 + 1):
                dy = (iy + 0.5) * cell + y0 - wy
                if abs(dca + dy * sa) <= hx_s and abs(dnsa + dy * ca) <= hy_s:
                    f = flags[base + iy]
                    if (f & forbid_bits) or ((f & require_bits) != require_bits):
                        return False
                    checked += 1
        return checked > 0

    def sample_ground_z(
        self,
        x: float,
        y: float,
        terrain_z_fn: Callable[[float, float], float],
        *,
        max_above_terrain_m: float = 5.0,
    ) -> float:
        tz = float(terrain_z_fn(x, y))
        ix, iy = self.world_to_idx(x, y)
        if 0 <= ix < self.nx and 0 <= iy < self.ny:
            sz = self.surf_z[ix * self.ny + iy]
            if not math.isnan(sz) and (tz - 1.5) <= sz <= (tz + max_above_terrain_m):
                return round(float(sz), 2)
        return round(tz, 2)

    def bfs_distance_cells(self, seed_bits: int, max_steps: int = 10) -> array:
        """Multi-source BFS distance (in grid cells) to nearest cell matching `seed_bits`."""
        N = self.n
        ny = self.ny
        nx = self.nx
        flags = self.flags
        dist = array("H", [999]) * N
        q: deque[int] = deque()
        for i in range(N):
            if flags[i] & seed_bits:
                dist[i] = 0
                q.append(i)
        while q:
            u = q.popleft()
            nd = dist[u] + 1
            if nd > max_steps:
                continue
            ix = u // ny
            iy = u - ix * ny
            if ix > 0 and dist[u - ny] > nd:
                dist[u - ny] = nd
                q.append(u - ny)
            if ix + 1 < nx and dist[u + ny] > nd:
                dist[u + ny] = nd
                q.append(u + ny)
            if iy > 0 and dist[u - 1] > nd:
                dist[u - 1] = nd
                q.append(u - 1)
            if iy + 1 < ny and dist[u + 1] > nd:
                dist[u + 1] = nd
                q.append(u + 1)
        return dist

    def audit_blank_space(
        self,
        *,
        prop_dist_m: float = 10.0,
        any_dist_m: float = 4.0,
        min_zone_m2: float = 150.0,
        require_any_dist: bool = True,
        district_fn: Callable[[float, float], str] | None = None,
    ) -> dict[str, Any]:
        """Measures exact 2 m blank open-space % and extracts connected blank zones >= min_zone_m2."""
        step_p = max(1, int(round(prop_dist_m / self.cell)))
        step_a = max(1, int(round(any_dist_m / self.cell)))
        dp = self.bfs_distance_cells(BIT_PROP, max_steps=max(step_p + 2, 8))
        da = self.bfs_distance_cells(BIT_PROP | BIT_BUILDING, max_steps=max(step_a + 2, 6))

        N = self.n
        ny = self.ny
        nx = self.nx
        flags = self.flags
        cell_m2 = self.cell * self.cell

        open_cells = 0
        blank_p_cells = 0
        blank_primary_cells = 0
        blank_mask = bytearray(N)
        for i in range(N):
            f = flags[i]
            if (f & BIT_DOMAIN) and not (f & BIT_BUILDING) and not (f & BIT_PAD_EXCL):
                open_cells += 1
                is_far_prop = dp[i] >= step_p
                if is_far_prop:
                    blank_p_cells += 1
                is_blank = is_far_prop and (da[i] >= step_a if require_any_dist else True)
                if is_blank:
                    blank_primary_cells += 1
                    blank_mask[i] = 1

        vis = bytearray(N)
        zones: list[dict[str, Any]] = []
        zone_cells_ge_min = 0
        for i in range(N):
            if not blank_mask[i] or vis[i]:
                continue
            vis[i] = 1
            st = [i]
            cnt = 0
            sx = sy = 0.0
            minx = miny = 1e9
            maxx = maxy = -1e9
            while st:
                u = st.pop()
                cnt += 1
                ix = u // ny
                iy = u - ix * ny
                wx = (ix + 0.5) * self.cell + self.x0
                wy = (iy + 0.5) * self.cell + self.y0
                sx += wx
                sy += wy
                if wx < minx:
                    minx = wx
                if wx > maxx:
                    maxx = wx
                if wy < miny:
                    miny = wy
                if wy > maxy:
                    maxy = wy
                if ix > 0 and blank_mask[u - ny] and not vis[u - ny]:
                    vis[u - ny] = 1
                    st.append(u - ny)
                if ix + 1 < nx and blank_mask[u + ny] and not vis[u + ny]:
                    vis[u + ny] = 1
                    st.append(u + ny)
                if iy > 0 and blank_mask[u - 1] and not vis[u - 1]:
                    vis[u - 1] = 1
                    st.append(u - 1)
                if iy + 1 < ny and blank_mask[u + 1] and not vis[u + 1]:
                    vis[u + 1] = 1
                    st.append(u + 1)
            area_m2 = cnt * cell_m2
            if area_m2 >= min_zone_m2:
                zone_cells_ge_min += cnt
                cx, cy = sx / cnt, sy / cnt
                zones.append(
                    {
                        "area_m2": int(round(area_m2)),
                        "centre": [round(cx, 1), round(cy, 1)],
                        "width_m": round(maxx - minx + self.cell, 1),
                        "depth_m": round(maxy - miny + self.cell, 1),
                        "district": district_fn(cx, cy) if district_fn else "",
                    }
                )
        zones.sort(key=lambda z: z["area_m2"], reverse=True)
        open_area_m2 = open_cells * cell_m2
        return {
            "open_non_pad_area_m2": int(round(open_area_m2)),
            "blank_area_dp10_m2": int(round(blank_p_cells * cell_m2)),
            "blank_pct_dp10": round(100.0 * blank_p_cells / max(1, open_cells), 2),
            "blank_area_primary_m2": int(round(blank_primary_cells * cell_m2)),
            "blank_pct_primary": round(100.0 * blank_primary_cells / max(1, open_cells), 2),
            "blank_zones_ge_150m2_count": len(zones),
            "blank_zones_ge_150m2_area_m2": int(round(zone_cells_ge_min * cell_m2)),
            "blank_zones_ge_150m2_pct": round(100.0 * zone_cells_ge_min / max(1, open_cells), 2),
            "largest_blank_zone_m2": zones[0]["area_m2"] if zones else 0,
            "top_blank_zones": zones[:20],
        }


def build_grid_from_instances(
    instances: list[list[Any]],
    block_part_ids: list[str],
    catalog: Any,
    pads: list[dict[str, Any]],
    *,
    pad_extra_m: float,
    min_pad_excl_r: float = 0.0,
    domain_bounds: tuple[float, float, float, float] | None = None,
    domain_mask_fn: Callable[[float, float], bool] | None = None,
    enterable: dict[str, Any] | None = None,
    npc_spots: list[dict[str, Any]] | None = None,
    walk_paths: list[dict[str, Any]] | None = None,
    protect_rails: bool = False,
    protect_walk_radius_m: float = 0.0,
    cell: float = 2.0,
) -> CityGrid2m:
    """Constructs and populates a 2 m rotated-OBB CityGrid2m from builder state."""
    if domain_bounds is not None:
        x0, x1, y0, y1 = domain_bounds
    else:
        xs = [float(r[2]) for r in instances]
        ys = [float(r[3]) for r in instances]
        x0 = math.floor(min(xs) / cell) * cell - 6.0
        x1 = math.ceil(max(xs) / cell) * cell + 6.0
        y0 = math.floor(min(ys) / cell) * cell - 6.0
        y1 = math.ceil(max(ys) / cell) * cell + 6.0

    grid = CityGrid2m(x0, x1, y0, y1, cell=cell)

    # Precompute part dimensions & classes
    binfo: list[tuple[str, float, float, float, float, float, bool]] = []
    for pid in block_part_ids:
        rec = catalog.get(pid)
        bmin, bmax = rec["bounds_min"], rec["bounds_max"]
        ct = classify_part(pid, bmin, bmax)
        hx = 0.5 * (bmax[0] - bmin[0])
        hy = 0.5 * (bmax[1] - bmin[1])
        cxl = 0.5 * (bmax[0] + bmin[0])
        cyl = 0.5 * (bmax[1] + bmin[1])
        doff = _surface_deck_z_offset(pid) if ct == "surface" else 0.0
        is_rail = pid in RAIL_AND_TRAM_PARTS
        binfo.append((ct, hx, hy, cxl, cyl, doff, is_rail))

    for row in instances:
        ct, hx, hy, cxl, cyl, doff, is_rail = binfo[int(row[0])]
        sc = float(row[8]) if len(row) >= 9 else 1.0
        x, y, z, yaw = float(row[2]), float(row[3]), float(row[4]), float(row[5])
        if protect_rails and is_rail:
            grid.rasterize_obb(
                x, y, yaw, hx * sc, hy * sc, cxl * sc, cyl * sc, BIT_PROTECTED, pad_margin=4.0
            )
        if ct == "overhead":
            continue
        bit = BIT_SURFACE if ct == "surface" else (BIT_BUILDING if ct == "building" else BIT_PROP)
        deck_z = (z + doff * sc) if ct == "surface" else None
        grid.rasterize_obb(x, y, yaw, hx * sc, hy * sc, cxl * sc, cyl * sc, bit, deck_z=deck_z)

    # Domain mask
    if domain_mask_fn is not None:
        flags = grid.flags
        ny = grid.ny
        for ix in range(grid.nx):
            wx = (ix + 0.5) * cell + grid.x0
            base = ix * ny
            for iy in range(ny):
                wy = (iy + 0.5) * cell + grid.y0
                if domain_mask_fn(wx, wy):
                    flags[base + iy] |= BIT_DOMAIN
    else:
        flags = grid.flags
        for i in range(grid.n):
            if flags[i] & (BIT_SURFACE | BIT_BUILDING | BIT_PROP):
                flags[i] |= BIT_DOMAIN

    # Landing pad blast clearance rings
    for pad in pads:
        c = pad["centre"]
        pr = max(_pad_radius_m(pad) + pad_extra_m, min_pad_excl_r)
        grid.mark_circle(float(c[0]), float(c[1]), pr, BIT_PAD_EXCL)

    # Doorways & NPC spots protection
    if enterable:
        for erec in enterable.values():
            door = erec.get("door") or erec.get("entry_point") or erec.get("centre")
            if door and len(door) >= 2:
                grid.mark_circle(float(door[0]), float(door[1]), 4.2, BIT_PROTECTED)
    if npc_spots:
        for sp in npc_spots:
            pt = sp.get("point")
            if pt and len(pt) >= 2:
                grid.mark_circle(float(pt[0]), float(pt[1]), 2.2, BIT_PROTECTED)
    if walk_paths and protect_walk_radius_m > 0.0:
        for wp in walk_paths:
            pts = wp.get("points") if isinstance(wp, dict) else wp
            if not isinstance(pts, list) or len(pts) < 2:
                continue
            vkind = str(wp.get("vertical_kind", "")).lower() if isinstance(wp, dict) else ""
            layer = str(wp.get("layer", "")).lower() if isinstance(wp, dict) else ""
            if "rooftop" in layer or "catwalk" in vkind or "skybridge" in vkind or "maglev" in vkind:
                continue
            for a, b in zip(pts, pts[1:]):
                grid.mark_segment_capsule(
                    float(a[0]), float(a[1]), float(b[0]), float(b[1]), protect_walk_radius_m, BIT_PROTECTED
                )

    return grid


# ---------------------------------------------------------------------------
# Placement helper wrapping builder.place() + live grid update
# ---------------------------------------------------------------------------
class _InfillPlacer:
    def __init__(
        self,
        grid: CityGrid2m,
        catalog: Any,
        place_cb: Callable[..., None],
        terrain_z_fn: Callable[[float, float], float],
        *,
        max_new_instances: int,
        non_nanite_caps: dict[str, int] | None = None,
        valid_xy_fn: Callable[[float, float], bool] | None = None,
    ) -> None:
        self.grid = grid
        self.catalog = catalog
        self.place_cb = place_cb
        self.terrain_z_fn = terrain_z_fn
        self.max_new_instances = max_new_instances
        self.non_nanite_caps = dict(non_nanite_caps or {})
        self.valid_xy_fn = valid_xy_fn
        self.placed_count = 0
        self.part_counts: Counter[str] = Counter()
        self.archetype_counts: Counter[str] = Counter()
        self.cluster_centers: list[tuple[str, float, float, float]] = []
        self._dim_cache: dict[str, tuple[float, float, float, float]] = {}

    def _dims(self, part_id: str, scale: float = 1.0) -> tuple[float, float, float, float]:
        if part_id not in self._dim_cache:
            rec = self.catalog.get(part_id)
            bmin, bmax = rec["bounds_min"], rec["bounds_max"]
            self._dim_cache[part_id] = (
                0.5 * (bmax[0] - bmin[0]),
                0.5 * (bmax[1] - bmin[1]),
                0.5 * (bmax[0] + bmin[0]),
                0.5 * (bmax[1] + bmin[1]),
            )
        hx, hy, cxl, cyl = self._dim_cache[part_id]
        return hx * scale, hy * scale, cxl * scale, cyl * scale

    def budget_left(self) -> int:
        return self.max_new_instances - self.placed_count

    def try_place(
        self,
        part_id: str,
        x: float,
        y: float,
        yaw: float,
        *,
        palette: str,
        district: str,
        archetype: str,
        scale: float = 1.0,
        margin: float = 0.5,
        z_override: float | None = None,
        forbid_bits: int = BIT_BUILDING | BIT_PROP | BIT_PAD_EXCL | BIT_PROTECTED,
        require_bits: int = BIT_DOMAIN,
        mark_as_prop: bool = True,
        ring: int | None = None,
    ) -> bool:
        if self.placed_count >= self.max_new_instances:
            return False
        if part_id in self.non_nanite_caps and self.part_counts[part_id] >= self.non_nanite_caps[part_id]:
            return False
        if self.valid_xy_fn is not None and not self.valid_xy_fn(x, y):
            return False

        hx, hy, cxl, cyl = self._dims(part_id, scale)
        if not self.grid.obb_is_clear(
            x,
            y,
            yaw,
            hx,
            hy,
            cxl,
            cyl,
            forbid_bits=forbid_bits,
            require_bits=require_bits,
            margin=margin,
        ):
            return False

        z = z_override if z_override is not None else self.grid.sample_ground_z(x, y, self.terrain_z_fn)
        kwargs: dict[str, Any] = {
            "yaw": yaw % 360.0,
            "scale": scale,
            "palette": palette,
            "district": district,
            "is_building": False,
        }
        if ring is not None:
            kwargs["ring"] = ring
        self.place_cb(part_id, x, y, z, **kwargs)
        bit = (BIT_PROP if mark_as_prop else BIT_BUILDING) | BIT_INFILL_NEW
        self.grid.rasterize_obb(x, y, yaw, hx, hy, cxl, cyl, bit)
        self.placed_count += 1
        self.part_counts[part_id] += 1
        self.archetype_counts[archetype] += 1
        return True


def _build_megascans_scatter_zones(
    cluster_centers: list[tuple[str, float, float, float]],
    archetype_to_ms_key: dict[str, str],
    biome: str,
    bucket_m: float = 48.0,
) -> list[dict[str, Any]]:
    """Aggregates placed infill clusters into verified Megascans scatter zones."""
    verified_ids = load_verified_megascans_ids()
    buckets: dict[tuple[str, int, int], list[tuple[float, float, float]]] = {}
    for arch, x, y, r in cluster_centers:
        key = (arch, int(x // bucket_m), int(y // bucket_m))
        buckets.setdefault(key, []).append((x, y, r))

    zones: list[dict[str, Any]] = []
    for idx, ((arch, _bx, _by), pts) in enumerate(sorted(buckets.items()), 1):
        cx = sum(p[0] for p in pts) / len(pts)
        cy = sum(p[1] for p in pts) / len(pts)
        rad = min(bucket_m * 0.75, max(12.0, max(p[2] for p in pts) + 4.0 * math.sqrt(len(pts))))
        ms_key = archetype_to_ms_key.get(arch, next(iter(archetype_to_ms_key.values())))
        raw_ids = MEGASCANS_SETS.get(ms_key, [])
        asset_ids = [aid for aid in raw_ids if not verified_ids or aid in verified_ids]
        zones.append(
            {
                "zone_id": f"{biome}_ms_{idx:03d}",
                "biome": biome,
                "archetype": arch,
                "megascans_set": ms_key,
                "centre": [round(cx, 1), round(cy, 1)],
                "radius_m": round(rad, 1),
                "density_per_100m2": round(min(4.5, 1.5 + 0.35 * len(pts)), 2),
                "megascans_asset_ids": asset_ids,
            }
        )
    return zones


# ---------------------------------------------------------------------------
# PORT MERIDIAN V11 VOID-INFILL PASS
# ---------------------------------------------------------------------------
def _meridian_archetype_and_palette(
    district: str,
    wealth: float,
    seediness: float,
    industrial: float,
) -> tuple[str, str]:
    if district == "d8_far_east_refinery_peninsula":
        return "refinery_manifold_yard", "arden_industrial_gritty"
    if district == "d3_citadel_headland":
        return "citadel_naval_staging", "arden_citadel_military"
    if district == "d7_far_west_cove_maritime":
        return "west_cove_maritime", "arden_oldtown_maritime"
    if district == "d4_east_estuary_starport_foundry":
        return "east_starport_apron", ("arden_harbor_industrial" if wealth >= 0.42 else "arden_industrial_gritty")
    if district == "d1_crescent_capitol" and wealth >= 0.54 and seediness <= 0.38:
        return "capitol_ceremonial_plaza", "arden_civic_limestone"
    if wealth >= 0.62 and seediness <= 0.32:
        return "urban_civic_plaza", "arden_civic_limestone"
    if wealth <= 0.36 or (seediness >= 0.54 and industrial >= 0.45):
        return "urban_working_market", "arden_shanty_working"
    return "urban_pocket_park_market", "arden_urban_street"


def run_port_meridian_void_infill(
    architect: Any,
    *,
    is_water_fn: Callable[..., bool],
    dominant_district_fn: Callable[[float, float], tuple[str, float]],
    terrain_z_fn: Callable[[float, float], float],
    max_total_instances: int = 62500,
    seed: int = 20261207,
) -> dict[str, Any]:
    """Runs deterministic 2 m rotated-OBB void-infill post-pass on Port Meridian V11."""
    rng = random.Random(seed)
    before_inst = len(architect.instances)
    budget = max(0, max_total_instances - before_inst)

    grid = build_grid_from_instances(
        architect.instances,
        architect._block_part_ids,
        architect.cat,
        architect.pads,
        pad_extra_m=12.0,
        min_pad_excl_r=30.0,
        enterable=architect.enterable,
        npc_spots=architect.npc_spots,
        walk_paths=architect.walk_paths,
        protect_rails=True,
        protect_walk_radius_m=2.0,
        cell=2.0,
    )

    dist_label_fn = lambda x, y: dominant_district_fn(x, y)[0]
    before_audit = grid.audit_blank_space(
        prop_dist_m=10.0,
        any_dist_m=4.0,
        min_zone_m2=150.0,
        require_any_dist=True,
        district_fn=dist_label_fn,
    )

    def _valid_land_or_pier(x: float, y: float) -> bool:
        if not is_water_fn(x, y, shore_margin=1.5, river_margin=2.0):
            return True
        # Allow dressing offshore concrete piers/quays where a built deck surface exists!
        ix, iy = grid.world_to_idx(x, y)
        if 0 <= ix < grid.nx and 0 <= iy < grid.ny:
            return bool(grid.flags[ix * grid.ny + iy] & BIT_SURFACE)
        return False

    placer = _InfillPlacer(
        grid,
        architect.cat,
        architect.place,
        terrain_z_fn,
        max_new_instances=budget,
        non_nanite_caps={
            "ard_botanical_conservatory_dome_18m": 4,
            "mkst_rain_shelter_walkway_canopy_8m": 32,
        },
        valid_xy_fn=_valid_land_or_pier,
    )

    def _place_meridian_module(
        cx: float,
        cy: float,
        arch: str,
        pal: str,
        district: str,
        wealth: float,
        seediness: float,
        clearance_m: float,
        yaw_base: float,
    ) -> bool:
        ring = architect._ring_of(cx, cy)
        allow_mku = wealth < 0.46 and seediness >= 0.38
        allow_mkhs = wealth >= 0.58 and seediness <= 0.34

        if arch == "east_starport_apron":
            # Hero straddle gantry or heavy cargo stack on giant open apron patches (`M1, M4, M18`)
            if clearance_m >= 26.0 and placer.part_counts["rf3_straddle_gantry_crane_42m"] < 26:
                if placer.try_place(
                    "rf3_straddle_gantry_crane_42m", cx, cy, yaw_base, palette=pal, district=district, archetype=arch, ring=ring, margin=1.0
                ):
                    # Tuck container stack beneath/beside gantry
                    rad = math.radians(yaw_base)
                    placer.try_place(
                        "cg1_iso_freight_pod_cluster_16m",
                        cx + math.cos(rad) * 14.0,
                        cy + math.sin(rad) * 14.0,
                        yaw_base,
                        palette=pal,
                        district=district,
                        archetype=arch,
                        ring=ring,
                    )
                    placer.cluster_centers.append((arch, cx, cy, 26.0))
                    return True
            if clearance_m >= 12.0:
                roll = rng.random()
                if roll < 0.34:
                    ok = placer.try_place(
                        "rf3_container_stack_block_16m", cx, cy, yaw_base, palette=pal, district=district, archetype=arch, ring=ring
                    )
                elif roll < 0.66:
                    ok = placer.try_place(
                        "cg1_iso_freight_pod_cluster_16m", cx, cy, yaw_base, palette=pal, district=district, archetype=arch, ring=ring
                    )
                else:
                    # Shaded passenger concourse island
                    canopy = (
                        "mkst_rain_shelter_walkway_canopy_8m"
                        if placer.part_counts["mkst_rain_shelter_walkway_canopy_8m"] < 32
                        else "mktr_platform_bench_and_shelter_6m"
                    )
                    ok = placer.try_place(
                        canopy, cx, cy, yaw_base, palette="arden_civic_limestone", district=district, archetype=arch, ring=ring
                    )
                    if ok:
                        rad = math.radians(yaw_base)
                        placer.try_place(
                            "mktr_ticket_holo_kiosk_2m",
                            cx - math.sin(rad) * 3.8,
                            cy + math.cos(rad) * 3.8,
                            yaw_base + 90.0,
                            palette="arden_civic_limestone",
                            district=district,
                            archetype=arch,
                            ring=ring,
                        )
                        placer.try_place(
                            "mkst_cafe_bistro_patio_set_3m",
                            cx + math.sin(rad) * 4.2,
                            cy - math.cos(rad) * 4.2,
                            yaw_base,
                            palette="arden_civic_limestone",
                            district=district,
                            archetype=arch,
                            ring=ring,
                        )
                if ok:
                    placer.cluster_centers.append((arch, cx, cy, 12.0))
                    return True
            # Compact freight/service cluster
            part = rng.choice(
                (
                    "mktr_platform_bench_and_shelter_6m",
                    "mkh_thruster_service_cradle",
                    "mkf_strapped_cargo_cluster",
                    "mku_battered_concrete_bollard_row_4m" if allow_mku else "mkst_low_path_bollard_cluster_4m",
                    "mkst_cafe_bistro_patio_set_3m",
                )
            )
            ok = placer.try_place(part, cx, cy, yaw_base, palette=pal, district=district, archetype=arch, ring=ring)
            if ok:
                placer.cluster_centers.append((arch, cx, cy, 6.0))
            return ok

        if arch == "capitol_ceremonial_plaza":
            if clearance_m >= 16.0:
                if placer.part_counts["ard_botanical_conservatory_dome_18m"] < 4 and rng.random() < 0.16:
                    if placer.try_place(
                        "ard_botanical_conservatory_dome_18m", cx, cy, yaw_base, palette="arden_civic_limestone", district=district, archetype=arch, ring=ring, margin=1.0
                    ):
                        placer.cluster_centers.append((arch, cx, cy, 16.0))
                        return True
                if rng.random() < 0.45:
                    if placer.try_place(
                        "st2_civic_plaza_monument_16m", cx, cy, yaw_base, palette="arden_civic_limestone", district=district, archetype=arch, ring=ring, margin=0.8
                    ):
                        rad = math.radians(yaw_base)
                        for side in (-1.0, 1.0):
                            placer.try_place(
                                "mkhs_ceremonial_banner_pylon_6m" if allow_mkhs else "mkst_tall_civic_streetlamp_7m",
                                cx + side * math.cos(rad) * 10.5,
                                cy + side * math.sin(rad) * 10.5,
                                yaw_base,
                                palette="arden_civic_limestone",
                                district=district,
                                archetype=arch,
                                ring=ring,
                            )
                        placer.cluster_centers.append((arch, cx, cy, 14.0))
                        return True
            if clearance_m >= 8.0 and rng.random() < 0.50:
                center_part = (
                    "mkhs_tiered_marble_fountain_6m"
                    if (allow_mkhs and rng.random() < 0.45)
                    else "mkst_solar_shade_pergola_6m"
                )
                if placer.try_place(center_part, cx, cy, yaw_base, palette=pal, district=district, archetype=arch, ring=ring):
                    rad = math.radians(yaw_base)
                    planter = "mkhs_sculpted_olive_tree_planter_3m" if allow_mkhs else "mkst_tree_grate_planter_bed_4m"
                    placer.try_place(
                        planter,
                        cx + math.cos(rad) * 5.8,
                        cy + math.sin(rad) * 5.8,
                        yaw_base,
                        palette=pal,
                        district=district,
                        archetype=arch,
                        ring=ring,
                    )
                    placer.try_place(
                        "mkf_civic_planter_bench_4m",
                        cx - math.cos(rad) * 5.8,
                        cy - math.sin(rad) * 5.8,
                        yaw_base + 180.0,
                        palette=pal,
                        district=district,
                        archetype=arch,
                        ring=ring,
                    )
                    placer.cluster_centers.append((arch, cx, cy, 9.0))
                    return True
            part = rng.choice(
                (
                    "mkhs_sculpted_olive_tree_planter_3m" if allow_mkhs else "mkst_tree_grate_planter_bed_4m",
                    "mkst_tree_grate_planter_bed_4m",
                    "mkf_civic_planter_bench_4m",
                    "mkst_solar_shade_pergola_6m",
                    "mkhs_ceremonial_banner_pylon_6m" if allow_mkhs else "mkst_terraced_amphitheater_bench_6m",
                    "mkst_cafe_bistro_patio_set_3m",
                )
            )
            ok = placer.try_place(part, cx, cy, yaw_base, palette=pal, district=district, archetype=arch, ring=ring)
            if ok:
                placer.cluster_centers.append((arch, cx, cy, 6.0))
            return ok

        if arch == "refinery_manifold_yard":
            # Strictly ZERO foliage! Pipe-rack / tanker / container / manifold yards!
            if clearance_m >= 20.0 and rng.random() < 0.35:
                big = rng.choice(("rf3_cryo_tank_monolith_32m", "rf3_ore_hopper_silo_24m"))
                if placer.try_place(big, cx, cy, yaw_base, palette=pal, district=district, archetype=arch, ring=ring, margin=1.0):
                    placer.cluster_centers.append((arch, cx, cy, 18.0))
                    return True
            if clearance_m >= 12.0 and rng.random() < 0.60:
                med = rng.choice(("rf3_container_stack_block_16m", "cg1_iso_freight_pod_cluster_16m"))
                if placer.try_place(med, cx, cy, yaw_base, palette=pal, district=district, archetype=arch, ring=ring):
                    placer.cluster_centers.append((arch, cx, cy, 12.0))
                    return True
            part = rng.choice(
                (
                    "mkh_thruster_service_cradle",
                    "mkh_cryo_fuel_cart",
                    "mkh_mobile_power_apu_cart",
                    "mkf_strapped_cargo_cluster",
                    "mku_tangled_pipe_manifold_4m" if allow_mku else "mkh_facade_cooling_fin_bank_4m",
                    "mku_battered_concrete_bollard_row_4m" if allow_mku else "mkst_low_path_bollard_cluster_4m",
                )
            )
            ok = placer.try_place(part, cx, cy, yaw_base, palette=pal, district=district, archetype=arch, ring=ring)
            if ok:
                placer.cluster_centers.append((arch, cx, cy, 6.0))
            return ok

        if arch == "west_cove_maritime":
            if clearance_m >= 10.0 and rng.random() < 0.32:
                if placer.try_place(
                    "mkvm_coastal_hydrofoil_commuter_boat_12m", cx, cy, yaw_base, palette=pal, district=district, archetype=arch, ring=ring
                ):
                    placer.cluster_centers.append((arch, cx, cy, 10.0))
                    return True
            part = rng.choice(
                (
                    "mkvm_harbor_hydro_market_stall_4m",
                    "mkvm_dockside_davit_cargo_hoist_4m",
                    "mkvm_quay_mooring_bollard_ropes_2m",
                    "mkvm_dock_shore_power_pedestal_2m",
                    "mkf_strapped_cargo_cluster",
                    "mkf_awning_membrane_civic_4m",
                    "mkst_tree_grate_planter_bed_4m",
                    "mkf_civic_planter_bench_4m",
                )
            )
            ok = placer.try_place(part, cx, cy, yaw_base, palette=pal, district=district, archetype=arch, ring=ring)
            if ok:
                placer.cluster_centers.append((arch, cx, cy, 6.0))
            return ok

        if arch == "citadel_naval_staging":
            part = rng.choice(
                (
                    "mkh_deployable_cover_barricade",
                    "mkh_ammo_magazine_crate_bank",
                    "mkh_thruster_service_cradle",
                    "mkh_mobile_power_apu_cart",
                    "mkh_armor_workbench_station",
                    "mkst_low_path_bollard_cluster_4m",
                )
            )
            ok = placer.try_place(part, cx, cy, yaw_base, palette=pal, district=district, archetype=arch, ring=ring)
            if ok:
                placer.cluster_centers.append((arch, cx, cy, 6.0))
            return ok

        # Midtown / Uptown / River Plinths: pocket parks, night markets, civic seating courts
        if arch == "urban_civic_plaza":
            if clearance_m >= 14.0 and rng.random() < 0.28:
                if placer.try_place(
                    "st2_civic_plaza_monument_16m", cx, cy, yaw_base, palette=pal, district=district, archetype=arch, ring=ring
                ):
                    placer.cluster_centers.append((arch, cx, cy, 12.0))
                    return True
            part = rng.choice(
                (
                    "mkst_solar_shade_pergola_6m",
                    "mkst_tree_grate_planter_bed_4m",
                    "mkf_civic_planter_bench_4m",
                    "mkst_cafe_bistro_patio_set_3m",
                    "mkst_terraced_amphitheater_bench_6m",
                    "mkhs_sculpted_olive_tree_planter_3m" if allow_mkhs else "mkst_tree_grate_planter_bed_4m",
                    "mkf_awning_membrane_civic_4m",
                )
            )
        elif arch == "urban_working_market":
            part = rng.choice(
                (
                    "mkf_street_kiosk_counter_4m",
                    "mkf_awning_membrane_civic_4m",
                    "mkst_street_food_synth_cart_3m",
                    "mkf_strapped_cargo_cluster",
                    "mkst_tree_grate_planter_bed_4m",
                    "mku_blackmarket_stall_canopy_4m" if allow_mku else "mkf_street_kiosk_counter_4m",
                    "mku_corrugated_alley_awning_4m" if allow_mku else "mkf_awning_membrane_civic_4m",
                )
            )
        else:
            part = rng.choice(
                (
                    "mkst_tree_grate_planter_bed_4m",
                    "mkf_civic_planter_bench_4m",
                    "mkst_solar_shade_pergola_6m",
                    "mkf_street_kiosk_counter_4m",
                    "mkf_awning_membrane_civic_4m",
                    "mkst_cafe_bistro_patio_set_3m",
                    "mkst_street_food_synth_cart_3m",
                    "mkst_terraced_amphitheater_bench_6m",
                )
            )

        ok = placer.try_place(part, cx, cy, yaw_base, palette=pal, district=district, archetype=arch, ring=ring)
        if ok:
            # Add occasional overhead lantern span on market alleys
            if arch in ("urban_pocket_park_market", "urban_working_market") and rng.random() < 0.14:
                rad = math.radians(yaw_base)
                z_lan = grid.sample_ground_z(cx, cy, terrain_z_fn) + 3.6
                placer.try_place(
                    "mkvm_alley_overhead_lantern_span_6m",
                    cx + math.cos(rad) * 3.0,
                    cy + math.sin(rad) * 3.0,
                    yaw_base + 90.0,
                    palette=pal,
                    district=district,
                    archetype=arch,
                    z_override=z_lan,
                    forbid_bits=BIT_BUILDING | BIT_PAD_EXCL,
                    ring=ring,
                    mark_as_prop=True,
                )
            placer.cluster_centers.append((arch, cx, cy, 7.0))
        return ok

    # Iterative multi-pass blank-zone sweep (Pass 1: large hero modules every 22 m; Pass 2: 14 m medium infill; Pass 3: residual 10 m polish)
    pass_specs = (
        (11, 6, 12.0, 26.0),  # stride 22 m, min da >= 12 m (hero plazas & apron expanses!)
        (8, 3, 6.0, 14.0),    # stride 16 m, min da >= 6 m
        (6, 2, 4.0, 8.0),     # stride 12 m, min da >= 4 m (closes remaining blank cells to < 5%!)
    )

    for stride_cells, min_da_cells, min_clear_m, max_clear_hint in pass_specs:
        if placer.budget_left() <= 0:
            break
        dp = grid.bfs_distance_cells(BIT_PROP, max_steps=7)
        da = grid.bfs_distance_cells(BIT_PROP | BIT_BUILDING, max_steps=14)
        flags = grid.flags
        ny = grid.ny
        nx = grid.nx

        # Collect candidate centers on strided lattice, sorted by highest openness (largest voids FIRST!)
        cands: list[tuple[int, int, int]] = []
        off = stride_cells // 2
        for ix in range(off, nx - 1, stride_cells):
            base = ix * ny
            for iy in range(off, ny - 1, stride_cells):
                idx = base + iy
                f = flags[idx]
                if not (f & BIT_DOMAIN) or (f & (BIT_BUILDING | BIT_PROP | BIT_PAD_EXCL | BIT_PROTECTED)):
                    continue
                if dp[idx] >= 5 and da[idx] >= min_da_cells:
                    cands.append((int(da[idx]), ix, iy))
        cands.sort(reverse=True)

        for da_c, ix, iy in cands:
            if placer.budget_left() <= 0:
                break
            # Re-check local neighborhood in case a neighbor placement already filled this spot
            idx = ix * ny + iy
            if flags[idx] & (BIT_BUILDING | BIT_PROP | BIT_PAD_EXCL | BIT_PROTECTED):
                continue
            wx, wy = grid.idx_to_world(ix, iy)
            dist_id, _ = dominant_district_fn(wx, wy)
            ns = architect.micro_field.sample(wx, wy)
            arch, pal = _meridian_archetype_and_palette(dist_id, ns.wealth, ns.seediness, ns.industrial_density)
            clear_m = min(max_clear_hint, float(da_c) * grid.cell)
            if clear_m < min_clear_m:
                continue
            yaw_base = (rng.choice((0.0, 90.0, 180.0, 270.0)) + (21.0 if dist_id == "d4_east_estuary_starport_foundry" else 6.0)) % 360.0
            _place_meridian_module(wx, wy, arch, pal, dist_id, ns.wealth, ns.seediness, clear_m, yaw_base)

    after_audit = grid.audit_blank_space(
        prop_dist_m=10.0,
        any_dist_m=4.0,
        min_zone_m2=150.0,
        require_any_dist=True,
        district_fn=dist_label_fn,
    )

    ms_zones = _build_megascans_scatter_zones(
        placer.cluster_centers,
        {
            "east_starport_apron": "meridian_starport_freight",
            "capitol_ceremonial_plaza": "meridian_capitol_civic",
            "refinery_manifold_yard": "meridian_refinery_yard",
            "west_cove_maritime": "meridian_maritime_cove",
            "citadel_naval_staging": "meridian_citadel_naval",
            "urban_civic_plaza": "meridian_capitol_civic",
            "urban_pocket_park_market": "meridian_pocket_park_market",
            "urban_working_market": "meridian_pocket_park_market",
        },
        biome="meridian_civic",
        bucket_m=144.0,
    )

    return {
        "engine": "void_infill_engine_v1",
        "city": "port_meridian_v11",
        "before_instances": before_inst,
        "added_instances": placer.placed_count,
        "after_instances": len(architect.instances),
        "before_audit": before_audit,
        "after_audit": after_audit,
        "by_archetype": dict(sorted(placer.archetype_counts.items())),
        "by_part": dict(sorted(placer.part_counts.items(), key=lambda kv: -kv[1])),
        "megascans_scatter_zones": ms_zones,
        "_grid": grid,  # stripped before JSON serialization by caller if desired
    }


# ---------------------------------------------------------------------------
# MOS KARRAN V4 VOID-INFILL PASS (100% DESERT-LORE LOCKED!)
# ---------------------------------------------------------------------------
def run_mos_karran_void_infill(
    architect: Any,
    *,
    is_inside_wall_fn: Callable[[float, float], bool],
    dist_to_wall_fn: Callable[[float, float], float],
    terrain_z_fn: Callable[[float, float], float],
    city_gates: tuple[dict[str, Any], ...],
    docking_bays: tuple[tuple[str, tuple[float, float], float, float, str], ...],
    moisture_plaza_xy: tuple[float, float],
    max_total_instances: int = 62500,
    seed: int = 20261207,
) -> dict[str, Any]:
    """Runs deterministic 2 m desert-lore-locked void-infill pass on Mos Karran V4."""
    rng = random.Random(seed)
    before_inst = len(architect.instances)
    budget = max(0, max_total_instances - before_inst)

    def _inside_walled(x: float, y: float) -> bool:
        return is_inside_wall_fn(x, y) and dist_to_wall_fn(x, y) >= 5.0

    grid = build_grid_from_instances(
        architect.instances,
        architect._block_part_ids,
        architect.cat,
        architect.pads,
        pad_extra_m=2.0,
        min_pad_excl_r=20.0,
        domain_bounds=(-520.0, 520.0, -440.0, 440.0),
        domain_mask_fn=_inside_walled,
        enterable=architect.enterable,
        npc_spots=architect.npc_spots,
        walk_paths=None,
        protect_rails=False,
        cell=2.0,
    )

    # Protect a strict 10 m clear central caravan lane (half_w = 5.0 m) inward from ALL 6 gates!
    for g in city_gates:
        gx, gy = float(g["xy"][0]), float(g["xy"][1])
        inx, iny = float(g["in_normal"][0]), float(g["in_normal"][1])
        ax, ay = gx, gy
        bx, by = gx + inx * 58.0, gy + iny * 58.0
        grid.mark_segment_capsule(ax, ay, bx, by, 5.0, BIT_PROTECTED)

    def _dist_for_pt(x: float, y: float) -> str:
        return architect._district_for_point(x, y, "mk2_d1_grand_bazaar_souk")

    before_audit = grid.audit_blank_space(
        prop_dist_m=10.0,
        any_dist_m=4.0,
        min_zone_m2=150.0,
        require_any_dist=False,
        district_fn=_dist_for_pt,
    )

    placer = _InfillPlacer(
        grid,
        architect.cat,
        architect.place,
        terrain_z_fn,
        max_new_instances=budget,
        valid_xy_fn=_inside_walled,
    )

    def _pal(x: float, y: float) -> str:
        s = architect.micro_field.query(x, y)
        return architect._palette_for_micro(s)

    # ------------------------------------------------------------------
    # HERO PASS A: Moisture-Guild Cistern Plaza (K1, ~2,800 m²)
    # Sunken octagonal cistern cluster ringed by water-broker souk stalls,
    # colonnade arches & lanterns!
    # ------------------------------------------------------------------
    mx, my = float(moisture_plaza_xy[0]), float(moisture_plaza_xy[1])
    m_dist = "mk2_d6_moisture_guild_cistern"
    m_pal = _pal(mx, my)
    # Central water cistern silo + radial octagonal ring of cisterns & broker stalls
    placer.try_place("sh3_water_cistern_silo_14m", mx, my, 22.5, palette=m_pal, district=m_dist, archetype="moisture_guild_cistern_plaza", margin=0.3)
    for k in range(8):
        ang = k * (math.tau / 8.0) + math.radians(14.0)
        deg = math.degrees(ang)
        # Inner ring (R = 9.5 m): moisture cistern clusters & tanks
        rx1, ry1 = mx + math.cos(ang) * 9.5, my + math.sin(ang) * 9.5
        part1 = "sh2_moisture_cistern_cluster" if (k % 2 == 0) else "fs_water_cistern_tank"
        placer.try_place(part1, rx1, ry1, deg + 90.0, palette=m_pal, district=m_dist, archetype="moisture_guild_cistern_plaza", margin=0.2)
        # Mid ring (R = 17.5 m): water-broker souk stalls + awnings + booths
        rx2, ry2 = mx + math.cos(ang) * 17.5, my + math.sin(ang) * 17.5
        part2 = "fs_market_stall_4m" if (k % 2 == 0) else "fs_awning_canopy_4m"
        placer.try_place(part2, rx2, ry2, deg + 180.0, palette="mos_karran_bazaar_cloth", district=m_dist, archetype="moisture_guild_cistern_plaza", margin=0.2)
        # Offset mid-ring lanterns & booths
        ang_h = ang + math.tau / 16.0
        rx3, ry3 = mx + math.cos(ang_h) * 15.5, my + math.sin(ang_h) * 15.5
        part3 = "fs_courtyard_arch_8m" if (k % 2 == 0) else "mkf_padded_booth_table_4m"
        placer.try_place(part3, rx3, ry3, math.degrees(ang_h) + 90.0, palette=m_pal, district=m_dist, archetype="moisture_guild_cistern_plaza", margin=0.2)
    # Two vaulted bazaar canopy courts on east/west flanks of Cistern Plaza
    for off_a in (0.0, math.pi):
        vx, vy = mx + math.cos(off_a + 0.4) * 24.0, my + math.sin(off_a + 0.4) * 24.0
        placer.try_place("sh3_bazaar_canopy_vault_12m", vx, vy, 14.0, palette="mos_karran_bazaar_cloth", district=m_dist, archetype="moisture_guild_cistern_plaza", margin=0.2)
    placer.cluster_centers.append(("moisture_guild_cistern_plaza", mx, my, 28.0))

    # ------------------------------------------------------------------
    # HERO PASS B: ALL 6 Inner Gate Caravanserai & Customs Plazas (K3–K7, K11)
    # Strictly preserve 10 m central caravan lane; richly dress BOTH flanks!
    # ------------------------------------------------------------------
    gate_plaza_added: dict[str, int] = {}
    for g in city_gates:
        gid = g["id"]
        gx, gy = float(g["xy"][0]), float(g["xy"][1])
        inx, iny = float(g["in_normal"][0]), float(g["in_normal"][1])
        tx, ty = float(g["tangent"][0]), float(g["tangent"][1])
        yaw_in = math.degrees(math.atan2(iny, inx)) % 360.0
        g_dist = str(g["district"])
        g_pal = _pal(gx + inx * 20.0, gy + iny * 20.0)
        start_c = placer.placed_count

        for depth in (11.0, 18.0, 25.0, 32.0, 40.0, 48.0):
            for side in (-1.0, 1.0):
                for lat in (7.8, 13.5, 19.5):
                    px = gx + inx * depth + tx * (side * lat)
                    py = gy + iny * depth + ty * (side * lat)
                    if not _inside_walled(px, py):
                        continue
                    face_yaw = (yaw_in + (90.0 if side > 0 else -90.0)) % 360.0
                    # Sequence customs arches, weighing kiosks, spice/pottery stalls, cargo, vaporators, booths
                    if depth == 18.0 and lat == 7.8:
                        cand_parts = ("mkf_street_kiosk_counter_4m", "fs_market_stall_4m")
                    elif depth in (11.0, 32.0) and lat == 7.8:
                        cand_parts = ("fs_courtyard_arch_8m", "fs_awning_canopy_4m", "fs_market_stall_4m")
                    elif lat == 13.5:
                        cand_parts = (
                            ("fs_market_stall_4m", "fs_awning_canopy_4m")
                            if int(depth) % 2 == 0
                            else ("sh2_bazaar_salvage_stall_4m", "mkf_padded_booth_table_4m")
                        )
                    else:
                        cand_parts = (
                            "sh2_scrap_cargo_stack",
                            "fs_moisture_vaporator",
                            "sh2_moisture_cistern_cluster",
                            "fs_crate_cluster_a",
                            "mkf_strapped_cargo_cluster",
                            "fs_street_lantern_post",
                        )
                    for pid_c in cand_parts:
                        pal_c = "mos_karran_bazaar_cloth" if "stall" in pid_c or "awning" in pid_c else g_pal
                        if placer.try_place(
                            pid_c, px, py, face_yaw, palette=pal_c, district=g_dist, archetype="inner_gate_caravanserai", margin=0.25
                        ):
                            break
        added_g = placer.placed_count - start_c
        gate_plaza_added[gid] = added_g
        placer.cluster_centers.append(("inner_gate_caravanserai", gx + inx * 24.0, gy + iny * 24.0, 24.0))

    # ------------------------------------------------------------------
    # HERO PASS C: South Twin Freight Apron Spine (K2, K10 — between Bays 12 & 14)
    # Preserves >= 20 m pad radii around Bay 12 (-24,-218) and Bay 14 (+74,-218)!
    # ------------------------------------------------------------------
    f_dist = "mk2_d4_south_freight_caravan"
    for fx, fy, fyaw, pid_f in (
        (25.0, -218.0, 90.0, "sh3_gantry_repair_arch_16m"),
        (25.0, -242.0, 90.0, "sh3_gantry_repair_arch_16m"),
        (25.0, -196.0, 90.0, "sh3_gantry_repair_arch_16m"),
    ):
        placer.try_place(pid_f, fx, fy, fyaw, palette="mos_karran_rust_salvage", district=f_dist, archetype="south_twin_freight_apron", margin=0.3)

    for fy in range(-260, -176, 8):
        for fx in range(6, 46, 8):
            if not _inside_walled(float(fx), float(fy)):
                continue
            part_f = rng.choice(
                (
                    "mkh_thruster_service_cradle",
                    "sh2_scrap_cargo_stack",
                    "fs_fuel_skid_hose",
                    "mku_corrugated_alley_awning_4m",
                    "mkh_mobile_power_apu_cart",
                    "sh2_int_repair_workbench_4m",
                    "mkf_strapped_cargo_cluster",
                    "mku_battered_concrete_bollard_row_4m",
                )
            )
            placer.try_place(
                part_f,
                float(fx),
                float(fy),
                rng.choice((0.0, 90.0, 180.0, 270.0)),
                palette="mos_karran_rust_salvage",
                district=f_dist,
                archetype="south_twin_freight_apron",
                margin=0.3,
            )
    placer.cluster_centers.append(("south_twin_freight_apron", 25.0, -218.0, 26.0))

    # ------------------------------------------------------------------
    # PASS D: Curtain-Wall Wedges (K8, K9, K12, K13) & Wide Bazaar Center-Islands
    # Iterative 2 m sweep closing ALL remaining walled blank space to < 5%!
    # ------------------------------------------------------------------
    for stride_cells, allow_lean_to in ((5, True), (4, False), (3, False)):
        if placer.budget_left() <= 0:
            break
        dp = grid.bfs_distance_cells(BIT_PROP, max_steps=7)
        da = grid.bfs_distance_cells(BIT_PROP | BIT_BUILDING, max_steps=10)
        flags = grid.flags
        ny = grid.ny
        nx = grid.nx

        cands: list[tuple[int, int, int, int]] = []
        off = stride_cells // 2
        for ix in range(off, nx - 1, stride_cells):
            base = ix * ny
            for iy in range(off, ny - 1, stride_cells):
                idx = base + iy
                f = flags[idx]
                if not (f & BIT_DOMAIN) or (f & (BIT_BUILDING | BIT_PROP | BIT_PAD_EXCL | BIT_PROTECTED)):
                    continue
                if dp[idx] >= 5:
                    cands.append((int(dp[idx]), int(da[idx]), ix, iy))
        cands.sort(reverse=True)

        for _dp_c, da_c, ix, iy in cands:
            if placer.budget_left() <= 0:
                break
            idx = ix * ny + iy
            if flags[idx] & (BIT_BUILDING | BIT_PROP | BIT_PAD_EXCL | BIT_PROTECTED):
                continue
            wx, wy = grid.idx_to_world(ix, iy)
            dist_id = _dist_for_pt(wx, wy)
            pal = _pal(wx, wy)
            d_wall = dist_to_wall_fn(wx, wy)
            yaw = rng.choice((0.0, 90.0, 180.0, 270.0)) + rng.uniform(-14.0, 14.0)

            # Curtain-wall wedges (`K8, K9, K12, K13`)
            if d_wall <= 24.0:
                arch = "curtain_wall_wedge"
                placed = False
                if allow_lean_to and da_c >= 4 and placer.part_counts["kwg_wall_attached_slum_shanties_16m"] < 14:
                    placed = placer.try_place(
                        "kwg_wall_attached_slum_shanties_16m",
                        wx,
                        wy,
                        yaw,
                        palette="mos_karran_slum_soot",
                        district=dist_id,
                        archetype=arch,
                        margin=0.4,
                        mark_as_prop=True,
                    )
                if not placed:
                    for pid_w in (
                        "sh2_bazaar_salvage_stall_4m",
                        "mku_corrugated_alley_awning_4m",
                        "sh2_scrap_cargo_stack",
                        "fs_water_cistern_tank",
                        "fs_crate_cluster_a",
                        "mku_oil_drum_spill_cluster_2m",
                    ):
                        if placer.try_place(pid_w, wx, wy, yaw, palette=pal, district=dist_id, archetype=arch, margin=0.25):
                            placed = True
                            break
                if placed:
                    placer.cluster_centers.append((arch, wx, wy, 7.0))
                continue

            # Wide bazaar aisles & courtyard pockets: preserve >= 3.5 m clear lanes on both sides!
            arch = "wide_bazaar_center_island" if da_c >= 3 else "medina_pocket_dressing"
            margin_m = 2.0 if da_c >= 3 else 0.35  # guarantees >= 3.5 m walkable flanking lanes in wide aisles
            pool = (
                (
                    "fs_market_stall_4m",
                    "fs_awning_canopy_4m",
                    "sh2_bazaar_salvage_stall_4m",
                    "sh2_moisture_cistern_cluster",
                    "mkf_padded_booth_table_4m",
                    "sh2_scrap_cargo_stack",
                    "fs_moisture_vaporator",
                    "fs_crate_cluster_a",
                )
                if da_c >= 3
                else (
                    "fs_crate_cluster_a",
                    "mkf_strapped_cargo_cluster",
                    "mkf_water_cistern_pod",
                    "fs_street_lantern_post",
                    "mku_metal_milk_crate_stack_1m",
                    "mku_oil_drum_spill_cluster_2m",
                )
            )
            start_i = rng.randrange(len(pool))
            for k in range(len(pool)):
                pid_b = pool[(start_i + k) % len(pool)]
                pal_b = "mos_karran_bazaar_cloth" if "stall" in pid_b or "awning" in pid_b else pal
                if placer.try_place(pid_b, wx, wy, yaw, palette=pal_b, district=dist_id, archetype=arch, margin=margin_m):
                    placer.cluster_centers.append((arch, wx, wy, 6.0))
                    break

    # Final pass: relax margin on any tiny remaining >=10 m pockets (still strictly respecting BIT_PROTECTED caravan lanes & pads!)
    if placer.budget_left() > 0:
        dp = grid.bfs_distance_cells(BIT_PROP, max_steps=7)
        flags = grid.flags
        ny = grid.ny
        nx = grid.nx
        for ix in range(1, nx - 1, 3):
            base = ix * ny
            for iy in range(1, ny - 1, 3):
                if placer.budget_left() <= 0:
                    break
                idx = base + iy
                f = flags[idx]
                if not (f & BIT_DOMAIN) or (f & (BIT_BUILDING | BIT_PROP | BIT_PAD_EXCL | BIT_PROTECTED)):
                    continue
                if dp[idx] < 5:
                    continue
                wx, wy = grid.idx_to_world(ix, iy)
                dist_id = _dist_for_pt(wx, wy)
                pal = _pal(wx, wy)
                for pid_f in ("fs_crate_cluster_a", "mkf_water_cistern_pod", "fs_street_lantern_post", "mku_metal_milk_crate_stack_1m"):
                    if placer.try_place(pid_f, wx, wy, rng.uniform(0, 360), palette=pal, district=dist_id, archetype="medina_pocket_dressing", margin=0.15):
                        break

    after_audit = grid.audit_blank_space(
        prop_dist_m=10.0,
        any_dist_m=4.0,
        min_zone_m2=150.0,
        require_any_dist=False,
        district_fn=_dist_for_pt,
    )

    ms_zones = _build_megascans_scatter_zones(
        placer.cluster_centers,
        {
            "moisture_guild_cistern_plaza": "mos_karran_cistern_souk",
            "inner_gate_caravanserai": "mos_karran_gate_caravanserai",
            "south_twin_freight_apron": "mos_karran_freight_salvage",
            "curtain_wall_wedge": "mos_karran_wall_wedge_alley",
            "wide_bazaar_center_island": "mos_karran_cistern_souk",
            "medina_pocket_dressing": "mos_karran_wall_wedge_alley",
        },
        biome="mos_karran",
    )

    return {
        "engine": "void_infill_engine_v1",
        "city": "mos_karran_v4",
        "before_instances": before_inst,
        "added_instances": placer.placed_count,
        "after_instances": len(architect.instances),
        "before_audit": before_audit,
        "after_audit": after_audit,
        "gate_plaza_props_added": gate_plaza_added,
        "by_archetype": dict(sorted(placer.archetype_counts.items())),
        "by_part": dict(sorted(placer.part_counts.items(), key=lambda kv: -kv[1])),
        "megascans_scatter_zones": ms_zones,
        "_grid": grid,
    }


# ---------------------------------------------------------------------------
# 2 m Visual Audit Map JPEG Renderer (Pillow, strictly < 420 KB!)
# ---------------------------------------------------------------------------
def render_city_audit_map_jpg(
    grid: CityGrid2m,
    out_path: str | Path,
    *,
    title: str,
    subtitle: str,
    pads: list[dict[str, Any]],
    pad_extra_m: float,
    require_any_dist: bool = True,
    max_width: int = 1600,
    max_bytes: int = 410_000,
) -> Path:
    """Renders a crisp overhead 2 m spatial audit map showing buildings, props,
    NEW void-infill modules, pad safety rings, and any residual blank cells."""
    from PIL import Image, ImageDraw

    dp = grid.bfs_distance_cells(BIT_PROP, max_steps=7)
    da = grid.bfs_distance_cells(BIT_PROP | BIT_BUILDING, max_steps=6)

    nx, ny = grid.nx, grid.ny
    step = max(1, int(math.ceil(nx / float(max_width))))
    raw_w = max(1, (nx + step - 1) // step)
    raw_h = max(1, (ny + step - 1) // step)
    upscale = 2 if raw_w < 800 else 1
    img_w = raw_w * upscale
    img_h = raw_h * upscale
    header_h = 68
    footer_h = 56

    map_img = Image.new("RGB", (raw_w, raw_h), (20, 27, 36))
    pix = map_img.load()
    flags = grid.flags

    for px in range(raw_w):
        ix0 = px * step
        ix1 = min(nx, ix0 + step)
        for py in range(raw_h):
            # Flip Y so North (+Y) is UP!
            iy_rev = (raw_h - 1 - py) * step
            iy0 = iy_rev
            iy1 = min(ny, iy0 + step)

            has_dom = False
            has_bldg = False
            has_new = False
            has_prop = False
            has_pad = False
            has_blank = False
            for ix in range(ix0, ix1):
                base = ix * ny
                for iy in range(iy0, iy1):
                    idx = base + iy
                    f = flags[idx]
                    if f & BIT_PAD_EXCL:
                        has_pad = True
                    if f & BIT_INFILL_NEW:
                        has_new = True
                    if f & BIT_BUILDING:
                        has_bldg = True
                    elif f & BIT_PROP:
                        has_prop = True
                    if f & BIT_DOMAIN:
                        has_dom = True
                        if not (f & BIT_BUILDING) and not (f & BIT_PAD_EXCL):
                            if dp[idx] >= 5 and (da[idx] >= 2 if require_any_dist else True):
                                has_blank = True

            if has_new:
                col = (46, 224, 180)      # Bright teal/emerald: NEW void-infill modules
            elif has_bldg:
                col = (128, 140, 158)     # Cool slate: buildings & walls
            elif has_pad:
                col = (186, 134, 48)      # Amber: landing pad blast clearance zones
            elif has_blank:
                col = (232, 62, 62)       # Crimson: residual blank open zones
            elif has_prop:
                col = (88, 178, 226)      # Sky blue: existing props
            elif has_dom:
                col = (52, 60, 72)        # Dark pavement: dressed walkable open space
            else:
                col = (20, 27, 36)        # Deep navy: water / outer terrain
            pix[px, py] = col

    if upscale > 1:
        map_img = map_img.resize((img_w, img_h), Image.Resampling.NEAREST)

    img = Image.new("RGB", (img_w, img_h + header_h + footer_h), (16, 20, 26))
    img.paste(map_img, (0, header_h))

    draw = ImageDraw.Draw(img)
    # Pad rings overlay
    for p in pads:
        c = p["centre"]
        pr = _pad_radius_m(p) + pad_extra_m
        gx = ((float(c[0]) - grid.x0) / (grid.cell * step)) * upscale
        gy = (raw_h - 1 - (float(c[1]) - grid.y0) / (grid.cell * step)) * upscale + header_h
        gr = max(3.0, (pr / (grid.cell * step)) * upscale)
        draw.ellipse((gx - gr, gy - gr, gx + gr, gy + gr), outline=(255, 206, 84), width=2)

    # Header bar (pure ASCII for crisp default PIL font rendering)
    safe_title = title.replace("\u2014", "--").replace("\u00b2", "2")
    safe_sub = subtitle.replace("\u2014", "--").replace("\u00b2", "2")
    draw.rectangle((0, 0, img_w, header_h), fill=(12, 16, 22))
    draw.text((16, 12), safe_title, fill=(242, 246, 250))
    draw.text((16, 36), safe_sub, fill=(140, 228, 198))

    # Footer legend (2 clean rows so all 6 entries always fit comfortably)
    fy = header_h + img_h
    draw.rectangle((0, fy, img_w, fy + footer_h), fill=(12, 16, 22))
    legend = [
        ((46, 224, 180), "NEW Void-Infill Modules"),
        ((88, 178, 226), "Existing Street/Plaza Props"),
        ((128, 140, 158), "Buildings / Fortified Walls"),
        ((186, 134, 48), "Landing Pad Safety Ring"),
        ((52, 60, 72), "Dressed Walkable (<10m)"),
        ((232, 62, 62), "Residual Blank (>=10m)"),
    ]
    col_w = max(240, (img_w - 32) // 3)
    for idx_l, (col, lbl) in enumerate(legend):
        r_idx = idx_l // 3
        c_idx = idx_l % 3
        lx = 16 + c_idx * col_w
        ly = fy + 8 + r_idx * 22
        draw.rectangle((lx, ly, lx + 14, ly + 14), fill=col)
        draw.text((lx + 20, ly + 1), lbl, fill=(224, 230, 238))

    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    for q in (88, 80, 72, 64, 56):
        img.save(out, format="JPEG", quality=q, optimize=True)
        if out.stat().st_size <= max_bytes:
            break
    return out
