"""Stage 3 — Dynamic Universal Building Packing + ANY-Building-to-ANY-Building Organic Alleys.

Breaks completely free of fixed 2-building templates:
  - Carves 7 distinct street-to-street organic alley topologies (`straight_shortcut`, `dogleg_z`,
    `l_corner`, `t_junction`, `micro_courtyard`, `stepped_stair_alley`, `covered_arcade`) directly
    inside multi-building city blocks with exact OBB clearance (`0` alley-on-alley overlaps).
  - Dynamically packs EVERY block using the full verified Port Meridian building catalog (70+ real
    buildings across 7 architectural families) flush to street frontages AND alley walls with exact
    2D SAT OBB checking (`0` overlapping building OBBs, `>= 20,000` dense buildings!).
  - Records exact flanking building-type pairs along every alley segment (proving universal
    any-building-to-any-building alleys!) and dresses alleys to match local micro-neighborhood vibes.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, field
from typing import Any

from .block_parcel_subdivider import CityBlock
from .city_profile import AssetSpec, CityProfile
from .geom2d import (
    OBB2D,
    OBBIndex,
    Poly2,
    Pt2,
    WorldReservationLedger,
    dist2,
    norm2,
    obb_inside_poly,
    point_in_poly,
    poly_obb_along_angle,
    poly_signed_area,
)
from .tensor_road_graph import RoadGraph


@dataclass
class PlacedBuilding:
    building_id: int
    part_id: str
    family: str
    palette: str
    x: float
    y: float
    z: float
    yaw_deg: float
    sx: float
    sy: float
    sz: float
    block_id: int
    district_id: str
    obb: OBB2D
    is_enterable: bool = False
    is_landmark: bool = False


@dataclass
class AlleySegment:
    alley_id: str
    seg_index: int
    block_id: int
    district_id: str
    topology: str
    vibe: str
    p0: Pt2
    p1: Pt2
    z0: float
    z1: float
    width_m: float
    yaw_deg: float
    length_m: float
    is_stair: bool = False
    is_covered: bool = False
    obb: OBB2D | None = None
    left_building_id: int | None = None
    right_building_id: int | None = None
    left_family: str = ""
    right_family: str = ""
    left_part_id: str = ""
    right_part_id: str = ""


@dataclass
class MicroCourtyard:
    courtyard_id: str
    block_id: int
    district_id: str
    vibe: str
    cx: float
    cy: float
    z: float
    radius_m: float
    yaw_deg: float
    poly: Poly2


@dataclass
class PropPlacement:
    part_id: str
    palette: str
    x: float
    y: float
    z: float
    yaw_deg: float
    category: str  # "alley_prop" | "alley_catwalk" | "courtyard_prop" | "park_prop"
    block_id: int = -1
    district_id: str = ""


@dataclass
class PackingResult:
    buildings: list[PlacedBuilding]
    alleys: list[AlleySegment]
    courtyards: list[MicroCourtyard]
    alley_props: list[PropPlacement]
    building_obb_index: OBBIndex
    alley_obb_index: OBBIndex
    stats: dict[str, Any] = field(default_factory=dict)


# ===========================================================================
# 1. Dynamic Street-to-Street Organic Alley Carver (7 Topologies, 0 Overlaps)
# ===========================================================================
def _ray_to_poly_boundary(origin: Pt2, direction: Pt2, poly: Poly2) -> Pt2 | None:
    """Intersects ray `origin + t * direction` (t > 0) with closed polygon boundary; returns nearest hit."""
    ox, oy = origin
    dx, dy = direction
    best_t = 1e18
    best_pt: Pt2 | None = None
    n = len(poly)
    for i in range(n):
        ax, ay = poly[i]
        bx, by = poly[(i + 1) % n]
        ex, ey = bx - ax, by - ay
        denom = dx * ey - dy * ex
        if abs(denom) < 1e-8:
            continue
        rx, ry = ax - ox, ay - oy
        t = (rx * ey - ry * ex) / denom
        u = (rx * dy - ry * dx) / denom
        if t > 0.5 and -1e-4 <= u <= 1.0 + 1e-4 and t < best_t:
            best_t = t
            best_pt = (ox + t * dx, oy + t * dy)
    return best_pt


def _make_alley_seg(
    alley_id: str,
    seg_index: int,
    blk: CityBlock,
    topo: str,
    p0: Pt2,
    p1: Pt2,
    width_m: float,
    profile: CityProfile,
    *,
    trim_start: float = 0.0,
    trim_end: float = 0.0,
    is_stair: bool = False,
    is_covered: bool = False,
) -> AlleySegment | None:
    L = dist2(p0, p1)
    if L < max(5.5, trim_start + trim_end + 3.0):
        return None
    ux, uy = norm2(p1[0] - p0[0], p1[1] - p0[1])
    q0 = (p0[0] + ux * trim_start, p0[1] + uy * trim_start)
    q1 = (p1[0] - ux * trim_end, p1[1] - uy * trim_end)
    qL = dist2(q0, q1)
    if qL < 3.5:
        return None
    mx, my = 0.5 * (q0[0] + q1[0]), 0.5 * (q0[1] + q1[1])
    yaw = math.degrees(math.atan2(q1[1] - q0[1], q1[0] - q0[0]))
    if is_stair:
        z0 = round(max(3.2, 0.45 * blk.elevation_z + 0.55 * profile.elevation_fn(q0[0], q0[1])), 2)
        z1 = round(max(3.2, 0.45 * blk.elevation_z + 0.55 * profile.elevation_fn(q1[0], q1[1])), 2)
    else:
        # Pin non-stair alleys cleanly to block terrace elevation so terracotta paving NEVER gets buried!
        z0 = round(blk.elevation_z, 2)
        z1 = round(blk.elevation_z, 2)
    obb = OBB2D.create(mx, my, 0.5 * qL, 0.5 * width_m, yaw, tag=f"alley_{alley_id}_{seg_index}")
    return AlleySegment(
        alley_id=alley_id,
        seg_index=seg_index,
        block_id=blk.block_id,
        district_id=blk.district_id,
        topology=topo,
        vibe=blk.alley_vibe,
        p0=q0,
        p1=q1,
        z0=z0,
        z1=z1,
        width_m=round(width_m, 2),
        yaw_deg=round(yaw, 2),
        length_m=round(qL, 2),
        is_stair=is_stair,
        is_covered=is_covered,
        obb=obb,
    )


def _carve_block_alleys(
    blk: CityBlock,
    profile: CityProfile,
    rng: random.Random,
    alley_obb_idx: OBBIndex,
    bldg_obb_idx: OBBIndex | None = None,
) -> tuple[list[AlleySegment], MicroCourtyard | None]:
    """Carves a guaranteed street-to-street, zero-overlap organic alley sub-graph inside `blk`."""
    if blk.is_hero_reserved or blk.buildable_area_m2 < 1050.0:
        return ([], None)

    # Fit OBB along longest edge of buildable_poly
    n = len(blk.buildable_poly)
    best_ang = 0.0
    best_l = -1.0
    for i in range(n):
        a = blk.buildable_poly[i]
        b = blk.buildable_poly[(i + 1) % n]
        L = dist2(a, b)
        if L > best_l:
            best_l = L
            best_ang = math.atan2(b[1] - a[1], b[0] - a[0])

    cx, cy, wu, dv, _u0, _v0 = poly_obb_along_angle(blk.buildable_poly, best_ang)
    if min(wu, dv) < 28.0 or max(wu, dv) < 38.0:
        return ([], None)

    # Local unit vectors: U along longest axis, V perpendicular
    if dv > wu:
        best_ang += 0.5 * math.pi
        wu, dv = dv, wu
    ux, uy = math.cos(best_ang), math.sin(best_ang)
    vx, vy = -uy, ux

    # Choose organic alley topology dynamically from block geometry, slope & neighborhood vibe
    slope_dz = blk.z_max - blk.z_min
    is_hill = slope_dz >= 1.8
    width_m = round(rng.uniform(4.2, 6.4), 2)
    aid = f"al_b{blk.block_id}"

    # Weighted topology selection ensuring rich diversity across every district
    candidates: list[tuple[str, float]] = [
        ("dogleg_z", 2.4),
        ("t_junction", 2.0 if max(wu, dv) >= 56.0 else 0.7),
        ("l_corner", 1.7),
        ("micro_courtyard", 1.8 if min(wu, dv) >= 42.0 else 0.3),
        ("covered_arcade", 1.6 if blk.alley_vibe in ("industrial_catwalk", "neon_market") else 0.7),
        ("straight_shortcut", 1.2),
        ("stepped_stair_alley", 3.2 if is_hill else 0.25),
    ]
    tot_w = sum(w for _, w in candidates)
    pick = rng.uniform(0.0, tot_w)
    topo = "dogleg_z"
    acc = 0.0
    for name, w in candidates:
        acc += w
        if pick <= acc:
            topo = name
            break

    # Helper to find street-edge hit points on buildable_poly extended +1.5m into sidewalk edge
    def _hit(orig: Pt2, dvec: Pt2) -> Pt2 | None:
        h = _ray_to_poly_boundary(orig, dvec, blk.buildable_poly)
        if h is None:
            return None
        return (h[0] + dvec[0] * 1.4, h[1] + dvec[1] * 1.4)

    raw_specs: list[tuple[Pt2, Pt2, float, float, bool, bool]] = []  # (p0, p1, trim0, trim1, stair, cov)
    courtyard: MicroCourtyard | None = None
    is_stair = topo == "stepped_stair_alley"
    is_cov = topo == "covered_arcade"

    if topo in ("straight_shortcut", "stepped_stair_alley", "covered_arcade"):
        # Cross across shorter axis (V) slightly offset from center so blocks feel organic
        off_u = rng.uniform(-0.14, 0.14) * wu
        mid = (cx + ux * off_u, cy + uy * off_u)
        if not point_in_poly(mid[0], mid[1], blk.buildable_poly):
            mid = blk.centroid
        h_pos = _hit(mid, (vx, vy))
        h_neg = _hit(mid, (-vx, -vy))
        if h_pos and h_neg:
            raw_specs.append((h_neg, h_pos, 0.0, 0.0, is_stair, is_cov))

    elif topo == "dogleg_z":
        # 3-segment classic Z-bend: Street(-V) -> elbow1 -> lateral jog along U -> elbow2 -> Street(+V)
        jog_u = max(8.0, min(18.0, 0.22 * wu)) * (1.0 if rng.random() < 0.5 else -1.0)
        off_v = rng.uniform(-0.10, 0.10) * dv
        e1 = (cx - 0.5 * jog_u * ux + off_v * vx, cy - 0.5 * jog_u * uy + off_v * vy)
        e2 = (cx + 0.5 * jog_u * ux + off_v * vx, cy + 0.5 * jog_u * uy + off_v * vy)
        if point_in_poly(e1[0], e1[1], blk.buildable_poly) and point_in_poly(e2[0], e2[1], blk.buildable_poly):
            h1 = _hit(e1, (-vx, -vy))
            h2 = _hit(e2, (vx, vy))
            if h1 and h2:
                # Trim flush at elbows so 0.0 m overlap between perpendicular segments!
                hw = 0.5 * width_m + 0.15
                raw_specs.append((h1, e1, 0.0, hw, False, False))
                raw_specs.append((e1, e2, -0.5 * width_m, -0.5 * width_m, False, blk.alley_vibe == "neon_market"))
                raw_specs.append((e2, h2, hw, 0.0, False, False))

    elif topo == "l_corner":
        # 2-segment L-bend connecting -V street to +U street cleanly around a corner!
        off_u = rng.uniform(-0.12, 0.12) * wu
        off_v = rng.uniform(-0.12, 0.12) * dv
        corner = (cx + off_u * ux + off_v * vx, cy + off_u * uy + off_v * vy)
        if not point_in_poly(corner[0], corner[1], blk.buildable_poly):
            corner = blk.centroid
        s_u = 1.0 if rng.random() < 0.5 else -1.0
        s_v = 1.0 if rng.random() < 0.5 else -1.0
        h1 = _hit(corner, (s_v * vx, s_v * vy))
        h2 = _hit(corner, (s_u * ux, s_u * uy))
        if h1 and h2:
            hw = 0.5 * width_m + 0.15
            raw_specs.append((h1, corner, 0.0, -0.5 * width_m, False, False))
            raw_specs.append((corner, h2, hw, 0.0, False, False))

    elif topo == "t_junction":
        # Full cross spine (-V <-> +V) + perpendicular branch (+U or -U) to 3rd bounding street!
        off_u = rng.uniform(-0.12, 0.12) * wu
        off_v = rng.uniform(-0.14, 0.14) * dv
        jct = (cx + off_u * ux + off_v * vx, cy + off_u * uy + off_v * vy)
        if not point_in_poly(jct[0], jct[1], blk.buildable_poly):
            jct = blk.centroid
        h_neg = _hit(jct, (-vx, -vy))
        h_pos = _hit(jct, (vx, vy))
        s_u = 1.0 if rng.random() < 0.5 else -1.0
        h_br = _hit(jct, (s_u * ux, s_u * uy))
        if h_neg and h_pos and h_br:
            hw = 0.5 * width_m + 0.15
            raw_specs.append((h_neg, h_pos, 0.0, 0.0, False, False))
            raw_specs.append((jct, h_br, hw, 0.0, False, blk.alley_vibe == "industrial_catwalk"))

    elif topo == "micro_courtyard":
        # Widened sunlit pocket micro-courtyard at block core + 2 or 3 street-connected alley arms!
        mid = blk.centroid
        cr = round(rng.uniform(7.5, 10.5), 2)
        # Octagonal courtyard polygon aligned to block OBB
        c_poly: Poly2 = []
        for k in range(8):
            a = best_ang + (k + 0.5) * (math.pi / 4.0)
            c_poly.append((mid[0] + cr * math.cos(a), mid[1] + cr * math.sin(a)))
        if all(point_in_poly(p[0], p[1], blk.buildable_poly) for p in c_poly):
            h_neg = _hit(mid, (-vx, -vy))
            h_pos = _hit(mid, (vx, vy))
            if h_neg and h_pos:
                courtyard = MicroCourtyard(
                    courtyard_id=f"mc_b{blk.block_id}",
                    block_id=blk.block_id,
                    district_id=blk.district_id,
                    vibe=blk.alley_vibe,
                    cx=round(mid[0], 2),
                    cy=round(mid[1], 2),
                    z=blk.elevation_z,
                    radius_m=cr,
                    yaw_deg=round(math.degrees(best_ang), 2),
                    poly=c_poly,
                )
                # Trim alley arms right at courtyard perimeter (zero overlap with courtyard pad!)
                raw_specs.append((h_neg, mid, 0.0, cr - 0.3, False, False))
                raw_specs.append((mid, h_pos, cr - 0.3, 0.0, False, False))
                # Optional 3rd arm on larger blocks
                if wu >= 66.0:
                    s_u = 1.0 if rng.random() < 0.5 else -1.0
                    h_br = _hit(mid, (s_u * ux, s_u * uy))
                    if h_br:
                        raw_specs.append((mid, h_br, cr - 0.3, 0.0, False, False))

    # Fallback if a complex topology couldn't fit an irregular wedge -> clean straight shortcut
    if not raw_specs:
        mid = blk.centroid
        h_pos = _hit(mid, (vx, vy))
        h_neg = _hit(mid, (-vx, -vy))
        if h_pos and h_neg:
            topo = "stepped_stair_alley" if is_hill else "straight_shortcut"
            raw_specs.append((h_neg, h_pos, 0.0, 0.0, is_hill, False))

    # Validate & register non-overlapping alley segments (also avoiding any pre-placed skyscraper OBBs!)
    placed: list[AlleySegment] = []
    for si, (p0, p1, t0, t1, st_f, cov_f) in enumerate(raw_specs):
        seg = _make_alley_seg(
            aid, si, blk, topo, p0, p1, width_m, profile,
            trim_start=t0, trim_end=t1, is_stair=st_f, is_covered=cov_f,
        )
        if seg is None or seg.obb is None:
            continue
        if alley_obb_idx.hits_any(seg.obb, margin=-0.05):
            continue
        if bldg_obb_idx is not None and bldg_obb_idx.hits_any(seg.obb, margin=0.25):
            continue
        alley_obb_idx.add(seg.obb)
        placed.append(seg)

    if courtyard is not None:
        c_obb = OBB2D.create(courtyard.cx, courtyard.cy, courtyard.radius_m, courtyard.radius_m, courtyard.yaw_deg, tag=courtyard.courtyard_id)
        if not placed or (bldg_obb_idx is not None and bldg_obb_idx.hits_any(c_obb, margin=0.25)):
            courtyard = None
        else:
            alley_obb_idx.add(c_obb)

    return (placed, courtyard)


# ===========================================================================
# 2. Full-Catalog Architectural Family Selector & Dense Multi-Pass Building Packer
# ===========================================================================
def _district_family_weights(blk: CityBlock) -> list[tuple[str, float]]:
    """Returns rich mixed building-family weights for a block (ALWAYS mixing 3-5 families!)."""
    d = blk.district_id
    if d == "capitol_civic":
        return [
            ("civic_tower", 1.8 + 1.4 * blk.verticality),
            ("midrise_office", 2.4),
            ("mixed_use_shop", 2.2),
            ("residential_tenement", 1.8),
        ]
    if d == "neon_underworld":
        return [
            ("mixed_use_shop", 3.0),
            ("residential_tenement", 2.4),
            ("warehouse_cargo", 1.6),
            ("industrial_factory", 1.1),
            ("midrise_office", 1.0),
        ]
    if d == "east_foundry":
        return [
            ("industrial_factory", 2.6 + 1.2 * blk.industrial),
            ("warehouse_cargo", 2.5),
            ("mixed_use_shop", 1.7),
            ("residential_tenement", 1.6),
            ("harbor_maritime", 0.8),
        ]
    if d == "midtown_residential":
        return [
            ("residential_tenement", 2.8),
            ("mixed_use_shop", 2.3),
            ("midrise_office", 1.7),
            ("civic_tower", 1.0 + 0.8 * blk.verticality),
        ]
    if d == "hillside_oldtown":
        return [
            ("residential_tenement", 3.0),
            ("mixed_use_shop", 2.2),
            ("harbor_maritime", 1.4),
            ("midrise_office", 1.3),
        ]
    if d == "maritime_harbor":
        return [
            ("harbor_maritime", 2.8),
            ("warehouse_cargo", 2.2),
            ("mixed_use_shop", 2.1),
            ("residential_tenement", 1.8),
            ("industrial_factory", 0.9),
        ]
    # grand_starport
    return [
        ("midrise_office", 2.3),
        ("civic_tower", 1.7),
        ("warehouse_cargo", 2.0),
        ("mixed_use_shop", 1.9),
        ("residential_tenement", 1.4),
    ]


ACCENT_SPIRE_PARTS: frozenset[str] = frozenset({
    "st2_control_tower_monolith_36m",
    "ard_atmo_sensor_spire_34m",
    "hs3_coastal_lighthouse_beacon_26m",
    "sh3_water_cistern_silo_14m",
    "mc3_control_monolith_48m",
    "cg1_freight_dispatch_tower_38m",
})


def _pick_building_candidate(
    pool_by_fam: dict[str, list[AssetSpec]],
    fam_weights: list[tuple[str, float]],
    max_u: float,
    max_v: float,
    rng: random.Random,
    *,
    prefer_compact: bool = False,
    prefer_tall: bool = False,
    min_height_m: float = 0.0,
    max_height_m: float = 999.0,
    exclude_family: str | None = None,
    allow_accent_spires: bool = False,
) -> tuple[AssetSpec, bool] | None:
    """Picks a real catalog building fitting inside `(max_u, max_v)` & `[min_height_m, max_height_m]`."""
    fams = [(f, w) for f, w in fam_weights if f in pool_by_fam and f != exclude_family]
    if not fams:
        fams = [(f, w) for f, w in fam_weights if f in pool_by_fam]
    tot = sum(w for _, w in fams)
    if tot <= 0.0:
        return None

    for _ in range(12):
        r = rng.uniform(0.0, tot)
        acc = 0.0
        chosen_fam = fams[0][0]
        for f, w in fams:
            acc += w
            if r <= acc:
                chosen_fam = f
                break
        cands = pool_by_fam[chosen_fam]
        fitting: list[tuple[AssetSpec, bool, float]] = []
        for a in cands:
            if not allow_accent_spires and a.part_id in ACCENT_SPIRE_PARTS:
                continue
            if a.sz < min_height_m or a.sz > max_height_m:
                continue
            if prefer_compact and a.sx * a.sy > 460.0:
                continue
            if prefer_tall and a.sz < 44.0:
                continue
            w_eff = a.weight * (2.2 if (prefer_tall and a.sz >= 90.0) else 1.0)
            if a.sx <= max_u and a.sy <= max_v:
                fitting.append((a, False, w_eff))
            elif a.sy <= max_u and a.sx <= max_v:
                fitting.append((a, True, w_eff * 0.9))
        if fitting:
            ftot = sum(w for _, _, w in fitting)
            fr = rng.uniform(0.0, ftot)
            facc = 0.0
            for a, rot90, w in fitting:
                facc += w
                if fr <= facc:
                    return (a, rot90)

    # Fallback across all allowed families (NEVER repeating spire mushrooms & respecting height cap!)
    all_fit: list[tuple[AssetSpec, bool, float]] = []
    for f, _ in fams:
        for a in pool_by_fam[f]:
            if a.part_id in ACCENT_SPIRE_PARTS:
                continue
            if a.sz < min_height_m or a.sz > max_height_m:
                continue
            if a.sx <= max_u and a.sy <= max_v:
                all_fit.append((a, False, a.weight))
            elif a.sy <= max_u and a.sx <= max_v:
                all_fit.append((a, True, a.weight))
    if not all_fit:
        return None
    if prefer_tall:
        all_fit.sort(key=lambda t: -t[0].sz)
    else:
        # Prefer taller multi-story urban buildings over tiny 1-story boxes!
        all_fit.sort(key=lambda t: -(t[0].sz * 1.2 + math.sqrt(t[0].sx * t[0].sy) * 0.4))
    top = all_fit[: min(len(all_fit), 10)]
    tot2 = sum(w for _, _, w in top)
    r2 = rng.uniform(0.0, tot2)
    acc2 = 0.0
    for a, rot90, w in top:
        acc2 += w
        if r2 <= acc2:
            return (a, rot90)
    return (top[0][0], top[0][1])


def pack_buildings_and_alleys(
    profile: CityProfile,
    graph: RoadGraph,
    blocks: list[CityBlock],
    *,
    rail_obb_idx: OBBIndex | None = None,
    ledger: WorldReservationLedger | None = None,
) -> PackingResult:
    """Runs Stage 3: carves organic street-to-street alleys, packs dense real urban buildings with 0 overlaps
    (and 0 collisions with Cyan elevated rail viaducts OR Transit Hubs via shared `WorldReservationLedger`!),
    tracks universal any-to-any flanking building pairs, and dresses alleys to match local vibes."""
    rng = random.Random(profile.seed + 303)
    bldg_obb_idx = OBBIndex(cell_size=40.0)
    alley_obb_idx = OBBIndex(cell_size=24.0)

    buildings: list[PlacedBuilding] = []
    alleys: list[AlleySegment] = []
    courtyards: list[MicroCourtyard] = []
    alley_props: list[PropPlacement] = []

    b_counter = 0

    def _try_place_building(
        spec: AssetSpec,
        cx: float,
        cy: float,
        z: float,
        yaw_deg: float,
        blk: CityBlock,
        *,
        is_landmark: bool = False,
        require_in_block: bool = True,
        clearance_m: float = 0.45,
    ) -> PlacedBuilding | None:
        nonlocal b_counter
        hx, hy = 0.5 * spec.sx, 0.5 * spec.sy
        obb = OBB2D.create(cx, cy, hx, hy, yaw_deg, tag=f"bldg_{b_counter}")
        if require_in_block and not obb_inside_poly(obb, blk.buildable_poly, inset_margin=0.0):
            return None
        if bldg_obb_idx.hits_any(obb, margin=clearance_m):
            return None
        if alley_obb_idx.hits_any(obb, margin=0.30):
            return None
        # HARD ZERO-CLIPPING RULE: EVERY building — INCLUDING Hero Landmarks! — MUST stay cleanly clear
        # of ALL curved elevated rail corridors AND ALL real Transit Hub buildings!
        transit_margin = 2.5 if is_landmark else 0.85
        if ledger is not None and ledger.hits_any(obb, layers=("rail_corridors", "transit_hubs"), margin=transit_margin):
            return None
        if rail_obb_idx is not None and rail_obb_idx.hits_any(obb, margin=transit_margin):
            return None
        pb = PlacedBuilding(
            building_id=b_counter,
            part_id=spec.part_id,
            family=spec.family,
            palette=spec.palette,
            x=round(cx, 2),
            y=round(cy, 2),
            z=round(z, 2),
            yaw_deg=round(yaw_deg, 2),
            sx=spec.sx,
            sy=spec.sy,
            sz=spec.sz,
            block_id=blk.block_id,
            district_id=blk.district_id,
            obb=obb,
            is_enterable=spec.is_enterable,
            is_landmark=is_landmark,
        )
        obb.meta = pb
        bldg_obb_idx.add(obb)
        if ledger is not None:
            ledger.reserve("hero_landmarks" if is_landmark else "buildings", obb)
        buildings.append(pb)
        b_counter += 1
        return pb

    # -----------------------------------------------------------------------
    # Step A: Place Guaranteed Hero Landmarks (Capitol Dome, Concord Spire,
    #         2x Aspire Loop Arch 420m "Hole-in-the-Middle" Downtown Icon!,
    #         2x Corporate Ziggurat 440m, 2x Arcology Biodome, Starport Apron,
    #         & large-footprint Current Meridian civic/port icons — ZERO rail/hub clipping!)
    # -----------------------------------------------------------------------
    capitol_hub = next((h for h in profile.hubs if h.kind == "capitol"), None)
    starport_hub = next((h for h in profile.hubs if h.kind == "starport"), None)
    hero_blocks = [b for b in blocks if b.is_hero_reserved]
    cap_placed = False
    spire_placed = False
    apron_placed = False
    for blk in hero_blocks:
        if capitol_hub and dist2(blk.centroid, (capitol_hub.x, capitol_hub.y)) < 320.0:
            if not cap_placed and "mer_concord_capitol_140m" in profile.assets:
                sp = profile.assets["mer_concord_capitol_140m"]
                # Keep Capitol Dome centered on its unobstructed Crescent Bayfront plaza (y~343), strictly rail-free!
                if _try_place_building(sp, blk.centroid[0], blk.centroid[1], blk.elevation_z, 0.0, blk, is_landmark=True, require_in_block=False):
                    cap_placed = True
                    continue
            if not spire_placed and "mer_concord_spire_540m" in profile.assets:
                sp = profile.assets["mer_concord_spire_540m"]
                if _try_place_building(sp, blk.centroid[0], blk.centroid[1], blk.elevation_z, 0.0, blk, is_landmark=True, require_in_block=False):
                    spire_placed = True
                    continue
        if starport_hub and dist2(blk.centroid, (starport_hub.x, starport_hub.y)) < 340.0:
            if not apron_placed and "mc6_unified_skyport_apron_180m" in profile.assets:
                sp = profile.assets["mc6_unified_skyport_apron_180m"]
                if _try_place_building(sp, blk.centroid[0], blk.centroid[1], blk.elevation_z, 12.0, blk, is_landmark=True, require_in_block=False):
                    apron_placed = True
                    continue

    # Guarantee Capitol Dome, Concord Spire, Skyport Apron, 2x Aspire Loop Arch 420m ("hole-in-the-middle"!),
    # 2x Corporate Ziggurat 440m, 2x Arcology Biodome 96m + large-footprint Current Meridian civic/industrial icons
    # ALL place cleanly on dedicated rail-free & hub-free city blocks!
    if profile.city_id == "meridian_next_v2":
        monument_targets: list[tuple[str, float, float, float, float]] = [
            # (part_id, target_x, target_y, yaw_deg, min_block_area)
            ("mc6_aspire_loop_arch_420m", 280.0, 660.0, 0.0, 8000.0),
            ("mc6_aspire_loop_arch_420m", -200.0, 660.0, 90.0, 8000.0),
            ("mc6_corporate_ziggurat_440m", 40.0, 840.0, 0.0, 8000.0),
            ("mc6_corporate_ziggurat_440m", 760.0, 740.0, 0.0, 8000.0),
            ("mc6_arcology_biodome_96m", 320.0, 920.0, 0.0, 6000.0),
            ("mc6_arcology_biodome_96m", -40.0, 1080.0, 0.0, 6000.0),
            # Guaranteed placement of large-footprint genuine Current Meridian urban & interior icons (Zero Regression!)
            ("cdi2_civic_courthouse_hall_36m", -160.0, 380.0, 0.0, 2000.0),
            ("mc3_control_monolith_48m", 1560.0, 1080.0, 12.0, 2500.0),
            ("st2_control_tower_monolith_36m", 1640.0, 880.0, 12.0, 2000.0),
            ("ard_atmo_sensor_spire_34m", -760.0, 1480.0, 0.0, 1600.0),
            ("indc_double_wide_customs_hall_80m", 1560.0, 320.0, 12.0, 4000.0),
            ("indc_battered_wing_monolith_150m", 1420.0, 420.0, 12.0, 3000.0),
            ("cg1_unified_heavy_cargo_deck_76m", 1760.0, 260.0, 12.0, 4000.0),
            ("cg1_cantilever_port_crane_48m", 1680.0, 160.0, 12.0, 2000.0),
            ("cg1_customs_inspection_arch_28m", 1480.0, 660.0, 12.0, 1600.0),
            ("cg1_freight_dispatch_tower_38m", 1840.0, 640.0, 12.0, 2000.0),
            ("rf3_straddle_gantry_crane_42m", 1360.0, 180.0, 12.0, 2000.0),
            ("m45_garrison_hangar_monolith", 1920.0, 960.0, 12.0, 2500.0),
            ("m45_double_wide_carrier_arm_144m", 1820.0, 1180.0, 12.0, 4000.0),
            ("urb_freight_rail_yard_48m", 1620.0, 460.0, 12.0, 2500.0),
        ]
        if not cap_placed:
            monument_targets.insert(0, ("mer_concord_capitol_140m", 32.5, 343.4, 0.0, 4000.0))
        if not spire_placed:
            monument_targets.insert(0, ("mer_concord_spire_540m", 40.0, 660.0, 0.0, 6000.0))
        if not apron_placed:
            monument_targets.insert(0, ("mc6_unified_skyport_apron_180m", 1520.0, 920.0, 12.0, 5000.0))
    else:
        # Generalized multi-city / Ecumenopolis Sector monuments centered around profile's dominant skyline pockets!
        pks = profile.skyline_pockets
        c0 = (pks[0].cx, pks[0].cy) if pks else (0.0, 0.0)
        c1 = (pks[1].cx, pks[1].cy) if len(pks) > 1 else (600.0, -400.0)
        c2 = (pks[2].cx, pks[2].cy) if len(pks) > 2 else (-600.0, 400.0)
        monument_targets = [
            ("mer_concord_spire_540m", c0[0], c0[1], 0.0, 5000.0),
            ("mc6_aspire_loop_arch_420m", c0[0] + 180.0, c0[1] + 140.0, 0.0, 5000.0),
            ("mc6_corporate_ziggurat_440m", c0[0] - 180.0, c0[1] - 140.0, 0.0, 5000.0),
            ("mc6_corporate_ziggurat_440m", c2[0], c2[1], 0.0, 5000.0),
            ("indc_split_foundry_tower_310m", c1[0], c1[1], 15.0, 3000.0),
            ("indc_exhaust_spire_tower_240m", c1[0] + 160.0, c1[1] - 120.0, 15.0, 2500.0),
            ("mc6_aspire_loop_arch_420m", c2[0] + 160.0, c2[1] - 120.0, 90.0, 5000.0),
        ]

    preplaced_monument_counts: dict[str, int] = {}
    preplaced_monument_pos: dict[str, list[tuple[float, float]]] = {}
    for m_pid, tx, ty, myaw, min_area in monument_targets:
        sp = profile.assets.get(m_pid)
        if sp is None:
            continue
        cand_blks = sorted(
            [b for b in blocks if b.buildable_area_m2 >= min_area],
            key=lambda b: dist2(b.centroid, (tx, ty)),
        )
        placed_m = False
        # First try strict inside-block placement across nearest 24 candidate blocks
        for cb in cand_blks[:24]:
            for yaw_try in (myaw, myaw + 90.0):
                pb = _try_place_building(sp, cb.centroid[0], cb.centroid[1], cb.elevation_z, yaw_try, cb, is_landmark=True, require_in_block=True, clearance_m=4.0)
                if pb is not None:
                    preplaced_monument_counts[m_pid] = preplaced_monument_counts.get(m_pid, 0) + 1
                    preplaced_monument_pos.setdefault(m_pid, []).append((pb.x, pb.y))
                    placed_m = True
                    break
            if placed_m:
                break
        # Fallback: relax block boundary (for 150-196m mega-landmarks) while STILL STRICTLY enforcing rail/hub/building ledger!
        if not placed_m:
            for cb in cand_blks[:40]:
                if profile.is_water_fn(cb.centroid[0], cb.centroid[1], 0.5 * sp.sx, 0.5 * sp.sy):
                    continue
                for yaw_try in (myaw, myaw + 90.0):
                    pb = _try_place_building(sp, cb.centroid[0], cb.centroid[1], cb.elevation_z, yaw_try, cb, is_landmark=True, require_in_block=False, clearance_m=4.0)
                    if pb is not None:
                        preplaced_monument_counts[m_pid] = preplaced_monument_counts.get(m_pid, 0) + 1
                        preplaced_monument_pos.setdefault(m_pid, []).append((pb.x, pb.y))
                        placed_m = True
                        break
                if placed_m:
                    break

    # -----------------------------------------------------------------------
    # Step B: Carve Organic Street-to-Street Alleys & Pack Buildings Per Block
    # -----------------------------------------------------------------------
    block_alleys_map: dict[int, list[AlleySegment]] = {}
    block_buildings_map: dict[int, list[PlacedBuilding]] = {}
    pool_by_fam = profile.buildings_by_family

    # Prepare pocket-park parcel reservations so parks stay lush & open!
    park_parcel_obbs: dict[int, list[Poly2]] = {}
    for blk in blocks:
        for prc in blk.parcels:
            if prc.role in ("pocket_park", "civic_plaza") and len(blk.parcels) >= 2:
                park_parcel_obbs.setdefault(blk.block_id, []).append(prc.poly)

    # Helper to resolve nearest SkylinePocket & normalized distance `t = dist / pocket.radius_m`
    def _block_skyline_pocket(bx: float, by: float) -> tuple[Any | None, float]:
        best_pk = None
        best_t = 999.0
        for pk in profile.skyline_pockets:
            t = dist2((bx, by), (pk.cx, pk.cy)) / max(1.0, pk.radius_m)
            if t < best_t:
                best_t = t
                best_pk = pk
        return (best_pk, best_t)

    # Curated skyscraper tiers for Downtown Core & Secondary Pockets (real verified Port Meridian meshes!)
    supertall_counts: dict[str, int] = dict(preplaced_monument_counts)
    supertall_positions: dict[str, list[tuple[float, float]]] = {k: list(v) for k, v in preplaced_monument_pos.items()}
    supertall_caps = {
        "mc6_corporate_ziggurat_440m": 2,
        "mc6_aspire_loop_arch_420m": 2,
        "mc6_airfoil_blade_310m": 20,
        "mc6_cornice_pilaster_slim_145m": 44,
        "mc6_cornice_pilaster_tower_175m": 34,
        "mc6_hooded_slate_slab_155m": 32,
        "mc6_bevel_hood_monolith_130m": 38,
        "mc6_curved_louver_wing_92m": 38,
        "mc6_double_wide_civic_plaza_hall_72m": 10,
        "mc6_arcology_biodome_96m": 8,
        "indc_split_foundry_tower_310m": 6,
        "indc_exhaust_spire_tower_240m": 10,
        "indc_battered_wing_monolith_150m": 8,
        "indc_stepped_workers_block_96m": 10,
        "indc_double_wide_customs_hall_80m": 8,
        "rf3_cracker_monolith_150m": 12,
        "rf3_smelter_bastion_96m": 6,
    }
    pocket_tower_caps: dict[str, int] = {
        "pocket_downtown_core": 120,
        "pocket_east_foundry": 22,
        "pocket_starport_trade": 20,
        "pocket_midtown_west": 22,
        "pocket_uptown_north": 14,
    }
    for pk in profile.skyline_pockets:
        if pk.pocket_id not in pocket_tower_caps:
            pocket_tower_caps[pk.pocket_id] = 110 if pk.is_dominant_core else int(24 + 28 * pk.tower_density)
    dom_pk_id = next((pk.pocket_id for pk in profile.skyline_pockets if pk.is_dominant_core), "pocket_downtown_core")
    pocket_tower_placed: dict[str, int] = {
        dom_pk_id: sum(preplaced_monument_counts.values()),
    }
    downtown_towers = [
        "mc6_airfoil_blade_310m",
        "mc6_cornice_pilaster_tower_175m",
        "mc6_hooded_slate_slab_155m",
        "mc6_cornice_pilaster_slim_145m",
        "mc6_bevel_hood_monolith_130m",
        "mc6_curved_louver_wing_92m",
        "mc6_double_wide_civic_plaza_hall_72m",
        "mc6_arcology_biodome_96m",
    ]
    corporate_towers = [
        "mc6_cornice_pilaster_slim_145m",
        "mc6_cornice_pilaster_tower_175m",
        "mc6_hooded_slate_slab_155m",
        "mc6_bevel_hood_monolith_130m",
        "mc6_curved_louver_wing_92m",
        "mc6_double_wide_civic_plaza_hall_72m",
    ]
    foundry_towers = [
        "indc_split_foundry_tower_310m",
        "indc_exhaust_spire_tower_240m",
        "indc_battered_wing_monolith_150m",
        "rf3_cracker_monolith_150m",
        "indc_stepped_workers_block_96m",
        "indc_double_wide_customs_hall_80m",
        "rf3_smelter_bastion_96m",
    ]
    high_midrises = [
        "urb_dense_midrise_row_48m",
        "urb_courtyard_block_48m",
        "urb_commercial_galleria_48m",
        "cdi3_skybridge_arcade_galleria_28m",
        "cdi_cylindrical_atrium_tower_32m",
        "cdi_diagrid_corporate_midrise_32m",
        "cdi2_botanical_greenhouse_tower_32m",
        "cdi2_cantilever_research_lab_32m",
        "cdi_stepped_terrace_apartments_32m",
        "cdi2_artdeco_residential_crescent_32m",
        "cdi_brutalist_concrete_tenement_32m",
        "cdi2_civic_courthouse_hall_36m",
        "cdi3_high_society_embassy_pavilion_32m",
        "cdi_civic_library_pavilion_32m",
        "st2_trade_guildhall_32m",
    ]
    district_midrises: dict[str, list[str]] = {
        "capitol_civic": high_midrises,
        "midtown_residential": [
            "urb_dense_midrise_row_48m", "urb_courtyard_block_48m", "urb_commercial_galleria_48m",
            "cdi_stepped_terrace_apartments_32m", "cdi2_artdeco_residential_crescent_32m",
            "cdi_brutalist_concrete_tenement_32m", "cdi3_hillside_terrace_townhomes_24m",
            "cdi3_skybridge_arcade_galleria_28m", "cdi_civic_library_pavilion_32m",
            "cdi_diagrid_corporate_midrise_32m", "cdi_cylindrical_atrium_tower_32m",
        ],
        "neon_underworld": [
            "urb_dense_midrise_row_48m", "cdi3_underworld_noodle_alley_block_24m",
            "cdi2_modular_container_flats_32m", "cdi_brutalist_concrete_tenement_32m",
            "cdi3_skybridge_arcade_galleria_28m", "cdi_sawtooth_workshop_lofts_32m",
            "urb_courtyard_block_48m", "cdi_stepped_terrace_apartments_32m",
        ],
        "east_foundry": [
            "cdi2_weathered_foundry_brewery_32m", "cdi_sawtooth_workshop_lofts_32m",
            "cg1_automated_container_vault_44m", "cg1_sorting_warehouse_interior_44m",
            "rf3_cryo_tank_monolith_32m", "cdi2_modular_container_flats_32m",
            "rf3_ore_hopper_silo_24m", "st2_cargo_customs_warehouse_28m",
            "cg1_bulk_cryo_transfer_bay_28m",
        ],
        "grand_starport": [
            "urb_dense_midrise_row_48m", "urb_commercial_galleria_48m", "urb_courtyard_block_48m",
            "cg1_automated_container_vault_44m", "cg1_sorting_warehouse_interior_44m",
            "st2_trade_guildhall_32m", "st2_customs_trade_hall_interior_32m",
            "cdi_diagrid_corporate_midrise_32m", "cdi2_cantilever_research_lab_32m",
            "cdi3_skybridge_arcade_galleria_28m", "st2_cargo_customs_warehouse_28m",
        ],
        "hillside_oldtown": [
            "cdi3_hillside_terrace_townhomes_24m", "cdi_stepped_terrace_apartments_32m",
            "cdi2_artdeco_residential_crescent_32m", "urb_dense_midrise_row_48m",
            "cdi_civic_library_pavilion_32m", "cdi2_botanical_greenhouse_tower_32m",
            "ard_cantilever_research_pavilion_32m", "st2_trade_guildhall_32m",
            "urb_courtyard_block_48m",
        ],
        "maritime_harbor": [
            "cdi3_harbor_maritime_guildhouse_28m", "cdi3_hillside_terrace_townhomes_24m",
            "st2_cargo_customs_warehouse_28m", "st2_trade_guildhall_32m",
            "cg1_sorting_warehouse_interior_44m", "urb_dense_midrise_row_48m",
            "cdi2_artdeco_residential_crescent_32m", "cdi_sawtooth_workshop_lofts_32m",
        ],
    }

    # Process Dominant Downtown Core blocks FIRST (closest to Capitol center first!), then secondary
    # skyline pockets, then the rest of the city so Downtown claims the richest skyline variety first!
    def _blk_pack_priority(b: CityBlock) -> tuple[int, float]:
        pk, pt = _block_skyline_pocket(b.centroid[0], b.centroid[1])
        if pk is not None and pk.is_dominant_core and pt <= 1.05:
            return (0, pt)
        if pk is not None and pt <= 1.05:
            return (1, pt)
        return (2, b.block_id * 1e-4)

    ordered_blocks = sorted(blocks, key=_blk_pack_priority)

    for blk in ordered_blocks:
        if blk.is_hero_reserved:
            continue
        if len(blk.parcels) == 1 and blk.parcels[0].role == "pocket_park":
            continue

        fam_weights = _district_family_weights(blk)
        reserved_parks = park_parcel_obbs.get(blk.block_id, [])

        def _in_reserved_park(px: float, py: float) -> bool:
            return any(point_in_poly(px, py, pp) for pp in reserved_parks)

        poly = blk.buildable_poly
        np_v = len(poly)
        blk_ang = 0.0
        blk_best_l = -1.0
        for i in range(np_v):
            L = dist2(poly[i], poly[(i + 1) % np_v])
            if L > blk_best_l:
                blk_best_l = L
                blk_ang = math.atan2(poly[(i + 1) % np_v][1] - poly[i][1], poly[(i + 1) % np_v][0] - poly[i][0])
        blk_yaw = math.degrees(blk_ang)

        pocket, pocket_t = _block_skyline_pocket(blk.centroid[0], blk.centroid[1])
        in_skyline_core = pocket is not None and pocket_t <= 1.0
        in_skyline_collar = pocket is not None and pocket_t <= 1.42
        in_downtown_core = pocket is not None and pocket.is_dominant_core and pocket_t <= 1.08
        # Outside skyline pockets: rich medium-rise city (<= 63m so urb_dense_midrise_row_48m & cdi 32m thrive!)
        # Inside Downtown Core: ZERO 1-2 story huts (strict min_height_m = 22m everywhere in Downtown!)
        block_max_h = (pocket.max_height_m if in_skyline_core else (70.0 if in_skyline_collar else 64.0))
        block_min_h = 22.0 if in_downtown_core else (14.5 if in_skyline_core else 0.0)

        # -------------------------------------------------------------------
        # PASS 0A — Pocketed Skyscraper Forest Pass (RUNS BEFORE ALLEY CARVING
        #           on Skyline Pocket superblocks so 68-196 m towers fit cleanly!)
        # -------------------------------------------------------------------
        _ocx0, _ocy0, wu0, dv0, u00, v00 = poly_obb_along_angle(poly, blk_ang)
        ca0, sa0 = math.cos(blk_ang), math.sin(blk_ang)
        if in_skyline_collar and pocket is not None and blk.buildable_area_m2 >= 1800.0:
            wu, dv, u0, v0, ca, sa = wu0, dv0, u00, v00, ca0, sa0

            # Build pocket-matched skyscraper pool
            if pocket.is_dominant_core and pocket_t <= 1.0:
                tower_ids = list(downtown_towers)
            elif pocket.style == "industrial_foundry" and pocket_t <= 1.0:
                tower_ids = list(foundry_towers)
            elif pocket_t <= 1.0:
                tower_ids = list(corporate_towers)
            else:
                tower_ids = []

            # 1) Systematically pack dramatic skyscraper clusters (>= 90 m) aligned straight to rectangular blocks!
            pk_cap = pocket_tower_caps.get(pocket.pocket_id, 18)
            if tower_ids and pocket_tower_placed.get(pocket.pocket_id, 0) < pk_cap:
                probe_pts: list[tuple[float, float]] = [(blk.centroid[0], blk.centroid[1])]
                step_sk = 13.0 if pocket.is_dominant_core else 16.0
                tu = u0 + 14.0
                while tu <= u0 + wu - 14.0:
                    tv = v0 + 14.0
                    while tv <= v0 + dv - 14.0:
                        ju = tu + rng.uniform(-2.0, 2.0)
                        jv = tv + rng.uniform(-2.0, 2.0)
                        probe_pts.append((ju * ca - jv * sa, ju * sa + jv * ca))
                        tv += step_sk
                    tu += step_sk

                rest = probe_pts[1:]
                rest.sort(key=lambda p: dist2(p, (pocket.cx, pocket.cy)) + rng.uniform(-65.0, 65.0))
                probe_pts = [probe_pts[0]] + rest

                max_towers_blk = (
                    max(7, int(blk.buildable_area_m2 // 2400.0))
                    if pocket.is_dominant_core
                    else max(2, int(blk.buildable_area_m2 // 4200.0))
                )
                placed_here = 0
                for px, py in probe_pts:
                    if placed_here >= max_towers_blk or pocket_tower_placed.get(pocket.pocket_id, 0) >= pk_cap:
                        break
                    if not point_in_poly(px, py, poly) or _in_reserved_park(px, py):
                        continue
                    loc_t = dist2((px, py), (pocket.cx, pocket.cy)) / max(1.0, pocket.radius_m)
                    if loc_t > 1.05:
                        continue
                    cands = list(tower_ids)
                    rng.shuffle(cands)
                    if pocket.is_dominant_core and loc_t <= 0.72 and rng.random() < 0.55:
                        cands.sort(key=lambda tid: 0 if tid in ("mc6_airfoil_blade_310m", "mc6_arcology_biodome_96m", "mc6_double_wide_civic_plaza_hall_72m") else 1)
                    for tid in cands:
                        sp = profile.assets.get(tid)
                        if sp is None or sp.sz > pocket.max_height_m:
                            continue
                        if tid in supertall_caps:
                            if supertall_counts.get(tid, 0) >= supertall_caps[tid]:
                                continue
                            # Footprint-aware anti-domino spacing: NEVER place identical skyscrapers adjacent!
                            min_same = max(sp.sx, sp.sy) * (1.10 if pocket.is_dominant_core else 1.40) + 6.0
                            if any(dist2((px, py), op) < min_same for op in supertall_positions.get(tid, ())):
                                continue
                            if tid == "mc6_airfoil_blade_310m" and loc_t > 0.90:
                                continue
                        placed_ok = False
                        rot_choices = [0.0, 90.0]
                        rng.shuffle(rot_choices)
                        for rot_off in rot_choices:
                            yaw = blk_yaw + rot_off + (180.0 if rng.random() < 0.5 else 0.0)
                            # Tight, architectural Manhattan canyon spacing (2.2-5.0m between Downtown towers!)
                            clr = rng.uniform(2.2, 5.0) if pocket.is_dominant_core else rng.uniform(3.5, 7.5)
                            pb = _try_place_building(sp, px, py, blk.elevation_z, yaw, blk, clearance_m=clr, require_in_block=True)
                            if pb is not None:
                                block_buildings_map.setdefault(blk.block_id, []).append(pb)
                                if tid in supertall_caps:
                                    supertall_counts[tid] = supertall_counts.get(tid, 0) + 1
                                    supertall_positions.setdefault(tid, []).append((px, py))
                                pocket_tower_placed[pocket.pocket_id] = pocket_tower_placed.get(pocket.pocket_id, 0) + 1
                                placed_here += 1
                                placed_ok = True
                                break
                        if placed_ok:
                            break

        # 1. Carve crisp street-to-street alley network inside this block (avoiding pre-placed skyscrapers!)
        b_alleys, b_court = _carve_block_alleys(blk, profile, rng, alley_obb_idx, bldg_obb_idx=bldg_obb_idx)
        if b_alleys:
            alleys.extend(b_alleys)
            block_alleys_map[blk.block_id] = b_alleys
        if b_court is not None:
            courtyards.append(b_court)

        # -------------------------------------------------------------------
        # PASS 0B — CITY-WIDE DENSE MEDIUM-RISE & HIGH-RISE STREET-WALL PASS
        #           Packs 22-62m (6-15 story!) urban blocks shoulder-to-shoulder
        #           aligned straight to rectangular street edges across EVERY district!
        # -------------------------------------------------------------------
        d_mid_pool = district_midrises.get(blk.district_id, high_midrises)
        # Walk EVERY straight street edge first with tight 24-50m urban mid-rises (0.25m clearance!)
        for ei in range(np_v):
            a = poly[ei]
            b = poly[(ei + 1) % np_v]
            eL = dist2(a, b)
            if eL < 22.0:
                continue
            tx, ty = norm2(b[0] - a[0], b[1] - a[1])
            inx, iny = -ty, tx
            edge_yaw = math.degrees(math.atan2(ty, tx))
            s = 0.5
            while s < eL - 18.0:
                rem = eL - s - 0.5
                # In Downtown Core, pack 100% mid/high-rise; outside Downtown, pack ~72% medium-rise street-walls!
                if not in_downtown_core and rng.random() > (0.82 if in_skyline_collar else 0.68):
                    s += 18.0
                    continue
                cands_m = list(d_mid_pool)
                rng.shuffle(cands_m)
                placed_m = False
                for mid_id in cands_m[:6]:
                    sp = profile.assets.get(mid_id)
                    if sp is None or sp.sz > block_max_h or sp.sz < block_min_h:
                        continue
                    for rot90 in (False, True):
                        along_len = sp.sy if rot90 else sp.sx
                        depth_len = sp.sx if rot90 else sp.sy
                        if along_len > rem + 0.2:
                            continue
                        s_mid = s + 0.5 * along_len
                        setback = 0.30
                        px = a[0] + tx * s_mid + inx * (0.5 * depth_len + setback)
                        py = a[1] + ty * s_mid + iny * (0.5 * depth_len + setback)
                        yaw = edge_yaw + (90.0 if rot90 else 0.0)
                        if not _in_reserved_park(px, py):
                            pb = _try_place_building(sp, px, py, blk.elevation_z, yaw, blk, clearance_m=0.25)
                            if pb is not None:
                                block_buildings_map.setdefault(blk.block_id, []).append(pb)
                                s += along_len + rng.uniform(0.30, 0.70)
                                placed_m = True
                                break
                    if placed_m:
                        break
                if not placed_m:
                    s += 12.0

        # Interior medium-rise grid fill (especially dense in Downtown Core & large rectilinear blocks!)
        if wu0 >= 32.0 and dv0 >= 30.0:
            step_mu = 26.0 if in_downtown_core else 32.0
            step_mv = 24.0 if in_downtown_core else 30.0
            tu = u00 + 16.0
            while tu <= u00 + wu0 - 14.0:
                tv = v00 + 16.0
                while tv <= v00 + dv0 - 14.0:
                    px = tu * ca0 - tv * sa0
                    py = tu * sa0 + tv * ca0
                    if point_in_poly(px, py, poly) and not _in_reserved_park(px, py):
                        cands_m = list(d_mid_pool)
                        rng.shuffle(cands_m)
                        for mid_id in cands_m[:5]:
                            sp = profile.assets.get(mid_id)
                            if sp is None or sp.sz > block_max_h or sp.sz < block_min_h:
                                continue
                            yaw = blk_yaw + (90.0 if rng.random() < 0.5 else 0.0)
                            pb = _try_place_building(sp, px, py, blk.elevation_z, yaw, blk, clearance_m=0.25)
                            if pb is not None:
                                block_buildings_map.setdefault(blk.block_id, []).append(pb)
                                break
                    tv += step_mv
                tu += step_mu

        # 2. PASS 1 — Tight Alley-Frontage Packing (Dense multi-story walls flanking EVERY alley!)
        for aseg in b_alleys:
            ax, ay = norm2(aseg.p1[0] - aseg.p0[0], aseg.p1[1] - aseg.p0[1])
            nx, ny = -ay, ax  # left normal
            last_left_fam: str | None = None
            for side_sign in (+1.0, -1.0):
                t = 1.0
                while t < aseg.length_m - 3.0:
                    excl = last_left_fam if side_sign < 0.0 and rng.random() < 0.78 else None
                    pick = _pick_building_candidate(
                        pool_by_fam, fam_weights, 34.0, 28.0, rng,
                        prefer_compact=False, min_height_m=block_min_h, max_height_m=block_max_h, exclude_family=excl,
                    )
                    if pick is None:
                        t += 7.0
                        continue
                    spec, rot90 = pick
                    along_len = spec.sy if rot90 else spec.sx
                    depth_len = spec.sx if rot90 else spec.sy
                    if t + along_len > aseg.length_m + 3.0:
                        pick2 = _pick_building_candidate(
                            pool_by_fam, fam_weights, max(12.0, aseg.length_m - t + 2.0), 22.0, rng,
                            prefer_compact=False, min_height_m=block_min_h, max_height_m=block_max_h,
                        )
                        if pick2 is None:
                            break
                        spec, rot90 = pick2
                        along_len = spec.sy if rot90 else spec.sx
                        depth_len = spec.sx if rot90 else spec.sy

                    s_mid = t + 0.5 * along_len
                    off_n = side_sign * (0.5 * aseg.width_m + 0.5 * depth_len + 0.35)
                    px = aseg.p0[0] + ax * s_mid + nx * off_n
                    py = aseg.p0[1] + ay * s_mid + ny * off_n
                    yaw = aseg.yaw_deg + (90.0 if rot90 else 0.0) + (180.0 if side_sign > 0.0 else 0.0)
                    if not _in_reserved_park(px, py):
                        pb = _try_place_building(spec, px, py, blk.elevation_z, yaw, blk, clearance_m=0.22)
                        if pb is not None:
                            block_buildings_map.setdefault(blk.block_id, []).append(pb)
                            if side_sign > 0.0:
                                last_left_fam = pb.family
                            t += along_len + rng.uniform(0.30, 0.80)
                            continue
                    t += 5.0

        # 3. PASS 2 — Tight Street-Frontage Perimeter Ring (Shoulder-to-shoulder flush street walls!)
        for ei in range(np_v):
            a = poly[ei]
            b = poly[(ei + 1) % np_v]
            eL = dist2(a, b)
            if eL < 10.5:
                continue
            tx, ty = norm2(b[0] - a[0], b[1] - a[1])
            inx, iny = -ty, tx
            edge_yaw = math.degrees(math.atan2(ty, tx))
            s = 0.5
            while s < eL - 8.5:
                rem = eL - s - 0.5
                max_u = min(rem, 48.0)
                max_v = 40.0
                pick = _pick_building_candidate(
                    pool_by_fam, fam_weights, max_u, max_v, rng,
                    prefer_compact=False, min_height_m=block_min_h, max_height_m=block_max_h,
                )
                if pick is None:
                    s += 6.0
                    continue
                spec, rot90 = pick
                along_len = spec.sy if rot90 else spec.sx
                depth_len = spec.sx if rot90 else spec.sy
                s_mid = s + 0.5 * along_len
                setback = rng.uniform(0.20, 0.65)
                px = a[0] + tx * s_mid + inx * (0.5 * depth_len + setback)
                py = a[1] + ty * s_mid + iny * (0.5 * depth_len + setback)
                yaw = edge_yaw + (90.0 if rot90 else 0.0)
                if not _in_reserved_park(px, py):
                    pb = _try_place_building(spec, px, py, blk.elevation_z, yaw, blk, clearance_m=0.20)
                    if pb is not None:
                        block_buildings_map.setdefault(blk.block_id, []).append(pb)
                        s += along_len + rng.uniform(0.25, 0.70)
                        continue
                s += 5.5

        # 4. PASS 3 — Tight Interior Infill Scan (Zero loose gaps! Straight-aligned multi-story packing!)
        wu, dv, u0, v0, ca, sa = wu0, dv0, u00, v00, ca0, sa0
        base_yaw = blk_yaw

        step_u = 7.5
        step_v = 7.5
        u = u0 + 4.5
        while u < u0 + wu - 4.0:
            v = v0 + 4.5
            while v < v0 + dv - 4.0:
                px = u * ca - v * sa
                py = u * sa + v * ca
                if point_in_poly(px, py, poly) and not _in_reserved_park(px, py):
                    for max_dim in (34.0, 26.0, 20.0, 15.0):
                        pick = _pick_building_candidate(
                            pool_by_fam, fam_weights, max_dim, max_dim, rng,
                            prefer_compact=False, min_height_m=block_min_h, max_height_m=block_max_h,
                        )
                        if pick is None:
                            continue
                        spec, rot90 = pick
                        yaw = base_yaw + (90.0 if rot90 else 0.0) + (180.0 if rng.random() < 0.5 else 0.0)
                        pb = _try_place_building(spec, px, py, blk.elevation_z, yaw, blk, clearance_m=0.18)
                        if pb is not None:
                            block_buildings_map.setdefault(blk.block_id, []).append(pb)
                            break
                v += step_v
            u += step_u

    # -----------------------------------------------------------------------
    # Step C: Compute Exact Flanking Building Pairs Along EVERY Alley Segment
    #         (Proves Universal ANY-Building-to-ANY-Building Alleys!)
    # -----------------------------------------------------------------------
    family_pair_counts: dict[str, int] = {}
    part_pair_counts: dict[str, int] = {}
    topo_counts: dict[str, int] = {}
    vibe_counts: dict[str, int] = {}

    for aseg in alleys:
        topo_counts[aseg.topology] = topo_counts.get(aseg.topology, 0) + 1
        vibe_counts[aseg.vibe] = vibe_counts.get(aseg.vibe, 0) + 1
        mx, my = 0.5 * (aseg.p0[0] + aseg.p1[0]), 0.5 * (aseg.p0[1] + aseg.p1[1])
        ax, ay = norm2(aseg.p1[0] - aseg.p0[0], aseg.p1[1] - aseg.p0[1])
        nx, ny = -ay, ax  # left normal

        srch = max(18.0, 0.5 * aseg.length_m + 14.0)
        best_l: tuple[float, PlacedBuilding | None] = (1e18, None)
        best_r: tuple[float, PlacedBuilding | None] = (1e18, None)
        for idx in bldg_obb_idx.query_indices(mx - srch, my - srch, mx + srch, my + srch):
            obb = bldg_obb_idx.items[idx]
            pb = obb.meta
            if not isinstance(pb, PlacedBuilding):
                continue
            dx, dy = pb.x - mx, pb.y - my
            along = abs(dx * ax + dy * ay)
            if along > 0.5 * aseg.length_m + 0.5 * max(pb.sx, pb.sy) + 2.0:
                continue
            lat = dx * nx + dy * ny
            clear_d = abs(lat) - 0.5 * max(pb.sx, pb.sy) - 0.5 * aseg.width_m
            if clear_d > 14.0:
                continue
            if lat > 0.0 and abs(lat) < best_l[0]:
                best_l = (abs(lat), pb)
            elif lat < 0.0 and abs(lat) < best_r[0]:
                best_r = (abs(lat), pb)

        if best_l[1] is not None:
            aseg.left_building_id = best_l[1].building_id
            aseg.left_family = best_l[1].family
            aseg.left_part_id = best_l[1].part_id
        if best_r[1] is not None:
            aseg.right_building_id = best_r[1].building_id
            aseg.right_family = best_r[1].family
            aseg.right_part_id = best_r[1].part_id

        if aseg.left_family and aseg.right_family:
            fp = " <-> ".join(sorted((aseg.left_family, aseg.right_family)))
            family_pair_counts[fp] = family_pair_counts.get(fp, 0) + 1
            pp = " <-> ".join(sorted((aseg.left_part_id, aseg.right_part_id)))
            part_pair_counts[pp] = part_pair_counts.get(pp, 0) + 1

    # -----------------------------------------------------------------------
    # Step D: Dynamic Neighborhood-Matched Alley & Micro-Courtyard Dressing
    # -----------------------------------------------------------------------
    # Stay disciplined on prop count (~4,500–6,500 rich props) to keep total instances comfortably <= 62,000!
    vibe_overhead_map = {
        "neon_market": ("mku_overhead_cable_festoon_6m", "mku_vertical_neon_blade_sign_3m", "mkst_street_food_synth_cart_3m", "mku_steam_vent_grate_2m"),
        "industrial_catwalk": ("mkvm_open_mezzanine_catwalk_6m", "mku_overhead_cable_festoon_6m", "mku_steam_vent_grate_2m", "mkst_recessed_trench_drain_grate_4m"),
        "civic_lantern": ("mkvm_alley_overhead_lantern_span_6m", "mkst_wall_alley_sconce_pair_2m", "mkhs_sculpted_olive_tree_planter_3m", "mkst_cafe_bistro_patio_set_3m"),
        "hillside_stone": ("mkvm_alley_overhead_lantern_span_6m", "mkst_wall_alley_sconce_pair_2m", "mkhs_sculpted_olive_tree_planter_3m", "mkf_civic_planter_bench_4m"),
    }

    # Exact solid-wall anchor verifier so ZERO neon signs, sconces, pipes, festoons, or catwalks EVER float!
    _recessed_facade_keys = ("cylindrical", "skybridge_arcade_galleria", "biodome", "atrium", "cantilever", "crane", "monument", "conservatory")

    def _has_solid_wall_at(px: float, py: float, nx: float, ny: float, side: float, hw: float, z_req: float) -> bool:
        qx = px + side * nx * (hw + 0.65)
        qy = py + side * ny * (hw + 0.65)
        for idx in bldg_obb_idx.query_indices(qx - 1.5, qy - 1.5, qx + 1.5, qy + 1.5):
            b_obb = bldg_obb_idx.items[idx]
            pb = b_obb.meta
            if isinstance(pb, PlacedBuilding) and (pb.z + pb.sz >= z_req + 2.5):
                if any(rk in pb.part_id for rk in _recessed_facade_keys):
                    continue
                dx, dy = qx - b_obb.cx, qy - b_obb.cy
                # Point MUST lie strictly INSIDE the verified straight building wall (0 floating air gaps!)
                if abs(dx * b_obb.ux + dy * b_obb.uy) <= b_obb.hx - 0.10 and abs(dx * b_obb.vx + dy * b_obb.vy) <= b_obb.hy - 0.10:
                    return True
        return False

    # V5: Dense Wall-Hugging Lived-In Universal Alley Dressing (strictly preserving >= 2.2m clear central walking lane,
    # 0 floating wall fixtures via `_has_solid_wall_at`, and 0 prop-on-prop overlaps via `alley_prop_obb`!)
    alley_prop_obb = OBBIndex(cell_size=16.0)
    vibe_ground_pools: dict[str, list[str]] = {
        "neon_market": [
            "mkst_street_food_synth_cart_3m",
            "mku_blackmarket_stall_canopy_4m",
            "mkst_cafe_bistro_patio_set_3m",
            "mku_dripping_condenser_unit_2m",
            "mku_battered_concrete_bollard_row_4m",
        ],
        "industrial_catwalk": [
            "mku_dripping_condenser_unit_2m",
            "mku_alley_steam_chimney_4m",
            "mku_battered_concrete_bollard_row_4m",
            "mku_blackmarket_stall_canopy_4m",
            "mkst_street_food_synth_cart_3m",
        ],
        "civic_lantern": [
            "mkst_cafe_bistro_patio_set_3m",
            "mkf_civic_planter_bench_4m",
            "mkhs_sculpted_olive_tree_planter_3m",
            "mkst_low_path_bollard_cluster_4m",
            "mkf_awning_membrane_civic_4m",
        ],
        "hillside_stone": [
            "mkhs_sculpted_olive_tree_planter_3m",
            "mkf_civic_planter_bench_4m",
            "mkst_cafe_bistro_patio_set_3m",
            "mkst_low_path_bollard_cluster_4m",
            "mkst_street_food_synth_cart_3m",
        ],
    }

    def _try_add_alley_prop(
        part_id: str,
        x: float,
        y: float,
        z: float,
        yaw_deg: float,
        cat: str,
        aseg: AlleySegment,
        *,
        check_prop_obb: bool = True,
    ) -> bool:
        sp = profile.assets.get(part_id)
        if sp is None:
            return False
        if check_prop_obb:
            pobb = OBB2D.create(x, y, max(0.7, 0.45 * sp.sx), max(0.5, 0.45 * sp.sy), yaw_deg)
            if alley_prop_obb.hits_any(pobb, margin=0.35):
                return False
            alley_prop_obb.add(pobb)
        alley_props.append(
            PropPlacement(
                part_id=part_id,
                palette=sp.palette,
                x=round(x, 2),
                y=round(y, 2),
                z=round(z, 2),
                yaw_deg=round(yaw_deg, 2),
                category=cat,
                block_id=aseg.block_id,
                district_id=aseg.district_id,
            )
        )
        return True

    for aseg in alleys:
        ax, ay = norm2(aseg.p1[0] - aseg.p0[0], aseg.p1[1] - aseg.p0[1])
        nx, ny = -ay, ax
        hw = 0.5 * aseg.width_m
        ov_part, wall_part, side_part, floor_part = vibe_overhead_map.get(aseg.vibe, vibe_overhead_map["civic_lantern"])
        if aseg.is_covered and "mkvm_open_mezzanine_catwalk_6m" in profile.assets:
            ov_part = "mkvm_open_mezzanine_catwalk_6m"

        # 1. Overhead cable festoons / lantern spans / catwalks & flush wall signs (STRICTLY anchored to solid walls!)
        n_spans = max(1, min(4, int(aseg.length_m // 12.0)))
        for k in range(n_spans):
            t = (k + 0.5) / n_spans
            px = aseg.p0[0] + (aseg.p1[0] - aseg.p0[0]) * t
            py = aseg.p0[1] + (aseg.p1[1] - aseg.p0[1]) * t
            pz = aseg.z0 + (aseg.z1 - aseg.z0) * t
            ov_z = pz + (5.2 if "catwalk" in ov_part else 4.4)
            wall_l_ov = _has_solid_wall_at(px, py, nx, ny, +1.0, hw, ov_z)
            wall_r_ov = _has_solid_wall_at(px, py, nx, ny, -1.0, hw, ov_z)
            if wall_l_ov and wall_r_ov:
                cat = "alley_catwalk" if "catwalk" in ov_part else "alley_prop"
                _try_add_alley_prop(ov_part, px, py, ov_z, aseg.yaw_deg + 90.0, cat, aseg, check_prop_obb=False)
            # Wall neon/sconce STRICTLY snapped flush onto verified solid wall!
            side = 1.0 if (k % 2 == 0) else -1.0
            if _has_solid_wall_at(px, py, nx, ny, side, hw, pz + 3.0):
                edge_off = side * (hw + 0.22)
                _try_add_alley_prop(
                    wall_part, px + nx * edge_off, py + ny * edge_off, pz + 3.0,
                    aseg.yaw_deg + (0.0 if side > 0 else 180.0), "alley_prop", aseg, check_prop_obb=False,
                )
            # Wall-mounted HVAC pipes on alternate wall side
            if aseg.vibe in ("industrial_catwalk", "neon_market") and _has_solid_wall_at(px, py, nx, ny, -side, hw, pz + 2.2):
                p_off = -side * (hw - 0.15)
                _try_add_alley_prop(
                    "mku_tangled_pipe_manifold_4m", px + nx * p_off, py + ny * p_off, pz + 1.5,
                    aseg.yaw_deg + (180.0 if side > 0 else 0.0), "alley_prop", aseg, check_prop_obb=False,
                )

        # 2. Dense Wall-Hugging Ground Street-Life Rhythm (~7.5m spacing, strictly keeping >= 2.2m central lane open!)
        if not aseg.is_stair and aseg.length_m >= 8.0 and aseg.width_m >= 3.8:
            # Clear half-lane >= 1.1m -> prop center sits hugging wall apron at max(1.45, hw - 0.72)
            hug_off = max(1.42, hw - 0.68)
            g_pool = vibe_ground_pools.get(aseg.vibe, vibe_ground_pools["civic_lantern"])
            n_bays = max(1, min(6, int((aseg.length_m - 3.0) // 7.5)))
            for bi in range(n_bays):
                tb = (bi + 0.5) / n_bays
                s_dist = 2.0 + tb * (aseg.length_m - 4.0)
                bx = aseg.p0[0] + ax * s_dist
                by = aseg.p0[1] + ay * s_dist
                bz = aseg.z0 + (aseg.z1 - aseg.z0) * (s_dist / max(1.0, aseg.length_m)) + 0.14
                # Alternate left & right walls (or dress BOTH walls on wider >= 5.2m market alleys!)
                sides_here = (+1.0, -1.0) if (aseg.width_m >= 5.2 and bi % 2 == 0) else ((1.0 if bi % 2 == 0 else -1.0),)
                for sgn in sides_here:
                    if not _has_solid_wall_at(bx, by, nx, ny, sgn, hw, bz + 1.0):
                        continue
                    pick_p = g_pool[(bi + aseg.block_id + (0 if sgn > 0 else 2)) % len(g_pool)]
                    _try_add_alley_prop(
                        pick_p,
                        bx + nx * (sgn * hug_off),
                        by + ny * (sgn * hug_off),
                        bz,
                        aseg.yaw_deg + (0.0 if sgn > 0 else 180.0),
                        "alley_prop",
                        aseg,
                        check_prop_obb=True,
                    )

        # 3. Center recessed drain/steam vent grates + grounded entry bollards framing street entrance
        if floor_part in profile.assets and aseg.length_m >= 10.0 and not aseg.is_stair:
            mx, my = 0.5 * (aseg.p0[0] + aseg.p1[0]), 0.5 * (aseg.p0[1] + aseg.p1[1])
            mz = 0.5 * (aseg.z0 + aseg.z1)
            _try_add_alley_prop(floor_part, mx, my, mz + 0.05, aseg.yaw_deg, "alley_prop", aseg, check_prop_obb=False)
            bollard_p = "mku_battered_concrete_bollard_row_4m" if aseg.vibe in ("industrial_catwalk", "neon_market") else "mkst_low_path_bollard_cluster_4m"
            if aseg.length_m >= 14.0 and aseg.width_m >= 4.0:
                bx_e = aseg.p0[0] + ax * 1.5 + nx * (hw - 0.55)
                by_e = aseg.p0[1] + ay * 1.5 + ny * (hw - 0.55)
                _try_add_alley_prop(bollard_p, bx_e, by_e, aseg.z0 + 0.14, aseg.yaw_deg, "alley_prop", aseg, check_prop_obb=True)

    # Dress sunlit interior pocket micro-courtyards with centerpiece fountain/olive trees & benches!
    for mc in courtyards:
        center_part = (
            "mkhs_tiered_marble_fountain_6m"
            if mc.vibe in ("civic_lantern", "hillside_stone") and "mkhs_tiered_marble_fountain_6m" in profile.assets
            else "mkhs_sculpted_olive_tree_planter_3m"
        )
        if center_part in profile.assets:
            alley_props.append(
                PropPlacement(
                    part_id=center_part,
                    palette=profile.assets[center_part].palette,
                    x=mc.cx,
                    y=mc.cy,
                    z=mc.z,
                    yaw_deg=mc.yaw_deg,
                    category="courtyard_prop",
                    block_id=mc.block_id,
                    district_id=mc.district_id,
                )
            )
        # 4 perimeter olive trees / benches nestled cleanly around courtyard rim
        for k in range(4):
            ang = math.radians(mc.yaw_deg + k * 90.0 + 45.0)
            r_off = max(3.5, mc.radius_m - 2.4)
            px = mc.cx + r_off * math.cos(ang)
            py = mc.cy + r_off * math.sin(ang)
            part = "mkhs_sculpted_olive_tree_planter_3m" if (k % 2 == 0) else "mkf_civic_planter_bench_4m"
            if part in profile.assets:
                alley_props.append(
                    PropPlacement(
                        part_id=part,
                        palette=profile.assets[part].palette,
                        x=round(px, 2),
                        y=round(py, 2),
                        z=mc.z,
                        yaw_deg=round(mc.yaw_deg + k * 90.0, 2),
                        category="courtyard_prop",
                        block_id=mc.block_id,
                        district_id=mc.district_id,
                    )
                )

    # Summary statistics
    built_footprint_m2 = sum(b.sx * b.sy for b in buildings)
    total_buildable_m2 = max(1.0, sum(b.buildable_area_m2 for b in blocks))
    unique_bldg_parts = len({b.part_id for b in buildings})
    by_family: dict[str, int] = {}
    for b in buildings:
        by_family[b.family] = by_family.get(b.family, 0) + 1

    # Pick rich representative alley showcase samples across topologies & mixed building pairs
    showcase_samples: dict[str, list[dict[str, Any]]] = {}
    for aseg in alleys:
        if not (aseg.left_family and aseg.right_family):
            continue
        arr = showcase_samples.setdefault(aseg.topology, [])
        if len(arr) < 12:
            arr.append({
                "alley_id": aseg.alley_id,
                "block_id": aseg.block_id,
                "district": aseg.district_id,
                "vibe": aseg.vibe,
                "p0": [round(aseg.p0[0], 2), round(aseg.p0[1], 2)],
                "p1": [round(aseg.p1[0], 2), round(aseg.p1[1], 2)],
                "z0": aseg.z0,
                "z1": aseg.z1,
                "width_m": aseg.width_m,
                "length_m": aseg.length_m,
                "yaw_deg": aseg.yaw_deg,
                "left_family": aseg.left_family,
                "right_family": aseg.right_family,
                "left_part": aseg.left_part_id,
                "right_part": aseg.right_part_id,
            })

    # Per-pocket skyscraper distribution audit
    pocket_skyscrapers: dict[str, int] = {pk.pocket_id: 0 for pk in profile.skyline_pockets}
    pocket_skyscrapers["outside_pockets"] = 0
    pocket_midrises: dict[str, int] = {pk.pocket_id: 0 for pk in profile.skyline_pockets}
    pocket_midrises["outside_pockets"] = 0
    for b in buildings:
        pk, pt = _block_skyline_pocket(b.x, b.y)
        key = pk.pocket_id if (pk is not None and pt <= 1.25) else "outside_pockets"
        if b.sz >= 90.0:
            pocket_skyscrapers[key] = pocket_skyscrapers.get(key, 0) + 1
        elif b.sz >= 45.0:
            pocket_midrises[key] = pocket_midrises.get(key, 0) + 1

    stats = {
        "total_buildings": len(buildings),
        "skyscrapers_ge_90m": sum(1 for b in buildings if b.sz >= 90.0),
        "high_midrises_45_to_90m": sum(1 for b in buildings if 45.0 <= b.sz < 90.0),
        "skyscrapers_by_pocket": pocket_skyscrapers,
        "high_midrises_by_pocket": pocket_midrises,
        "enterable_buildings": sum(1 for b in buildings if b.is_enterable),
        "unique_building_parts_used": unique_bldg_parts,
        "buildings_by_family": by_family,
        "built_coverage_pct": round(100.0 * built_footprint_m2 / total_buildable_m2, 1),
        "total_alley_segments": len(alleys),
        "unique_alley_blocks": len(block_alleys_map),
        "micro_courtyards": len(courtyards),
        "alley_props_placed": len(alley_props),
        "alley_topologies": topo_counts,
        "alley_vibes": vibe_counts,
        "distinct_building_family_alley_pairs": len(family_pair_counts),
        "distinct_building_part_alley_pairs": len(part_pair_counts),
        "top_family_alley_pairs": dict(sorted(family_pair_counts.items(), key=lambda kv: -kv[1])[:18]),
        "showcase_samples": showcase_samples,
    }

    return PackingResult(
        buildings=buildings,
        alleys=alleys,
        courtyards=courtyards,
        alley_props=alley_props,
        building_obb_index=bldg_obb_idx,
        alley_obb_index=alley_obb_idx,
        stats=stats,
    )
