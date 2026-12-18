"""Local frame, bent tube sections and service fittings shared by the lane kit.

All measurements in metres. Positive Z in a drawing plane points out of
the surface. Profiles, legends and flanges are actual silhouette geometry.
"""

from __future__ import annotations

from itertools import pairwise
from math import cos, hypot, radians, sin, tau

from Tools.site_letters import outline, relief
from Tools.world.orbital_decks.parts import PALETTE, Part
from ..chunk_mesh import ChunkMesh
from .catalogue import PRIORITY, SOURCES, PANE
from ..waterfront_mesh import cross, minus, unit

# Instance each local light colour once. Other slots are existing assets.
COATS = {
    **{k: (name, rgb) for k, (name, parent, rgb, power) in SOURCES.items()},
    "pane": (PANE, (0.172, 0.318, 0.374)),
    "enamel": ("MI_PBR_CeramicBathTile", (0.676, 0.754, 0.725)),
    "slip": ("MI_PBR_CeramicSlateTile", (0.122, 0.166, 0.214)),
}
STOCK = tuple(PALETTE.values()) + tuple(COATS.values())
COOL = (0.417, 0.801, 1.0)
AMBER = (1.0, 0.505, 0.178)
DAY = (0.827, 0.908, 1.0)
BULB = (1.0, 0.728, 0.411)
PETAL = (1.0, 0.193, 0.437)
MINT = (0.188, 1.0, 0.75)


