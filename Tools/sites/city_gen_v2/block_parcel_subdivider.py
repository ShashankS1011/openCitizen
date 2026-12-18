"""Stage 2 — Exact Half-Edge Planar Cycle Extraction & Recursive OBB Parcel Subdivision (`block_parcel_subdivider.py`).

Extracts EVERY closed planar city block directly from `RoadGraph`, computes exact
right-of-way polygon insets, assigns smooth organic district + micro-neighborhood zoning,
and recursively subdivides blocks along street-frontage OBB axes into varied buildable parcels
(Vanegas et al. 2012) while reserving interior courtyard & residual plaza zones.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, field
from typing import Any

from .city_profile import CityProfile, DistrictSeed
from .geom2d import (
    Poly2,
    Pt2,
    clean_polygon,
    clip_poly_halfplane,
    dist2,
    ensure_ccw,
    inset_polygon,
    norm2,
    point_in_poly,
    point_to_segment_dist,
    poly_centroid,
    poly_longest_edge_angle,
    poly_obb_along_angle,
    poly_signed_area,
)
from .tensor_road_graph import RoadGraph


@dataclass
class ParcelSpec:
    parcel_id: str
    block_id: int
    poly: Poly2
    centroid: Pt2
    area_m2: float
    frontage_angle_deg: float
    frontage_edge: tuple[Pt2, Pt2]
    width_u: float
    depth_v: float
    district_id: str
    role: str = "buildable"  # "buildable" | "pocket_park" | "civic_plaza" | "landmark"
    elevation_z: float = 3.2


@dataclass
class CityBlock:
    block_id: int
    outer_poly: Poly2        # exact road-centerline polygon (CCW)
    buildable_poly: Poly2    # inset by exact street half-widths + sidewalks (CCW)
    edge_ids: list[int]
    centroid: Pt2
    outer_area_m2: float
    buildable_area_m2: float
    elevation_z: float
    z_min: float
    z_max: float
    district_id: str
    alley_vibe: str
    palette: str
    wealth: float
    grunge: float
    industrial: float
    verticality: float
    greenness: float
    shape_class: str         # "rect_like" | "trapezoid" | "wedge_triangle" | "organic_curved"
    parcels: list[ParcelSpec] = field(default_factory=list)
    is_hero_reserved: bool = False


# ===========================================================================
# 1. Exact Half-Edge Planar Face Extraction (Minimal CCW Cycles)
# ===========================================================================
def extract_planar_blocks(profile: CityProfile, graph: RoadGraph) -> list[tuple[Poly2, list[int], list[float], list[float]]]:
    """Extracts all bounded interior planar faces from `RoadGraph`.

    Returns list of `(outer_poly_ccw, edge_ids, edge_insets, vertex_zs)`.
    """
    # Build CCW-sorted outgoing half-edge list at every node
    # Half-edge is `(u, v, eid)`
    out_sorted: dict[int, list[tuple[float, int, int]]] = {}
    for nid, node in graph.nodes.items():
        lst: list[tuple[float, int, int]] = []
        for eid in node.adj:
            e = graph.edges[eid]
            other = e.v if e.u == nid else e.u
            onode = graph.nodes[other]
            ang = math.atan2(onode.y - node.y, onode.x - node.x)
            lst.append((ang, other, eid))
        lst.sort(key=lambda t: t[0])
        out_sorted[nid] = lst

    # Index lookup: (u, v) -> index in out_sorted[u]
    pos_index: dict[tuple[int, int], int] = {}
    for u, lst in out_sorted.items():
        for idx, (_ang, v, _eid) in enumerate(lst):
            pos_index[(u, v)] = idx

    visited_he: set[tuple[int, int]] = set()
    faces: list[tuple[Poly2, list[int], list[float], list[float]]] = []

    for u, lst in out_sorted.items():
        for _ang, v, eid in lst:
            he = (u, v)
            if he in visited_he:
                continue
            ring_nodes: list[int] = []
            ring_eids: list[int] = []
            cur_u, cur_v, cur_eid = u, v, eid
            guard = 0
            closed = False
            while guard < 420:
                guard += 1
                if (cur_u, cur_v) in visited_he:
                    break
                visited_he.add((cur_u, cur_v))
                ring_nodes.append(cur_u)
                ring_eids.append(cur_eid)
                # At cur_v, find twin (cur_v -> cur_u) in out_sorted[cur_v], then pick previous CCW edge
                # (taking the sharpest left turn keeps interior faces strictly CCW with positive area!)
                twin_idx = pos_index.get((cur_v, cur_u))
                if twin_idx is None:
                    break
                nbrs = out_sorted[cur_v]
                nxt_idx = (twin_idx - 1) % len(nbrs)
                _, nxt_v, nxt_eid = nbrs[nxt_idx]
                cur_u, cur_v, cur_eid = cur_v, nxt_v, nxt_eid
                if cur_u == u and cur_v == v:
                    closed = True
                    break

            if not closed or len(ring_nodes) < 3:
                continue

            poly = [(graph.nodes[n].x, graph.nodes[n].y) for n in ring_nodes]
            area = poly_signed_area(poly)
            # Positive signed area = bounded interior CCW face; negative = outer unbounded boundary or bridge loop
            if area < 320.0 or area > 980_000.0:
                continue

            cx, cy = poly_centroid(poly)
            # Drop water/estuary faces (e.g. polygons enclosed between bridges and riverbanks!)
            if profile.is_water_fn(cx, cy, 2.0, 2.0):
                continue
            if sum(1 for reid in ring_eids if graph.edges[reid].is_bridge) >= 2:
                continue

            insets = [0.5 * graph.edges[reid].width_m + graph.edges[reid].sidewalk_m for reid in ring_eids]
            vzs = [graph.nodes[n].z for n in ring_nodes]
            faces.append((poly, ring_eids, insets, vzs))

    return faces


# ===========================================================================
# 2. Smooth Organic District & Micro-Neighborhood Zoning
# ===========================================================================
def sample_micro_zoning(
    profile: CityProfile, x: float, y: float, rng: random.Random
) -> tuple[DistrictSeed, float, float, float, float, float]:
    """Smoothly blends district traits with organic multi-frequency waves + micro-jitter."""
    best_d = profile.districts[0]
    best_w = -1.0
    w_sum = 0.0
    wealth = grunge = ind = vert = green = 0.0

    for d in profile.districts:
        # Respect river estuary so east industrial foundry doesn't bleed across water into Capitol
        rc = profile.river_x_fn(max(180.0, y))
        same_bank = (x < rc) == (d.cx < profile.river_x_fn(max(180.0, d.cy)))
        bank_mult = 1.0 if same_bank else 0.14
        dist = math.hypot(x - d.cx, y - d.cy)
        w = bank_mult * math.exp(-min(40.0, (dist / (d.radius_m * 0.92)) ** 2)) + 1e-5
        if w > best_w:
            best_w = w
            best_d = d
        w_sum += w
        wealth += w * d.wealth
        grunge += w * d.grunge
        ind += w * d.industrial
        vert += w * d.verticality
        green += w * d.greenness

    inv = 1.0 / max(1e-6, w_sum)
    # Add smooth organic neighborhood pockets + subtle per-block individuality
    wave = 0.08 * math.sin(x / 190.0 + 0.7 * math.cos(y / 170.0))
    j = lambda: rng.uniform(-0.06, 0.06)
    clamp = lambda v: max(0.0, min(1.0, v))
    return (
        best_d,
        clamp(wealth * inv + wave + j()),
        clamp(grunge * inv - wave + j()),
        clamp(ind * inv + j()),
        clamp(vert * inv + 0.5 * wave + j()),
        clamp(green * inv + j()),
    )


def _classify_block_shape(poly: Poly2) -> str:
    """Counts significant architectural corners (turn angle > 22 deg) so curved streamlines don't mask triangles/quads."""
    corners: list[Pt2] = []
    n = len(poly)
    for i in range(n):
        p0 = poly[(i - 1) % n]
        p1 = poly[i]
        p2 = poly[(i + 1) % n]
        u = norm2(p1[0] - p0[0], p1[1] - p0[1])
        v = norm2(p2[0] - p1[0], p2[1] - p1[1])
        dot = max(-1.0, min(1.0, u[0] * v[0] + u[1] * v[1]))
        if math.degrees(math.acos(dot)) > 22.0:
            corners.append(p1)
    k = len(corners)
    if k <= 3:
        return "wedge_triangle"
    if k == 4:
        t0 = norm2(corners[1][0] - corners[0][0], corners[1][1] - corners[0][1])
        t2 = norm2(corners[3][0] - corners[2][0], corners[3][1] - corners[2][1])
        if abs(t0[0] * t2[0] + t0[1] * t2[1]) > 0.93:
            return "rect_like"
        return "trapezoid"
    if k == 5:
        return "trapezoid"
    return "organic_curved"


