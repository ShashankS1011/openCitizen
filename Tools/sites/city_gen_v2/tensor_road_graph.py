"""Stage 1 — Continuous 2D Symmetric Tensor Field & Hierarchical RK4 Road Graph (`tensor_road_graph.py`).

Implements Chen et al. (SIGGRAPH 2008) tensor-field streamline integration combined with:
  - Coastal Crescent Bay & Arden River Estuary alignment tensors
  - Radial civic hub tensors (Capitol Dome, Grand Central, Starport Concourse)
  - Smooth Gaussian-RBF blended multi-district grid tensors (ZERO hard colliding grids!)
  - Organic perimeter ring boulevard + river bridges (ZERO dangling stubs by construction!)
  - Exact planar intersection splitting, vertex snapping, degree>=2 pruning & grade-clamped elevations.
"""

from __future__ import annotations

import math
import random
from collections import deque
from dataclasses import dataclass, field
from typing import Any

from .city_profile import CityProfile
from .geom2d import (
    Pt2,
    dist2,
    norm2,
    point_to_segment_dist,
    segment_intersection,
)


@dataclass
class RoadNode:
    node_id: int
    x: float
    y: float
    z: float = 3.2
    kind: str = "intersection"  # "intersection" | "bridge_abutment" | "waterfront" | "perimeter"
    adj: list[int] = field(default_factory=list)  # list of edge_ids


@dataclass
class RoadEdge:
    edge_id: int
    u: int
    v: int
    level: int  # 1=arterial (20-24m), 2=secondary (12m), 3=tertiary (9m)
    width_m: float
    sidewalk_m: float
    kind: str = "street"  # "arterial" | "waterfront" | "riverfront" | "bridge" | "secondary" | "tertiary" | "hillside_stair"
    is_bridge: bool = False
    is_stair_street: bool = False
    grade: float = 0.0
    length_m: float = 0.0


@dataclass
class RoadGraph:
    nodes: dict[int, RoadNode]
    edges: dict[int, RoadEdge]
    stats: dict[str, Any] = field(default_factory=dict)

    def node_xy(self, nid: int) -> Pt2:
        n = self.nodes[nid]
        return (n.x, n.y)

    def edge_angle_deg(self, eid: int) -> float:
        e = self.edges[eid]
        nu, nv = self.nodes[e.u], self.nodes[e.v]
        return math.degrees(math.atan2(nv.y - nu.y, nv.x - nu.x))

    def degree(self, nid: int) -> int:
        return len(self.nodes[nid].adj)


# ===========================================================================
# 1. Continuous 2D Symmetric Tensor Field T(x, y) = [[a, b], [b, -a]]
# ===========================================================================
class CityTensorField:
    """Smooth blended 2D cross-field combining coastlines, riverbanks, radial hubs & district grids."""

    def __init__(self, profile: CityProfile) -> None:
        self.profile = profile
        # Precompute district grid tensor constants (cos 2θ, sin 2θ)
        self._district_tensors: list[tuple[float, float, float, float, float]] = []
        for d in profile.districts:
            ang2 = math.radians(2.0 * d.preferred_yaw_deg)
            self._district_tensors.append((d.cx, d.cy, d.radius_m, math.cos(ang2), math.sin(ang2)))
        # Radial hubs (Capitol, Grand Central, Starport)
        self._radial_hubs: list[tuple[float, float, float, float]] = []
        for h in profile.hubs:
            if h.kind in ("capitol", "grand_central", "starport"):
                self._radial_hubs.append((h.x, h.y, h.radius_m * 2.4, 2.1 if h.kind == "capitol" else 1.5))

    def sample_ab(self, x: float, y: float) -> tuple[float, float]:
        a_sum = 0.0
        b_sum = 0.0

        # 1. Smoothly blended district grid tensors (Gaussian RBF — zero sharp Voronoi seams!)
        for cx, cy, rad, ca, cb in self._district_tensors:
            d2 = (x - cx) ** 2 + (y - cy) ** 2
            w = 1.8 * math.exp(-min(40.0, d2 / (rad * rad * 1.15)))
            a_sum += w * ca
            b_sum += w * cb

        # 2. Coastal alignment tensor along Crescent Meridian Bay
        sy = self.profile.shore_y_fn(x)
        d_shore = y - sy
        if -60.0 <= d_shore <= 360.0:
            w_coast = 5.2 * math.exp(-min(40.0, (max(0.0, d_shore) / 165.0) ** 2))
            t_ang = self.profile.shore_tangent_fn(x)
            a_sum += w_coast * math.cos(2.0 * t_ang)
            b_sum += w_coast * math.sin(2.0 * t_ang)

        # 3. Winding Arden River Estuary alignment tensor
        rsd = self.profile.river_dist_fn(x, y)
        if rsd <= 320.0 and y >= sy - 20.0:
            w_riv = 4.6 * math.exp(-min(40.0, (max(0.0, rsd) / 150.0) ** 2))
            r_ang = self.profile.river_tangent_fn(y)
            a_sum += w_riv * math.cos(2.0 * r_ang)
            b_sum += w_riv * math.sin(2.0 * r_ang)

        # 4. Radial civic hub tensors around Capitol, Grand Central & Starport
        for hx, hy, hrad, hweight in self._radial_hubs:
            dx, dy = x - hx, y - hy
            r2 = dx * dx + dy * dy
            if r2 < (hrad * 2.2) ** 2 and r2 > 16.0:
                # Smoothly vanish right at hub center to avoid degenerate singularity
                inner_fade = 1.0 - math.exp(-r2 / (48.0 * 48.0))
                w_rad = hweight * inner_fade * math.exp(-min(40.0, r2 / (hrad * hrad)))
                phi = math.atan2(dy, dx)
                a_sum += w_rad * math.cos(2.0 * phi)
                b_sum += w_rad * math.sin(2.0 * phi)

        mag = math.hypot(a_sum, b_sum)
        if mag < 1e-6:
            return (1.0, 0.0)
        return (a_sum / mag, b_sum / mag)

    def eigenvector(self, x: float, y: float, *, major: bool = True, align_to: Pt2 | None = None) -> Pt2:
        a, b = self.sample_ab(x, y)
        theta = 0.5 * math.atan2(b, a)
        if not major:
            theta += 0.5 * math.pi
        vx, vy = math.cos(theta), math.sin(theta)
        if align_to is not None and (vx * align_to[0] + vy * align_to[1]) < 0.0:
            vx, vy = -vx, -vy
        return (vx, vy)

    def rk4_step(self, x: float, y: float, dir_hint: Pt2, ds: float, *, major: bool) -> tuple[float, float, Pt2]:
        k1 = self.eigenvector(x, y, major=major, align_to=dir_hint)
        k2 = self.eigenvector(x + 0.5 * ds * k1[0], y + 0.5 * ds * k1[1], major=major, align_to=k1)
        k3 = self.eigenvector(x + 0.5 * ds * k2[0], y + 0.5 * ds * k2[1], major=major, align_to=k2)
        k4 = self.eigenvector(x + ds * k3[0], y + ds * k3[1], major=major, align_to=k3)
        vx = (k1[0] + 2.0 * k2[0] + 2.0 * k3[0] + k4[0]) / 6.0
        vy = (k1[1] + 2.0 * k2[1] + 2.0 * k3[1] + k4[1]) / 6.0
        vx, vy = norm2(vx, vy)
        return (x + ds * vx, y + ds * vy, (vx, vy))