def lerp(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def cubic(a, b, c, d, n=10):
    def at(t):
        u = 1.0 - t
        return tuple(
            u * u * (u * x + 3.0 * t * y) + t * t * (3.0 * u * w + t * z) for x, y, w, z in zip(a, b, c, d)
        )

    return [at(i / n) for i in range(n + 1)]


def radial(start, stop, r, count, z=0.0, centre=(0.0, 0.0), ry=None):
    return [
        (centre[0] + r * cos(t), centre[1] + (r if ry is None else ry) * sin(t), z)
        for t in (radians(start + (stop - start) * i / count) for i in range(count + 1))
    ]


def add(a, b):
    return tuple(x + y for x, y in zip(a, b))


def times(a, k):
    return tuple(x * k for x in a)


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def frame(delta):
    d = unit(delta)
    u = unit(cross((0.0, 0.0, 1.0) if abs(d[2]) < 0.997 else (0.0, 1.0, 0.0), d))
    return u, cross(d, u), d


def tube_sections(points, diameter, n=8):
    """Sweep a circular section without rotating the cable at a bend."""
    clean = [points[0]]
    for p in points[1:]:
        if hypot(*minus(p, clean[-1])) > 1.0e-6:
            clean.append(p)
    if len(clean) < 2:
        raise ValueError("Need a path")
    direction = [unit(minus(b, a)) for a, b in pairwise(clean)]
    tangents = [direction[0]] + [unit(add(a, b)) for a, b in pairwise(direction)] + [direction[-1]]
    u = frame(tangents[0])[0]
    ring = [(cos(j * tau / n), sin(j * tau / n)) for j in range(n)]
    for i, (p, t) in enumerate(zip(clean, tangents)):
        v = unit(cross(t, u))
        u = cross(v, t)
        r = 0.5 * (diameter(i / (len(clean) - 1)) if callable(diameter) else diameter)
        yield [
            (
                p[0] + r * (a * u[0] + b * v[0]),
                p[1] + r * (a * u[1] + b * v[1]),
                p[2] + r * (a * u[2] + b * v[2]),
            )
            for a, b in ring
        ]


class Fit(Part):
    """An orthonormal modelling frame sharing mesh, fixtures and controls."""

    def __init__(self, mesh=None, point=None, mirror=False, lights=None):
        super().__init__(mesh if mesh is not None else ChunkMesh(STOCK), point, mirror)
        self.lights = lights if lights is not None else []

    def export(self, pid, directory, *, curved=()):
        if getattr(self.mesh, "bays", None):
            from .bays import export

            return export(self, pid, directory)
        return super().export(pid, directory, curved=curved)

    def local(self, q):
        return Fit(q.mesh, q.pt, q.flip, self.lights)

    def moved(self, x=0.0, y=0.0, z=0.0, yaw=0.0, side=1.0):
        return self.local(super().moved(x, y, z, yaw, side))

    def elevation(self, x=0.0, y=0.0, z=0.0):
        return self.local(super().elevation(x, y, z))

    def section(self, x=0.0, y=0.0, z=0.0):
        return self.local(super().section(x, y, z))

    def along(self, a, b):
        """Face normal along a pipe, with local Z from a to b."""
        u, v, d = frame(minus(b, a))
        return Fit(
            self.mesh,
            lambda x, y, z: self.pt(*add(a, add(times(u, x), add(times(v, y), times(d, z))))),
            self.flip,
            self.lights,
        )

    def pitched(self, angle):
        """Rotate about local X. Positive Y slopes upward for positive angles."""
        s, c = sin(radians(angle)), cos(radians(angle))
        return Fit(
            self.mesh, lambda x, y, z: self.pt(x, c * y - s * z, s * y + c * z), self.flip, self.lights
        )

    def solid(self, x, y, z, w, d, h, *, cut=0.0):
        self.box(x, y, z, w, d, h, -1, True, cut=cut)

    def cable(self, points, diameter, mat, n=8, caps=True):
        self.loft(list(tube_sections(points, diameter, n)), mat, False, caps)

    def plate(self, w, h, thickness, slot, cut=0.024, edge=0.006, n=2):
        """Return plate with its attachment face just inside the host at Z=0."""
        if min(w, h, thickness) <= 0.0:
            raise ValueError("Plate dimensions")
        edge = min(thickness * 0.37, min(w, h) * 0.103, edge)
        cut = min(cut, 0.485 * min(w, h))
        self.taper(
            0.0, 0.0, 0.0, w, h, cut, ((-0.002, 0.0), (thickness - edge, 0.0), (thickness, edge)), slot, n=n
        )

    def banding(self, w, h, width, t, slot, cut=0.042, n=2):
        self.rim(0.0, 0.0, -0.001, w, h, width, cut, t + 0.001, slot, n)

    def studs(self, w, h, size, slot=None, slit=False):
        for i in (-1.0, 1.0):
            for j in (-1.0, 1.0):
                q = self.moved(i * w * 0.5, j * h * 0.5)
                q.drum(
                    0.0,
                    0.0,
                    0.08 * size,
                    size * 0.5,
                    size * 0.5,
                    size * 0.25,
                    self.steel if slot is None else slot,
                    6,
                )
                if slit:
                    q.box(0.0, 0.0, 0.202 * size, size * 0.134, size * 0.68, size * 0.05, self.tire)

    def lathe(self, profile, mat, n=16, caps=True):
        """Cross-section given as (local Z, radius) from foot to head."""
        ring = [(cos(j * tau / n), sin(j * tau / n)) for j in range(n)]
        self.loft([[(x * r, y * r, z) for x, y in ring] for z, r in profile], mat, False, caps)

    def inscription(self, word, width, height, material, edge=None, depth=0.012, style="civic"):
        if self.flip:
            raise ValueError("Move lettering to a forward-facing frame")
        pts, faces = outline(word, width, height, style)
        pts, faces = relief(pts, faces, -0.002, depth)
        for f in faces:
            ink = material if edge is None or pts[f[0]][2] > 0.0 and len(f) == 3 else edge
            self.face([pts[i] for i in f], ink)

    def fixture(self, key, point, aim, size, lm, radius, colour, axis=(1.0, 0.0, 0.0)):
        """Emitter position and unit vectors are stored relative to the kit pivot."""
        p = self.pt(*point)
        ray = unit(minus(self.pt(*add(point, aim)), p))
        u = unit(minus(self.pt(*add(point, axis)), p))
        if abs(dot(ray, u)) > 0.00001 or min(*size, lm, radius) <= 0:
            raise ValueError(f"Invalid emitter {key}")

        def tidy(seq):
            return [round(f, 6) for f in seq]

        self.lights.append(
            dict(
                id=key,
                kind="rect",
                priority=PRIORITY[key],
                point=tidy(p),
                aim=tidy(ray),
                axis=tidy(u),
                width_m=round(size[0], 4),
                height_m=round(size[1], 4),
                lumens=lm,
                reach_m=radius,
                colour=list(colour),
            )
        )


for _index, _name in enumerate(COATS, len(PALETTE)):
    setattr(Fit, _name, _index)


def rivet(q, r=0.017):
    q.drum(0.0, 0.0, 0.0034, r, r, 0.011, q.steel, 6)
    q.box(0.0, 0.0, 0.009, r * 1.19, r * 0.187, 0.0019, q.tire)


def gland(q, r, mat=None):
    q.lathe(
        (
            (-0.009, r),
            (0.061 * r, r),
            (0.15 * r, 0.92 * r),
            (0.16 * r, 0.729 * r),
            (0.44 * r, 0.694 * r),
            (0.546 * r, 0.618 * r),
        ),
        mat if mat is not None else q.steel,
        12,
    )


def rib(q, w, d, h, slot):
    """A locally vertical rolled square hollow with two unequal face returns."""
    q.box(0.0, 0.0, 0.0, w, d, h, slot, cut=min(d, w) * 0.198, segments=2)
    q.box(0.0, -d * 0.492, 0.0, 0.643 * w, 0.017, h - 0.034, q.tire, cut=0.006)
    q.box(-w * 0.13, -d * 0.527, 0.0, 0.042 * w, 0.014, h - 0.072, q.steel)


def louvres(q, w, h, slot, back=None, depth=0.052, count=6, cut=0.036, vertical=False):
    """Rectangular intake with actual tilted blades. Host face is local XY."""
    if vertical:
        q = q.moved(yaw=90.0)
        w, h = h, w
    q.plate(w, h, depth * 0.242, back if back is not None else q.tire, cut=cut, n=2)
    frame = min(0.026, w * 0.086, h * 0.109)
    q.banding(w, h, frame, depth, slot, cut, 2)
    pitch = (h - 2 * frame) / count
    for i in range(count):
        b = q.moved(y=(i + 0.5 - count * 0.5) * pitch, z=0.485 * depth).pitched(49.0)
        b.box(0.0, 0.0, 0.0, w - 1.67 * frame, min(depth * 0.966, pitch * 0.939), 0.012, slot)


def strip(q, key, w, hue, light=None, power=1200, reach=3.2):
    """Linear diffuser on the local XY face. Emission points to +Z."""
    q.plate(w + 0.107, 0.153, 0.047, q.graphite, 0.032)
    q.box(0.0, 0.0, 0.044, w, 0.082, 0.032, hue, cut=0.016)
    for i in (-1.0, 1.0):
        q.box(i * (w * 0.5 + 0.008), 0.0, 0.034, 0.031, 0.116, 0.061, q.steel, cut=0.011)
    if light is not None:
        q.fixture(key, (0.0, 0.0, 0.084), (0.0, 0.0, 1.0), (w, 0.078), power, reach, light)