# ===========================================================================
# 3. Recursive OBB Street-Frontage Parcel Subdivision (Vanegas et al. 2012)
# ===========================================================================
def _best_street_frontage(parcel_poly: Poly2, block_outer: Poly2) -> tuple[float, tuple[Pt2, Pt2]]:
    """Finds the parcel edge closest to the outer bounding street so buildings face the street flush!"""
    best_score = 1e18
    best_edge = (parcel_poly[0], parcel_poly[1])
    best_ang = poly_longest_edge_angle(parcel_poly)
    n = len(parcel_poly)
    m = len(block_outer)
    for i in range(n):
        a = parcel_poly[i]
        b = parcel_poly[(i + 1) % n]
        L = dist2(a, b)
        if L < 5.0:
            continue
        mx, my = 0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])
        # Minimum distance to any outer street edge
        min_d = 1e18
        for j in range(m):
            oa = block_outer[j]
            ob = block_outer[(j + 1) % m]
            d, _, _ = point_to_segment_dist(mx, my, oa[0], oa[1], ob[0], ob[1])
            if d < min_d:
                min_d = d
        # Prefer edges right on the street frontage AND reasonably long
        score = min_d - 0.12 * min(35.0, L)
        if score < best_score:
            best_score = score
            best_edge = (a, b)
            best_ang = math.atan2(b[1] - a[1], b[0] - a[0])
    return (math.degrees(best_ang), best_edge)