# ===========================================================================
# 2. Spatial Segment Grid for Fast Streamline Stopping & Planar Splitting
# ===========================================================================
@dataclass
class _RawSeg:
    p0: Pt2
    p1: Pt2
    level: int
    width_m: float
    sidewalk_m: float
    kind: str
    is_bridge: bool = False
    family_major: bool | None = None


class _SegGrid:
    def __init__(self, cell_m: float = 48.0) -> None:
        self.cell_m = cell_m
        self.segs: list[_RawSeg] = []
        self._grid: dict[tuple[int, int], list[int]] = {}

    def _cells(self, x0: float, y0: float, x1: float, y1: float, pad: float = 0.0):
        cs = self.cell_m
        ix0 = int(math.floor((min(x0, x1) - pad) / cs))
        iy0 = int(math.floor((min(y0, y1) - pad) / cs))
        ix1 = int(math.floor((max(x0, x1) + pad) / cs))
        iy1 = int(math.floor((max(y0, y1) + pad) / cs))
        for ix in range(ix0, ix1 + 1):
            for iy in range(iy0, iy1 + 1):
                yield (ix, iy)

    def add(self, seg: _RawSeg) -> int:
        idx = len(self.segs)
        self.segs.append(seg)
        for c in self._cells(seg.p0[0], seg.p0[1], seg.p1[0], seg.p1[1]):
            self._grid.setdefault(c, []).append(idx)
        return idx

    def query(self, x0: float, y0: float, x1: float, y1: float, pad: float = 0.0) -> set[int]:
        out: set[int] = set()
        for c in self._cells(x0, y0, x1, y1, pad=pad):
            b = self._grid.get(c)
            if b:
                out.update(b)
        return out

    def nearest_crossing(
        self, a0: Pt2, a1: Pt2, *, skip_indices: set[int] | None = None
    ) -> tuple[float, Pt2, int] | None:
        best_t = 2.0
        best_pt: Pt2 | None = None
        best_idx = -1
        for idx in self.query(a0[0], a0[1], a1[0], a1[1], pad=2.0):
            if skip_indices and idx in skip_indices:
                continue
            s = self.segs[idx]
            hit = segment_intersection(a0, a1, s.p0, s.p1, eps=1e-5)
            if hit is not None:
                ta, _tb, pt = hit
                if 0.02 <= ta < best_t:
                    best_t = ta
                    best_pt = pt
                    best_idx = idx
        if best_pt is None:
            return None
        return (best_t, best_pt, best_idx)

    def too_close_parallel(
        self,
        pt: Pt2,
        tangent: Pt2,
        min_sep: float,
        *,
        skip_indices: set[int] | None = None,
        max_level: int = 3,
    ) -> bool:
        for idx in self.query(pt[0], pt[1], pt[0], pt[1], pad=min_sep + 2.0):
            if skip_indices and idx in skip_indices:
                continue
            s = self.segs[idx]
            if s.level > max_level:
                continue
            d, _, _ = point_to_segment_dist(pt[0], pt[1], s.p0[0], s.p0[1], s.p1[0], s.p1[1])
            if d < min_sep:
                sx, sy = norm2(s.p1[0] - s.p0[0], s.p1[1] - s.p0[1])
                dot = abs(sx * tangent[0] + sy * tangent[1])
                if dot > 0.68:  # roughly parallel (~< 47 deg)
                    return True
        return False


# ===========================================================================
# 3. Backbone Boulevards (Waterfront, Riverfront, Bridges & Perimeter Ring)
# ===========================================================================
def _add_polyline(
    grid: _SegGrid,
    pts: list[Pt2],
    *,
    level: int,
    width_m: float,
    sidewalk_m: float,
    kind: str,
    is_bridge: bool = False,
) -> list[int]:
    added: list[int] = []
    for i in range(len(pts) - 1):
        if dist2(pts[i], pts[i + 1]) < 2.0:
            continue
        added.append(
            grid.add(
                _RawSeg(
                    p0=pts[i],
                    p1=pts[i + 1],
                    level=level,
                    width_m=width_m,
                    sidewalk_m=sidewalk_m,
                    kind=kind,
                    is_bridge=is_bridge,
                )
            )
        )
    return added


