"""Pure-Python 2D computational geometry & spatial indexing primitives for `city_gen_v2`.

Zero third-party dependencies so the entire generator runs deterministically in
standard Python 3, Blender 5.2's embedded Python, UE 5.8 Python, and CI.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Iterable, Sequence

Pt2 = tuple[float, float]
Poly2 = list[Pt2]


# ---------------------------------------------------------------------------
# Basic 2D Vector Helpers
# ---------------------------------------------------------------------------
def dist2(a: Pt2, b: Pt2) -> float:
    return math.hypot(a[0] - b[0], a[1] - b[1])


def dist2_sq(a: Pt2, b: Pt2) -> float:
    dx = a[0] - b[0]
    dy = a[1] - b[1]
    return dx * dx + dy * dy


def norm2(vx: float, vy: float) -> tuple[float, float]:
    L = math.hypot(vx, vy)
    if L < 1e-9:
        return (1.0, 0.0)
    return (vx / L, vy / L)


def cross2(ax: float, ay: float, bx: float, by: float) -> float:
    return ax * by - ay * bx


def angle_wrap_deg(a: float) -> float:
    a = (a + 180.0) % 360.0 - 180.0
    return a


def angle_diff_axial_deg(a_deg: float, b_deg: float) -> float:
    """Smallest undirected axial angle error in [0, 90] degrees (modulo 180 deg)."""
    d = abs(angle_wrap_deg(a_deg - b_deg))
    if d > 90.0:
        d = 180.0 - d
    return d


# ---------------------------------------------------------------------------
# Polygon Measurements, Winding, Point-in-Polygon, Clipping & Inset
# ---------------------------------------------------------------------------
def poly_signed_area(poly: Sequence[Pt2]) -> float:
    n = len(poly)
    if n < 3:
        return 0.0
    s = 0.0
    for i in range(n):
        x0, y0 = poly[i]
        x1, y1 = poly[(i + 1) % n]
        s += x0 * y1 - x1 * y0
    return 0.5 * s


def ensure_ccw(poly: Sequence[Pt2]) -> Poly2:
    pts = list(poly)
    if poly_signed_area(pts) < 0.0:
        pts.reverse()
    return pts


def poly_centroid(poly: Sequence[Pt2]) -> Pt2:
    n = len(poly)
    if n == 0:
        return (0.0, 0.0)
    a = poly_signed_area(poly)
    if abs(a) < 1e-6:
        return (sum(p[0] for p in poly) / n, sum(p[1] for p in poly) / n)
    cx = cy = 0.0
    for i in range(n):
        x0, y0 = poly[i]
        x1, y1 = poly[(i + 1) % n]
        c = x0 * y1 - x1 * y0
        cx += (x0 + x1) * c
        cy += (y0 + y1) * c
    inv = 1.0 / (6.0 * a)
    return (cx * inv, cy * inv)


def poly_bbox(poly: Sequence[Pt2]) -> tuple[float, float, float, float]:
    xs = [p[0] for p in poly]
    ys = [p[1] for p in poly]
    return (min(xs), min(ys), max(xs), max(ys))


def point_in_poly(x: float, y: float, poly: Sequence[Pt2]) -> bool:
    inside = False
    n = len(poly)
    j = n - 1
    for i in range(n):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / ((yj - yi) + 1e-18) + xi):
            inside = not inside
        j = i
    return inside


def point_to_segment_dist(px: float, py: float, ax: float, ay: float, bx: float, by: float) -> tuple[float, float, Pt2]:
    """Returns (distance, t_clamped, closest_point)."""
    vx, vy = bx - ax, by - ay
    l2 = vx * vx + vy * vy
    if l2 < 1e-12:
        return (math.hypot(px - ax, py - ay), 0.0, (ax, ay))
    t = max(0.0, min(1.0, ((px - ax) * vx + (py - ay) * vy) / l2))
    qx, qy = ax + t * vx, ay + t * vy
    return (math.hypot(px - qx, py - qy), t, (qx, qy))


def point_to_poly_edge_dist(x: float, y: float, poly: Sequence[Pt2]) -> float:
    best = 1e18
    n = len(poly)
    for i in range(n):
        ax, ay = poly[i]
        bx, by = poly[(i + 1) % n]
        d, _, _ = point_to_segment_dist(x, y, ax, ay, bx, by)
        if d < best:
            best = d
    return best


def segment_intersection(
    a0: Pt2, a1: Pt2, b0: Pt2, b1: Pt2, *, eps: float = 1e-7
) -> tuple[float, float, Pt2] | None:
    """Returns (t_a, t_b, (ix, iy)) if segments [a0,a1] and [b0,b1] intersect properly/at interior."""
    ax, ay = a1[0] - a0[0], a1[1] - a0[1]
    bx, by = b1[0] - b0[0], b1[1] - b0[1]
    denom = ax * by - ay * bx
    if abs(denom) < 1e-9:
        return None
    dx, dy = b0[0] - a0[0], b0[1] - a0[1]
    ta = (dx * by - dy * bx) / denom
    tb = (dx * ay - dy * ax) / denom
    if -eps <= ta <= 1.0 + eps and -eps <= tb <= 1.0 + eps:
        ta_c = max(0.0, min(1.0, ta))
        tb_c = max(0.0, min(1.0, tb))
        return (ta_c, tb_c, (a0[0] + ta_c * ax, a0[1] + ta_c * ay))
    return None


def clip_poly_halfplane(poly: Sequence[Pt2], origin: Pt2, normal: Pt2) -> Poly2:
    """Clips polygon to half-plane `(p - origin) · normal >= 0` (Sutherland-Hodgman)."""
    if len(poly) < 3:
        return []
    ox, oy = origin
    nx, ny = normal
    out: Poly2 = []
    n = len(poly)
    prev = poly[-1]
    prev_d = (prev[0] - ox) * nx + (prev[1] - oy) * ny
    for curr in poly:
        curr_d = (curr[0] - ox) * nx + (curr[1] - oy) * ny
        if curr_d >= 0.0:
            if prev_d < 0.0:
                t = prev_d / (prev_d - curr_d)
                out.append((prev[0] + t * (curr[0] - prev[0]), prev[1] + t * (curr[1] - prev[1])))
            out.append(curr)
        elif prev_d >= 0.0:
            t = prev_d / (prev_d - curr_d)
            out.append((prev[0] + t * (curr[0] - prev[0]), prev[1] + t * (curr[1] - prev[1])))
        prev, prev_d = curr, curr_d
    return out


def clean_polygon(poly: Sequence[Pt2], min_edge: float = 0.25) -> Poly2:
    """Removes near-duplicate consecutive vertices and collinear spikes."""
    if len(poly) < 3:
        return []
    pts: Poly2 = []
    for p in poly:
        if not pts or dist2(pts[-1], p) >= min_edge:
            pts.append(p)
    if len(pts) >= 2 and dist2(pts[0], pts[-1]) < min_edge:
        pts.pop()
    if len(pts) < 3:
        return []
    # Remove near-collinear redundant vertices
    out: Poly2 = []
    n = len(pts)
    for i in range(n):
        p0 = pts[(i - 1) % n]
        p1 = pts[i]
        p2 = pts[(i + 1) % n]
        ux, uy = norm2(p1[0] - p0[0], p1[1] - p0[1])
        vx, vy = norm2(p2[0] - p1[0], p2[1] - p1[1])
        if abs(cross2(ux, uy, vx, vy)) > 1e-3 or (ux * vx + uy * vy) < 0.0:
            out.append(p1)
    return out if len(out) >= 3 else pts


def inset_polygon(poly: Sequence[Pt2], edge_insets: Sequence[float] | float) -> Poly2:
    """Insets a CCW polygon inward by per-edge offset distances (safe for convex & mildly non-convex blocks).

    Uses iterative half-plane clipping for convex polygons and mitered-edge vertex shifting with
    self-intersection fallback for concave polygons.
    """
    pts = ensure_ccw(poly)
    n = len(pts)
    if n < 3:
        return []
    if isinstance(edge_insets, (int, float)):
        insets = [float(edge_insets)] * n
    else:
        insets = [float(v) for v in edge_insets]
        if len(insets) != n:
            insets = [insets[0] if insets else 0.0] * n

    # Check if polygon is convex (all CCW turns >= -1e-4)
    is_convex = True
    for i in range(n):
        p0 = pts[(i - 1) % n]
        p1 = pts[i]
        p2 = pts[(i + 1) % n]
        if cross2(p1[0] - p0[0], p1[1] - p0[1], p2[0] - p1[0], p2[1] - p1[1]) < -1e-3:
            is_convex = False
            break

    if is_convex:
        res = list(pts)
        for i in range(n):
            a = pts[i]
            b = pts[(i + 1) % n]
            tx, ty = norm2(b[0] - a[0], b[1] - a[1])
            nx, ny = -ty, tx  # inward normal for CCW
            off = insets[i]
            origin = (a[0] + nx * off, a[1] + ny * off)
            res = clip_poly_halfplane(res, origin, (nx, ny))
            if len(res) < 3:
                return []
        res = clean_polygon(res, 0.35)
        return res if poly_signed_area(res) > 25.0 else []

    # General mitered inset for concave polygons (with safe miter clamp)
    out: Poly2 = []
    for i in range(n):
        p_prev = pts[(i - 1) % n]
        p_curr = pts[i]
        p_next = pts[(i + 1) % n]
        d0 = insets[(i - 1) % n]
        d1 = insets[i]
        t0x, t0y = norm2(p_curr[0] - p_prev[0], p_curr[1] - p_prev[1])
        t1x, t1y = norm2(p_next[0] - p_curr[0], p_next[1] - p_curr[1])
        n0x, n0y = -t0y, t0x
        n1x, n1y = -t1y, t1x
        # Solve intersection of offset lines: (p - (p_curr + n0*d0)) · n0 = 0 and (p - (p_curr + n1*d1)) · n1 = 0
        det = n0x * n1y - n0y * n1x
        if abs(det) < 0.12:
            mx = 0.5 * (n0x * d0 + n1x * d1)
            my = 0.5 * (n0y * d0 + n1y * d1)
            out.append((p_curr[0] + mx, p_curr[1] + my))
        else:
            # rhs0 = d0, rhs1 = d1 relative to p_curr
            dx = (d0 * n1y - n0y * d1) / det
            dy = (n0x * d1 - d0 * n1x) / det
            mag = math.hypot(dx, dy)
            max_m = max(d0, d1) * 2.2
            if mag > max_m and mag > 1e-6:
                dx *= max_m / mag
                dy *= max_m / mag
            out.append((p_curr[0] + dx, p_curr[1] + dy))

    out = clean_polygon(out, 0.35)
    if len(out) < 3 or poly_signed_area(out) <= 30.0:
        # Fallback: shrink toward centroid conservatively
        cx, cy = poly_centroid(pts)
        avg_d = sum(insets) / max(1, len(insets))
        avg_r = sum(dist2(p, (cx, cy)) for p in pts) / n
        if avg_r <= avg_d + 4.0:
            return []
        sc = max(0.15, (avg_r - avg_d) / avg_r)
        fb = [(cx + (p[0] - cx) * sc, cy + (p[1] - cy) * sc) for p in pts]
        return fb if poly_signed_area(fb) > 25.0 else []
    # Validate all vertices remain inside original polygon; if self-inverted, fallback to centroid shrink
    if any(not point_in_poly(p[0], p[1], pts) for p in out):
        cx, cy = poly_centroid(pts)
        avg_d = sum(insets) / max(1, len(insets))
        avg_r = sum(dist2(p, (cx, cy)) for p in pts) / n
        if avg_r <= avg_d + 4.0:
            return []
        sc = max(0.20, (avg_r - avg_d * 1.15) / avg_r)
        fb = [(cx + (p[0] - cx) * sc, cy + (p[1] - cy) * sc) for p in pts]
        return fb if poly_signed_area(fb) > 25.0 else []
    return out


# ---------------------------------------------------------------------------
# Oriented Bounding Box (2D SAT) + O(1) Spatial Hash Index
# ---------------------------------------------------------------------------
@dataclass(slots=True)
class OBB2D:
    cx: float
    cy: float
    hx: float  # half-extent along local +X (yaw direction)
    hy: float  # half-extent along local +Y (yaw + 90 deg)
    yaw_deg: float
    ux: float = 1.0
    uy: float = 0.0
    vx: float = 0.0
    vy: float = 1.0
    radius: float = 0.0
    tag: str = ""
    meta: object = None

    @staticmethod
    def create(
        cx: float,
        cy: float,
        hx: float,
        hy: float,
        yaw_deg: float,
        tag: str = "",
        meta: object = None,
    ) -> "OBB2D":
        rad = math.radians(yaw_deg)
        c, s = math.cos(rad), math.sin(rad)
        return OBB2D(
            cx=cx,
            cy=cy,
            hx=max(0.05, hx),
            hy=max(0.05, hy),
            yaw_deg=yaw_deg,
            ux=c,
            uy=s,
            vx=-s,
            vy=c,
            radius=math.hypot(hx, hy),
            tag=tag,
            meta=meta,
        )

    def corners(self) -> tuple[Pt2, Pt2, Pt2, Pt2]:
        dx1, dy1 = self.ux * self.hx, self.uy * self.hx
        dx2, dy2 = self.vx * self.hy, self.vy * self.hy
        return (
            (self.cx - dx1 - dx2, self.cy - dy1 - dy2),
            (self.cx + dx1 - dx2, self.cy + dy1 - dy2),
            (self.cx + dx1 + dx2, self.cy + dy1 + dy2),
            (self.cx - dx1 + dx2, self.cy - dy1 + dy2),
        )

    def aabb(self, pad: float = 0.0) -> tuple[float, float, float, float]:
        ex = abs(self.ux) * self.hx + abs(self.vx) * self.hy + pad
        ey = abs(self.uy) * self.hx + abs(self.vy) * self.hy + pad
        return (self.cx - ex, self.cy - ey, self.cx + ex, self.cy + ey)

    def contains_point(self, x: float, y: float, pad: float = 0.0) -> bool:
        dx, dy = x - self.cx, y - self.cy
        lx = dx * self.ux + dy * self.uy
        ly = dx * self.vx + dy * self.vy
        return abs(lx) <= self.hx + pad and abs(ly) <= self.hy + pad


def obb_intersects(a: OBB2D, b: OBB2D, *, margin: float = 0.0) -> bool:
    """Exact 2D Separating Axis Theorem (SAT) overlap test with optional clearance margin."""
    dx = b.cx - a.cx
    dy = b.cy - a.cy
    r_sum = a.radius + b.radius + margin
    if dx * dx + dy * dy >= r_sum * r_sum:
        return False

    ahx, ahy = a.hx + 0.5 * margin, a.hy + 0.5 * margin
    bhx, bhy = b.hx + 0.5 * margin, b.hy + 0.5 * margin

    # Project onto 4 candidate separating axes: a.u, a.v, b.u, b.v
    for ax, ay, ea in ((a.ux, a.uy, ahx), (a.vx, a.vy, ahy)):
        dist = abs(dx * ax + dy * ay)
        eb = abs(b.ux * ax + b.uy * ay) * bhx + abs(b.vx * ax + b.vy * ay) * bhy
        if dist >= ea + eb - 1e-6:
            return False

    for ax, ay, eb in ((b.ux, b.uy, bhx), (b.vx, b.vy, bhy)):
        dist = abs(dx * ax + dy * ay)
        ea = abs(a.ux * ax + a.uy * ay) * ahx + abs(a.vx * ax + a.vy * ay) * ahy
        if dist >= ea + eb - 1e-6:
            return False

    return True


def obb_inside_poly(obb: OBB2D, poly: Sequence[Pt2], *, inset_margin: float = 0.0) -> bool:
    """Fast & accurate test: all 4 OBB corners + edge midpoints lie inside `poly`."""
    c0, c1, c2, c3 = obb.corners()
    if inset_margin > 0.0:
        for px, py in (c0, c1, c2, c3):
            if not point_in_poly(px, py, poly):
                return False
            if point_to_poly_edge_dist(px, py, poly) < inset_margin:
                return False
        return True
    for px, py in (
        c0,
        c1,
        c2,
        c3,
        (0.5 * (c0[0] + c1[0]), 0.5 * (c0[1] + c1[1])),
        (0.5 * (c1[0] + c2[0]), 0.5 * (c1[1] + c2[1])),
        (0.5 * (c2[0] + c3[0]), 0.5 * (c2[1] + c3[1])),
        (0.5 * (c3[0] + c0[0]), 0.5 * (c3[1] + c0[1])),
    ):
        if not point_in_poly(px, py, poly):
            return False
    return True


class OBBIndex:
    """O(1) spatial hash index for exact 2D SAT OBB collision queries."""

    def __init__(self, cell_size: float = 36.0) -> None:
        self.cell_size = float(cell_size)
        self.items: list[OBB2D] = []
        self._grid: dict[tuple[int, int], list[int]] = {}

    def _cells_for(self, x0: float, y0: float, x1: float, y1: float) -> Iterable[tuple[int, int]]:
        cs = self.cell_size
        ix0, iy0 = int(math.floor(x0 / cs)), int(math.floor(y0 / cs))
        ix1, iy1 = int(math.floor(x1 / cs)), int(math.floor(y1 / cs))
        for ix in range(ix0, ix1 + 1):
            for iy in range(iy0, iy1 + 1):
                yield (ix, iy)

    def add(self, obb: OBB2D) -> int:
        idx = len(self.items)
        self.items.append(obb)
        x0, y0, x1, y1 = obb.aabb()
        for cell in self._cells_for(x0, y0, x1, y1):
            self._grid.setdefault(cell, []).append(idx)
        return idx

    def query_indices(self, x0: float, y0: float, x1: float, y1: float) -> set[int]:
        found: set[int] = set()
        for cell in self._cells_for(x0, y0, x1, y1):
            bucket = self._grid.get(cell)
            if bucket:
                found.update(bucket)
        return found

    def hits_any(self, obb: OBB2D, *, margin: float = 0.0, ignore_tags: set[str] | None = None) -> bool:
        x0, y0, x1, y1 = obb.aabb(pad=max(0.0, margin) + 1.0)
        for idx in self.query_indices(x0, y0, x1, y1):
            other = self.items[idx]
            if ignore_tags and other.tag in ignore_tags:
                continue
            if obb_intersects(obb, other, margin=margin):
                return True
        return False

    def intersecting_items(self, obb: OBB2D, *, margin: float = 0.0) -> list[OBB2D]:
        out: list[OBB2D] = []
        x0, y0, x1, y1 = obb.aabb(pad=max(0.0, margin) + 1.0)
        for idx in self.query_indices(x0, y0, x1, y1):
            other = self.items[idx]
            if obb_intersects(obb, other, margin=margin):
                out.append(other)
        return out


# ---------------------------------------------------------------------------
# Polygon OBB Fit & Ear-Clipping Triangulation (for Procedural Mesh Chunks)
# ---------------------------------------------------------------------------
def poly_obb_along_angle(poly: Sequence[Pt2], angle_rad: float) -> tuple[float, float, float, float, float, float]:
    """Returns (cx, cy, width_u, depth_v, u_min, v_min) in the frame rotated by `angle_rad`."""
    c, s = math.cos(angle_rad), math.sin(angle_rad)
    us = [p[0] * c + p[1] * s for p in poly]
    vs = [-p[0] * s + p[1] * c for p in poly]
    u0, u1 = min(us), max(us)
    v0, v1 = min(vs), max(vs)
    cu, cv = 0.5 * (u0 + u1), 0.5 * (v0 + v1)
    cx = cu * c - cv * s
    cy = cu * s + cv * c
    return (cx, cy, u1 - u0, v1 - v0, u0, v0)


def poly_longest_edge_angle(poly: Sequence[Pt2]) -> float:
    best_l = -1.0
    best_ang = 0.0
    n = len(poly)
    for i in range(n):
        a = poly[i]
        b = poly[(i + 1) % n]
        L = dist2(a, b)
        if L > best_l:
            best_l = L
            best_ang = math.atan2(b[1] - a[1], b[0] - a[0])
    return best_ang


def triangulate_polygon_2d(poly: Sequence[Pt2]) -> list[tuple[int, int, int]]:
    """Robust ear-clipping triangulation for simple CCW 2D polygons. Returns triangle index triples."""
    pts = list(poly)
    n = len(pts)
    if n < 3:
        return []
    if n == 3:
        return [(0, 1, 2)]

    # Work on index list; ensure CCW order
    indices = list(range(n))
    if poly_signed_area(pts) < 0.0:
        indices.reverse()

    def _pt_in_tri(p: Pt2, a: Pt2, b: Pt2, c: Pt2) -> bool:
        c1 = cross2(b[0] - a[0], b[1] - a[1], p[0] - a[0], p[1] - a[1])
        c2 = cross2(c[0] - b[0], c[1] - b[1], p[0] - b[0], p[1] - b[1])
        c3 = cross2(a[0] - c[0], a[1] - c[1], p[0] - c[0], p[1] - c[1])
        return c1 >= -1e-7 and c2 >= -1e-7 and c3 >= -1e-7

    tris: list[tuple[int, int, int]] = []
    guard = n * n + 8
    while len(indices) > 3 and guard > 0:
        guard -= 1
        m = len(indices)
        clipped = False
        for i in range(m):
            i0 = indices[(i - 1) % m]
            i1 = indices[i]
            i2 = indices[(i + 1) % m]
            a, b, c = pts[i0], pts[i1], pts[i2]
            if cross2(b[0] - a[0], b[1] - a[1], c[0] - a[0], c[1] - a[1]) <= 1e-6:
                continue
            has_inside = False
            for j in range(m):
                ij = indices[j]
                if ij in (i0, i1, i2):
                    continue
                if _pt_in_tri(pts[ij], a, b, c):
                    has_inside = True
                    break
            if not has_inside:
                tris.append((i0, i1, i2))
                indices.pop(i)
                clipped = True
                break
        if not clipped:
            # Degenerate vertex fallback: fan-clip remaining vertices
            for k in range(1, len(indices) - 1):
                tris.append((indices[0], indices[k], indices[k + 1]))
            return tris
    if len(indices) == 3:
        tris.append((indices[0], indices[1], indices[2]))
    return tris


# ---------------------------------------------------------------------------
# Unified Cross-Layer World Reservation Ledger (Core Zero-Clipping Primitive)
# ---------------------------------------------------------------------------
class WorldReservationLedger:
    """Authoritative multi-layer spatial reservation ledger shared across ALL city stages.

    Every procedural layer (Hero Landmarks, Curved Elevated Rail Corridors, Transit Hubs,
    Dense Buildings, Organic Alleys, Skybridges, Pocket Parks & Street Props) checks against
    and reserves into this single ledger using real mesh-bounds OBBs so NO subsequent layer
    can ever clip anything already placed while preserving maximum shoulder-to-shoulder density.
    """

    def __init__(self, cell_size: float = 48.0) -> None:
        self._cell_size = cell_size
        self._layers: dict[str, OBBIndex] = {}

    def _get(self, layer: str) -> OBBIndex:
        idx = self._layers.get(layer)
        if idx is None:
            idx = OBBIndex(cell_size=self._cell_size)
            self._layers[layer] = idx
        return idx

    def reserve(self, layer: str, obb: OBB2D) -> None:
        self._get(layer).add(obb)

    def hits_any(
        self,
        obb: OBB2D,
        *,
        layers: Sequence[str] | None = None,
        margin: float = 0.0,
    ) -> bool:
        target_layers = self._layers.keys() if layers is None else layers
        for lyr in target_layers:
            idx = self._layers.get(lyr)
            if idx is not None and idx.hits_any(obb, margin=margin):
                return True
        return False

    def count(self, layer: str | None = None) -> int:
        if layer is not None:
            idx = self._layers.get(layer)
            return len(idx.items) if idx is not None else 0
        return sum(len(idx.items) for idx in self._layers.values())

    def layer_index(self, layer: str) -> OBBIndex:
        return self._get(layer)