def _subdivide_polygon_obb(
    poly: Poly2,
    rng: random.Random,
    *,
    min_side_m: float,
    max_side_m: float,
    min_area_m2: float,
    depth: int = 0,
    max_depth: int = 7,
) -> list[Poly2]:
    """Recursively splits a polygon along its longer OBB axis with controlled organic split ratios."""
    poly = clean_polygon(poly, 0.35)
    if len(poly) < 3:
        return []
    area = poly_signed_area(poly)
    if area < min_area_m2:
        return [poly] if area >= 70.0 else []

    ang = poly_longest_edge_angle(poly)
    cx, cy, wu, dv, u0, v0 = poly_obb_along_angle(poly, ang)
    if depth >= max_depth or (wu <= max_side_m and dv <= max_side_m):
        return [poly]

    # Choose longer axis to split
    c, s = math.cos(ang), math.sin(ang)
    if wu >= dv and wu > min_side_m * 1.95:
        ratio = rng.uniform(0.41, 0.59)
        u_split = u0 + wu * ratio
        v_mid = v0 + 0.5 * dv
        origin = (u_split * c - v_mid * s, u_split * s + v_mid * c)
        n_pos = (c, s)
        n_neg = (-c, -s)
    elif dv > min_side_m * 1.95:
        ratio = rng.uniform(0.41, 0.59)
        v_split = v0 + dv * ratio
        u_mid = u0 + 0.5 * wu
        origin = (u_mid * c - v_split * s, u_mid * s + v_split * c)
        n_pos = (-s, c)
        n_neg = (s, -c)
    else:
        return [poly]

    p_pos = clip_poly_halfplane(poly, origin, n_pos)
    p_neg = clip_poly_halfplane(poly, origin, n_neg)
    if poly_signed_area(p_pos) < 80.0 or poly_signed_area(p_neg) < 80.0:
        return [poly]

    out: list[Poly2] = []
    out.extend(
        _subdivide_polygon_obb(
            p_pos, rng, min_side_m=min_side_m, max_side_m=max_side_m, min_area_m2=min_area_m2, depth=depth + 1, max_depth=max_depth
        )
    )
    out.extend(
        _subdivide_polygon_obb(
            p_neg, rng, min_side_m=min_side_m, max_side_m=max_side_m, min_area_m2=min_area_m2, depth=depth + 1, max_depth=max_depth
        )
    )
    return out