def _build_waterfront_and_river_backbones(profile: CityProfile, grid: _SegGrid) -> list[Pt2]:
    """Builds the sweeping Crescent Bay Waterfront Boulevard, both Arden River Embankment Drives,
    4 cross-river arterial bridges, and a continuous organic urban perimeter ring!"""
    seed_pts: list[Pt2] = []
    xmin, ymin, xmax, ymax = profile.bounds_xy

    # 1. West & East Bay Waterfront Boulevards (hugging shore_y + 34m, breaking at Arden River mouth)
    west_bay: list[Pt2] = []
    east_bay: list[Pt2] = []
    x = xmin + 60.0
    while x <= xmax - 60.0:
        sy = profile.shore_y_fn(x)
        wy = sy + 36.0
        rsd = profile.river_dist_fn(x, wy)
        if profile.in_city_mask_fn(x, wy) and rsd > 26.0:
            if x < profile.river_x_fn(max(180.0, wy)):
                west_bay.append((x, wy))
            else:
                east_bay.append((x, wy))
        x += 34.0

    _add_polyline(grid, west_bay, level=1, width_m=22.0, sidewalk_m=4.5, kind="waterfront")
    _add_polyline(grid, east_bay, level=1, width_m=22.0, sidewalk_m=4.5, kind="waterfront")
    seed_pts.extend(west_bay[::3])
    seed_pts.extend(east_bay[::3])

    # 2. West & East Arden River Embankment Drives
    west_riv: list[Pt2] = []
    east_riv: list[Pt2] = []
    y = 220.0
    while y <= ymax - 80.0:
        rc = profile.river_x_fn(y)
        # Estimate local river half-width cleanly via river_dist_fn at center
        hw = max(32.0, -profile.river_dist_fn(rc, y))
        wx = rc - hw - 30.0
        ex = rc + hw + 30.0
        if profile.in_city_mask_fn(wx, y) and y > profile.shore_y_fn(wx) + 28.0:
            west_riv.append((wx, y))
        if profile.in_city_mask_fn(ex, y) and y > profile.shore_y_fn(ex) + 28.0:
            east_riv.append((ex, y))
        y += 34.0

    # Connect bay ends cleanly to river embankment starts so corners are closed!
    if west_bay and west_riv:
        west_riv.insert(0, west_bay[-1])
    if east_bay and east_riv:
        east_riv.insert(0, east_bay[0])

    _add_polyline(grid, west_riv, level=1, width_m=20.0, sidewalk_m=4.0, kind="riverfront")
    _add_polyline(grid, east_riv, level=1, width_m=20.0, sidewalk_m=4.0, kind="riverfront")
    seed_pts.extend(west_riv[::3])
    seed_pts.extend(east_riv[::3])

    # 3. Five Cross-Estuary Arterial Bridges tying West Capitol/Uptown <-> East Foundry/Starport into 1 network!
    for bridge_y in (420.0, 740.0, 1120.0, 1520.0, 1940.0):
        w_cand = [p for p in west_riv if abs(p[1] - bridge_y) < 75.0]
        e_cand = [p for p in east_riv if abs(p[1] - bridge_y) < 75.0]
        if w_cand and e_cand:
            pw = min(w_cand, key=lambda p: abs(p[1] - bridge_y))
            pe = min(e_cand, key=lambda p: abs(p[1] - bridge_y))
            _add_polyline(grid, [pw, pe], level=1, width_m=22.0, sidewalk_m=3.5, kind="bridge", is_bridge=True)
            seed_pts.append(pw)
            seed_pts.append(pe)

    # 4. Organic Perimeter Ring Boulevard around West Landmass & East Landmass
    def _trace_inland_perimeter(cx: float, cy: float, ang_start: float, ang_end: float, steps: int, side: str) -> list[Pt2]:
        ring: list[Pt2] = []
        for i in range(steps + 1):
            a = ang_start + (ang_end - ang_start) * (i / steps)
            dx, dy = math.cos(a), math.sin(a)
            hi = 3600.0
            last_in = 0.0
            r = 80.0
            while r <= hi:
                px, py = cx + r * dx, cy + r * dy
                ok = profile.in_city_mask_fn(px, py)
                if ok:
                    rc = profile.river_x_fn(max(180.0, py))
                    if side == "west" and px > rc - 38.0:
                        ok = False
                    if side == "east" and px < rc + 38.0:
                        ok = False
                if ok:
                    last_in = r
                elif last_in > 0.0 and r - last_in > 260.0:
                    break
                r += 34.0
            if last_in > 120.0:
                px, py = cx + (last_in - 16.0) * dx, cy + (last_in - 16.0) * dy
                if py > profile.shore_y_fn(px) + 52.0:
                    ring.append((px, py))
        return ring

    west_ring = _trace_inland_perimeter(-680.0, 820.0, math.radians(24.0), math.radians(216.0), 68, "west")
    if west_riv and west_ring:
        west_ring.insert(0, west_riv[-1])
    if west_bay and west_ring:
        west_ring.append(west_bay[0])
    _add_polyline(grid, west_ring, level=1, width_m=18.0, sidewalk_m=3.5, kind="arterial")

    east_ring = _trace_inland_perimeter(1640.0, 740.0, math.radians(-38.0), math.radians(110.0), 52, "east")
    if east_bay and east_ring:
        east_ring.insert(0, east_bay[-1])
    if east_riv and east_ring:
        east_ring.append(east_riv[-1])
    _add_polyline(grid, east_ring, level=1, width_m=18.0, sidewalk_m=3.5, kind="arterial")

    return seed_pts


