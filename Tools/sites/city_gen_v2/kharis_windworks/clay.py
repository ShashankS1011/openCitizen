"""Small lofting tools for the cut tiles, turned bodies and stretched canvas.

Build in right-handed site metres, with the outward face towards +Y on
the wall kits. Skin rows follow the section. Columns run along the section.
Each edge can keep a crease or share an analytic tangent. Preserve actual
surface distance in the UVs, including the unwrapped side of a return bend.
"""
from __future__ import annotations

from collections import defaultdict
from functools import lru_cache
from hashlib import sha256
from math import cos, sin, pi, radians
from pathlib import Path

import numpy as np

from ..chunk_mesh import _GLB

# All are already used on the dressed Medina. Fallback RGB is only for
# standalone glTF inspection. The editor installs the site's actual MIs.
MATERIALS = {
    "adobe": ("AdobePlaster", (.698, .463, .256)),
    "lime": ("WarmPlaster", (.826, .683, .510)),
    "sand": ("WarmSandstone", (.758, .542, .313)),
    "chalk": ("LimestoneClad", (.718, .623, .461)),
    "slip": ("GlazedCeramicWhite", (.913, .843, .718)),
    "clay": ("TerracottaPot", (.612, .274, .158)),
    "lagoon": ("AccentTeal", (.020, .419, .430)),
    "blue": ("SCHull_PolarisBlue", (.080, .201, .320)),
    "slate": ("CeramicSlateTile", (.224, .253, .272)),
    "ochre": ("KharisSandstoneFlag", (.587, .427, .266)),
    "bronze": ("AnodizedBronze", (.470, .245, .098)),
    "brass": ("CopperBrass", (.720, .464, .220)),
    "iron": ("CastIronDark", (.035, .042, .048)),
    "coal": ("DarkRecess", (.014, .021, .033)),
    "timber": ("WeatheredWood", (.349, .229, .156)),
    "cedar": ("WarmWood", (.489, .231, .146)),
    "canvas": ("CanvasTarp", (.771, .557, .370)),
    "linen": ("LinenCream", (.786, .699, .565)),
    "reed": ("BurlapSack", (.529, .370, .225)),
    "madder": ("VelvetCrimson", (.489, .063, .071)),
    "indigo": ("VelvetNavy", (.049, .115, .258)),
    "hide": ("LeatherCognac", (.406, .192, .116)),
}
METAL = {"iron", "brass", "bronze"}
FABRIC = {"canvas", "linen", "reed", "madder", "indigo"}


def unit(v):
    a = np.asarray(v, dtype=float)
    return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1.e-15)


def point(x, y, z):
    return np.stack(np.broadcast_arrays(x, y, z), axis=-1)


def path(*controls, n=9):
    """Sample a Bezier bend with both ferrule centres included."""
    t = np.linspace(0., 1., n)[None, :, None]
    p = np.asarray(controls, dtype=float)[:, None, :]
    while len(p) > 1:
        p = p[:-1]*(1.-t) + p[1:]*t
    return p[0]


def frame(direction, normal=None):
    """An orthonormal frame with +Z along a pipe or spindle."""
    z = unit(direction)
    if normal is None:
        normal = (1., 0., 0.) if abs(z[0]) < .9 else (0., 1., 0.)
    y = unit(np.cross(z, normal))
    return np.stack([np.cross(y, z), y, z], axis=1)


def turn(a, k=2):
    c, s = cos(radians(a)), sin(radians(a))
    i, j = (k+1) % 3, (k+2) % 3
    m = np.eye(3)
    m[i, i] = m[j, j] = c
    m[i, j], m[j, i] = -s, s
    return m


@lru_cache(None)
def _faces(rows, cols):
    v = np.arange(rows*cols).reshape(rows, cols)
    a, b, c, d = v[:-1, :-1], v[:-1, 1:], v[1:, 1:], v[1:, :-1]
    return np.stack((a, b, c, a, c, d), axis=-1).reshape(-1, 3)


def _uv(p):
    """Use a common running length at each ring to avoid diagonal shear."""
    u = np.linalg.norm(np.diff(p, axis=1), axis=-1).mean(0)
    v = np.linalg.norm(np.diff(p, axis=0), axis=-1).mean(1)
    return np.stack(np.meshgrid(np.r_[0., np.cumsum(u)], -np.r_[0., np.cumsum(v)]), axis=-1)