# ===========================================================================
# 4. Public Stage 2 Entry Point
# ===========================================================================
def build_blocks_and_parcels(profile: CityProfile, graph: RoadGraph) -> tuple[list[CityBlock], dict[str, Any]]:
    """Extracts all planar city blocks, zones them dynamically, and subdivides into buildable parcels."""
    rng = random.Random(profile.seed + 202)
    raw_faces = extract_planar_blocks(profile, graph)

    # Identify hero landmark zones (Capitol dome & Spire, Starport apron) so we reserve their block cleanly
    capitol_hub = next((h for h in profile.hubs if h.kind == "capitol"), None)
    starport_hub = next((h for h in profile.hubs if h.kind == "starport"), None)

    blocks: list[CityBlock] = []
    shape_counts: dict[str, int] = {}
    district_counts: dict[str, int] = {}
    total_parcels = 0
    park_parcels = 0

    for bid, (outer_poly, edge_ids, insets, vzs) in enumerate(raw_faces):
        outer_ccw = ensure_ccw(outer_poly)
        outer_area = poly_signed_area(outer_ccw)
        buildable = inset_polygon(outer_ccw, insets)
        if not buildable or poly_signed_area(buildable) < 95.0:
            # Tiny triangular traffic island / tight wedge -> keep as exact-polygon pocket park/plaza block!
            shrunk = inset_polygon(outer_ccw, [max(4.5, v * 0.72) for v in insets])
            if not shrunk or poly_signed_area(shrunk) < 42.0:
                continue
            buildable = shrunk

        b_area = poly_signed_area(buildable)
        cx, cy = poly_centroid(buildable)
        z_min = min(vzs)
        z_max = max(vzs)
        # Snap block plateau cleanly to nearest 0.5 m tier around median road elevation
        z_med = sorted(vzs)[len(vzs) // 2]
        elev_z = round(max(3.2, round(z_med * 2.0) * 0.5), 2)

        dist_seed, wealth, grunge, ind, vert, green = sample_micro_zoning(profile, cx, cy, rng)
        shape_cls = _classify_block_shape(outer_ccw)
        shape_counts[shape_cls] = shape_counts.get(shape_cls, 0) + 1
        district_counts[dist_seed.district_id] = district_counts.get(dist_seed.district_id, 0) + 1

        is_hero = False

        blk = CityBlock(
            block_id=bid,
            outer_poly=outer_ccw,
            buildable_poly=buildable,
            edge_ids=edge_ids,
            centroid=(cx, cy),
            outer_area_m2=round(outer_area, 1),
            buildable_area_m2=round(b_area, 1),
            elevation_z=elev_z,
            z_min=round(z_min, 2),
            z_max=round(z_max, 2),
            district_id=dist_seed.district_id,
            alley_vibe=dist_seed.alley_vibe,
            palette=dist_seed.palette,
            wealth=round(wealth, 3),
            grunge=round(grunge, 3),
            industrial=round(ind, 3),
            verticality=round(vert, 3),
            greenness=round(green, 3),
            shape_class=shape_cls,
            is_hero_reserved=is_hero,
        )

        # Subdivide buildable polygon into parcels tuned to district architectural scale
        if is_hero:
            f_ang, f_edge = _best_street_frontage(buildable, outer_ccw)
            _, _, wu, dv, _, _ = poly_obb_along_angle(buildable, math.radians(f_ang))
            blk.parcels.append(
                ParcelSpec(
                    parcel_id=f"b{bid}_hero",
                    block_id=bid,
                    poly=buildable,
                    centroid=(cx, cy),
                    area_m2=round(b_area, 1),
                    frontage_angle_deg=round(f_ang, 2),
                    frontage_edge=f_edge,
                    width_u=round(wu, 2),
                    depth_v=round(dv, 2),
                    district_id=dist_seed.district_id,
                    role="landmark",
                    elevation_z=elev_z,
                )
            )
            total_parcels += 1
        elif b_area < 280.0 or shape_cls == "wedge_triangle" and b_area < 550.0:
            # Small wedge / tight corner -> lush exact-polygon Pocket Park / Civic Statue Plaza!
            f_ang, f_edge = _best_street_frontage(buildable, outer_ccw)
            _, _, wu, dv, _, _ = poly_obb_along_angle(buildable, math.radians(f_ang))
            blk.parcels.append(
                ParcelSpec(
                    parcel_id=f"b{bid}_park",
                    block_id=bid,
                    poly=buildable,
                    centroid=(cx, cy),
                    area_m2=round(b_area, 1),
                    frontage_angle_deg=round(f_ang, 2),
                    frontage_edge=f_edge,
                    width_u=round(wu, 2),
                    depth_v=round(dv, 2),
                    district_id=dist_seed.district_id,
                    role="pocket_park",
                    elevation_z=elev_z,
                )
            )
            total_parcels += 1
            park_parcels += 1
        else:
            # Varied parcel grain by district! Compact tight parcels in oldtown/neon/midtown,
            # mixed tower + midrise parcels in Capitol/Foundry/Starport
            if dist_seed.district_id in ("capitol_civic", "east_foundry", "grand_starport"):
                min_s = rng.uniform(16.0, 22.0)
                max_s = rng.uniform(34.0, 48.0)
                min_a = 240.0
            else:
                min_s = rng.uniform(14.0, 18.0)
                max_s = rng.uniform(24.0, 34.0)
                min_a = 180.0

            sub_polys = _subdivide_polygon_obb(
                buildable, rng, min_side_m=min_s, max_side_m=max_s, min_area_m2=min_a
            )
            # Designate ~9-14% of interior/smaller parcels in greener districts as pocket parks / civic plazas
            for pi, sp in enumerate(sub_polys):
                sp_area = poly_signed_area(sp)
                if sp_area < 85.0:
                    continue
                pcx, pcy = poly_centroid(sp)
                f_ang, f_edge = _best_street_frontage(sp, outer_ccw)
                _, _, wu, dv, _, _ = poly_obb_along_angle(sp, math.radians(f_ang))
                role = "buildable"
                if sp_area < 190.0:
                    role = "pocket_park"
                elif len(sub_polys) >= 4 and pi == len(sub_polys) - 1 and sp_area <= 1400.0 and rng.random() < (0.06 + 0.14 * green):
                    role = "pocket_park" if green >= 0.45 else "civic_plaza"
                if role in ("pocket_park", "civic_plaza"):
                    park_parcels += 1
                blk.parcels.append(
                    ParcelSpec(
                        parcel_id=f"b{bid}_p{pi}",
                        block_id=bid,
                        poly=sp,
                        centroid=(pcx, pcy),
                        area_m2=round(sp_area, 1),
                        frontage_angle_deg=round(f_ang, 2),
                        frontage_edge=f_edge,
                        width_u=round(wu, 2),
                        depth_v=round(dv, 2),
                        district_id=dist_seed.district_id,
                        role=role,
                        elevation_z=elev_z,
                    )
                )
                total_parcels += 1

        blocks.append(blk)

    # Guarantee EXACTLY the nearest 2 blocks to Capitol Hub (Capitol Dome + Concord Spire) & nearest 1 block to Starport Hub!
    if capitol_hub:
        cap_cands = sorted(blocks, key=lambda b: dist2(b.centroid, (capitol_hub.x, capitol_hub.y)))
        for b in cap_cands[:2]:
            b.is_hero_reserved = True
    if starport_hub:
        st_cands = sorted(blocks, key=lambda b: dist2(b.centroid, (starport_hub.x, starport_hub.y)))
        for b in st_cands[:1]:
            b.is_hero_reserved = True

    stats = {
        "total_blocks": len(blocks),
        "total_parcels": total_parcels,
        "buildable_parcels": total_parcels - park_parcels,
        "park_and_plaza_parcels": park_parcels,
        "shape_distribution": shape_counts,
        "blocks_by_district": district_counts,
        "total_buildable_area_km2": round(sum(b.buildable_area_m2 for b in blocks) / 1e6, 3),
    }
    return blocks, stats