# ===========================================================================
# 4. RK4 Streamline Tracer (Bidirectional, Auto-Snapping & Anti-Parallel)
# ===========================================================================
def _trace_streamline(
    profile: CityProfile,
    field: CityTensorField,
    grid: _SegGrid,
    start: Pt2,
    *,
    major: bool,
    level: int,
    width_m: float,
    sidewalk_m: float,
    kind: str,
    step_m: float,
    min_sep_m: float,
    max_steps: int,
) -> list[Pt2]:
    """Traces a streamline in BOTH directions from `start` until hitting an existing road or boundary."""
    if not profile.in_city_mask_fn(start[0], start[1]):
        return []
    init_dir = field.eigenvector(start[0], start[1], major=major)
    if grid.too_close_parallel(start, init_dir, min_sep_m * 0.72, max_level=level):
        return []

    def _trace_one(sign: float) -> list[Pt2]:
        pts: list[Pt2] = [start]
        cx, cy = start
        d_vec = (init_dir[0] * sign, init_dir[1] * sign)
        local_skips: set[int] = set()
        for step_i in range(max_steps):
            nx, ny, d_vec = field.rk4_step(cx, cy, d_vec, step_m, major=major)
            # Stop if crossing into water or outside city mask
            if profile.is_water_fn(nx, ny, 8.0, 12.0) or not profile.in_city_mask_fn(nx, ny):
                # Look slightly further to see if we cross the perimeter/waterfront edge cleanly
                hit = grid.nearest_crossing((cx, cy), (nx + d_vec[0] * step_m, ny + d_vec[1] * step_m))
                if hit is not None:
                    pts.append(hit[1])
                break
            # Check crossing an existing street segment!
            hit = grid.nearest_crossing((cx, cy), (nx, ny))
            if hit is not None and step_i >= 1:
                pts.append(hit[1])
                break
            # Anti-parallel spacing check (don't run parallel too close to existing same/higher-level road)
            if step_i >= 2 and grid.too_close_parallel((nx, ny), d_vec, min_sep_m, max_level=level):
                # Snap cleanly into a nearby road if one is right ahead, otherwise stop
                hit_ahead = grid.nearest_crossing((cx, cy), (nx + d_vec[0] * step_m * 1.4, ny + d_vec[1] * step_m * 1.4))
                if hit_ahead is not None:
                    pts.append(hit_ahead[1])
                break
            pts.append((nx, ny))
            cx, cy = nx, ny
            if step_i > 4 and dist2((cx, cy), start) < step_m * 1.1:
                pts.append(start)
                break
        return pts

    fwd = _trace_one(+1.0)
    bwd = _trace_one(-1.0)
    full = list(reversed(bwd[1:])) + fwd
    if len(full) < 2:
        return []
    # Require minimum meaningful span so tiny micro-stubs aren't emitted
    total_len = sum(dist2(full[i], full[i + 1]) for i in range(len(full) - 1))
    if total_len < max(26.0, step_m * 1.4):
        return []
    _add_polyline(grid, full, level=level, width_m=width_m, sidewalk_m=sidewalk_m, kind=kind)
    return full