def _tangents(q, axis, loop):
    edges = unit(np.diff(q, axis=axis))
    if loop:
        return np.concatenate((edges.take([-1], axis=axis), edges), axis=axis) + np.concatenate(
            (edges, edges.take([0], axis=axis)), axis=axis)
    return np.concatenate((edges.take([0], axis=axis), edges), axis=axis) + np.concatenate(
        (edges, edges.take([-1], axis=axis)), axis=axis)


def _rim(w, d, radius, n):
    a, b = w*.5, d*.5
    r = min(radius, a-.0001, b-.0001)
    if r <= 0.:
        return np.array([[a, b], [-a, b], [-a, -b], [a, -b]])
    rows = []
    for i, (x, y) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        angles = (i + np.linspace(0., 1., n+1))*(pi*.5)
        rows.extend(np.stack((x*(a-r)+r*np.cos(angles), y*(b-r)+r*np.sin(angles)), axis=1))
    return np.array(rows)


def _mean_cross(q):
    return np.sum(np.cross(q, np.roll(q, -1, axis=0)), axis=0)


class Kiln:
    """A local work frame sharing the same output bins as the parent."""

    def __init__(self, groups=None, transform=None, offset=None):
        self.groups = defaultdict(list) if groups is None else groups
        self.basis = np.eye(3) if transform is None else transform
        self.origin = np.zeros(3) if offset is None else offset
        self.reflected = np.linalg.det(self.basis) < 0.

    def at(self, xyz):
        return np.asarray(xyz) @ self.basis.T + self.origin

    def place(self, xyz=(0., 0., 0.), axes=None, *, yaw=0., pitch=0., roll=0., mirror=False):
        matrix = np.eye(3) if axes is None else axes
        if yaw:
            matrix = matrix @ turn(yaw)
        if pitch:
            matrix = matrix @ turn(pitch, 1)
        if roll:
            matrix = matrix @ turn(roll, 0)
        if mirror:
            matrix = matrix @ np.diag([-1., 1., 1.])
        return Kiln(self.groups, self.basis @ matrix, self.at(xyz))

    def front(self, x=0., y=0., z=0.):
        """Use the wall elevation as a bench, with thickness out toward +Y."""
        return self.place((x, y, z), np.eye(3)[:, (0, 2, 1)])

    def _emit(self, xyz, normals, uv, indices, coat, flip=False):
        if coat not in MATERIALS:
            raise KeyError(coat)
        pos = self.at(xyz.reshape(-1, 3))
        norm = unit(normals.reshape(-1, 3) @ np.linalg.inv(self.basis))
        if flip:
            norm = -norm
        # A nonzero offset gives identical castings on different supports
        # different grain. Keep it locked to the parent and avoid Python hash.
        phase = pos[0] @ np.array([[.327, .219], [-.19, .363], [.234, -.127]])
        repeat = 1.6 if coat in FABRIC else 1.9 if coat in METAL else 2.15
        tex = uv.reshape(-1, 2)/repeat + phase
        both = np.column_stack((pos, norm, tex)).astype('<f4')
        tris = indices[:, ::-1] if self.reflected != flip else indices
        self.groups[coat].append((both, tris))

    def skin(self, grid, coat, *, wrap=False, loop=False, flip=False, smooth=True, tex=None):
        q = np.asarray(grid, dtype=float)
        rows, cols, _ = q.shape
        indices = _faces(rows, cols)
        uv = _uv(q) if tex is None else np.asarray(tex)
        if smooth:
            du = _tangents(q, 1, wrap)
            dv = _tangents(q, 0, loop)
            normals = unit(np.cross(du, dv))
            self._emit(q, normals, uv, indices, coat, flip)
        else:
            p = q.reshape(-1, 3)[indices]
            n = unit(np.cross(p[:, 1]-p[:, 0], p[:, 2]-p[:, 0]))
            self._emit(p, np.repeat(n, 3, axis=0), uv.reshape(-1, 2)[indices],
                       np.arange(p.shape[0]*3).reshape(-1, 3), coat, flip)

    def lid(self, vertices, coat, *, flip=False):
        """Cap a convex perimeter. Planar coordinates avoid collapsed UVs."""
        p = np.asarray(vertices, dtype=float)
        normal = unit(_mean_cross(p-p[0]))
        plane = frame(normal)
        uv = (p @ plane[:, :2])*[1., -1.]
        k = np.arange(1, len(p)-1)
        tri = np.column_stack((np.zeros_like(k), k, k+1))
        self._emit(p, np.broadcast_to(normal, p.shape), uv, tri, coat, flip)

    def loft(self, rings, coat, *, bottom=True, top=True, smooth=True, flip=False):
        """Closed sections ordered counter-clockwise looking down the stack."""
        q = np.asarray(rings, dtype=float)
        slots = [coat]*(len(q)-1) if isinstance(coat, str) else list(coat)
        if len(q)-1 != len(slots):
            raise ValueError("Coat needed for each interval")
        skin = np.concatenate((q, q[:, :1]), axis=1)
        if smooth and len(set(slots)) == 1:
            self.skin(skin, slots[0], wrap=True, flip=flip)
        else:
            for i, name in enumerate(slots):
                self.skin(skin[i:i+2], name, wrap=True, flip=flip, smooth=smooth)
        if bottom:
            self.lid(q[0], slots[0], flip=not flip)
        if top:
            self.lid(q[-1], slots[-1], flip=flip)

    def tile(self, xyz, size, coat, radius=.012, bevel=.003, n=2, *, rim=None):
        """A rounded slab with bevelled return and a flat working face."""
        x, y, z = xyz
        w, d, h = size
        b = min(bevel, h*.34, radius*.72, w*.14, d*.14)
        loops = [(0., -.5*h), (0., .5*h)]
        if b>.0001:
            loops = [(b, -.5*h), (0., -.5*h+b), (0., .5*h-b), (b, .5*h)]
        rings = []
        for inset, height in loops:
            q = _rim(w-2*inset, d-2*inset, radius-inset, n)
            rings.append(point(q[:, 0]+x, q[:, 1]+y, z+height))
        self.loft(rings, [coat, coat, rim or coat] if len(loops)==4 else coat,
                  smooth=radius>0.)

    def pot(self, xyz, profile, coat, n=20, *, closed=True, smooth=True):
        """Turn a local (height, radius) profile. Optional separate Y radius."""
        a = np.arange(n)*(2*pi/n)
        q = [point(np.cos(a)*p[1], np.sin(a)*p[-1], p[0]) for p in profile]
        self.loft(np.asarray(q)+xyz, coat, bottom=closed, top=closed, smooth=smooth)

    def disc(self, xyz, radius, height, coat, n=16, b=.002):
        e = min(radius*.2, height*.25, b)
        a = height*.5
        prof = [(-a, radius), (a, radius)]
        if e>.00001:
            prof = [(-a, radius-e), (e-a, radius), (a-e, radius), (a, radius-e)]
        self.pot(xyz, prof, coat, n)

    def polygon(self, xy, bottom, top, coat, *, chamfer=0.):
        """Extrude a convex tile in the local plane."""
        r = np.asarray(xy, dtype=float)
        if _mean_cross(point(r[:, 0], r[:, 1], 0.))[2] < 0.:
            r = r[::-1]
        a = point(r[:, 0], r[:, 1], bottom)
        b = point(r[:, 0], r[:, 1], top)
        if chamfer:
            t = (r-r.mean(0))*(1.-chamfer)+r.mean(0)
            c = point(t[:, 0], t[:, 1], top)
            b[:, 2] -= min((top-bottom)*.4, .005)
            self.loft((a, b, c), coat, smooth=False)
        else:
            self.loft((a, b), coat, smooth=False)

    def brace(self, start, end, width, depth, coat, *, bevel=.002, up=(0., 0., 1.)):
        """A timber between points, with the depth measured along up."""
        v = np.subtract(end, start)
        x = unit(v)
        if abs(np.dot(x, up)) > .9999:
            up = (0., 1., 0.)
        y = unit(np.cross(up, x))
        matrix = np.stack((x, y, np.cross(x, y)), axis=1)
        local = self.place((np.add(start, end))*.5, matrix)
        local.tile((0., 0., 0.), (np.linalg.norm(v), width, depth), coat,
                   radius=bevel*1.5, bevel=bevel, n=1)

    def tube(self, line, radius, coat, n=9, *, loop=False, caps=True):
        """Sweep a round tube using parallel transport across bends."""
        q = np.asarray(line, dtype=float)
        if loop:
            if np.linalg.norm(q[0]-q[-1])<1.e-8:
                q = q[:-1]
            run = unit(np.roll(q, -1, axis=0)-q)
            tangent = unit(run+np.roll(run, 1, axis=0))
        else:
            run = unit(np.diff(q, axis=0))
            tangent = unit(np.r_[run[:1], run]+np.r_[run, run[-1:]])
        sections = []
        x = frame(tangent[0])[:, 0]
        angle = np.arange(n)*(2*pi/n)
        for z in tangent:
            y = unit(np.cross(z, x))
            x = np.cross(y, z)
            sections.append(np.cos(angle)[:, None]*x + np.sin(angle)[:, None]*y)
        tube = q[:, None, :]+np.asarray(sections)*np.broadcast_to(radius, (len(q),))[:, None, None]
        if loop:
            a = np.concatenate((tube, tube[:, :1]), axis=1)
            self.skin(np.concatenate((a, a[:1])), coat, wrap=True, loop=True)
        else:
            self.loft(tube, coat, bottom=caps, top=caps)

    def rod(self, a, b, radius, coat, n=10):
        self.tube([a, b], radius, coat, n)

    def export(self, name, folder: Path):
        """Emit one indexed opaque GLB with real material slots and no hull."""
        out = _GLB(name)
        out.doc["asset"]["generator"] = "SpaceGame Mos Karris Windworks"
        materials = out.doc["materials"] = []
        lower, upper = np.full(3, np.inf), np.full(3, -np.inf)
        total = 0
        for coat, pieces in sorted(self.groups.items()):
            mapped, color = MATERIALS[coat]
            material = "MI_PBR_"+mapped
            rows, faces = [], []
            count = 0
            for v, t in pieces:
                rows.append(v)
                faces.append(t+count)
                count += len(v)
            data, inverse = np.unique(np.concatenate(rows), axis=0, return_inverse=True)
            tri = inverse.reshape(-1)[np.concatenate(faces)]
            if not np.isfinite(data).all() or np.min(np.linalg.norm(data[:, 3:6], axis=1)) < .999:
                raise ValueError(f"{name} has a degenerate tangent on {coat}")
            p = data[tri, :3]
            areas = np.linalg.norm(np.cross(p[:, 1]-p[:, 0], p[:, 2]-p[:, 0]), axis=1)
            if np.min(areas) < 1.e-9:
                raise ValueError(f"{name} degenerate faces on {coat}")
            lower = np.minimum(lower, data[:, :3].min(0))
            upper = np.maximum(upper, data[:, :3].max(0))
            total += len(tri)
            # Site Z-up -> glTF Y-up. The determinant is positive.
            vertex = data[:, [0, 2, 1, 3, 5, 4]].copy()
            vertex[:, [2, 5]] *= -1.
            tint = np.tile(np.uint8(np.rint(np.array([*color, 1.])*255)), (len(data), 1))
            attributes = dict(POSITION=out.add(vertex[:, :3], position=True),
                              NORMAL=out.add(vertex[:, 3:]), TEXCOORD_0=out.add(data[:, 6:]),
                              COLOR_0=out.add(tint))
            group = dict(attributes=attributes, indices=out.add(tri.astype('<u4').reshape(-1)),
                         material=len(materials))
            out.doc["meshes"][0]["primitives"].append(group)
            materials.append(dict(name=material, pbrMetallicRoughness=dict(
                baseColorFactor=[*color, 1.], metallicFactor=.8 if coat in METAL else 0.,
                roughnessFactor=.52 if coat in METAL else .8)))
        folder.mkdir(parents=True, exist_ok=True)
        target = folder / (name+".glb")
        out.write(target)
        return dict(id=name, materials=[m["name"] for m in materials], moving=False, glass=False,
                    triangles=total, bounds_min=np.round(lower, 5).tolist(), bounds_max=np.round(upper, 5).tolist(),
                    signature=sha256(target.read_bytes()).hexdigest())
