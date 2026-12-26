#!/usr/bin/env python3
"""Compile the generated streets, plazas and rail system on CPU with NumPy.

    python3 Tools/sites/city_gen_v2/build_meridian_next_chunks.py

The legacy Blender invocation with arguments after -- remains supported.
No DCC or GPU is required.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path
from typing import Any

if __package__:
    from .capitol_walk import capitol_walk
    from .skyline import make_tower
    from .coastal_service import FLEET
    from .harbour_vessels import make_vessel
    from .quay_planting import PLANTING, make_tree
    from .waterfront_mesh import MATERIALS
    from .chunk_mesh import ChunkMesh, XYZ, subtract_plazas
    from .street_surface import StreetNetwork
    from .harbour_geometry import add_berth, add_market
    from .wayfinding import add_marker
    from .transit_signs import add_sign
else:
    from capitol_walk import capitol_walk
    from skyline import make_tower
    from coastal_service import FLEET
    from harbour_vessels import make_vessel
    from quay_planting import PLANTING, make_tree
    from waterfront_mesh import MATERIALS
    from chunk_mesh import ChunkMesh, XYZ, subtract_plazas
    from street_surface import StreetNetwork
    from harbour_geometry import add_berth, add_market
    from wayfinding import add_marker
    from transit_signs import add_sign

REPO_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_SPEC = REPO_ROOT / "Content" / "Data" / "World" / "meridian_next_geometry.json"
DEFAULT_OUT = REPO_ROOT / "SourceAssets" / "generated" / "loc_kit" / "meridian_next_chunks_kit"

SLOTS: list[tuple[str, tuple[float, float, float]]] = [
    ("mn_street_road", (0.18, 0.25, 0.36)),      # 0: Slate Blue-Grey carriageway
    ("mn_street_inter", (0.25, 0.35, 0.48)),     # 1: Seamless exact-angle intersection hub
    ("mn_sidewalk_curb", (0.58, 0.60, 0.63)),    # 2: Raised sidewalks & limestone coping
    ("mn_alley_pave", (0.86, 0.38, 0.12)),       # 3: Warm Terracotta / Amber organic alleys
    ("mn_alley_courtyard", (0.88, 0.52, 0.18)),  # 4: Sunlit interior micro-courtyard paving
    ("mn_plaza_terrace", (0.52, 0.54, 0.57)),    # 5: Horizontally flat stepped civic terrace stone
    ("mn_retaining_wall", (0.30, 0.32, 0.36)),   # 6: Board-formed vertical retaining walls & piers
    ("mn_park_turf", (0.12, 0.42, 0.16)),        # 7: Lush Forest-Green pocket park turf beds
    ("mn_stair_stone", (0.82, 0.77, 0.68)),      # 8: Stepped civic stair treads & risers
    ("mn_rail_deck", (0.04, 0.82, 0.96)),        # 9: Seamless curved elevated magrail deck
    ("mn_road_marking", (0.88, 0.88, 0.84)),     # 10: Crisp crosswalk zebra stripes & lane markings
    ("mn_drain_grate", (0.11, 0.14, 0.19)),      # 11: Recessed gunmetal street/alley utility drain grates
    ("sub_titanium_frame", (0.19, 0.34, 0.38)),
    ("sub_emi_cyan", (0.04, 0.54, 0.86)),
    ("sub_emi_warm", (0.96, 0.54, 0.19)),
    ("tactile_yellow", (0.79, 0.46, 0.14)),
    ("mer_gold_trim", (0.70, 0.43, 0.25)),
] + MATERIALS + [
    ("mer_plaza_granite", (.53, .525, .502)),
    ("mer_industrial_deck", (.37, .392, .423)),
]
SLOT_IDX = {name: i for i, (name, _) in enumerate(SLOTS)}


def _add_box_aligned(
    bm: ChunkMesh,
    ax: float, ay: float, az: float,
    bx: float, by: float, bz: float,
    half_w: float,
    depth_down: float,
    mat_top: int,
    mat_side: int,
    *,
    lift_z: float = 0.0,
    cap: bool = True,
    underside: bool = False,
) -> None:
    dx, dy = bx - ax, by - ay
    L = math.hypot(dx, dy)
    if L < 0.002:
        return
    nx, ny = -dy / L, dx / L
    t0 = (ax - nx * half_w, ay - ny * half_w, az + lift_z)
    t1 = (bx - nx * half_w, by - ny * half_w, bz + lift_z)
    t2 = (bx + nx * half_w, by + ny * half_w, bz + lift_z)
    t3 = (ax + nx * half_w, ay + ny * half_w, az + lift_z)
    bm.face((t0, t1, t2, t3), mat_top, collide=depth_down > 0.01)
    if depth_down > 0.01:
        b0 = (t0[0], t0[1], t0[2] - depth_down)
        b1 = (t1[0], t1[1], t1[2] - depth_down)
        b2 = (t2[0], t2[1], t2[2] - depth_down)
        b3 = (t3[0], t3[1], t3[2] - depth_down)
        bm.face((b0, b1, t1, t0), mat_side)
        bm.face((t3, t2, b2, b3), mat_side)
        if cap:
            bm.face((b3, b0, t0, t3), mat_side)
            bm.face((b1, b2, t2, t1), mat_side)
        if underside:
            bm.face((b3, b2, b1, b0), mat_side)


def _add_stepped_stairs(
    bm: ChunkMesh,
    ax: float, ay: float, az: float,
    bx: float, by: float, bz: float,
    half_w: float,
    mat_step: int,
    mat_side: int,
) -> None:
    dx, dy, dz = bx - ax, by - ay, bz - az
    L = math.hypot(dx, dy)
    if L < 1.0 or abs(dz) < 0.35:
        _add_box_aligned(bm, ax, ay, az, bx, by, bz, half_w, 0.8, mat_step, mat_side)
        return
    if dz > 0.:
        return _add_stepped_stairs(bm, bx, by, bz, ax, ay, az, half_w, mat_step, mat_side)
    n_steps = max(3, math.ceil(abs(dz) / 0.18))
    nx, ny = -dy / L * half_w, dx / L * half_w

    def point(sign, step, z):
        return ax + dx*step/n_steps + sign*nx, ay + dy*step/n_steps + sign*ny, z

    for k in range(n_steps):
        z = az + dz * (k + 0.5) / n_steps
        a, b = point(-1, k, z), point(-1, k+1, z)
        c, d = point(1, k+1, z), point(1, k, z)
        bm.face((a, b, c, d), mat_step)
        if k+1 < n_steps:
            next_z = z + dz/n_steps
            bm.face((b, point(-1, k+1, next_z), point(1, k+1, next_z), c), mat_side)
        za, zb = az + dz*k/n_steps - .42, az + dz*(k+1)/n_steps - .42
        bm.face((a, point(-1, k, za), point(-1, k+1, zb), b), mat_side)
        bm.face((d, c, point(1, k+1, zb), point(1, k, za)), mat_side)
        if (k == 0 or k == n_steps-1) and L / n_steps > .20:
            bm.face((point(-1, k+.45, z+.009), point(-1, k+.78, z+.009),
                     point(1, k+.78, z+.009), point(1, k+.45, z+.009)), SLOT_IDX["tactile_yellow"], collide=False)
    bm.face((point(1, 0, az-.42), point(1, n_steps, bz-.42),
             point(-1, n_steps, bz-.42), point(-1, 0, az-.42)), mat_side)


def _add_poly_fan_3d(
    bm: ChunkMesh, center: tuple[float, float, float], ring_3d: list[list[float]], ox: float, oy: float, oz: float, mat_i: int, *, z_bias: float = 0.0
) -> None:
    n = len(ring_3d)
    if n < 3:
        return
    cx, cy, cz = center[0] - ox, center[1] - oy, center[2] - oz + z_bias
    vc = (cx, cy, cz)
    vs = [(p[0] - ox, p[1] - oy, p[2] - oz + z_bias) for p in ring_3d]
    for i in range(n):
        v1 = vs[i]
        v2 = vs[(i + 1) % n]
        area2 = (v1[0] - cx) * (v2[1] - cy) - (v1[1] - cy) * (v2[0] - cx)
        if abs(area2) < 1e-4:
            continue
        tri = (vc, v1, v2) if area2 > 0.0 else (vc, v2, v1)
        bm.face(tri, mat_i)


def _add_swept_viaduct_spline(
    bm: ChunkMesh,
    pts: list[list[float]],
    ox: float,
    oy: float,
    oz: float,
    deck_width_m: float,
    is_closed: bool,
    mat_deck: int,
    mat_pier: int,
) -> None:
    """Sweeps ONE UNIFIED, WATERTIGHT, SMOOTH CURVED 3D SCULPTED ELEVATED HIGHWAY/MAGRAIL MESH
    along `pts` (`[x, y, z, ground_z, in_station]`) with shared ring vertices (ZERO disconnected straight boxes!),
    complete with underside box-girder spine, chamfered haunches, dual acoustic parapets, raised central magrail
    guideway, and spaced sculpted concrete Y-piers grounded cleanly down to terrain!"""
    n = len(pts)
    if n < 2:
        return
    s_lat = deck_width_m / 10.6
    profile_2d = [
        (-2.5 * s_lat, -2.05),
        (+2.5 * s_lat, -2.05),
        (+5.25 * s_lat, -0.75),
        (+5.55 * s_lat, +1.35),
        (+5.10 * s_lat, +1.35),
        (+4.95 * s_lat, +0.00),
        (+0.85 * s_lat, +0.00),
        (+0.62 * s_lat, +0.58),
        (-0.62 * s_lat, +0.58),
        (-0.85 * s_lat, +0.00),
        (-4.95 * s_lat, +0.00),
        (-5.10 * s_lat, +1.35),
        (-5.55 * s_lat, +1.35),
        (-5.25 * s_lat, -0.75),
    ]
    np_ring = len(profile_2d)

    n_unique = n - 1 if (is_closed and n > 2) else n
    rings: list[list[XYZ]] = []
    tangents: list[tuple[float, float]] = []
    normals: list[tuple[float, float]] = []

    for i in range(n_unique):
        if is_closed:
            pm = pts[(i - 1) % n_unique]
            pp = pts[(i + 1) % n_unique]
        else:
            pm = pts[max(0, i - 1)]
            pp = pts[min(n_unique - 1, i + 1)]
        dx = float(pp[0]) - float(pm[0])
        dy = float(pp[1]) - float(pm[1])
        L = math.hypot(dx, dy)
        tx, ty = (1.0, 0.0) if L < 1e-5 else (dx / L, dy / L)
        if len(pts[i]) >= 8:
            tx, ty = pts[i][5:7]  # Global tangent preserved across tile boundaries.
        rx, ry = ty, -tx
        tangents.append((tx, ty))
        normals.append((rx, ry))

        px = float(pts[i][0]) - ox
        py = float(pts[i][1]) - oy
        pz = float(pts[i][2]) - oz
        ring_v = [(px + rx * lat, py + ry * lat, pz + dz) for (lat, dz) in profile_2d]
        rings.append(ring_v)

    n_spans = n_unique if is_closed else (n_unique - 1)
    for i in range(n_spans):
        ra = rings[i]
        rb = rings[(i + 1) % n_unique]
        for k in range(np_ring):
            kn = (k + 1) % np_ring
            # The profile runs along the right vector. Traverse the span
            # first so the deck faces up and the girder underside faces down.
            material = SLOT_IDX["mn_drain_grate"] if k in (5, 9) else mat_deck
            if k in (3, 11):
                material = SLOT_IDX["mn_sidewalk_curb"]
            bm.face((ra[k], rb[k], rb[kn], ra[kn]), material)

        # Recessed guide rails on each running surface and a light on the
        # outside of each parapet. The platform approaches change colour.
        def stripe(index: int, lateral: float, height: float) -> XYZ:
            p = pts[index]
            u, v = normals[index]
            return p[0] - ox + u*lateral, p[1] - oy + v*lateral, p[2] - oz + height

        j = (i + 1) % n_unique
        light = SLOT_IDX["sub_emi_warm" if len(pts[i]) > 4 and pts[i][4] else "sub_emi_cyan"]
        for side in (-1., 1.):
            a, b = (i, j) if side > 0. else (j, i)
            bm.face((stripe(a, 5.49*side, .71), stripe(b, 5.49*side, .71),
                     stripe(b, 5.51*side, .85), stripe(a, 5.51*side, .85)), light, collide=False)
            for offset in (1.91, 3.67):
                bm.face((stripe(a, (offset+.09)*side, .018), stripe(b, (offset+.09)*side, .018),
                         stripe(b, (offset-.09)*side, .018), stripe(a, (offset-.09)*side, .018)),
                        mat_deck, collide=False)

    if len(pts[0]) >= 8:
        # Right endpoints are owned by the next chunk, except for the
        # terminal itself where no pier is required.
        piers = [i for i in range(n_spans) if pts[i][7]]
    else:
        piers = range(4, n_unique - 3, 9)
    for i in piers:
        if len(pts[i]) >= 5 and int(pts[i][4]) != 0:
            continue
        px = float(pts[i][0]) - ox
        py = float(pts[i][1]) - oy
        pz = float(pts[i][2]) - oz
        gz = (float(pts[i][3]) if len(pts[i]) >= 4 else 3.2) - oz
        col_top_z = pz - 2.0
        col_bot_z = min(col_top_z - 2.0, gz - 3.5)
        tx, ty = tangents[i]
        rx, ry = normals[i]

        def _add_prism(z_b: float, z_t: float, h_t_b: float, h_r_b: float, h_t_t: float, h_r_t: float, r_off_b: float = 0.0, r_off_t: float = 0.0) -> None:
            vb = [
                (px + tx * (-h_t_b) + rx * (r_off_b - h_r_b), py + ty * (-h_t_b) + ry * (r_off_b - h_r_b), z_b),
                (px + tx * (+h_t_b) + rx * (r_off_b - h_r_b), py + ty * (+h_t_b) + ry * (r_off_b - h_r_b), z_b),
                (px + tx * (+h_t_b) + rx * (r_off_b + h_r_b), py + ty * (+h_t_b) + ry * (r_off_b + h_r_b), z_b),
                (px + tx * (-h_t_b) + rx * (r_off_b + h_r_b), py + ty * (-h_t_b) + ry * (r_off_b + h_r_b), z_b),
            ]
            vt = [
                (px + tx * (-h_t_t) + rx * (r_off_t - h_r_t), py + ty * (-h_t_t) + ry * (r_off_t - h_r_t), z_t),
                (px + tx * (+h_t_t) + rx * (r_off_t - h_r_t), py + ty * (+h_t_t) + ry * (r_off_t - h_r_t), z_t),
                (px + tx * (+h_t_t) + rx * (r_off_t + h_r_t), py + ty * (+h_t_t) + ry * (r_off_t + h_r_t), z_t),
                (px + tx * (-h_t_t) + rx * (r_off_t + h_r_t), py + ty * (-h_t_t) + ry * (r_off_t + h_r_t), z_t),
            ]
            for a, b, c, d in (
                (vb[0], vb[1], vt[1], vt[0]),
                (vb[1], vb[2], vt[2], vt[1]),
                (vb[2], vb[3], vt[3], vt[2]),
                (vb[3], vb[0], vt[0], vt[3]),
            ):
                bm.face((d, c, b, a), mat_pier)

        neck_z = max(col_bot_z + 1.5, col_top_z - 3.2)
        _add_prism(col_bot_z, neck_z, 1.05, 1.15, 0.95, 1.35)
        _add_prism(neck_z, col_top_z + 0.5, 0.90, 0.85, 0.95, 0.95, r_off_b=-0.45, r_off_t=-2.3 * s_lat)
        _add_prism(neck_z, col_top_z + 0.5, 0.90, 0.85, 0.95, 0.95, r_off_b=+0.45, r_off_t=+2.3 * s_lat)


def _bridge_openings(network):
    """Decks can meet quay walls on a different tile, including across a split span.

    Intersect the two outside pavement lines with the end stations of the road.
    An acute miter can pull the outside edge inwards by metres. Clipping at the
    nominal width alone would open a hole beside the shortened footway.
    """
    def side(arm):
        a, b = arm.start[1], arm.end[1]
        d = arm.chainage(b) - arm.chainage(a)
        width = arm.road + arm.pavement
        def offset(at):
            span = width
            if d > .01:
                t = (arm.chainage(at) - arm.chainage(a)) / d
                x, y = (a[i] + t*(b[i]-a[i]) - at[i] for i in range(2))
                span = min(width, max(arm.road, y*arm.dx - x*arm.dy))
            return at[0] - arm.dy * span, at[1] + arm.dx * span
        return offset(arm.b), offset(arm.a)

    ends = {}
    for bridge in getattr(network, "bridges", ()):
        left, right = network.halves(bridge)
        r0, r1 = side(right)
        l1, l0 = side(left)
        yield dict(ring=(r0, r1, l1, l0), origin=left.a)
        # Two spans sharing a station can have different bearings. Their
        # perpendicular end planes leave an uncut triangle on the outside
        # of the bend. Fill that triangle only, in the same CCW winding.
        for station, a, b in ((left.a, l0, r0), (left.b, r1, l1)):
            x, y, _ = station
            previous = ends.setdefault(station, [])
            for start, end in previous:
                for p, q in ((a, end), (start, b)):
                    area = (p[0]-x)*(q[1]-y) - (p[1]-y)*(q[0]-x)
                    if area > .00001:
                        yield dict(ring=((x, y), p, q), origin=station)
            previous.append((a, b))


# Set to "quiet" for the designed signs of quiet_signs.py. The published tiles
# are pinned by hash in districts/quarter_ground_v2.json, so changing this
# needs a new receipt.
SIGNAGE = None


def build_chunk(chunk: dict[str, Any], network: StreetNetwork) -> ChunkMesh:
    bm = ChunkMesh(SLOTS)
    bm.signage = SIGNAGE
    ox, oy, oz = [float(v) for v in chunk["origin"]]

    m_sw = SLOT_IDX["mn_sidewalk_curb"]
    m_alley = SLOT_IDX["mn_alley_pave"]
    m_court = SLOT_IDX["mn_alley_courtyard"]
    m_plaza = SLOT_IDX["mn_plaza_terrace"]
    m_wall = SLOT_IDX["mn_retaining_wall"]
    m_park = SLOT_IDX["mn_park_turf"]
    m_stair = SLOT_IDX["mn_stair_stone"]
    m_rail = SLOT_IDX["mn_rail_deck"]
    m_mark = SLOT_IDX["mn_road_marking"]
    m_grate = SLOT_IDX["mn_drain_grate"]
    m_link = SLOT_IDX["sub_titanium_frame"]

    # Build street joints once across all tiles, then translate at export.
    for road in chunk["streets"]:
        network.emit(bm, road, SLOT_IDX)
    bm.translate((-ox, -oy, -oz))
    for road in chunk["streets"]:
        if not road["is_bridge"]:
            continue
        p0, p1 = road["p0"], road["p1"]
        n_piers = max(1, round(math.dist(p0, p1) / 48))
        for index in range(1, n_piers):
            t = index / n_piers
            x, y, z = (a + (b - a) * t - o for a, b, o in zip(p0, p1, chunk["origin"]))
            _add_box_aligned(bm, x - 2, y, z - 3.26, x + 2, y, z - 3.26, 2.5, 18., m_wall, m_wall)

    # 2B. Crisp Continuous Curving Waterfront Quay Seawalls, Coping, Balustrades & Boat-Dock Landings!
    quay = ChunkMesh(SLOTS)
    for qw in chunk.get("quay_walls", []):
        p0, p1 = qw["p0"], qw["p1"]
        ax, ay, az = p0[0] - ox, p0[1] - oy, p0[2] - oz
        bx, by, bz = p1[0] - ox, p1[1] - oy, p1[2] - oz
        inx, iny = float(qw["inward_n"][0]), float(qw["inward_n"][1])
        # Wide limestone waterfront promenade apron + deep vertical concrete seawall dropping into bay (-8m)
        _add_box_aligned(quay, ax + inx * 1.4, ay + iny * 1.4, az, bx + inx * 1.4, by + iny * 1.4, bz, 1.8, 10.5, m_sw, m_wall)
        # Keep both the ship apron and the low jetty open to pedestrians.
        opening = qw.get("apron_mouth_m", 4.7 if qw.get("has_dock_landing") else 0.)
        length = math.hypot(bx - ax, by - ay)
        if qw.get("widened"):
            continue
        spans = [(0., 1.)]
        if opening:
            gap = min(.5, opening*.5 / length)
            spans = [(0., .5-gap), (.5+gap, 1.)]
        for start, end in spans:
            a = (ax+(bx-ax)*start, ay+(by-ay)*start, az+(bz-az)*start)
            b = (ax+(bx-ax)*end, ay+(by-ay)*end, az+(bz-az)*end)
            _add_box_aligned(quay, *a, *b, .28, .76, m_sw, m_wall, lift_z=.73)
            _add_box_aligned(quay, *a, *b, .12, 0., SLOT_IDX["mer_gold_trim"], m_sw, lift_z=.746)
        # Periodic stepped boat-dock landing jutting cleanly out toward the water!
        if qw.get("has_dock_landing"):
            mx, my, mz = 0.5 * (ax + bx), 0.5 * (ay + by), 0.5 * (az + bz)
            wx, wy = -inx, -iny
            # Stepped stone stair flight descending from promenade down to floating dock pier at z=+1.0m
            _add_stepped_stairs(quay, mx, my, mz, mx + wx * 6.5, my + wy * 6.5, 1.0 - oz, 2.2, m_stair, m_wall)
            _add_box_aligned(quay, mx + wx * 6.2, my + wy * 6.2, 1.0 - oz, mx + wx * 14.5, my + wy * 14.5, 1.0 - oz, 3.4, 2.8, m_sw, m_wall)

    # Both render and collision builds cut only waterside masonry. Never
    # punch through the host carriageway, bridge piers or nearby terraces.
    subtract_plazas(quay, tuple(_bridge_openings(network)), chunk["origin"])
    for group, faces in quay.faces.items():
        if faces:
            bm.faces[group].extend(faces)

    if "capitol_walk" in chunk:
        capitol_walk(bm,SLOT_IDX,chunk["capitol_walk"],chunk["origin"])
    for berth in chunk.get("berths", []):
        add_berth(bm, SLOT_IDX, berth, chunk["origin"], plated=getattr(network, "plated_berths", False))

    # 3. Seamless Warm Terracotta Organic Alleys (w/ Recessed Center Drain Channel + Raised Side Curbs!) & Micro-Courtyards
    for al in chunk.get("alleys", []):
        p0, p1 = al["p0"], al["p1"]
        ax, ay, az = p0[0] - ox, p0[1] - oy, p0[2] - oz
        bx, by, bz = p1[0] - ox, p1[1] - oy, p1[2] - oz
        hw = 0.5 * float(al["width_m"])
        if al.get("is_stair") and abs(bz - az) >= 0.45:
            _add_stepped_stairs(bm, ax, ay, az, bx, by, bz, hw, m_alley, m_wall)
        else:
            _add_box_aligned(bm, ax, ay, az, bx, by, bz, hw, 0.45, m_alley, m_wall, lift_z=0.06)
            dx, dy = bx - ax, by - ay
            L = math.hypot(dx, dy)
            if L >= 4.0 and hw >= 1.5:
                nx, ny = -dy / L, dx / L
                # V5: Recessed dark gunmetal center drainage grate channel running down alley spine!
                _add_box_aligned(bm, ax, ay, az, bx, by, bz, 0.22, 0.0, m_grate, m_wall, lift_z=0.075)
                # V5: Raised pale-limestone side wall-curb aprons (+0.14m) flanking BOTH alley walls!
                curb_w = min(0.45, hw * 0.22)
                for sgn in (-1.0, 1.0):
                    c_off = sgn * (hw - 0.5 * curb_w)
                    _add_box_aligned(
                        bm,
                        ax + nx * c_off, ay + ny * c_off, az + 0.14,
                        bx + nx * c_off, by + ny * c_off, bz + 0.14,
                        0.5 * curb_w,
                        0.12,
                        m_sw,
                        m_wall,
                    )

    for mc in chunk.get("courtyards", []):
        ctr = mc["center"]
        c3 = (float(ctr[0]), float(ctr[1]), float(ctr[2]) + 0.08)
        ring3 = [[p[0], p[1], c3[2]] for p in mc["poly"]]
        _add_poly_fan_3d(bm, c3, ring3, ox, oy, oz, m_court)
        # V5: Crisp pale-limestone curb rim framing every sunlit micro-courtyard!
        mpoly = mc["poly"]
        nm = len(mpoly)
        for i in range(nm):
            p0, p1 = mpoly[i], mpoly[(i + 1) % nm]
            _add_box_aligned(
                bm,
                p0[0] - ox, p0[1] - oy, c3[2] - oz + 0.06,
                p1[0] - ox, p1[1] - oy, c3[2] - oz + 0.06,
                0.22, 0.08, m_sw, m_wall,
            )

    # 4. Exact-Polygon Horizontally Flat Stepped Architectural Terraces (normal.z == 1.000!) + Limestone Coping Borders
    for ter in chunk.get("terraces", []):
        poly = ter["poly"]
        tris = ter["tris"]
        tz = float(ter["z"]) - oz
        sk = float(ter.get("skirt_depth_m", 10.0))
        top_vs = [(p[0] - ox, p[1] - oy, tz) for p in poly]
        if "cut_surface" in ter:
            for sub in ter["cut_surface"]:
                bm.face([(v[0]-ox, v[1]-oy, tz) for v in sub], m_plaza)
        else:
            for a, b, c in tris:
                bm.face((top_vs[a], top_vs[b], top_vs[c]), m_plaza)
        # Vertical retaining skirt around exact perimeter (zero floating edges!)
        n_v = len(poly)
        bot_vs = [(p[0] - ox, p[1] - oy, tz - sk) for p in poly]
        for i in range(n_v):
            j = (i + 1) % n_v
            bm.face((top_vs[i], bot_vs[i], bot_vs[j], top_vs[j]), m_wall)
        # A narrow coping is passable at every ramp and stair landing.
        coping_h, coping_hw = .022, .19
        for i in range(n_v):
            p0, p1 = poly[i], poly[(i + 1) % n_v]
            _add_box_aligned(
                bm,
                p0[0] - ox, p0[1] - oy, tz + coping_h,
                p1[0] - ox, p1[1] - oy, tz + coping_h,
                coping_hw, coping_h + 0.04, m_sw, m_wall,
            )

    for p0, p1, half, depth in chunk.get("plinths", []):
        _add_box_aligned(bm, p0[0]-ox, p0[1]-oy, p0[2]-oz,
                         p1[0]-ox, p1[1]-oy, p1[2]-oz, half, depth, m_sw, m_wall)

    for link in chunk.get("terrace_access", []):
        lot = [a - o for a, o in zip(link["terrace"], chunk["origin"])]
        walk = [a - o for a, o in zip(link["pavement"], chunk["origin"])]
        lot[2] += .035
        walk[2] += .026
        _add_stepped_stairs(bm, *lot, *walk, link["width_m"]*.5, m_stair, m_wall)

    # 5. Raised Lush Forest-Green Pocket Park Planter Beds
    for pk in chunk.get("parks", []):
        poly = pk["poly"]
        tris = pk["tris"]
        pz = float(pk["z"]) - oz
        top_vs = [(p[0] - ox, p[1] - oy, pz) for p in poly]
        for a, b, c in tris:
            bm.face((top_vs[a], top_vs[b], top_vs[c]), m_park)
        # Limestone seat-wall planter curb
        n_v = len(poly)
        bot_vs = [(p[0] - ox, p[1] - oy, pz - 0.50) for p in poly]
        for i in range(n_v):
            j = (i + 1) % n_v
            bm.face((top_vs[i], bot_vs[i], bot_vs[j], top_vs[j]), m_sw)

    # 6. UNIFIED SMOOTH CURVED SWEPT Elevated Highway/Magrail Network (Electric Cyan!)
    for sp in chunk.get("rail_splines", []):
        _add_swept_viaduct_spline(
            bm,
            sp["points"],
            ox, oy, oz,
            float(sp.get("deck_width_m", 10.6)),
            bool(sp.get("is_closed", False)),
            m_rail,
            m_rail,
        )
    # Fallback for any legacy segment-based rail_decks
    for rd in chunk.get("rail_decks", []):
        p0, p1 = rd["p0"], rd["p1"]
        ax, ay, az = p0[0] - ox, p0[1] - oy, p0[2] - oz
        bx, by, bz = p1[0] - ox, p1[1] - oy, p1[2] - oz
        hw = 0.5 * float(rd.get("width_m", 10.5))
        _add_box_aligned(bm, ax, ay, az, bx, by, bz, hw, 1.8, m_rail, m_rail)

    # 6B. V5 Visible Sculptural L_1 <-> L_0 <-> L_-1 Pedestrian Interchange Bridges, Escalator Stairs & Covered Plaza Walkways!
    for lnk in chunk.get("interchange_links", []):
        p0, p1 = lnk["p0"], lnk["p1"]
        ax, ay, az = float(p0[0]) - ox, float(p0[1]) - oy, float(p0[2]) - oz
        bx, by, bz = float(p1[0]) - ox, float(p1[1]) - oy, float(p1[2]) - oz
        hw = 0.5 * float(lnk.get("width_m", 3.8))
        kind = lnk.get("kind", "plaza_walkway")
        dx, dy = bx - ax, by - ay
        L = math.hypot(dx, dy)
        if L < 1.5:
            continue
        tx, ty = dx / L, dy / L
        nx, ny = -ty, tx

        if kind == "elevated_stair_bridge":
            # Sculpted elevated platform landing (first 22% horizontal at L1 bay) -> stepped descending stair/escalator flight!
            split = min(4.5, L * 0.24)
            mx, my = ax + tx * split, ay + ty * split
            _add_box_aligned(bm, ax, ay, az, mx, my, az, hw, 0.55, m_stair, m_wall)
            _add_stepped_stairs(bm, mx, my, az, bx, by, bz, hw, m_stair, m_wall)
            # Twin sculptural Emerald-Teal glazed balustrade parapets sweeping down BOTH sides of the landing + stair!
            for sgn in (-1.0, 1.0):
                poff = sgn * (hw + 0.16)
                _add_box_aligned(bm, ax + nx * poff, ay + ny * poff, az + 1.15, mx + nx * poff, my + ny * poff, az + 1.15, 0.16, 1.35, m_link, m_link)
                _add_box_aligned(bm, mx + nx * poff, my + ny * poff, az + 1.15, bx + nx * poff, by + ny * poff, bz + 1.15, 0.16, 1.45, m_link, m_link)
            # Intermediate support column beneath elevated landing
            _add_box_aligned(bm, mx - tx * 0.6, my - ty * 0.6, az - 0.5, mx + tx * 0.6, my + ty * 0.6, az - 0.5, 0.75, max(2.0, az - bz + 2.0), m_wall, m_wall)
        else:
            # Raised travertine pedestrian concourse promenade + emerald-teal canopy ribs linking L0 plaza <-> L-1 subway!
            _add_box_aligned(bm, ax, ay, az, bx, by, bz, hw, 0.35, m_stair, m_wall, lift_z=0.22)
            # Crisp pale coping curbs along both sides
            for sgn in (-1.0, 1.0):
                coff = sgn * (hw + 0.18)
                _add_box_aligned(bm, ax + nx * coff, ay + ny * coff, az + 0.28, bx + nx * coff, by + ny * coff, bz + 0.28, 0.18, 0.36, m_link, m_wall)
            # Sleek canopy rib arches every ~7.5 m overhead (+3.6m) so the L0<->L-1 pedestrian link reads unmistakably from above & eye-level!
            n_arches = max(2, min(8, int(L // 7.5) + 1))
            for k in range(n_arches):
                tf = (k + 0.5) / n_arches
                rx = ax + dx * tf
                ry = ay + dy * tf
                rz = az + (bz - az) * tf + 0.22
                # Overhead canopy transom beam spanning width
                _add_box_aligned(bm, rx - nx * (hw + 0.2), ry - ny * (hw + 0.2), rz + 3.7, rx + nx * (hw + 0.2), ry + ny * (hw + 0.2), rz + 3.7, 0.28, 0.28, m_link, m_link)
                # Twin vertical stanchions grounded on the curb
                for sgn in (-1.0, 1.0):
                    sx = rx + nx * (sgn * (hw + 0.12))
                    sy = ry + ny * (sgn * (hw + 0.12))
                    _add_box_aligned(bm, sx - tx * 0.14, sy - ty * 0.14, rz + 3.7, sx + tx * 0.14, sy + ty * 0.14, rz + 3.7, 0.14, 3.7, m_link, m_link)
            # Longitudinal glazed canopy roof strip linking the ribs
            _add_box_aligned(bm, ax, ay, az + 3.92, bx, by, bz + 3.92, hw * 0.72, 0.12, m_link, m_link)

    # Excavate the surveyed station footprints before adding their own
    # aprons. This includes steep streets crossing the transit reservation.
    subtract_plazas(bm, chunk.get("station_cuts"), chunk["origin"])
    for apron in chunk.get("station_aprons", []):
        x, y, z = [a - o for a, o in zip(apron["origin"], chunk["origin"])]
        yaw = math.radians(apron["yaw_deg"])
        c, s = math.cos(yaw), math.sin(yaw)
        w, front, back = apron["half_width"], apron["front"], apron["back"]

        def panel(x0, x1, y0, y1):
            if x1 <= x0 or y1 <= y0:
                return
            mid = (x0+x1)*.5
            _add_box_aligned(bm, x + c*mid - s*y0, y + s*mid + c*y0, z-.026,
                             x + c*mid - s*y1, y + s*mid + c*y1, z-.026,
                             (x1-x0)*.5, 10., m_stair, m_wall)

        if apron["underground"]:
            # The entrance apron ends above a genuine six-metre stairwell.
            # Do not place a second deck across the opening.
            panel(-w, w, -front, -9.08)
            panel(-w, w, 9.08, back)
            panel(-w, -12.08, -9.08, 9.08)
            panel(12.08, w, -9.08, 9.08)
        else:
            panel(-w, w, -front, back)
        link = apron.get("link")
        if link:
            a = [v-o for v, o in zip(link["p0"], chunk["origin"])]
            b = [v-o for v, o in zip(link["p1"], chunk["origin"])]
            _add_stepped_stairs(bm, *a, *b, link["width_m"]*.5, m_stair, m_wall)
            for side in (-1., 1.):
                off = side*(link["width_m"]*.5+.09)
                p, q = ((v[0]+c*off, v[1]+s*off, v[2]) for v in (a, b))
                _add_box_aligned(bm, *p, *q, .10, .40, m_grate, m_wall, lift_z=.22)
                _add_box_aligned(bm, *p, *q, .043, 0., SLOT_IDX["sub_emi_cyan"], m_wall, lift_z=.237)

    for market in chunk.get("markets", []):
        add_market(bm, SLOT_IDX, market, chunk["origin"])
    for sign in chunk.get("departure_signs", []):
        add_sign(bm, SLOT_IDX, sign, chunk["origin"])
    for marker in chunk.get("markers", []):
        add_marker(bm, SLOT_IDX, marker, chunk["origin"])
    return bm


def road_tiles(chunks, output, *, plated=False, select=None, repair_plinths=False,
               plated_berths=False, district_bridges=False):
    """Generate complete road tiles with optional inlaid visual carriageways.

    Build both networks from all neighbours, even in a partial publish.
    The baked simulation surface stays independent of graphic complexity.
    District bridge openings belong to the paired Quarters overlay. Keep
    the common ground, lettering and optional berth releases reproducible.
    """
    if plated_berths and not plated:
        raise ValueError("Graded berths belong to the plated street network")
    if repair_plinths:
        from .streets import plinths
        if not plated or (select is not None and not {14, 17, 18}.issubset(select)):
            raise ValueError("Update the three surveyed tiles and their legacy support kit together")
        chunks = plinths.refit(chunks)
    physical = StreetNetwork(chunks, district_bridges=district_bridges)
    if plated:
        from .street_plating import PlatedStreets
        visible = PlatedStreets(chunks, district_bridges=district_bridges)
        visible.plated_berths = plated_berths
    for index, chunk in enumerate(chunks):
        if select is not None and index not in select:
            continue
        base = build_chunk(chunk, physical)
        rendered = build_chunk(chunk, visible) if plated else base
        yield rendered.export(chunk["chunk_id"], output, collision_source=base if plated else None,
                              local_tiles=bool(plated_berths and chunk.get("berths")))


def build_road_tiles(chunks, output, **options):
    return list(road_tiles(chunks, output, **options))


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else sys.argv[1:]
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec", type=Path, default=DEFAULT_SPEC)
    ap.add_argument("--out-dir", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--manifest-name", default="meridian_next_chunks_kit_manifest.json")
    args = ap.parse_args(argv)

    t0 = time.time()
    spec = json.loads(args.spec.read_text(encoding="utf-8"))
    chunks = spec.get("chunks", [])
    modules = build_road_tiles(chunks, args.out_dir)
    total_tris = sum(int(m["tris"]) for m in modules)

    for pid in spec.get("waterfront_modules", []):
        mesh = ChunkMesh(SLOTS)
        if pid.startswith("meridian_next_tower_"):
            make_tower(mesh, SLOT_IDX, pid.removeprefix("meridian_next_tower_"))
        elif pid in PLANTING:
            make_tree(mesh, SLOT_IDX, pid)
        elif pid in FLEET:
            make_vessel(mesh, SLOT_IDX, pid)
        else:
            raise ValueError("Unsupported module " + pid)
        meta = mesh.export(pid, args.out_dir)
        modules.append(meta)
        total_tris += int(meta["tris"])
    manifest_doc = {
        "schema": "spacegame_meridian_next_chunks_kit_v1",
        "city": spec.get("city", "meridian_next_v2"),
        "ue_content_folder": spec.get("ue_content_folder", "/Game/Art/Modular/meridian_next_ground_kit"),
        "total_chunks": len(chunks),
        "additional_modules": len(modules)-len(chunks),
        "visual_glbs": len(modules),
        "collision_glbs": len(modules),
        "total_triangles": total_tris,
        "all_have_uvs": all(m["has_uvs"] for m in modules),
        "all_have_color_0": all(m["has_color_0"] for m in modules),
        "modules": modules,
    }
    mf_path = args.out_dir / args.manifest_name
    mf_path.write_text(json.dumps(manifest_doc, indent=2), encoding="utf-8")
    print(
        f"[meridian_next_chunks] Exported {len(modules)} visual + {len(modules)} collision (_c.glb) Nanite modules "
        f"({total_tris:,} tris, UVs+COLOR_0) & {mf_path.name} to {args.out_dir} in {time.time() - t0:.2f}s",
        flush=True,
    )


if __name__ == "__main__":
    main()