# ===========================================================================
# 5. Exact Planarization, Vertex Snapping, Pruning & Grade-Clamped Elevations
# ===========================================================================
def _planarize_and_clean(profile: CityProfile, raw_segs: list[_RawSeg], snap_r: float = 11.0) -> RoadGraph:
    """Splits all segment crossings, merges nearby vertices, prunes ALL degree-1 dead ends,
    and retains the single connected metropolitan road graph."""
    # Spatial grid over raw_segs to find all pairwise intersections in O(N)
    sg = _SegGrid(cell_m=56.0)
    for s in raw_segs:
        sg.add(s)

    splits: list[list[float]] = [[0.0, 1.0] for _ in raw_segs]
    n_seg = len(raw_segs)
    for i in range(n_seg):
        si = raw_segs[i]
        cands = sg.query(si.p0[0], si.p0[1], si.p1[0], si.p1[1], pad=2.0)
        for j in cands:
            if j <= i:
                continue
            sj = raw_segs[j]
            hit = segment_intersection(si.p0, si.p1, sj.p0, sj.p1, eps=1e-5)
            if hit is not None:
                ta, tb, _pt = hit
                if 1e-4 < ta < 1.0 - 1e-4:
                    splits[i].append(ta)
                if 1e-4 < tb < 1.0 - 1e-4:
                    splits[j].append(tb)

    # Spatial vertex merger (grid-accelerated union/clustering within snap_r)
    v_coords: list[list[float]] = []  # [sum_x, sum_y, count, kind_prio, kind_str]
    v_grid: dict[tuple[int, int], list[int]] = {}

    def _get_or_merge_vertex(x: float, y: float, kind: str) -> int:
        gx, gy = int(math.floor(x / snap_r)), int(math.floor(y / snap_r))
        best_vid = -1
        best_d2 = snap_r * snap_r
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for vid in v_grid.get((gx + dx, gy + dy), ()):
                    vx = v_coords[vid][0] / v_coords[vid][2]
                    vy = v_coords[vid][1] / v_coords[vid][2]
                    d2 = (x - vx) ** 2 + (y - vy) ** 2
                    if d2 < best_d2:
                        best_d2 = d2
                        best_vid = vid
        if best_vid >= 0:
            v_coords[best_vid][0] += x
            v_coords[best_vid][1] += y
            v_coords[best_vid][2] += 1.0
            return best_vid
        vid = len(v_coords)
        v_coords.append([x, y, 1.0])
        v_grid.setdefault((gx, gy), []).append(vid)
        return vid

    # Emit split edges between snapped vertices, deduplicating (u, v) by keeping highest-class road
    edge_map: dict[tuple[int, int], tuple[int, float, float, str, bool]] = {}
    for i, s in enumerate(raw_segs):
        ts = sorted(set(round(t, 5) for t in splits[i]))
        dx, dy = s.p1[0] - s.p0[0], s.p1[1] - s.p0[1]
        for k in range(len(ts) - 1):
            t0, t1 = ts[k], ts[k + 1]
            if t1 - t0 < 1e-4:
                continue
            p0 = (s.p0[0] + t0 * dx, s.p0[1] + t0 * dy)
            p1 = (s.p0[0] + t1 * dx, s.p0[1] + t1 * dy)
            u = _get_or_merge_vertex(p0[0], p0[1], s.kind)
            v = _get_or_merge_vertex(p1[0], p1[1], s.kind)
            if u == v:
                continue
            key = (u, v) if u < v else (v, u)
            prev = edge_map.get(key)
            if prev is None or s.level < prev[0] or (s.is_bridge and not prev[4]):
                edge_map[key] = (s.level, s.width_m, s.sidewalk_m, s.kind, s.is_bridge)

    nodes: dict[int, RoadNode] = {}
    for vid, vc in enumerate(v_coords):
        nx, ny = vc[0] / vc[2], vc[1] / vc[2]
        nodes[vid] = RoadNode(node_id=vid, x=nx, y=ny, z=profile.elevation_fn(nx, ny))

    edges: dict[int, RoadEdge] = {}
    eid_counter = 0
    for (u, v), (lvl, w_m, sw_m, kind, is_br) in edge_map.items():
        # Verify non-bridge edges don't accidentally cut through deep water
        nu, nv = nodes[u], nodes[v]
        mx, my = 0.5 * (nu.x + nv.x), 0.5 * (nu.y + nv.y)
        if not is_br and profile.is_water_fn(mx, my, 2.0, 2.0):
            continue
        L = dist2((nu.x, nu.y), (nv.x, nv.y))
        if L < 4.0:
            continue
        e = RoadEdge(
            edge_id=eid_counter,
            u=u,
            v=v,
            level=lvl,
            width_m=w_m,
            sidewalk_m=sw_m,
            kind=kind,
            is_bridge=is_br,
            length_m=L,
        )
        edges[eid_counter] = e
        nodes[u].adj.append(eid_counter)
        nodes[v].adj.append(eid_counter)
        eid_counter += 1

    # Iterative degree-1 leaf pruning -> ZERO dangling street stubs by construction!
    pruned_edges = 0
    q = deque(nid for nid, n in nodes.items() if len(n.adj) == 1)
    while q:
        nid = q.popleft()
        n = nodes.get(nid)
        if n is None or len(n.adj) != 1:
            continue
        eid = n.adj[0]
        e = edges.pop(eid, None)
        if e is None:
            n.adj.clear()
            continue
        pruned_edges += 1
        other = e.v if e.u == nid else e.u
        n.adj.clear()
        if other in nodes and eid in nodes[other].adj:
            nodes[other].adj.remove(eid)
            if len(nodes[other].adj) == 1:
                q.append(other)

    # Keep only the single largest connected component (guaranteeing 100% city-wide connectivity!)
    visited: set[int] = set()
    best_comp: set[int] = set()
    for nid, n in nodes.items():
        if not n.adj or nid in visited:
            continue
        comp: set[int] = set()
        dq = deque([nid])
        visited.add(nid)
        while dq:
            cur = dq.popleft()
            comp.add(cur)
            for eid in nodes[cur].adj:
                e = edges[eid]
                nxt = e.v if e.u == cur else e.u
                if nxt not in visited:
                    visited.add(nxt)
                    dq.append(nxt)
        if len(comp) > len(best_comp):
            best_comp = comp

    nodes = {nid: n for nid, n in nodes.items() if nid in best_comp}
    edges = {eid: e for eid, e in edges.items() if e.u in best_comp and e.v in best_comp}
    for n in nodes.values():
        n.adj = [eid for eid in n.adj if eid in edges]

    # Smooth terrain-conforming vertex elevation & enforce max street grade (<= 8% drivable; steeper -> stair street)
    for n in nodes.values():
        has_bridge = any(edges[eid].is_bridge for eid in n.adj)
        base_z = profile.elevation_fn(n.x, n.y)
        n.z = max(7.2, base_z) if has_bridge else max(3.2, base_z)

    # 16 passes of terrain-tethered Laplacian smoothing + 8% grade relaxation on arterials/secondaries
    for _ in range(16):
        new_z: dict[int, float] = {}
        for nid, n in nodes.items():
            if not n.adj:
                new_z[nid] = n.z
                continue
            has_br = any(edges[eid].is_bridge for eid in n.adj)
            target = max(7.2, profile.elevation_fn(n.x, n.y)) if has_br else max(3.2, profile.elevation_fn(n.x, n.y))
            acc = target * 0.45
            wsum = 0.45
            for eid in n.adj:
                e = edges[eid]
                other = nodes[e.v if e.u == nid else e.u]
                w = 1.6 if e.level == 1 else (1.0 if e.level == 2 else 0.7)
                dz = other.z - n.z
                max_dz = 0.075 * max(8.0, e.length_m)
                clamped_other = n.z + max(-max_dz, min(max_dz, dz))
                acc += w * (0.5 * other.z + 0.5 * clamped_other)
                wsum += w
            new_z[nid] = max(7.2 if has_br else 3.2, acc / wsum)
        for nid, zval in new_z.items():
            nodes[nid].z = round(zval, 2)

    # Final grade measurement & hillside stair tagging (strictly <= 7.9% on all drivable streets!)
    for _pass in range(40):
        changed = False
        for e in edges.values():
            nu, nv = nodes[e.u], nodes[e.v]
            L = max(1.0, dist2((nu.x, nu.y), (nv.x, nv.y)))
            e.length_m = round(L, 2)
            g = abs(nv.z - nu.z) / L
            if g > 0.076 and (e.level == 1 or e.is_bridge):
                mid_z = 0.5 * (nu.z + nv.z)
                cap = 0.068 * L * 0.5
                sgn = 1.0 if nv.z >= nu.z else -1.0
                nu.z = round(max(3.2, mid_z - sgn * cap), 2)
                nv.z = round(max(3.2, mid_z + sgn * cap), 2)
                changed = True
        if not changed:
            break

    stair_streets = 0
    max_drivable_grade = 0.0
    for e in edges.values():
        nu, nv = nodes[e.u], nodes[e.v]
        L = max(1.0, dist2((nu.x, nu.y), (nv.x, nv.y)))
        e.length_m = round(L, 2)
        g = abs(nv.z - nu.z) / L
        e.grade = round(g, 4)
        if g > 0.079 and not e.is_bridge:
            e.is_stair_street = True
            e.kind = "hillside_stair"
            stair_streets += 1
        elif e.grade > max_drivable_grade:
            max_drivable_grade = e.grade

    # Intersection degree statistics
    deg_counts: dict[int, int] = {}
    for n in nodes.values():
        d = len(n.adj)
        deg_counts[d] = deg_counts.get(d, 0) + 1

    stats = {
        "nodes": len(nodes),
        "edges": len(edges),
        "arterial_edges": sum(1 for e in edges.values() if e.level == 1),
        "secondary_edges": sum(1 for e in edges.values() if e.level == 2),
        "tertiary_edges": sum(1 for e in edges.values() if e.level == 3),
        "bridges": sum(1 for e in edges.values() if e.is_bridge),
        "hillside_stair_streets": stair_streets,
        "dangling_degree_1_nodes": deg_counts.get(1, 0),
        "degree_histogram": deg_counts,
        "pruned_dead_end_edges": pruned_edges,
        "max_drivable_grade_pct": round(max_drivable_grade * 100.0, 2),
        "total_road_length_km": round(sum(e.length_m for e in edges.values()) / 1000.0, 2),
    }
    return RoadGraph(nodes=nodes, edges=edges, stats=stats)


def _add_clipped_straight_line(
    profile: CityProfile,
    grid: _SegGrid,
    p0: Pt2,
    p1: Pt2,
    *,
    zone_fn: Any,
    level: int,
    width_m: float,
    sidewalk_m: float,
    kind: str,
    step_m: float = 20.0,
    skip_boxes: list[tuple[float, float, float, float]] | None = None,
) -> None:
    """Emits a crisp straight structural street polyline clipped strictly to dry land, `zone_fn`,
    and outside any reserved monumental superblock `skip_boxes` (so 160-200m superblocks stay intact!)."""
    L = dist2(p0, p1)
    if L < 24.0:
        return
    ux, uy = (p1[0] - p0[0]) / L, (p1[1] - p0[1]) / L
    n_steps = max(2, int(L / step_m))
    run: list[Pt2] = []

    def _flush() -> None:
        if len(run) >= 2:
            # Extend start/end slightly to cleanly cross & snap into boundary streets (waterfront/river/seam)!
            ext0 = (run[0][0] - ux * 18.0, run[0][1] - uy * 18.0)
            ext1 = (run[-1][0] + ux * 18.0, run[-1][1] + uy * 18.0)
            h0 = grid.nearest_crossing(run[0], ext0)
            h1 = grid.nearest_crossing(run[-1], ext1)
            pts = list(run)
            if h0 is not None:
                pts.insert(0, h0[1])
            if h1 is not None:
                pts.append(h1[1])
            if sum(dist2(pts[i], pts[i + 1]) for i in range(len(pts) - 1)) >= 28.0:
                _add_polyline(grid, pts, level=level, width_m=width_m, sidewalk_m=sidewalk_m, kind=kind)
        run.clear()

    for i in range(n_steps + 1):
        t = (i / n_steps) * L
        x = p0[0] + ux * t
        y = p0[1] + uy * t
        inside = (
            profile.in_city_mask_fn(x, y)
            and not profile.is_water_fn(x, y, 10.0, 14.0)
            and zone_fn(x, y)
        )
        if inside and skip_boxes:
            for bx0, by0, bx1, by1 in skip_boxes:
                if bx0 < x < bx1 and by0 < y < by1:
                    inside = False
                    break
        if inside:
            run.append((x, y))
        else:
            _flush()
    _flush()


def _emit_structural_rect_grid(
    profile: CityProfile,
    grid: _SegGrid,
    *,
    origin: Pt2,
    yaw_deg: float,
    u_range: tuple[float, float],
    v_range: tuple[float, float],
    art_step_m: float,
    sec_step_m: float,
    zone_fn: Any,
    skip_boxes_sec: list[tuple[float, float, float, float]] | None = None,
) -> None:
    """Emits a crisp straight orthogonal architectural grid (arterials + secondary streets) rotated by `yaw_deg`."""
    ang = math.radians(yaw_deg)
    ca, sa = math.cos(ang), math.sin(ang)
    ox, oy = origin

    def _to_world(u: float, v: float) -> Pt2:
        return (ox + u * ca - v * sa, oy + u * sa + v * ca)

    # 1. Primary Arterial Grid Lines (every art_step_m, e.g. 240m -> 3x 80m blocks!)
    n_u0 = int(math.floor(u_range[0] / sec_step_m))
    n_u1 = int(math.ceil(u_range[1] / sec_step_m))
    n_v0 = int(math.floor(v_range[0] / sec_step_m))
    n_v1 = int(math.ceil(v_range[1] / sec_step_m))
    art_every = max(2, int(round(art_step_m / sec_step_m)))

    for iu in range(n_u0, n_u1 + 1):
        u = iu * sec_step_m
        is_art = (iu % art_every == 0)
        _add_clipped_straight_line(
            profile, grid, _to_world(u, v_range[0]), _to_world(u, v_range[1]),
            zone_fn=zone_fn,
            level=1 if is_art else 2,
            width_m=20.0 if is_art else 12.0,
            sidewalk_m=3.8 if is_art else 2.6,
            kind="arterial" if is_art else "secondary",
            step_m=24.0,
            skip_boxes=None if is_art else skip_boxes_sec,
        )

    for iv in range(n_v0, n_v1 + 1):
        v = iv * sec_step_m
        is_art = (iv % art_every == 0)
        _add_clipped_straight_line(
            profile, grid, _to_world(u_range[0], v), _to_world(u_range[1], v),
            zone_fn=zone_fn,
            level=1 if is_art else 2,
            width_m=20.0 if is_art else 12.0,
            sidewalk_m=3.8 if is_art else 2.6,
            kind="arterial" if is_art else "secondary",
            step_m=24.0,
            skip_boxes=None if is_art else skip_boxes_sec,
        )


def _build_landlocked_sector_road_graph(profile: CityProfile, field: CityTensorField, grid: _SegGrid) -> None:
    """Profile-driven road generator for landlocked / ecumenopolis multi-core sectors:
    traces a closed octagonal/circular outer ring boulevard from `in_city_mask_fn`,
    emits orthogonal + angled district grids across full `bounds_xy` with dynamic
    superblocks around `skyline_pockets`, and adds hub-linking grand diagonal avenues."""
    xmin, ymin, xmax, ymax = profile.bounds_xy
    cx0 = 0.5 * (xmin + xmax)
    cy0 = 0.5 * (ymin + ymax)
    rmax = max(xmax - xmin, ymax - ymin) * 0.62

    # 1. Closed perimeter ring boulevard hugging `in_city_mask_fn`
    ring_pts: list[Pt2] = []
    n_ring = 96
    for i in range(n_ring):
        ang = 2.0 * math.pi * (i / n_ring)
        dx, dy = math.cos(ang), math.sin(ang)
        last_in = 0.0
        r = 120.0
        while r <= rmax:
            px, py = cx0 + r * dx, cy0 + r * dy
            if profile.in_city_mask_fn(px, py):
                last_in = r
            elif last_in > 0.0 and r - last_in > 180.0:
                break
            r += 24.0
        if last_in > 240.0:
            ring_pts.append((cx0 + (last_in - 18.0) * dx, cy0 + (last_in - 18.0) * dy))
    if len(ring_pts) >= 8:
        ring_pts.append(ring_pts[0])
        _add_polyline(grid, ring_pts, level=1, width_m=22.0, sidewalk_m=4.0, kind="arterial")

    # 2. Inner Citadel Ring Boulevard (r = 460m) framing the dominant central megacore
    inner_ring: list[Pt2] = []
    for i in range(48):
        ang = 2.0 * math.pi * (i / 48)
        inner_ring.append((cx0 + 460.0 * math.cos(ang), cy0 + 460.0 * math.sin(ang)))
    inner_ring.append(inner_ring[0])
    _add_polyline(grid, inner_ring, level=1, width_m=20.0, sidewalk_m=3.8, kind="arterial")

    # 3. Dynamic Monument / Skyscraper Pocket Superblock Reservations (from profile.skyline_pockets!)
    pocket_superblocks: list[tuple[float, float, float, float]] = []
    for p in profile.skyline_pockets:
        r_sb = 240.0 if p.is_dominant_core else 175.0
        pocket_superblocks.append((p.cx - r_sb, p.cy - r_sb, p.cx + r_sb, p.cy + r_sb))

    # 4. Full-extent structural district grids:
    #    - SE Foundry Sector (+15° angled industrial grid)
    #    - NW Corporate Triad (-15° angled corporate grid)
    #    - Main Central Citadel + NE Hab Stacks + SW Neon Undercity (crisp 0° orthogonal grid)
    def _is_se_foundry(x: float, y: float) -> bool:
        return x > 480.0 and y < -180.0

    def _is_nw_triad(x: float, y: float) -> bool:
        return x < -480.0 and y > 180.0

    def _is_main_sector(x: float, y: float) -> bool:
        return not _is_se_foundry(x, y) and not _is_nw_triad(x, y)

    _emit_structural_rect_grid(
        profile, grid,
        origin=(0.0, 0.0),
        yaw_deg=0.0,
        u_range=(xmin - 120.0, xmax + 120.0),
        v_range=(ymin - 120.0, ymax + 120.0),
        art_step_m=240.0,
        sec_step_m=120.0,
        zone_fn=_is_main_sector,
        skip_boxes_sec=pocket_superblocks,
    )
    _emit_structural_rect_grid(
        profile, grid,
        origin=(860.0, -520.0),
        yaw_deg=+15.0,
        u_range=(-900.0, 1100.0),
        v_range=(-1100.0, 900.0),
        art_step_m=240.0,
        sec_step_m=120.0,
        zone_fn=_is_se_foundry,
        skip_boxes_sec=pocket_superblocks,
    )
    _emit_structural_rect_grid(
        profile, grid,
        origin=(-820.0, 560.0),
        yaw_deg=-15.0,
        u_range=(-1100.0, 900.0),
        v_range=(-900.0, 1100.0),
        art_step_m=240.0,
        sec_step_m=120.0,
        zone_fn=_is_nw_triad,
        skip_boxes_sec=pocket_superblocks,
    )

    # 5. Clean seam avenues + Grand Diagonal Boulevards linking all 4 quadrant megacores through Citadel!
    always_in = lambda x, y: True
    grand_diags = [
        ((480.0, -1580.0), (480.0, -180.0)),
        ((480.0, -180.0), (1580.0, -180.0)),
        ((-480.0, 180.0), (-480.0, 1580.0)),
        ((-1580.0, 180.0), (-480.0, 180.0)),
        ((-1380.0, -1180.0), (1380.0, 1180.0)),
        ((-1380.0, 1180.0), (1380.0, -1180.0)),
    ]
    for dp0, dp1 in grand_diags:
        _add_clipped_straight_line(
            profile, grid, dp0, dp1,
            zone_fn=always_in,
            level=1,
            width_m=20.0,
            sidewalk_m=3.8,
            kind="arterial",
            step_m=22.0,
            skip_boxes=pocket_superblocks,
        )


# ===========================================================================
# 6. Public Entry Point: Build Structural Grid + Off-Grid Diagonal Road Graph
# ===========================================================================
def build_tensor_road_graph(profile: CityProfile) -> RoadGraph:
    """Builds Stage 1's structural straight rectangular district grids punctuated by
    deliberate Broadway-style off-grid diagonal avenues, curving waterfront quays,
    5 river bridges, and occasional organic hillside cut-throughs (0 dangling stubs!)."""
    rng = random.Random(profile.seed + 101)
    field = CityTensorField(profile)
    grid = _SegGrid(cell_m=48.0)

    if profile.city_id != "meridian_next_v2":
        _build_landlocked_sector_road_graph(profile, field, grid)
        return _planarize_and_clean(profile, grid.segs, snap_r=9.5)

    # Step 1: Curving Crescent Bay Waterfront Quay Boulevards, Arden River Drives, 5 Bridges & Perimeter Ring
    _build_waterfront_and_river_backbones(profile, grid)

    # Reserve crisp oversized rectilinear Monument & Skyline Pocket Superblocks so 140m Capitol,
    # 156x143m Aspire Loop Arch ("hole in middle"!), 196x196m Corporate Ziggurat, and 68-108m pocket
    # skyscrapers + 48x50m urban mid-rises sit 100% natively inside straight rectangular blocks!
    downtown_superblock_boxes = [
        (-80.0, 320.0, 150.0, 560.0),     # Capitol Dome Monumental Block (230x240m)
        (165.0, 390.0, 405.0, 630.0),    # Aspire Loop Arch #1 ("hole in middle"!) Superblock
        (-320.0, 390.0, -85.0, 630.0),   # Aspire Loop Arch #2 Superblock
        (-75.0, 640.0, 160.0, 880.0),    # Corporate Ziggurat #1 Superblock
        (410.0, 390.0, 645.0, 630.0),    # Corporate Ziggurat #2 / Grand Central Superblock
        (165.0, 640.0, 405.0, 880.0),    # Downtown Central Skyscraper/Biodome Superblock
        (-1280.0, 380.0, -840.0, 780.0), # Midtown West High-Rise Pocket Superblocks
        (40.0, 1140.0, 440.0, 1460.0),   # Uptown North Skygarden Pocket Superblocks
    ]
    east_superblock_boxes = [
        (1060.0, 780.0, 1540.0, 1140.0),  # Grand Starport Apron & Trade Towers Superblocks
        (1140.0, 80.0, 1560.0, 420.0),    # East Foundry Industrial Megatower Superblocks
    ]

    # Geographic zone predicates (clean seam boundaries along Arden River & Hillside Ridge!)
    def _is_west_main(x: float, y: float) -> bool:
        rc = profile.river_x_fn(max(180.0, y))
        if x >= rc - 22.0:
            return False
        # Northwest Hillside angled terrace district sits above the ridge seam line
        if y > 1440.0 - 0.12 * (x + 600.0) and x < -180.0:
            return False
        return True

    def _is_nw_hillside(x: float, y: float) -> bool:
        rc = profile.river_x_fn(max(180.0, y))
        if x >= rc - 22.0:
            return False
        return y >= 1410.0 - 0.12 * (x + 600.0) and x < -150.0

    def _is_east_bank(x: float, y: float) -> bool:
        rc = profile.river_x_fn(max(180.0, y))
        return x > rc + 22.0

    # Step 2A: Zone A — Central Downtown, Midtown, Neon Market, Uptown & West Harbor (Crisp 0° Straight Rectilinear Grid!)
    # 240m Arterial Boulevards + 120m Secondary Streets -> crisp 120x120m structural blocks (~102x102m buildable!)
    # Perfectly sized for 48m urb_dense_midrise_row / urb_courtyard_block + 32m cdi midrises + skyscrapers!
    _emit_structural_rect_grid(
        profile, grid,
        origin=(-80.0, 160.0),
        yaw_deg=0.0,
        # The western bank bends east beyond X=1,700 m upstream. Continue
        # to the actual river clip. Stopping at X=1,200 created a 72 ha
        # shelf with 815 buildings and a single 1.7 km retaining wall.
        u_range=(-3600.0, 2160.0),
        v_range=(-960.0, 2640.0),
        art_step_m=240.0,
        sec_step_m=120.0,
        zone_fn=_is_west_main,
        skip_boxes_sec=downtown_superblock_boxes,
    )

    # Step 2B: Zone B — East Foundry & Grand Starport (Crisp +12° Angled Straight Structural Grid!)
    _emit_structural_rect_grid(
        profile, grid,
        origin=(1280.0, 260.0),
        yaw_deg=+12.0,
        u_range=(-720.0, 2520.0),
        v_range=(-1100.0, 2500.0),
        art_step_m=248.0,
        sec_step_m=124.0,
        zone_fn=_is_east_bank,
        skip_boxes_sec=east_superblock_boxes,
    )

    # Step 2C: Zone C — Northwest Hillside Old-Town Crest (Crisp -14° Angled Structural Terrace Grid!)
    _emit_structural_rect_grid(
        profile, grid,
        origin=(-900.0, 1760.0),
        yaw_deg=-14.0,
        u_range=(-2400.0, 1100.0),
        v_range=(-760.0, 1100.0),
        art_step_m=228.0,
        sec_step_m=114.0,
        zone_fn=_is_nw_hillside,
    )

    # Step 3: Deliberate Off-Grid Broadway-Style Diagonal Avenues (creating dynamic Flatiron wedges & hub shortcuts,
    # while preserving our Downtown Monument Superblocks intact!)
    offgrid_diagonals = [
        # Meridian Broadway: West Harbor Quay -> Midtown South -> Capitol West Edge -> Uptown East
        ((-1560.0, 180.0), (-320.0, 400.0), _is_west_main, downtown_superblock_boxes),
        ((-320.0, 400.0), (-80.0, 880.0), _is_west_main, downtown_superblock_boxes),
        ((-80.0, 880.0), (500.0, 1680.0), _is_west_main, downtown_superblock_boxes),
        # Saffron Market Diagonal: West Ridge -> Neon Market -> Midtown South -> Waterfront
        ((-1620.0, 960.0), (-420.0, 740.0), _is_west_main, downtown_superblock_boxes),
        ((-420.0, 740.0), (-80.0, 320.0), _is_west_main, downtown_superblock_boxes),
        # East Foundry <-> Starport Diagonal Spine
        ((1280.0, 260.0), (1480.0, 1600.0), _is_east_bank, east_superblock_boxes),
        ((1240.0, 940.0), (2080.0, 820.0), _is_east_bank, east_superblock_boxes),
        # Hillside Ridge Seam Boulevard cleanly stitching Zone A (0°) and Zone C (-14°)
        ((-2400.0, 1656.0), (-180.0, 1390.0), lambda x, y: x < profile.river_x_fn(max(180.0, y)) - 22.0, None),
    ]
    for dp0, dp1, zfn, sbox in offgrid_diagonals:
        _add_clipped_straight_line(
            profile, grid, dp0, dp1,
            zone_fn=zfn,
            level=1,
            width_m=20.0,
            sidewalk_m=3.8,
            kind="arterial",
            step_m=22.0,
            skip_boxes=sbox,
        )

    # Step 4: Occasional Non-Uniform Curving Local Lanes (only ~12 organic coastal/hillside accent streets
    # so the city reads as crisp structural rectangular blocks with tasteful organic variety here and there!)
    accent_seeds = [
        (-1340.0, 220.0), (-1180.0, 260.0), (-1780.0, 280.0),  # West Cove Harbor coastal curves
        (-740.0, 1460.0), (-460.0, 1540.0), (-1120.0, 1620.0), # Hillside Old-Town ridge curves
        (1640.0, 220.0), (1920.0, 280.0),                      # East Foundry dockside curves
    ]
    for sx, sy in accent_seeds:
        if profile.in_city_mask_fn(sx, sy):
            _trace_streamline(
                profile, field, grid, (sx, sy),
                major=True, level=3, width_m=10.0, sidewalk_m=2.2,
                kind="tertiary", step_m=16.0, min_sep_m=48.0, max_steps=18,
            )

    return _planarize_and_clean(profile, grid.segs, snap_r=9.5)
