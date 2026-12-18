"""Builds the player's body, a suit of sci-fi combat/flight armour, from code with headless Blender,
on Epic's mannequin skeleton so that every mannequin animation plays on it. Nothing is hand-modelled.

    blender -b --factory-startup --python-exit-code 1 -P Tools/blender/make_armor.py -- \\
        Intermediate/mannequin/SKM_Manny_Simple.fbx SourceAssets/generated/armor [options]

    options:  --views front,helmet    render only these previews (default: all; "none" for none)
              --no-export             skip armor.fbx and report.json (quick look while iterating)
              --no-wear               skip the Wear colour bake (quick look while iterating)

Writes armor.fbx, report.json and preview_*.png into the output folder.

How the armour is put together
------------------------------
* Everything is in the mannequin's own frame as Blender imports it, in metres: the figure faces -Y,
  +X is its left, Z is up, the soles stand on Z = 0. The skeleton and its rest pose are never touched.
* The undersuit is the mannequin's own body surface (it already has perfect skin weights), without
  its head and thinned out; its feet are swollen into boots.
* The hard parts are built on "surfaces" measured off that body by ray casting: a Limb is the skin
  round one bone (parameters: how far along the bone, and the angle round it), a Column the skin
  round the trunk, a Proj a patch seen from one side. An armour plate is an outline drawn in a
  surface's two parameters, raised off the skin, given thickness and bevelled; so every plate fits
  the body it sits on. The helmet is a designed shape (a stack of super-ellipse rings), not measured.
* Every hard part follows exactly one bone, so plates never bend; soft parts (bellows, straps,
  hoses, boots) take the weights of the nearest bit of the mannequin's skin.
* Nearly everything is built for the left side and mirrored.
* The body's faces that lie well inside an armour plate's outline are removed: they could only ever
  poke through it.
* Parts are collected in "buckets" by how their edges are finished (bevel width); each bucket is
  bevelled and given weighted normals in one go, then all are joined into the one skinned mesh.
* Material slots are named for what they are (see SLOTS; the game builds the materials from the
  table in report.json). As on the ship, the mesh carries a box-projected UV map (1 UV unit =
  1 metre) and a vertex colour layer "Wear" (red = exposed edges where paint chips, green = crevices).
"""

import json
import math
import os
import sys
import time

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

# The surfaces: base colour (linear), metallic, roughness, glow in nits (or None), and how much of
# it is paint that chips to bare metal on worn edges. The order here is the order of the slots.
SLOTS = {
    "armor_primary": ((0.115, 0.135, 0.155), 0.35, 0.44, None, 1.0),
    "armor_secondary": ((0.032, 0.035, 0.040), 0.45, 0.48, None, 1.0),
    "armor_accent": ((0.72, 0.22, 0.015), 0.10, 0.42, None, 1.0),
    "undersuit": ((0.014, 0.015, 0.017), 0.00, 0.82, None, 0.0),
    "rubber": ((0.012, 0.012, 0.013), 0.00, 0.62, None, 0.0),
    "webbing": ((0.050, 0.052, 0.046), 0.00, 0.92, None, 0.0),
    "metal_bare": ((0.56, 0.57, 0.59), 1.00, 0.30, None, 0.0),
    "metal_dark": ((0.07, 0.075, 0.08), 1.00, 0.38, None, 0.0),
    "visor": ((0.10, 0.13, 0.17), 1.00, 0.07, None, 0.0),
    "light_blue": ((0.02, 0.20, 0.35), 0.00, 0.40, (300.0, 2400.0, 4200.0), 0.0),
}
SLOT_NAMES = list(SLOTS)

# How each bucket's edges are finished: bevel width in metres, bevel segments, the angle (in
# degrees) an edge must turn through before it is bevelled, and the angle before it is shaded hard.
KINDS = {
    "plate": (0.0022, 1, 30.0, 21.0),   # armour plates
    "hard": (0.0014, 1, 30.0, 30.0),    # boxes, housings, buckles
    "fine": (0.0006, 1, 30.0, 30.0),    # small fittings
    "round": (0.0, 0, 40.0, 40.0),      # turned parts: studs, tubes, rings
    "soft": (0.0, 0, 80.0, 80.0),       # cloth and rubber
    "raw": (0.0, 0, 30.0, 30.0),        # no bevel: lights, visor
}
# How readily each bucket's edges wear: small fittings are all edge, and would wear all over.
WEAR = {"plate": 1.0, "hard": 0.8, "fine": 0.45, "round": 0.45, "soft": 0.0, "raw": 0.0}

X, Y, Z = np.array((1.0, 0.0, 0.0)), np.array((0.0, 1.0, 0.0)), np.array((0.0, 0.0, 1.0))
FRONT = -Y


# ----------------------------------------------------------------------------------------------
# Small maths helpers.
# ----------------------------------------------------------------------------------------------

def unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def lerp(a, b, t):
    return a + (b - a) * t


def smoothstep(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def interp(x, xs, ys):
    return np.interp(x, xs, ys)


def gauss(grid, sigma, axis, wrap):
    if sigma <= 0.0:
        return grid
    radius = int(math.ceil(sigma * 3.0))
    taps = np.exp(-0.5 * (np.arange(-radius, radius + 1) / sigma) ** 2)
    taps /= taps.sum()
    pad = [(0, 0)] * grid.ndim
    pad[axis] = (radius, radius)
    padded = np.pad(grid, pad, mode="wrap" if wrap else "edge")
    out = np.zeros_like(grid)
    count = grid.shape[axis]
    for k, w in enumerate(taps):
        index = [slice(None)] * grid.ndim
        index[axis] = slice(k, k + count)
        out += padded[tuple(index)] * w
    return out


def fill_holes(grid, wrap_v):
    """Fills the cells no ray found (NaN) from their neighbours, outward from the known ones."""
    grid = grid.copy()
    for _ in range(grid.shape[0] + grid.shape[1]):
        missing = np.isnan(grid)
        if not missing.any():
            return grid
        total = np.zeros_like(grid)
        count = np.zeros_like(grid)
        for axis, shift in ((0, 1), (0, -1), (1, 1), (1, -1)):
            moved = np.roll(grid, shift, axis=axis)
            if axis == 0 or not wrap_v:
                edge = [slice(None)] * 2
                edge[axis] = 0 if shift == 1 else -1
                moved[tuple(edge)] = np.nan
            known = ~np.isnan(moved)
            total[known] += moved[known]
            count[known] += 1
        ready = missing & (count > 0)
        grid[ready] = total[ready] / count[ready]
    grid[np.isnan(grid)] = 0.0
    return grid


def spline(table, u):
    """Catmull-Rom through the rows of table, which sit at u = 0, 1, 2..."""
    table = np.asarray(table, float)
    u = np.asarray(u, float)
    last = len(table) - 1
    i = np.clip(np.floor(u).astype(int), 0, last - 1)
    f = (u - i)[..., None]
    p0, p1, p2, p3 = table[np.clip(i - 1, 0, last)], table[i], table[i + 1], table[np.clip(i + 2, 0, last)]
    return 0.5 * ((2.0 * p1) + (-p0 + p2) * f + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * f * f + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * f ** 3)


def swap_side(name):
    if name is None:
        return None
    if name.endswith("_l"):
        return name[:-2] + "_r"
    if name.endswith("_r"):
        return name[:-2] + "_l"
    return name


# ----------------------------------------------------------------------------------------------
# The mannequin: its skin as arrays, and ray-cast trees of chosen parts of it.
# ----------------------------------------------------------------------------------------------

class Body:
    def __init__(self, obj, armature):
        mesh = obj.data
        scale = np.array(obj.matrix_world.to_scale()[:])
        self.co = np.array([v.co[:] for v in mesh.vertices]) * scale
        self.tris = np.array([p.vertices[:] for p in mesh.polygons], dtype=np.int64)
        self.names = [g.name for g in obj.vertex_groups]
        self.w = np.zeros((len(self.co), len(self.names)))
        for v in mesh.vertices:
            for e in v.groups:
                self.w[v.index, e.group] = e.weight
        self.w /= np.maximum(self.w.sum(axis=1, keepdims=True), 1e-9)
        self.dom = np.array(self.names)[self.w.argmax(axis=1)]
        world = armature.matrix_world
        self.joint = {b.name: np.array((world @ b.head_local)[:]) for b in armature.data.bones}
        normals = np.cross(self.co[self.tris[:, 1]] - self.co[self.tris[:, 0]], self.co[self.tris[:, 2]] - self.co[self.tris[:, 0]])
        vertex_normal = np.zeros_like(self.co)
        for k in range(3):
            np.add.at(vertex_normal, self.tris[:, k], normals)
        self.normal = vertex_normal / np.maximum(np.linalg.norm(vertex_normal, axis=1, keepdims=True), 1e-12)
        self.all = self.tree(None)

    def faces_of(self, prefixes, side=0):
        """The triangles whose three corners mostly follow bones named with one of these prefixes."""
        hit = np.array([name.startswith(tuple(prefixes)) for name in self.dom])
        keep = hit[self.tris].all(axis=1)
        if side:
            keep &= (self.co[self.tris][:, :, 0].mean(axis=1) * side) > 0.0
        return keep

    def tree(self, prefixes, side=0):
        tris = self.tris if prefixes is None else self.tris[self.faces_of(prefixes, side)]
        self._keep = (self.co, tris)
        return BVHTree.FromPolygons([tuple(p) for p in self.co], [tuple(int(i) for i in t) for t in tris])

    def weights_at(self, points):
        """Skin weights for arbitrary points: those of the nearest point of the mannequin's skin."""
        out = np.zeros((len(points), len(self.names)))
        for row, p in enumerate(points):
            location, _normal, index, _distance = self.all.find_nearest(Vector(p))
            a, b, c = self.tris[index]
            pa, pb, pc = self.co[a], self.co[b], self.co[c]
            v0, v1, v2 = pb - pa, pc - pa, np.array(location[:]) - pa
            d00, d01, d11, d20, d21 = v0 @ v0, v0 @ v1, v1 @ v1, v2 @ v0, v2 @ v1
            denominator = d00 * d11 - d01 * d01
            if abs(denominator) < 1e-18:
                out[row] = self.w[a]
                continue
            v = (d11 * d20 - d01 * d21) / denominator
            w = (d00 * d21 - d01 * d20) / denominator
            out[row] = self.w[a] * (1.0 - v - w) + self.w[b] * v + self.w[c] * w
        return out


# ----------------------------------------------------------------------------------------------
# Surfaces: two parameters (u, v) to a point in space, with a normal to lift things off along.
# ----------------------------------------------------------------------------------------------

class Surface:
    eps = (0.004, 2.0)

    def base(self, u, v):
        raise NotImplementedError

    def outward(self, u, v):
        raise NotImplementedError

    def normal(self, u, v):
        du, dv = self.eps
        along_u = self.base(u + du, v) - self.base(u - du, v)
        along_v = self.base(u, v + dv) - self.base(u, v - dv)
        n = np.cross(along_u, along_v)
        length = np.linalg.norm(n, axis=-1, keepdims=True)
        out = self.outward(u, v)
        n = np.where(length > 1e-12, n / np.maximum(length, 1e-12), out)
        sign = np.sign(np.sum(n * out, axis=-1, keepdims=True))
        sign[sign == 0.0] = 1.0
        return n * sign

    def point(self, u, v, lift=0.0):
        u, v, lift = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float), np.asarray(lift, float))
        p = self.base(u, v)
        if np.any(lift != 0.0):
            p = p + self.normal(u, v) * lift[..., None]
        return p

    def frame(self, u, v, lift=0.0):
        """A point on the surface and three unit axes there: out, along u, along v."""
        u, v = np.asarray(float(u)), np.asarray(float(v))
        n = self.normal(u, v)
        p = self.base(u, v) + n * lift
        tu = self.base(u + self.eps[0], v) - self.base(u - self.eps[0], v)
        tu = unit(tu - n * (tu @ n))
        return p, n, tu, np.cross(n, tu)

    def metres_u(self, u, v):
        du = self.eps[0]
        return np.linalg.norm(self.base(u + du, v) - self.base(u - du, v), axis=-1) / (2.0 * du)

    def metres_v(self, u, v):
        dv = self.eps[1]
        return np.linalg.norm(self.base(u, v + dv) - self.base(u, v - dv), axis=-1) / (2.0 * dv)

    wraps = (None, None)   # the period of each parameter, if it goes round


class Swapped(Surface):
    """The same surface with its two parameters exchanged."""

    def __init__(self, surf):
        self.surf = surf
        self.eps = (surf.eps[1], surf.eps[0])
        self.wraps = (surf.wraps[1], surf.wraps[0])

    def base(self, u, v):
        return self.surf.base(v, u)

    def outward(self, u, v):
        return self.surf.outward(v, u)

    def inverse(self, points):
        u, v = self.surf.inverse(points)
        return v, u


class Limb(Surface):
    """The skin round one bone: u runs along the bone (0 at its joint, 1 at the next joint), v is
    the angle round it in degrees, 0 toward `ref`. Radii are measured by rays cast in at the axis."""
    eps = (0.012, 2.0)
    wraps = (None, 360.0)

    def __init__(self, a, b, ref, tree, lo=-0.35, hi=1.35, nt=68, na=72, rmax=0.2, smooth=(1.3, 1.5), recenter=2, fill=0.02):
        self.tree, self.ref, self.lo, self.hi, self.nt, self.na, self.rmax = tree, np.asarray(ref, float), lo, hi, nt, na, rmax
        self.smooth, self.fill, self.shape = smooth, fill, None
        self._axis(np.asarray(a, float), np.asarray(b, float))
        self._sample()
        for _ in range(recenter):
            offsets = []
            angles = np.arange(0.0, 360.0, 10.0)
            for t in (0.25, 0.75):
                centre = self.a + self.d * self.L * t
                ring = centre + self.dirs(angles) * self.radius(np.full(angles.shape, t), angles)[:, None]
                offsets.append(ring.mean(axis=0) - centre)
            slope = (offsets[1] - offsets[0]) / 0.5
            self._axis(self.a + offsets[0] - slope * 0.25, self.b + offsets[0] + slope * 0.75)
            self._sample()

    def _axis(self, a, b):
        self.a, self.b = a, b
        self.L = float(np.linalg.norm(b - a))
        self.d = (b - a) / self.L
        self.e1 = unit(self.ref - self.d * (self.ref @ self.d))
        self.e2 = np.cross(self.e1, self.d)

    def _sample(self):
        ts = np.linspace(self.lo, self.hi, self.nt)
        angles = np.arange(self.na) * 360.0 / self.na
        grid = np.full((self.nt, self.na), np.nan)
        directions = self.dirs(angles)
        for i, t in enumerate(ts):
            centre = self.a + self.d * self.L * t
            for j in range(self.na):
                direction = directions[j]
                hit = self.tree.ray_cast(Vector(centre + direction * self.rmax), Vector(-direction), self.rmax)
                if hit[0] is not None:
                    grid[i, j] = self.rmax - hit[3]
        known = ~np.isnan(grid)
        if not known.any():
            grid[:] = self.fill
        grid = fill_holes(grid, True)
        grid = gauss(gauss(grid, self.smooth[0], 0, False), self.smooth[1], 1, True)
        self.R = grid

    def dirs(self, v):
        v = np.radians(np.asarray(v, float))
        return np.cos(v)[..., None] * self.e1 + np.sin(v)[..., None] * self.e2

    def radius(self, t, v):
        t, v = np.asarray(t, float), np.asarray(v, float)
        ti = np.clip((t - self.lo) / (self.hi - self.lo) * (self.nt - 1), 0.0, self.nt - 1.001)
        i0 = np.floor(ti).astype(int)
        ft = ti - i0
        aj = (v % 360.0) / 360.0 * self.na
        j0 = np.floor(aj).astype(int) % self.na
        j1 = (j0 + 1) % self.na
        fa = aj - np.floor(aj)
        r = (self.R[i0, j0] * (1 - fa) + self.R[i0, j1] * fa) * (1 - ft) + (self.R[i0 + 1, j0] * (1 - fa) + self.R[i0 + 1, j1] * fa) * ft
        return r

    def girth(self, t, how="max"):
        """The largest (or mean) radius round the limb at t."""
        t = np.asarray(t, float)
        ti = np.clip((t - self.lo) / (self.hi - self.lo) * (self.nt - 1), 0.0, self.nt - 1.001)
        i0 = np.floor(ti).astype(int)
        ft = ti - i0
        rows = self.R.max(axis=1) if how == "max" else self.R.mean(axis=1)
        return rows[i0] * (1 - ft) + rows[i0 + 1] * ft

    def base(self, u, v):
        u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
        r = self.radius(u, v)
        if self.shape is not None:
            r = self.shape(u, v, r)
        return self.a + self.d * (self.L * u)[..., None] + self.dirs(v) * r[..., None]

    def outward(self, u, v):
        u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
        return self.dirs(v)

    def inverse(self, points):
        rel = points - self.a
        along = rel @ self.d
        return along / self.L, np.degrees(np.arctan2(rel @ self.e2, rel @ self.e1))

    def shaped(self, shape):
        """The same limb with its radius passed through shape(u, v, radius)."""
        other = object.__new__(Limb)
        other.__dict__.update(self.__dict__)
        other.shape = shape
        return other

    def angle_of(self, direction):
        direction = np.asarray(direction, float)
        return float(np.degrees(np.arctan2(direction @ self.e2, direction @ self.e1)))


class Column(Surface):
    """The skin round the trunk: u is height in metres, v the angle round a vertical axis in
    degrees, 0 at the front and +90 at the figure's left."""
    eps = (0.006, 2.0)
    wraps = (None, 360.0)

    def __init__(self, tree, z0, z1, nz=96, na=120, rmax=0.42, smooth=(2.5, 2.0)):
        self.z0, self.z1, self.nz, self.na = z0, z1, nz, na
        zs = np.linspace(z0, z1, nz)
        centre = np.full(nz, np.nan)
        for i, z in enumerate(zs):
            front = tree.ray_cast(Vector((0.0, -0.6, z)), Vector((0.0, 1.0, 0.0)), 1.2)
            back = tree.ray_cast(Vector((0.0, 0.6, z)), Vector((0.0, -1.0, 0.0)), 1.2)
            if front[0] is not None and back[0] is not None:
                centre[i] = 0.5 * (front[0].y + back[0].y)
        known = ~np.isnan(centre)
        centre = np.interp(zs, zs[known], centre[known])
        self.zs, self.yc = zs, gauss(centre, 3.0, 0, False)
        angles = np.arange(na) * 360.0 / na
        grid = np.full((nz, na), np.nan)
        for i, z in enumerate(zs):
            c = np.array((0.0, self.yc[i], z))
            for j, angle in enumerate(angles):
                direction = np.array((math.sin(math.radians(angle)), -math.cos(math.radians(angle)), 0.0))
                hit = tree.ray_cast(Vector(c + direction * rmax), Vector(-direction), rmax)
                if hit[0] is not None:
                    grid[i, j] = rmax - hit[3]
        grid = fill_holes(grid, True)
        grid = 0.5 * (grid + np.roll(grid[:, ::-1], 1, axis=1))     # the two sides alike
        self.R = gauss(gauss(grid, smooth[0], 0, False), smooth[1], 1, True)
        self.shape = None

    def dirs(self, v):
        v = np.radians(np.asarray(v, float))
        return np.stack((np.sin(v), -np.cos(v), np.zeros_like(v)), axis=-1)

    def radius(self, z, v):
        z, v = np.asarray(z, float), np.asarray(v, float)
        zi = np.clip((z - self.z0) / (self.z1 - self.z0) * (self.nz - 1), 0.0, self.nz - 1.001)
        i0 = np.floor(zi).astype(int)
        fz = zi - i0
        aj = (v % 360.0) / 360.0 * self.na
        j0 = np.floor(aj).astype(int) % self.na
        j1 = (j0 + 1) % self.na
        fa = aj - np.floor(aj)
        return (self.R[i0, j0] * (1 - fa) + self.R[i0, j1] * fa) * (1 - fz) + (self.R[i0 + 1, j0] * (1 - fa) + self.R[i0 + 1, j1] * fa) * fz

    def base(self, u, v):
        u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
        r = self.radius(u, v)
        if self.shape is not None:
            r = self.shape(u, v, r)
        centre = np.stack((np.zeros_like(u), np.interp(u, self.zs, self.yc), u), axis=-1)
        return centre + self.dirs(v) * r[..., None]

    def outward(self, u, v):
        u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
        return self.dirs(v)

    def inverse(self, points):
        z = points[:, 2]
        yc = np.interp(z, self.zs, self.yc)
        return z, np.degrees(np.arctan2(points[:, 0], -(points[:, 1] - yc)))

    def shaped(self, shape):
        other = object.__new__(Column)
        other.__dict__.update(self.__dict__)
        other.shape = shape
        return other


class Shell(Surface):
    """A designed, not measured, shape: a stack of super-ellipse rings. u counts the rings (the
    rows of `stations`: height, front y, back y, half width, squareness), v is the angle round a
    vertical axis in degrees, 0 at the front and +90 at the figure's left."""
    eps = (0.03, 2.0)
    wraps = (None, 360.0)

    def __init__(self, stations, centre_y, facets=None, roundness=None):
        self.table, self.cy = np.asarray(stations, float), centre_y
        self.facets = None if facets is None else np.array(sorted(a % 360.0 for a in facets))
        self.roundness = roundness          # roundness(u): 0 = flat between the facet angles, 1 = the smooth shape

    def base(self, u, v):
        u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
        if self.facets is None:
            return self.smooth(u, v)
        angles = np.concatenate((self.facets, self.facets[:1] + 360.0))
        turned = (v - angles[0]) % 360.0 + angles[0]
        k = np.clip(np.searchsorted(angles, turned, side="right") - 1, 0, len(angles) - 2)
        t = ((turned - angles[k]) / (angles[k + 1] - angles[k]))[..., None]
        flat = self.smooth(u, angles[k]) * (1.0 - t) + self.smooth(u, angles[k + 1]) * t
        mix = np.clip(self.roundness(u), 0.0, 1.0)[..., None]
        return flat * (1.0 - mix) + self.smooth(u, v) * mix

    def smooth(self, u, v):
        row = spline(self.table, u)
        z, front, back, half, power = (row[..., k] for k in range(5))
        rad = np.radians(v)
        s, c = np.sin(rad), np.cos(rad)
        e = 2.0 / np.maximum(power, 1.0)
        x = half * np.sign(s) * np.abs(s) ** e
        depth = np.where(c >= 0.0, self.cy - front, back - self.cy)
        y = self.cy - depth * np.sign(c) * np.abs(c) ** e
        return np.stack((x, y, z), axis=-1)

    def outward(self, u, v):
        u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
        rad = np.radians(v)
        top = np.clip(u - (len(self.table) - 2), 0.0, 1.0)
        out = np.stack((np.sin(rad) * (1 - top), -np.cos(rad) * (1 - top), top + 0.05), axis=-1)
        return out / np.linalg.norm(out, axis=-1, keepdims=True)


class Proj(Surface):
    """A patch of skin seen from one side: u and v are metres along two axes of a flat frame, and
    the skin's height above that frame is measured by rays cast straight down at it."""
    eps = (0.003, 0.003)

    def __init__(self, tree, origin, eu, ev, n, urange, vrange, step=0.004, depth=0.25, smooth=1.2, floor=None):
        self.o, self.eu, self.ev, self.n = (np.asarray(x, float) for x in (origin, eu, ev, n))
        self.u0, self.u1 = urange
        self.v0, self.v1 = vrange
        self.nu = max(2, int(round((self.u1 - self.u0) / step)) + 1)
        self.nv = max(2, int(round((self.v1 - self.v0) / step)) + 1)
        grid = np.full((self.nu, self.nv), np.nan)
        for i, u in enumerate(np.linspace(self.u0, self.u1, self.nu)):
            for j, v in enumerate(np.linspace(self.v0, self.v1, self.nv)):
                start = self.o + self.eu * u + self.ev * v + self.n * depth
                hit = tree.ray_cast(Vector(start), Vector(-self.n), 2.0 * depth)
                if hit[0] is not None:
                    grid[i, j] = depth - hit[3]
        if floor is not None:
            grid[np.isnan(grid)] = floor
        grid = fill_holes(grid, False)
        self.H = gauss(gauss(grid, smooth, 0, False), smooth, 1, False)
        self.shape = None

    def height(self, u, v):
        ui = np.clip((u - self.u0) / (self.u1 - self.u0) * (self.nu - 1), 0.0, self.nu - 1.001)
        vi = np.clip((v - self.v0) / (self.v1 - self.v0) * (self.nv - 1), 0.0, self.nv - 1.001)
        i0, j0 = np.floor(ui).astype(int), np.floor(vi).astype(int)
        fu, fv = ui - i0, vi - j0
        h = self.H
        return (h[i0, j0] * (1 - fv) + h[i0, j0 + 1] * fv) * (1 - fu) + (h[i0 + 1, j0] * (1 - fv) + h[i0 + 1, j0 + 1] * fv) * fu

    def base(self, u, v):
        u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
        h = self.height(u, v)
        if self.shape is not None:
            h = self.shape(u, v, h)
        return self.o + u[..., None] * self.eu + v[..., None] * self.ev + h[..., None] * self.n

    def outward(self, u, v):
        u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
        return np.broadcast_to(self.n, u.shape + (3,))

    def inverse(self, points):
        rel = points - self.o
        return rel @ self.eu, rel @ self.ev


# ----------------------------------------------------------------------------------------------
# Parts. Each is a set of points and faces that follows one bone (or, with bone None, the skin
# beneath it), has a material slot per face, and goes in the bucket for its edge finish.
# ----------------------------------------------------------------------------------------------

BUCKETS = {}
BONES = []          # the bones hard parts follow, in order of first use
HIDES = []          # (surface, outline rows, margin, mode): the body under these is removed


def emit(points, faces, slots, bone, kind="plate", mode="C"):
    """mode: C as built; L left only (as built); R mirrored to the right only; LR both."""
    points = np.asarray(points, float).reshape(-1, 3)
    if isinstance(slots, str):
        slots = [slots] * len(faces)
    for flip in {"C": (False,), "L": (False,), "R": (True,), "LR": (False, True)}[mode]:
        bucket = BUCKETS.setdefault(kind, {"points": [], "faces": [], "slots": [], "bones": [], "count": 0})
        placed, name, ordered = points, bone, faces
        if flip:
            placed = points * np.array((-1.0, 1.0, 1.0))
            name = swap_side(bone)
            ordered = [tuple(reversed(face)) for face in faces]
        if name is not None and name not in BONES:
            BONES.append(name)
        start = bucket["count"]
        bucket["points"].append(placed)
        bucket["faces"].extend(tuple(int(i) + start for i in face) for face in ordered)
        bucket["slots"].extend(SLOT_NAMES.index(slot) for slot in slots)
        bucket["bones"].extend([-1 if name is None else BONES.index(name)] * len(placed))
        bucket["count"] += len(placed)


def solid(points, faces, slots, bone, kind="hard", mode="C"):
    """A closed solid: its faces are turned to face outward whichever way they were listed."""
    points = np.asarray(points, float).reshape(-1, 3)
    centre = points.mean(axis=0)
    volume = 0.0
    for face in faces:
        for k in range(1, len(face) - 1):
            volume += np.dot(points[face[0]] - centre, np.cross(points[face[k]] - centre, points[face[k + 1]] - centre))
    if volume < 0.0:
        faces = [tuple(reversed(face)) for face in faces]
    emit(points, faces, slots, bone, kind, mode)


def box(centre, ax, ay, az, hx, hy, hz, slot, bone, kind="hard", mode="C", taper=(1.0, 1.0), top_slot=None):
    """A box about `centre` with half sizes along three axes; `taper` narrows its +az face."""
    centre, ax, ay, az = (np.asarray(x, float) for x in (centre, ax, ay, az))
    points = []
    for sz in (-1.0, 1.0):
        tx, ty = (1.0, 1.0) if sz < 0.0 else taper
        for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            points.append(centre + ax * hx * sx * tx + ay * hy * sy * ty + az * hz * sz)
    faces = [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    slots = [slot, top_slot or slot, slot, slot, slot, slot]
    solid(points, faces, slots, bone, kind, mode)


def perpendiculars(axis):
    axis = unit(axis)
    other = X if abs(axis[0]) < 0.8 else Y
    e1 = unit(np.cross(axis, other))
    return e1, np.cross(axis, e1)


def loft(rings, slot, bone, kind="hard", mode="C", caps=(True, True), cap_slots=(None, None)):
    """Joins a row of rings (each the same number of points round) into a tube, with flat ends."""
    rings = [np.asarray(r, float) for r in rings]
    n = len(rings[0])
    points = np.concatenate(rings)
    faces, slots = [], []
    for k in range(len(rings) - 1):
        for j in range(n):
            a, b = k * n + j, k * n + (j + 1) % n
            faces.append((a, b, b + n, a + n))
            slots.append(slot)
    if caps[0]:
        faces.append(tuple(reversed(range(n))))
        slots.append(cap_slots[0] or slot)
    if caps[1]:
        faces.append(tuple(range((len(rings) - 1) * n, len(rings) * n)))
        slots.append(cap_slots[1] or slot)
    solid(points, faces, slots, bone, kind, mode)


def circle(centre, e1, e2, radius, n, start=0.0):
    angles = start + np.arange(n) * 2.0 * math.pi / n
    return np.asarray(centre) + np.cos(angles)[:, None] * np.asarray(e1) * radius + np.sin(angles)[:, None] * np.asarray(e2) * radius


def cyl(p0, p1, radius, slot, bone, radius1=None, n=12, kind="round", mode="C", cap_slots=(None, None), profile=None):
    """A turned part from p0 to p1. `profile` is a list of (fraction along, radius) if not a plain cylinder."""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    e1, e2 = perpendiculars(p1 - p0)
    if profile is None:
        profile = [(0.0, radius), (1.0, radius if radius1 is None else radius1)]
    rings = [circle(lerp(p0, p1, f), e1, e2, r, n) for f, r in profile]
    loft(rings, slot, bone, kind, mode, cap_slots=cap_slots)


def smooth_path(path, per=4):
    path = np.asarray(path, float)
    us = np.linspace(0.0, len(path) - 1.0, (len(path) - 1) * per + 1)
    return spline(path, us)


def pipe(path, radius, slot, bone, n=8, kind="soft", mode="C", per=4):
    """A hose along a path, bent smoothly through the given points."""
    path = smooth_path(path, per)
    tangents = np.gradient(path, axis=0)
    tangents /= np.linalg.norm(tangents, axis=1, keepdims=True)
    e1, _ = perpendiculars(tangents[0])
    rings = []
    for point, tangent in zip(path, tangents):
        e1 = unit(e1 - tangent * (e1 @ tangent))
        rings.append(circle(point, e1, np.cross(tangent, e1), radius, n))
    loft(rings, slot, bone, kind, mode)


def strap(path, normals, half_width, thick, slot, bone, kind="hard", mode="C"):
    """A flat strap along a path lying on the body: `normals` point out of the body along it."""
    path, normals = np.asarray(path, float), np.asarray(normals, float)
    tangents = np.gradient(path, axis=0)
    rings = []
    for point, normal, tangent in zip(path, normals, tangents):
        side = unit(np.cross(normal, tangent))
        normal = unit(np.cross(tangent, side))
        rings.append([point - side * half_width, point + side * half_width, point + side * half_width + normal * thick, point - side * half_width + normal * thick])
    loft(rings, slot, bone, kind, mode)


def grid_values(marks, count):
    """`count` even steps from 0 to 1, moved aside for the marks that must be hit exactly."""
    marks = sorted(set(round(float(m), 6) for m in marks if 0.0 <= m <= 1.0) | {0.0, 1.0})
    spacing = 1.0 / max(count, 1)
    values = list(marks)
    for value in np.linspace(0.0, 1.0, count + 1):
        if all(abs(value - m) > 0.45 * spacing for m in marks):
            values.append(float(value))
    return np.array(sorted(values))


class Top:
    """The finished top face of a plate, for standing things on: f across (0..1), g along (0..1)."""

    def __init__(self, gs, fs, grid, sign):
        self.gs, self.fs, self.grid, self.sign = gs, fs, grid, sign

    def frame(self, f, g, lift=0.0):
        i = int(np.clip(np.searchsorted(self.gs, g, side="right") - 1, 0, len(self.gs) - 2))
        j = int(np.clip(np.searchsorted(self.fs, f, side="right") - 1, 0, len(self.fs) - 2))
        a = (g - self.gs[i]) / (self.gs[i + 1] - self.gs[i])
        b = (f - self.fs[j]) / (self.fs[j + 1] - self.fs[j])
        q = self.grid
        p = (q[i, j] * (1 - b) + q[i, j + 1] * b) * (1 - a) + (q[i + 1, j] * (1 - b) + q[i + 1, j + 1] * b) * a
        along = (q[i + 1, j] - q[i, j]) * (1 - b) + (q[i + 1, j + 1] - q[i, j + 1]) * b
        across = (q[i, j + 1] - q[i, j]) * (1 - a) + (q[i + 1, j + 1] - q[i + 1, j]) * a
        n = unit(np.cross(across, along)) * self.sign
        tu = unit(along - n * (along @ n))
        return p + n * lift, n, tu, np.cross(n, tu)


def plate(surf, rows, slot, bone, h=0.010, base=0.004, sink=0.009, step=0.018, nu=None, nv=None, height=None,
          kind="plate", mode="LR", under=False, swap=False, hide=0.02, grooves_f=(), grooves_g=(), marks_f=(), marks_g=(),
          wall_slot=None, facets=0, inset=None, rim=0.0045):
    """An armour plate. `rows` is its outline in the surface's parameters: (u, v_low, v_high) from one
    end to the other (or (v, u_low, u_high) with swap). Its top stands base + h off the surface and its
    wall runs down to `sink` below `base`; `under` closes the underside too, for plates that stand clear.
    `height(f, g)` adds to the lift, f across (0..1) and g along (0..1). A groove is (position 0..1,
    width in metres, depth in metres) across (grooves_f) or along (grooves_g). `facets` makes the plate
    that many flat strips across instead of following the curve. `inset` is (border width, depth, slot):
    the middle of the plate is sunk by depth inside a border, and may take another slot. `rim` puts a
    line of vertices that far in from the edge, so that edge wear stays on the edge."""
    S = Swapped(surf) if swap else surf
    rows = np.asarray(rows, float)
    mids = S.point(rows[:, 0], 0.5 * (rows[:, 1] + rows[:, 2]))
    seg = np.linalg.norm(np.diff(mids, axis=0), axis=1)
    length = float(seg.sum())
    gk = np.concatenate(([0.0], np.cumsum(seg))) / length
    width = 0.0
    for u, lo, hi in rows:
        across = S.point(np.full(9, u), np.linspace(lo, hi, 9))
        width = max(width, float(np.linalg.norm(np.diff(across, axis=0), axis=1).sum()))
    marks_g, marks_f = list(marks_g) + list(gk), list(marks_f)
    for position, wide, _deep in grooves_g:
        marks_g += [position - 0.5 * wide / length, position, position + 0.5 * wide / length]
    for position, wide, _deep in grooves_f:
        marks_f += [position - 0.5 * wide / width, position, position + 0.5 * wide / width]
    step_in = 0.003
    if inset:
        border = inset[0]
        marks_f += [border / width, (border + step_in) / width, 1.0 - (border + step_in) / width, 1.0 - border / width]
        marks_g += [border / length, (border + step_in) / length, 1.0 - (border + step_in) / length, 1.0 - border / length]
    elif rim and min(width, length) > 5.0 * rim:
        marks_f += [rim / width, 1.0 - rim / width]
        marks_g += [rim / length, 1.0 - rim / length]
    if facets:
        marks_f += list(np.linspace(0.0, 1.0, facets + 1))
    gs = grid_values(marks_g, nu or max(2, int(round(length / step))))
    fs = grid_values(marks_f, nv or (1 if facets else max(2, int(round(width / step)))))
    G, F = np.meshgrid(gs, fs, indexing="ij")
    U = np.interp(G, gk, rows[:, 0])
    lo, hi = np.interp(G, gk, rows[:, 1]), np.interp(G, gk, rows[:, 2])
    V = lo + (hi - lo) * F
    lift = np.zeros(G.shape)
    if height is not None:
        lift = lift + height(F, G)
    for position, wide, deep in grooves_g:
        lift = lift - deep * np.clip(1.0 - np.abs(G - position) / (0.5 * wide / length), 0.0, 1.0)
    for position, wide, deep in grooves_f:
        lift = lift - deep * np.clip(1.0 - np.abs(F - position) / (0.5 * wide / width), 0.0, 1.0)
    edge = np.minimum(np.minimum(F, 1.0 - F) * width, np.minimum(G, 1.0 - G) * length)
    if inset:
        lift = lift - inset[1] * np.clip((edge - inset[0]) / step_in, 0.0, 1.0)

    if facets:
        # Flat strips: the surface is only read along the strips' edges, and spanned straight between.
        corners = np.linspace(0.0, 1.0, facets + 1)
        Uc = np.repeat(U[:, :1], facets + 1, axis=1)
        Vc = lo[:, :1] + (hi[:, :1] - lo[:, :1]) * corners[None, :]
        Bc, Nc = S.base(Uc, Vc), S.normal(Uc, Vc)
        Vm = 0.5 * (Vc[:, :-1] + Vc[:, 1:])
        sag = np.sum((S.base(Uc[:, :-1], Vm) - 0.5 * (Bc[:, :-1] + Bc[:, 1:])) * S.normal(Uc[:, :-1], Vm), axis=-1)
        base = base + max(float(sag.max()), 0.0)
        k = np.clip(np.floor(F * facets + 1e-9).astype(int), 0, facets - 1)
        t = (F * facets - k)[..., None]
        row = np.arange(G.shape[0])[:, None]

        def place(amount):
            amount = np.broadcast_to(np.asarray(amount, float), G.shape)[..., None]
            return (Bc[row, k] + Nc[row, k] * amount) * (1.0 - t) + (Bc[row, k + 1] + Nc[row, k + 1] * amount) * t
    else:
        def place(amount):
            return S.point(U, V, np.broadcast_to(np.asarray(amount, float), G.shape))

    ng, nf = G.shape
    top = place(lift + base + h).reshape(-1, 3)
    faces, slots = [], []
    for i in range(ng - 1):
        for j in range(nf - 1):
            faces.append((i * nf + j, i * nf + j + 1, (i + 1) * nf + j + 1, (i + 1) * nf + j))
            inner = inset and inset[2] and min(edge[i, j], edge[i, j + 1], edge[i + 1, j], edge[i + 1, j + 1]) >= inset[0] + step_in - 1e-7
            slots.append(inset[2] if inner else slot)
    border = [(0, j) for j in range(nf)] + [(i, nf - 1) for i in range(1, ng)] + [(ng - 1, j) for j in range(nf - 2, -1, -1)] + [(i, 0) for i in range(ng - 2, 0, -1)]
    border_index = [i * nf + j for i, j in border]
    low = place(base - sink)
    points = [top]
    if under:
        points.append(low.reshape(-1, 3))
        offset = len(top)
        for i in range(ng - 1):
            for j in range(nf - 1):
                faces.append((offset + (i + 1) * nf + j, offset + (i + 1) * nf + j + 1, offset + i * nf + j + 1, offset + i * nf + j))
                slots.append(wall_slot or slot)
        low_index = [offset + k for k in border_index]
    else:
        points.append(np.array([low[i, j] for i, j in border]))
        low_index = [len(top) + k for k in range(len(border))]
    count = len(border)
    for k in range(count):
        k1 = (k + 1) % count
        faces.append((border_index[k1], border_index[k], low_index[k], low_index[k1]))
        slots.append(wall_slot or slot)
    points = np.concatenate(points)
    # Which way is out: the middle top face against the surface's own normal there.
    i, j = (ng - 1) // 2, (nf - 1) // 2
    quad = top.reshape(ng, nf, 3)
    across = np.cross(quad[i, j + 1] - quad[i, j], quad[i + 1, j] - quad[i, j])
    sign = 1.0
    if across @ S.normal(U[i, j], V[i, j]) < 0.0:
        faces = [tuple(reversed(face)) for face in faces]
        sign = -1.0
    emit(points, faces, slots, bone, kind, mode)
    if hide:
        HIDES.append((S, rows, hide, mode))
    return Top(gs, fs, quad, sign)


def band(surf, u, profile, slot, bone, v0=0.0, v1=360.0, n=40, kind="hard", mode="LR", swap=False, slots=None):
    """Sweeps a closed profile, a list of (offset along u in metres, lift), along v at a fixed u:
    belts, cuffs, ribs, collars. Open-ended if v0..v1 is not the whole way round."""
    S = Swapped(surf) if swap else surf
    whole = abs((v1 - v0) - 360.0) < 1e-6 and S.wraps[1] is not None
    vs = np.linspace(v0, v1, n + 1)[: n if whole else n + 1]
    scale = float(S.metres_u(np.asarray(float(u)), np.asarray(float(0.5 * (v0 + v1)))))
    rings = []
    for du, lift in profile:
        rings.append(S.point(np.full(vs.shape, u + du / scale), vs, lift))
    rings = np.stack(rings, axis=1)                    # (round, profile, 3)
    count, m = rings.shape[0], rings.shape[1]
    faces, face_slots = [], []
    for k in range(count if whole else count - 1):
        k1 = (k + 1) % count
        for j in range(m):
            j1 = (j + 1) % m
            faces.append((k * m + j, k * m + j1, k1 * m + j1, k1 * m + j))
            face_slots.append(slots[j] if slots else slot)
    if not whole:
        faces.append(tuple(reversed(range(m))))
        faces.append(tuple((count - 1) * m + j for j in range(m)))
        face_slots += [slot, slot]
    solid(rings.reshape(-1, 3), faces, face_slots, bone, kind, mode)


def stud(surf, u, v, slot, bone, radius=0.003, tall=0.002, lift=0.0, n=6, mode="LR", kind="round"):
    """A bolt head or button standing on a surface at (u, v), or on a plate's Top at (f, g)."""
    p, normal, _tu, _tv = surf.frame(u, v, lift)
    cyl(p - normal * 0.002, p + normal * tall, radius, slot, bone, n=n, kind=kind, mode=mode)


def slab(surf, u, v, half_u, half_v, tall, slot, bone, lift=0.0, turn=0.0, kind="hard", mode="LR", taper=(1.0, 1.0), sink=0.003, top_slot=None):
    """A box lying on a surface at (u, v), or on a plate's Top at (f, g): half sizes along and across
    in metres, standing `tall` proud."""
    p, normal, tu, tv = surf.frame(u, v, lift)
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    ax, ay = tu * c + tv * s, tv * c - tu * s
    half = 0.5 * (tall + sink)
    box(p + normal * (half - sink), ax, ay, normal, half_u, half_v, half, slot, bone, kind, mode, taper, top_slot)
    return p + normal * tall, normal, ax, ay


# ----------------------------------------------------------------------------------------------
# The armour itself.
# ----------------------------------------------------------------------------------------------

class Rig:
    """Everything the builders share: the body and the surfaces measured off it."""


def build_surfaces(body):
    rig = Rig()
    rig.body = body
    J = body.joint
    rig.J = J
    arm = body.tree(("upperarm", "lowerarm", "hand", "index", "middle", "ring", "pinky", "thumb"), side=1)
    leg = body.tree(("thigh", "calf", "foot", "ball"), side=1)
    trunk = body.tree(("pelvis", "spine", "neck", "clavicle", "thigh"))
    chest = body.tree(("pelvis", "spine", "neck", "clavicle"))
    rig.upper_arm = Limb(J["upperarm_l"], J["lowerarm_l"], FRONT, arm, rmax=0.16)
    hand, index, pinky, middle = J["hand_l"], J["index_01_l"], J["pinky_01_l"], J["middle_01_l"]
    rig.dorsal = unit(np.cross(index - hand, pinky - hand))
    rig.forearm = Limb(J["lowerarm_l"], hand, rig.dorsal, arm, rmax=0.14)
    rig.thigh = Limb(J["thigh_l"], J["calf_l"], FRONT, leg, rmax=0.2, smooth=(1.6, 1.8))
    rig.calf = Limb(J["calf_l"], J["foot_l"], FRONT, leg, rmax=0.2, smooth=(1.4, 1.8))
    rig.trunk = Column(trunk, 0.80, 1.60)
    rig.chest = Column(chest, 1.00, 1.60)
    rig.arm_tree, rig.leg_tree, rig.chest_tree = arm, leg, chest
    return rig


def build_torso(rig):
    T, C = rig.trunk, rig.chest
    b4 = "spine_04"
    # Breastplate in pieces: a sternum plate, a pectoral plate either side, rib plates under those.
    top = plate(C, [(1.238, -9, 9), (1.262, -15, 15), (1.420, -17, 17), (1.446, -12, 12)], "armor_primary", b4, h=0.017, base=0.008,
                mode="C", inset=(0.008, 0.0018, "armor_secondary"))
    slab(top, 0.5, 0.82, 0.0035, 0.020, 0.0015, "light_blue", b4, mode="C", kind="raw", sink=0.001)
    p, n, ax, ay = slab(top, 0.5, 0.50, 0.026, 0.030, 0.008, "metal_dark", b4, mode="C", taper=(0.86, 0.88))
    box(p + ax * 0.006 + n * 0.0003, ax, ay, n, 0.010, 0.018, 0.0008, "light_blue", b4, "raw")
    for sign in (-1, 1):
        cyl(p - ax * 0.013 + ay * 0.012 * sign - n * 0.001, p - ax * 0.013 + ay * 0.012 * sign + n * 0.004, 0.0045, "metal_bare", b4, n=10)
    stud(top, 0.5, 0.16, "metal_bare", b4, mode="C")
    pec = plate(C, [(1.300, 20, 60), (1.318, 19.5, 70), (1.400, 19.5, 73), (1.450, 19.5, 64), (1.470, 22, 48)], "armor_primary", b4,
                h=0.013, base=0.008, facets=3, grooves_g=[(0.52, 0.006, 0.0015)])
    for k in range(2):
        slab(pec, 0.42, 0.78 - 0.10 * k, 0.004, 0.022, 0.0016, "armor_accent", b4, mode="L", kind="fine", sink=0.001)
    p, n, ax, ay = slab(pec, 0.42, 0.74, 0.016, 0.026, 0.010, "armor_secondary", b4, mode="R", taper=(0.86, 0.88))
    box(p + ax * 0.004 + n * 0.0003, ax, ay, n, 0.004, 0.012, 0.0008, "light_blue", b4, "raw", "R")
    stud(pec, 0.88, 0.20, "metal_bare", b4)
    stud(pec, 0.86, 0.80, "metal_bare", b4)
    rib = plate(C, [(1.214, 15, 42), (1.230, 12.5, 58), (1.284, 12.5, 67), (1.295, 14, 65)], "armor_secondary", b4, h=0.010, base=0.007, facets=3)
    stud(rib, 0.9, 0.5, "metal_bare", b4, radius=0.0026)

    # Back plate, under the pack.
    back_rows = [(108, 1.30, 1.39), (116, 1.245, 1.44), (135, 1.215, 1.47), (160, 1.20, 1.478), (180, 1.20, 1.478),
                 (200, 1.20, 1.478), (225, 1.215, 1.47), (244, 1.245, 1.44), (252, 1.30, 1.39)]
    plate(C, back_rows, "armor_primary", b4, h=0.011, base=0.005, swap=True, mode="C", step=0.022)
    # Flank plates under the arms, thin so the arms can hang.
    plate(C, [(1.200, 78, 102), (1.218, 74, 106), (1.305, 76, 104), (1.325, 82, 98)], "armor_secondary", b4,
          h=0.006, base=0.003, grooves_g=[(0.35, 0.005, 0.0012), (0.65, 0.005, 0.0012)], facets=2)
    # Yoke: a thin plate over each shoulder between the gorget and the pauldron.
    yoke = Proj(rig.chest_tree, (0.0, 0.0, 1.40), Y, X, Z, (-0.11, 0.13), (0.06, 0.18), step=0.005, depth=0.3, smooth=1.5)
    plate(yoke, [(-0.072, 0.106, 0.138), (-0.052, 0.099, 0.150), (0.078, 0.099, 0.150), (0.098, 0.106, 0.138)], "armor_secondary", "clavicle_l",
          h=0.006, base=0.004, sink=0.008, hide=0.015, inset=(0.007, 0.0012, None), step=0.02)

    # Belly: two lames, front and back, each on its own bit of spine.
    for z0, z1, bone, spread in ((1.118, 1.200, "spine_03", 56), (1.030, 1.110, "spine_02", 52)):
        rows = [(z0, -spread + 10, spread - 10), (z0 + 0.016, -spread, spread), (z1 - 0.012, -spread, spread), (z1, -spread + 6, spread - 6)]
        lame = plate(T, rows, "armor_secondary", bone, h=0.009, base=0.003, mode="C", facets=4)
        for f in (0.07, 0.93):
            stud(lame, f, 0.5, "metal_bare", bone, mode="C", radius=0.0028)
        rows = [(z0, 180 - spread + 14, 180 + spread - 14), (z0 + 0.016, 180 - spread + 4, 180 + spread - 4),
                (z1 - 0.012, 180 - spread + 4, 180 + spread - 4), (z1, 180 - spread + 10, 180 + spread - 10)]
        plate(T, rows, "armor_secondary", bone, h=0.008, base=0.003, mode="C", facets=4)
    # Ribbed flank between the lames and the hips: the suit's bellows.
    for z in np.arange(1.045, 1.185, 0.022):
        band(T, z, [(-0.007, 0.0), (0.0, 0.005), (0.007, 0.0), (0.0, -0.004)], "rubber", None, v0=60, v1=120, n=8, kind="soft")

    # Belt, buckle, cod piece, seat plate, hip plates.
    belt = [(-0.026, -0.002), (-0.026, 0.008), (-0.020, 0.011), (0.020, 0.011), (0.026, 0.008), (0.026, -0.002)]
    band(T, 0.992, belt, "webbing", "pelvis", n=48, mode="C")
    p, n, ax, ay = slab(T, 0.992, 0.0, 0.030, 0.042, 0.012, "metal_dark", "pelvis", lift=0.008, mode="C", taper=(0.82, 0.86))
    box(p + n * 0.001, ax, ay, n, 0.014, 0.022, 0.0015, "armor_accent", "pelvis", "fine")
    for sign in (-1, 1):
        box(p - n * 0.004 + ay * 0.048 * sign, ax, ay, n, 0.020, 0.006, 0.004, "metal_bare", "pelvis", "fine")
    plate(T, [(0.868, -9, 9), (0.895, -19, 19), (0.948, -27, 27), (0.962, -24, 24)], "armor_secondary", "pelvis", h=0.010,
          base=0.004, mode="C", facets=2)
    plate(T, [(0.880, 156, 204), (0.905, 148, 212), (0.950, 144, 216), (0.962, 148, 212)], "armor_secondary", "pelvis", h=0.008,
          base=0.004, mode="C", facets=2)
    # Pouches on the belt at the figure's left front, a canister across the small of the back.
    for v in (34.0, 52.0):
        p, n, ax, ay = slab(T, 0.990, v, 0.040, 0.024, 0.030, "webbing", "pelvis", lift=0.009, mode="L", taper=(0.9, 0.9))
        box(p + ax * 0.022 + n * 0.0005, ax, ay, n, 0.016, 0.0245, 0.0025, "webbing", "pelvis", "hard", "L")
        cyl(p + ax * 0.012, p + ax * 0.012 + n * 0.005, 0.0045, "metal_dark", "pelvis", n=8, mode="L")
    slab(T, 0.990, -44.0, 0.034, 0.018, 0.022, "armor_secondary", "pelvis", lift=0.009, mode="C", taper=(0.85, 0.85))
    p, n, _ax, _ay = T.frame(1.000, 180.0, 0.050)
    cyl(p - X * 0.085, p + X * 0.085, 0.034, "armor_primary", "pelvis", n=16, mode="C", kind="hard",
        profile=[(0.0, 0.022), (0.04, 0.034), (0.18, 0.034), (0.2, 0.031), (0.8, 0.031), (0.82, 0.034), (0.96, 0.034), (1.0, 0.022)])
    for sign in (-1, 1):
        box(p + X * 0.05 * sign - n * 0.024, X, Z, n, 0.010, 0.030, 0.018, "metal_dark", "pelvis", "hard")
        cyl(p + X * 0.085 * sign, p + X * 0.097 * sign, 0.013, "metal_bare", "pelvis", n=10)

    # Gorget: a raised collar on the chest and back that the helmet's neck ring sits inside.
    stations = [(1.455, -0.150, 0.158, 0.150, 2.6), (1.485, -0.128, 0.142, 0.135, 2.5), (1.512, -0.106, 0.124, 0.118, 2.4), (1.530, -0.096, 0.116, 0.110, 2.4)]
    gorget = Shell(stations, 0.01)
    rig.gorget = gorget
    ring = [(0.3, -0.012), (0.3, 0.0), (2.45, 0.0), (2.75, -0.004), (2.75, -0.012)]

    def collar(v0, v1, bone, slot):
        vs = np.linspace(v0, v1, 19)
        sweep = np.stack([gorget.point(np.full(vs.shape, u), vs, lift) for u, lift in ring], axis=1)
        m = len(ring)
        faces = [(k * m + j, k * m + (j + 1) % m, (k + 1) * m + (j + 1) % m, (k + 1) * m + j) for k in range(len(vs) - 1) for j in range(m)]
        faces += [tuple(reversed(range(m))), tuple((len(vs) - 1) * m + j for j in range(m))]
        solid(sweep.reshape(-1, 3), faces, slot, bone, "plate")

    collar(-62, 62, b4, "armor_primary")
    collar(118, 242, b4, "armor_primary")


def build_liner(rig):
    """A dark lining inside the trunk, facing inward, with a floor at the waist. Seen only from the
    wearer's own eyes, when the game cuts away what is nearest the camera: without it they would
    look down through their own chest at the ground."""
    C = rig.chest
    vs = np.linspace(0.0, 360.0, 25)[:-1]
    zs = np.linspace(1.03, 1.46, 9)
    rings = [C.point(np.full(vs.shape, z), vs, -0.014) for z in zs]
    count = len(vs)
    faces = [tuple(reversed(range(count)))] if np.cross(rings[0][1] - rings[0][0], rings[0][2] - rings[0][1])[2] < 0.0 else [tuple(range(count))]
    for k in range(len(rings) - 1):
        for j in range(count):
            a, b = k * count + j, k * count + (j + 1) % count
            faces.append((a, b, b + count, a + count))
    points = np.concatenate(rings)
    a, b, c = points[faces[1][0]], points[faces[1][1]], points[faces[1][2]]
    if np.cross(b - a, c - a) @ (0.5 * (a + c) - np.array((0.0, 0.0, 0.5 * (a[2] + c[2])))) > 0.0:      # facing out: turn the wall round
        faces = faces[:1] + [tuple(reversed(face)) for face in faces[1:]]
    emit(points, faces, "undersuit", None, "soft")


def build_neck(rig):
    """A ribbed rubber seal from the gorget up into the helmet; it bends with the neck."""
    stations = []
    for k in range(9):
        z = 1.470 + 0.014 * k
        swell = 0.006 if k % 2 else 0.0
        t = k / 8.0
        stations.append((z, lerp(-0.092, -0.082, t) - swell, lerp(0.112, 0.094, t) + swell, lerp(0.098, 0.086, t) + swell, 2.2))
    neck = Shell(stations, 0.008)
    vs = np.linspace(0.0, 360.0, 29)[:-1]
    rings = [neck.point(np.full(vs.shape, float(k)), vs) for k in range(len(stations))]
    loft(rings, "rubber", None, "soft", caps=(False, False))
    # Its floor, facing up: what the wearer sees of their own neck when they look straight down.
    emit(rings[0], [tuple(range(len(vs)))] if np.cross(rings[0][1] - rings[0][0], rings[0][2] - rings[0][1])[2] > 0.0 else [tuple(reversed(range(len(vs))))],
         "rubber", None, "soft")


def build_arm(rig):
    UA, FA = rig.upper_arm, rig.forearm
    J = rig.J
    # Pauldron: part of a ball about the shoulder joint, so it turns in place as the arm swings.
    L = UA.L
    ball_radius = 0.090

    def cap(u, v, r):
        s = u * L
        ball = np.sqrt(np.maximum(ball_radius ** 2 - s * s, 1e-6))
        skirt = interp(s, [0.02, 0.07, 0.14], [0.088, 0.082, 0.068])
        # Three flats round it (front, outer, back), each 72 degrees wide.
        off = np.radians((v - 90.0 + 36.0) % 72.0 - 36.0)
        flat = math.cos(math.radians(36.0)) / np.cos(off)
        return np.maximum(r + 0.006, np.where(s < 0.02, ball, np.maximum(ball, skirt)) * (1.09 * flat))

    PA = UA.shaped(cap)
    rig.pauldron = PA
    rows = [(-26, -0.018, 0.058), (-18, -0.034, 0.078), (18, -0.060, 0.118), (54, -0.068, 0.132), (90, -0.070, 0.138), (126, -0.068, 0.132),
            (162, -0.060, 0.118), (198, -0.034, 0.078), (206, -0.018, 0.058)]
    rows = [(v, lo / L, hi / L) for v, lo, hi in rows]
    top = plate(PA, rows, "armor_primary", "upperarm_l", h=0.010, base=0.0, sink=0.004, swap=True, under=True, hide=0,
                inset=(0.011, 0.0016, None), step=0.02, nu=10)
    for f, g in ((0.90, 0.5), (0.80, 0.20), (0.80, 0.80)):
        stud(top, f, g, "metal_bare", "upperarm_l")
    slab(top, 0.50, 0.5, 0.040, 0.030, 0.0016, "armor_accent", "upperarm_l", mode="R", kind="fine", sink=0.001, taper=(0.9, 0.86))
    slab(top, 0.50, 0.5, 0.036, 0.014, 0.004, "armor_secondary", "upperarm_l", mode="L", taper=(0.9, 0.8))
    slab(top, 0.50, 0.5, 0.020, 0.0025, 0.0048, "light_blue", "upperarm_l", mode="L", kind="raw", sink=0.0)

    def under_cap(u, v, r):
        s = u * L
        return np.maximum(r + 0.004, interp(s, [0.05, 0.10, 0.16, 0.20], [0.074, 0.070, 0.061, 0.056]))

    PB = UA.shaped(under_cap)
    rows = [(18, 0.118, 0.160), (45, 0.090, 0.184), (90, 0.090, 0.192), (135, 0.090, 0.184), (162, 0.118, 0.160)]
    rows = [(v, lo / L, hi / L) for v, lo, hi in rows]
    plate(PB, rows, "armor_secondary", "upperarm_l", h=0.007, base=0.0, sink=0.004, swap=True, under=True, hide=0, step=0.022)

    # Upper arm plate on the outside of the arm.
    top = plate(UA, [(0.66, 44, 136), (0.70, 22, 158), (0.84, 16, 164), (0.90, 36, 144)], "armor_primary", "upperarm_l", h=0.009, base=0.004,
                facets=3, grooves_g=[(0.5, 0.005, 0.0012)])
    stud(top, 0.10, 0.75, "metal_bare", "upperarm_l")
    stud(top, 0.90, 0.75, "metal_bare", "upperarm_l")
    # Elbow bellows.
    for t in (0.93, 0.985):
        band(UA, t, [(-0.006, 0.0), (0.0, 0.005), (0.006, 0.0), (0.0, -0.004)], "rubber", None, n=14, kind="soft")
    for t in (0.04, 0.095):
        band(FA, t, [(-0.006, 0.0), (0.0, 0.005), (0.006, 0.0), (0.0, -0.004)], "rubber", None, n=14, kind="soft")

    # Elbow cop: on the point of the elbow, following the forearm.
    upper, fore = unit(J["lowerarm_l"] - J["upperarm_l"]), unit(J["hand_l"] - J["lowerarm_l"])
    point = -unit(fore - upper * (fore @ upper))
    elbow = FA.angle_of(point)
    rig.elbow_angle = elbow

    def cop(u, v, r):
        return np.maximum(r + 0.004, 0.047 - 0.9 * np.abs(u - 0.02) * FA.L * 0.25)

    EC = FA.shaped(cop)
    rows = [(-0.19, elbow - 30, elbow + 30), (-0.14, elbow - 58, elbow + 58), (0.06, elbow - 62, elbow + 62), (0.15, elbow - 34, elbow + 34)]
    top = plate(EC, rows, "armor_primary", "lowerarm_l", h=0.010, base=0.0, sink=0.005, under=True, hide=0, facets=4)
    stud(top, 0.12, 0.5, "metal_bare", "lowerarm_l")
    stud(top, 0.88, 0.5, "metal_bare", "lowerarm_l")

    # Vambrace: a rounder tube than the arm inside it, so the wrist can turn within.
    def tube(u, v, r):
        return lerp(r, FA.girth(u), 0.55) + 0.002

    VB = FA.shaped(tube)
    rig.vambrace = VB
    outer = plate(VB, [(0.19, -70, 70), (0.24, -112, 112), (0.84, -112, 112), (0.90, -96, 96)], "armor_primary", "lowerarm_l", h=0.009, base=0.003,
                  facets=5, grooves_g=[(0.16, 0.005, 0.0012), (0.86, 0.005, 0.0012)])
    plate(VB, [(0.26, 116, 244), (0.30, 114, 246), (0.84, 114, 246), (0.88, 118, 242)], "armor_secondary", "lowerarm_l", h=0.006, base=0.003,
          facets=3)
    for g in (0.22, 0.80):
        for f in (0.06, 0.94):
            stud(outer, f, g, "metal_bare", "lowerarm_l", radius=0.0028)
    # The right vambrace carries a ribbed block, the left one a wrist computer.
    p, n, ax, ay = slab(outer, 0.5, 0.50, 0.050, 0.015, 0.006, "armor_secondary", "lowerarm_l", mode="R", taper=(0.88, 0.8))
    for k in range(4):
        box(p + ax * 0.018 * (k - 1.5) + n * 0.0005, ax, ay, n, 0.004, 0.010, 0.0012, "metal_dark", "lowerarm_l", "fine", "R")
    p, n, ax, ay = slab(outer, 0.5, 0.52, 0.048, 0.026, 0.010, "armor_secondary", "lowerarm_l", mode="L", taper=(0.90, 0.86), sink=0.007)
    box(p + ax * 0.008 + n * 0.0004, ax, ay, n, 0.026, 0.017, 0.0010, "light_blue", "lowerarm_l", "raw", "L")
    for k in range(3):
        box(p - ax * 0.031 + ay * 0.011 * (k - 1) + n * 0.0006, ax, ay, n, 0.004, 0.0035, 0.0012, "metal_bare" if k else "armor_accent", "lowerarm_l", "fine", "L")
    cyl(p - ax * 0.048 * 0.9 - n * 0.006, p - ax * 0.062 - n * 0.006, 0.005, "metal_dark", "lowerarm_l", n=8, mode="L")
    # Wrist cuff.
    band(VB, 0.925, [(-0.010, 0.002), (-0.010, 0.010), (0.006, 0.012), (0.010, 0.008), (0.010, 0.002)], "metal_dark", "lowerarm_l", n=20)


def build_hand(rig):
    J, body = rig.J, rig.body
    hand = J["hand_l"]
    knuckle = J["middle_01_l"]
    along = unit(knuckle - hand)
    dorsal = unit(rig.dorsal - along * (rig.dorsal @ along))
    across = np.cross(dorsal, along)          # toward the little finger on the left hand
    tree = body.tree(("hand", "index_meta", "middle_meta", "ring_meta", "pinky_meta"), side=1)
    span = float(np.linalg.norm(knuckle - hand))
    HB = Proj(tree, hand, along, across, dorsal, (-0.02, span + 0.03), (-0.06, 0.06), step=0.003, depth=0.08, smooth=1.5)
    rig.hand_back = HB
    rows = [(0.012, -0.020, 0.024), (0.024, -0.026, 0.030), (span - 0.022, -0.036, 0.036), (span - 0.010, -0.034, 0.034)]
    top = plate(HB, rows, "armor_primary", "hand_l", h=0.0045, base=0.0015, sink=0.005, step=0.012, hide=0, rim=0.003,
                grooves_g=[(0.45, 0.003, 0.0008)])
    stud(top, 0.5, 0.2, "metal_bare", "hand_l", radius=0.0022, tall=0.0012)
    rows = [(span - 0.008, -0.036, 0.035), (span - 0.002, -0.039, 0.038), (span + 0.010, -0.039, 0.038), (span + 0.015, -0.036, 0.035)]
    plate(HB, rows, "armor_secondary", "hand_l", h=0.0055, base=0.0015, sink=0.005, step=0.012, hide=0, rim=0)
    # Finger plates: one on each of the first two joints.
    for finger in ("index", "middle", "ring", "pinky"):
        tree = body.tree((finger + "_0",), side=1)
        joints = [J[f"{finger}_0{k}_l"] for k in (1, 2, 3)]
        for k in range(2):
            a, b = joints[k], joints[k + 1]
            F = Limb(a, b, rig.dorsal, tree, lo=-0.2, hi=1.2, nt=14, na=24, rmax=0.03, smooth=(0.8, 0.8), recenter=1, fill=0.008)
            rows = [(0.16, -40, 40), (0.26, -62, 62), (0.76, -62, 62), (0.86, -44, 44)]
            plate(F, rows, "armor_secondary" if k else "armor_primary", f"{finger}_0{k + 1}_l", h=0.0022, base=0.0008, sink=0.003,
                  kind="fine", hide=0, nu=1, facets=3, rim=0)
    tree = body.tree(("thumb_0",), side=1)
    F = Limb(J["thumb_02_l"], J["thumb_03_l"], rig.dorsal - across * 1.2, tree, lo=-0.2, hi=1.2, nt=14, na=24, rmax=0.03, smooth=(0.8, 0.8), recenter=1, fill=0.01)
    plate(F, [(0.14, -40, 40), (0.24, -60, 60), (0.78, -60, 60), (0.88, -44, 44)], "armor_primary", "thumb_02_l", h=0.0022, base=0.0008,
          sink=0.003, kind="fine", hide=0, nu=1, facets=3, rim=0)


def build_leg(rig):
    TH, CF = rig.thigh, rig.calf
    # Cuisse: front and outside of the thigh, in flat strips, with a second plate over the hip above it.
    rows = [(0.30, 20, 118), (0.335, -22, 132), (0.40, -46, 140), (0.70, -50, 140), (0.77, -40, 130), (0.84, -18, 110), (0.875, 0, 84)]
    top = plate(TH, rows, "armor_primary", "thigh_l", h=0.009, base=0.004, facets=5, grooves_g=[(0.80, 0.006, 0.0015)])
    for f, g in ((0.30, 0.10), (0.70, 0.10), (0.30, 0.90), (0.70, 0.90)):
        stud(top, f, g, "metal_bare", "thigh_l")
    slab(top, 0.30, 0.74, 0.022, 0.005, 0.0016, "armor_accent", "thigh_l", mode="L", kind="fine", sink=0.001)
    plate(TH, [(0.12, 70, 112), (0.15, 46, 130), (0.255, 36, 136), (0.28, 42, 132)], "armor_secondary", "thigh_l", h=0.010, base=0.004, facets=3,
          hide=0.012)
    # On the outside strip: a plain dark panel on the left thigh, the pistol's holster plate on the right.
    p, n, ax, ay = slab(top, 0.70, 0.44, 0.050, 0.018, 0.005, "armor_secondary", "thigh_l", mode="L", taper=(0.9, 0.8))
    box(p + n * 0.0004, ax, ay, n, 0.030, 0.004, 0.0010, "metal_dark", "thigh_l", "fine", "L")
    p, n, ax, ay = slab(top, 0.70, 0.44, 0.062, 0.022, 0.007, "metal_dark", "thigh_l", mode="R", taper=(0.92, 0.84))
    for k in (-1, 1):
        box(p + ax * 0.040 * k + n * 0.002, ax, ay, n, 0.008, 0.024, 0.003, "metal_bare", "thigh_l", "hard", "R")
    box(p + n * 0.0004, ax, ay, n, 0.012, 0.013, 0.0010, "armor_accent", "thigh_l", "fine", "R")
    mirror = np.array((-1.0, 1.0, 1.0))
    rig.holster = ((p + n * 0.006) * mirror, ax * mirror, n * mirror)
    for t in (0.42, 0.62):            # two straps round the right thigh hold it
        band(TH, t, [(-0.010, 0.002), (-0.010, 0.0065), (0.010, 0.0065), (0.010, 0.002)], "webbing", None, v0=142, v1=360 - 52, n=14, kind="hard", mode="R")
    plate(TH, [(0.36, 176, 244), (0.40, 166, 254), (0.68, 168, 252), (0.72, 178, 242)], "armor_secondary", "thigh_l", h=0.006, base=0.003,
          facets=3, grooves_g=[(0.5, 0.005, 0.0012)])
    # Knee bellows behind the plates.
    for t in (0.90, 0.95, 1.0):
        band(TH, t, [(-0.008, 0.0), (0.0, 0.006), (0.008, 0.0), (0.0, -0.004)], "rubber", None, n=16, kind="soft")
    band(CF, 0.05, [(-0.008, 0.0), (0.0, 0.006), (0.008, 0.0), (0.0, -0.004)], "rubber", None, n=16, kind="soft")

    # Poleyn: the knee cap, following the shin.
    def knee(u, v, r):
        bulge = 0.010 * np.clip(1.0 - np.abs(u + 0.01) / 0.16, 0.0, 1.0)
        return r + 0.004 + bulge

    KN = CF.shaped(knee)
    rows = [(-0.17, -30, 30), (-0.12, -58, 58), (0.04, -72, 72), (0.11, -56, 56), (0.15, -26, 26)]
    top = plate(KN, rows, "armor_primary", "calf_l", h=0.011, base=0.0, sink=0.006, under=True, hide=0, facets=4,
                grooves_g=[(0.42, 0.005, 0.0012)])
    stud(top, 0.10, 0.58, "metal_bare", "calf_l")
    stud(top, 0.90, 0.58, "metal_bare", "calf_l")

    # Greave: shin and sides in flat strips; a darker plate over the calf muscle behind.
    rows = [(0.13, -26, 26), (0.18, -74, 74), (0.30, -98, 98), (0.80, -100, 100), (0.88, -84, 84), (0.905, -40, 40)]
    top = plate(CF, rows, "armor_primary", "calf_l", h=0.010, base=0.004, facets=5, grooves_g=[(0.20, 0.006, 0.0015), (0.86, 0.006, 0.0015)])
    for g in (0.30, 0.78):
        for f in (0.07, 0.93):
            stud(top, f, g, "metal_bare", "calf_l")
    slab(top, 0.5, 0.56, 0.060, 0.007, 0.003, "armor_secondary", "calf_l", taper=(0.92, 0.7))
    for k in range(2):
        slab(top, 0.70, 0.30 + 0.05 * k, 0.005, 0.016, 0.0016, "armor_accent", "calf_l", mode="R", kind="fine", sink=0.001)
    plate(CF, [(0.20, 128, 232), (0.26, 108, 252), (0.66, 106, 254), (0.76, 124, 236)], "armor_secondary", "calf_l", h=0.007, base=0.004,
          facets=4, grooves_g=[(0.5, 0.005, 0.0012)])


def build_boot(rig):
    """The mannequin's own shoe, swollen, is the boot's upper (see prepare_body). Here: sole, toe
    cap, heel cup, ankle ring and a strap."""
    body = rig.body
    tree = body.tree(("foot", "ball"), side=1)
    # The sole's outline, from the shoe's own widest points.
    inner, outer = [], []
    ys = np.linspace(-0.205, 0.058, 16)
    for y in ys:
        lo = min((tree.ray_cast(Vector((0.0, y, z)), Vector((1.0, 0.0, 0.0)), 0.5)[0] or Vector((0.16, 0, 0))).x for z in (0.012, 0.025, 0.04))
        hi = max((tree.ray_cast(Vector((0.5, y, z)), Vector((-1.0, 0.0, 0.0)), 0.5)[0] or Vector((0.16, 0, 0))).x for z in (0.012, 0.025, 0.04))
        inner.append(lo)
        outer.append(hi)
    inner, outer = gauss(np.array(inner), 1.0, 0, False), gauss(np.array(outer), 1.0, 0, False)

    def outline(grow, z):
        mid = 0.5 * (inner + outer)
        half = 0.5 * (outer - inner) + grow
        ring = [(mid[k] + half[k], ys[k], z) for k in range(len(ys))]
        ring += [(mid[-1] + half[-1] * 0.55, ys[-1] + 0.012 + grow, z), (mid[-1] - half[-1] * 0.55, ys[-1] + 0.012 + grow, z)]
        ring += [(mid[k] - half[k], ys[k], z) for k in range(len(ys) - 1, -1, -1)]
        ring += [(mid[0] - half[0] * 0.5, ys[0] - 0.012 - grow, z), (mid[0] + half[0] * 0.5, ys[0] - 0.012 - grow, z)]
        return np.array(ring)

    loft([outline(0.006, 0.0), outline(0.009, 0.004), outline(0.009, 0.016)], "rubber", None, "hard", mode="LR")
    loft([outline(0.006, 0.016), outline(0.006, 0.027), outline(0.003, 0.030)], "metal_dark", None, "hard", mode="LR")
    # Toe cap and heel cup.
    heel, toe = np.array((0.150, 0.062, 0.045)), np.array((0.160, -0.214, 0.030))
    FT = Limb(heel, toe, Z, tree, lo=-0.1, hi=1.1, nt=40, na=48, rmax=0.12, smooth=(1.0, 1.2), recenter=0)
    rig.foot = FT
    rows = [(0.735, -62, 62), (0.775, -100, 100), (0.93, -106, 106), (0.992, -108, 108)]
    plate(FT, rows, "armor_primary", "ball_l", h=0.007, base=0.006, sink=0.008, hide=0, step=0.009, grooves_g=[(0.3, 0.004, 0.001)])
    CF = rig.calf
    rows = [(0.93, 150, 210), (0.97, 112, 248), (1.10, 108, 252), (1.135, 116, 244)]
    plate(CF, rows, "armor_primary", "foot_l", h=0.007, base=0.007, sink=0.008, hide=0, step=0.016, grooves_g=[(0.45, 0.004, 0.001)])
    # Ankle ring where the greave meets the boot, and a strap over the instep.
    band(CF, 0.915, [(-0.010, 0.004), (-0.010, 0.013), (0.008, 0.015), (0.012, 0.010), (0.012, 0.004)], "metal_dark", None, n=20, kind="hard")
    band(FT, 0.50, [(-0.011, 0.004), (-0.011, 0.0085), (0.011, 0.0085), (0.011, 0.004)], "webbing", None, v0=-118, v1=118, n=12, kind="hard")
    slab(FT, 0.50, 62.0, 0.013, 0.010, 0.004, "metal_bare", "foot_l", lift=0.008)


HELMET = [  # height, front y, back y, half width, squareness
    (1.552, -0.112, 0.080, 0.096, 3.0),
    (1.568, -0.148, 0.091, 0.108, 3.0),
    (1.596, -0.172, 0.101, 0.116, 2.9),
    (1.630, -0.182, 0.109, 0.120, 2.8),
    (1.664, -0.178, 0.114, 0.123, 2.7),
    (1.700, -0.171, 0.117, 0.124, 2.6),
    (1.736, -0.161, 0.115, 0.122, 2.5),
    (1.768, -0.145, 0.107, 0.116, 2.4),
    (1.794, -0.121, 0.094, 0.106, 2.4),
    (1.814, -0.090, 0.075, 0.088, 2.3),
    (1.827, -0.050, 0.044, 0.058, 2.2),
    (1.832, -0.008, -0.008, 0.0005, 2.0),
]
HELMET_CY = -0.008
HELMET_FACETS = (-16, 16, 56, 104, 150, 210, 256, 304)


def build_helmet(rig):
    # Flat-sided below the eyes, rounding into a dome above them.
    H = Shell(HELMET, HELMET_CY, HELMET_FACETS, lambda u: 0.28 + 0.52 * smoothstep(4.5, 9.0, u))
    rig.helmet = H
    bone = "head"
    apex = len(HELMET) - 1
    # The dark inner shell: the whole helmet, closed, with a floor round the neck.
    vs = np.array(sorted(set(np.linspace(0.0, 360.0, 37)[:-1]) | {a % 360.0 for a in HELMET_FACETS}))
    count = len(vs)
    us = np.concatenate((np.linspace(0.0, 9.0, 19), np.linspace(9.0, apex, 6)[1:]))
    rings = [H.point(np.full(vs.shape, u), vs) for u in us[:-1]]
    floor = np.array(rings[0])
    floor[:, 0] *= 0.78
    floor[:, 1] = 0.01 + (floor[:, 1] - 0.01) * 0.78
    points = np.concatenate([floor] + rings + [H.point(np.asarray(float(apex)), np.asarray(0.0))[None, :]])
    faces = []
    for k in range(len(rings)):
        for j in range(count):
            a, b = k * count + j, k * count + (j + 1) % count
            faces.append((a, b, b + count, a + count))
    last = len(rings) * count
    faces += [(last + j, last + (j + 1) % count, len(points) - 1) for j in range(count)]
    faces.append(tuple(reversed(range(count))))
    solid(points, faces, "armor_secondary", bone, "round")

    # Visor: a wide band, deepest in the middle, sunk between the plates round it.
    visor = [(-72, 4.80, 5.72), (-56, 4.46, 5.92), (-16, 4.32, 6.00), (16, 4.32, 6.00), (56, 4.46, 5.92), (72, 4.80, 5.72)]
    plate(H, visor, "visor", bone, h=0.002, base=0.001, sink=0.004, swap=True, mode="C", hide=0, kind="raw", step=0.012, rim=0)

    # Brow and crown: one plate from above the visor over the top to the back of the head, with a
    # thick lip overhanging the visor.
    crown = [(6.08, -74, 74), (6.5, -88, 88), (7.6, -104, 104), (9.0, -114, 114), (10.3, -122, 122)]
    top = plate(H, crown, "armor_primary", bone, h=0.008, base=0.001, sink=0.004, mode="C", hide=0, step=0.015,
                height=lambda f, g: 0.006 * np.clip(1.0 - g / 0.10, 0.0, 1.0), marks_g=[0.10],
                grooves_f=[(0.5 - 0.10, 0.004, 0.001), (0.5 + 0.10, 0.004, 0.001)])
    p, n, ax, ay = slab(top, 0.5, 0.05, 0.007, 0.017, 0.004, "armor_secondary", bone, mode="C", taper=(0.8, 0.8))      # brow sensor
    box(p + n * 0.0003, ax, ay, n, 0.0022, 0.009, 0.0008, "light_blue", bone, "raw")
    # A stripe of colour over the crown, off to the wearer's right.
    plate(H, [(6.25, -52, -31), (7.6, -62, -37), (9.0, -74, -44), (10.1, -88, -52)], "armor_accent", bone, h=0.0018, base=0.009, sink=0.003,
          mode="C", hide=0, step=0.02, rim=0, kind="fine")
    rear = [(1.2, 128, 232), (2.0, 118, 242), (6.2, 112, 248), (9.0, 122, 238), (10.3, 132, 228)]
    top = plate(H, rear, "armor_primary", bone, h=0.008, base=0.001, sink=0.004, mode="C", hide=0, step=0.016,
                inset=(0.012, 0.0016, None))
    slab(top, 0.5, 0.17, 0.004, 0.016, 0.0015, "light_blue", bone, mode="C", kind="raw", sink=0.001)
    for k in range(3):
        slab(top, 0.5, 0.30 + 0.055 * k, 0.004, 0.030, 0.0025, "metal_dark", bone, mode="C", kind="fine")
    slab(top, 0.5, 0.70, 0.022, 0.020, 0.005, "armor_secondary", bone, mode="C", taper=(0.82, 0.8))
    # Cheek and jaw guards either side of the breather.
    cheek = [(0.5, 34, 72), (1.2, 27, 104), (3.2, 30, 108), (4.0, 36, 108), (4.62, 60, 108), (5.9, 78, 106), (6.4, 90, 104)]
    top = plate(H, cheek, "armor_primary", bone, h=0.009, base=0.001, sink=0.004, mode="LR", hide=0, step=0.014,
                grooves_g=[(0.40, 0.005, 0.0012)])
    slab(top, 0.30, 0.52, 0.004, 0.012, 0.0015, "light_blue", bone, kind="raw", sink=0.001)
    for k in range(3):
        slab(top, 0.60 + 0.085 * k, 0.24, 0.016, 0.0035, 0.002, "metal_dark", bone, kind="fine")
    stud(top, 0.90, 0.36, "metal_bare", bone, radius=0.0026)
    stud(top, 0.90, 0.10, "metal_bare", bone, radius=0.0026)
    # Breather: the muzzle block with its slats and two filter caps.
    muzzle = [(0.3, -19, 19), (1.0, -24, 24), (3.1, -26, 26), (3.95, -30, 30), (4.18, -27, 27)]
    top = plate(H, muzzle, "armor_secondary", bone, h=0.014, base=0.001, sink=0.004, mode="C", hide=0, step=0.014, marks_f=[0.5],
                height=lambda f, g: 0.007 * (1.0 - np.abs(2.0 * f - 1.0)))
    for k in range(4):
        for f in (0.30, 0.70):
            slab(top, f, 0.30 + 0.10 * k, 0.0035, 0.011, 0.002, "metal_dark", bone, mode="C", kind="fine")
    slab(top, 0.5, 0.80, 0.010, 0.012, 0.003, "metal_dark", bone, mode="C", kind="hard", taper=(0.8, 0.8))
    for sign in (-1, 1):
        p, n, tu, tv = H.frame(1.9, 33.0 * sign, 0.006)
        aim = unit(n + np.array((0.5 * sign, -0.5, -0.25)))
        cyl(p - aim * 0.008, p + aim * 0.030, 0.021, "metal_dark", bone, n=14, kind="hard",
            profile=[(0.0, 0.023), (0.5, 0.023), (0.56, 0.020), (0.9, 0.020), (1.0, 0.016)], cap_slots=(None, "rubber"))
    # Ear hubs with a short aerial on the left.
    for sign in (-1, 1):
        p, n, tu, tv = H.frame(4.7, 88.0 * sign, 0.006)
        cyl(p - n * 0.006, p + n * 0.012, 0.030, "armor_secondary", bone, n=16, kind="hard",
            profile=[(0.0, 0.034), (0.55, 0.034), (0.7, 0.028), (1.0, 0.026)])
        cyl(p + n * 0.010, p + n * 0.016, 0.014, "metal_bare", bone, n=10, kind="fine")
    p, n, tu, tv = H.frame(4.7, 88.0, 0.006)
    box(p + n * 0.006 + Y * 0.034 + Z * 0.012, X, Y, Z, 0.007, 0.010, 0.016, "armor_secondary", bone, "hard", taper=(0.8, 0.8))
    box(p + n * 0.006 + Y * 0.034 + Z * 0.066, X, Y, Z, 0.003, 0.005, 0.042, "metal_dark", bone, "fine", taper=(0.6, 0.6))
    # Crest along the top.
    crest = [(6.3, -7, 7), (7.0, -9, 9), (9.6, -11, 11), (10.3, -9, 9)]
    plate(H, crest, "armor_secondary", bone, h=0.006, base=0.008, sink=0.004, mode="C", hide=0, step=0.02, rim=0)
    # Neck ring: the rim the helmet locks to the suit with.
    ring = [(0.0, -0.002), (0.0, 0.010), (0.9, 0.012), (1.15, 0.006), (1.15, -0.002)]
    sweep = np.stack([H.point(np.full(vs.shape, u), vs, lift) for u, lift in ring], axis=1)
    m = len(ring)
    faces = [(k * m + j, k * m + (j + 1) % m, ((k + 1) % count) * m + (j + 1) % m, ((k + 1) % count) * m + j) for k in range(count) for j in range(m)]
    solid(sweep.reshape(-1, 3), faces, "metal_dark", bone, "hard")


def build_pack(rig):
    """The life-support pack on the back, with the rifle's mag-lock plate on its outer face."""
    bone = "spine_04"

    def ring(y, grow):
        half_top, half_low = 0.130 + grow, 0.104 + grow
        z0, z1 = 1.195 - grow, 1.490 + grow
        cut = 0.034
        return np.array([(half_low - cut, y, z0), (half_low, y, z0 + cut), (half_top, y, z1 - cut * 1.4), (half_top - cut, y, z1),
                         (-(half_top - cut), y, z1), (-half_top, y, z1 - cut * 1.4), (-half_low, y, z0 + cut), (-(half_low - cut), y, z0)])

    loft([ring(0.105, -0.004), ring(0.206, 0.0), ring(0.230, -0.020)], "armor_primary", bone, "plate")
    # A raised spine down the middle carries the mag-lock plate, canted like a slung rifle.
    box(np.array((0.0, 0.233, 1.345)), X, Z, Y, 0.052, 0.132, 0.006, "armor_secondary", bone, "plate", taper=(0.9, 0.96))
    lean = math.radians(18.0)
    ax, az = np.array((math.sin(lean), 0.0, math.cos(lean))), Y
    ay = np.cross(az, ax)
    centre = np.array((0.0, 0.239, 1.362))
    rig.back_mount = (centre + Y * 0.012, ax)
    box(centre + Y * 0.003, ax, ay, az, 0.095, 0.032, 0.005, "metal_dark", bone, "hard", taper=(0.94, 0.86))
    for k in (-1, 1):
        box(centre + ax * 0.060 * k + Y * 0.010, ax, ay, az, 0.011, 0.036, 0.004, "metal_bare", bone, "hard", taper=(0.8, 0.9))
        box(centre + ax * 0.028 * k + Y * 0.0085, ax, ay, az, 0.004, 0.024, 0.0012, "armor_accent", bone, "fine")
    for sign in (-1, 1):
        # Side panels on the back face, a light on each upper corner.
        box(np.array((0.086 * sign, 0.2295, 1.392)), X, Z, Y, 0.022, 0.052, 0.0022, "armor_primary", bone, "hard", taper=(0.9, 0.94))
        box(np.array((0.080 * sign, 0.2295, 1.286)), X, Z, Y, 0.018, 0.036, 0.0022, "armor_secondary", bone, "hard", taper=(0.9, 0.94))
        box(np.array((0.086 * sign, 0.2320, 1.428)), X, Z, Y, 0.012, 0.004, 0.0010, "light_blue", bone, "raw")
        for z in (1.350, 1.434):
            cyl(np.array((0.103 * sign, 0.2290, z)), np.array((0.103 * sign, 0.2335, z)), 0.003, "metal_bare", bone, n=6)
        # Tanks down either side.
        a, b = np.array((0.136 * sign, 0.168, 1.222)), np.array((0.152 * sign, 0.168, 1.440))
        cyl(a, b, 0.034, "armor_secondary", bone, n=14, kind="hard", profile=[(0.0, 0.020), (0.05, 0.034), (0.86, 0.034), (0.94, 0.025), (1.0, 0.013)])
        cyl(lerp(a, b, 0.28), lerp(a, b, 0.34), 0.0355, "metal_bare", bone, n=14, kind="fine")
        cyl(lerp(a, b, 0.70), lerp(a, b, 0.76), 0.0355, "metal_bare", bone, n=14, kind="fine")
        cyl(lerp(a, b, 0.44), lerp(a, b, 0.60), 0.0350, "armor_accent", bone, n=14, kind="fine")
        # Hose from the tank top over to the gorget.
        pipe([b + Z * -0.004, b + Z * 0.034 + X * -0.012 * sign, np.array((0.090 * sign, 0.150, 1.500)), np.array((0.060 * sign, 0.128, 1.502))],
             0.009, "rubber", bone, n=8)
        cyl(np.array((0.062 * sign, 0.132, 1.502)), np.array((0.054 * sign, 0.118, 1.502)), 0.012, "metal_bare", bone, n=10, kind="fine")
        # Thruster ports below.
        cyl(np.array((0.068 * sign, 0.176, 1.202)), np.array((0.072 * sign, 0.186, 1.172)), 0.018, "metal_dark", bone, n=12, kind="hard",
            profile=[(0.0, 0.016), (0.6, 0.018), (1.0, 0.023)])
    # Vent slats low on the spine, a filter housing on top with its intake.
    for k in range(5):
        box(np.array((0.0, 0.2395, 1.232 + 0.010 * k)), X, Z, Y, 0.036, 0.003, 0.002, "metal_dark", bone, "fine")
    box(np.array((0.0, 0.172, 1.500)), X, Y, Z, 0.078, 0.042, 0.016, "armor_secondary", bone, "plate", taper=(0.84, 0.74))
    for k in range(4):
        box(np.array((0.0, 0.150 + 0.014 * k, 1.5165)), X, Y, Z, 0.046, 0.0035, 0.0018, "metal_dark", bone, "fine")
    for sign in (-1, 1):
        cyl(np.array((0.064 * sign, 0.172, 1.508)), np.array((0.064 * sign, 0.172, 1.522)), 0.010, "metal_bare", bone, n=10, kind="fine")


def build_all(body):
    rig = build_surfaces(body)
    build_torso(rig)
    build_liner(rig)
    build_neck(rig)
    build_arm(rig)
    build_hand(rig)
    build_leg(rig)
    build_boot(rig)
    build_helmet(rig)
    build_pack(rig)
    return rig


# ----------------------------------------------------------------------------------------------
# The body under the armour: the mannequin's skin without its head, thinned out, feet made boots.
# ----------------------------------------------------------------------------------------------

HAND_BONES = ("hand", "index", "middle", "ring", "pinky", "thumb")


def hidden_vertices(body):
    """Which of the body's vertices lie well inside the outline of an armour plate, close under it."""
    hidden = np.zeros(len(body.co), dtype=bool)
    for S, rows, margin, mode in HIDES:
        for flip in {"C": (False,), "L": (False,), "R": (True,), "LR": (False, True)}[mode]:
            points = body.co * np.array((-1.0, 1.0, 1.0)) if flip else body.co
            u, v = S.inverse(points)
            period = S.wraps[1]
            if period:
                middle = 0.5 * (rows[:, 1].mean() + rows[:, 2].mean())
                v = middle + (v - middle + 0.5 * period) % period - 0.5 * period
            period = S.wraps[0]
            if period:
                middle = 0.5 * (rows[0, 0] + rows[-1, 0])
                u = middle + (u - middle + 0.5 * period) % period - 0.5 * period
            inside = (u > rows[0, 0]) & (u < rows[-1, 0])
            if not inside.any():
                continue
            ui, vi = u[inside], v[inside]
            lo, hi = np.interp(ui, rows[:, 0], rows[:, 1]), np.interp(ui, rows[:, 0], rows[:, 2])
            on = S.base(ui, np.clip(vi, lo, hi))
            mu = margin / np.maximum(S.metres_u(ui, np.clip(vi, lo, hi)), 1e-6)
            mv = margin / np.maximum(S.metres_v(ui, np.clip(vi, lo, hi)), 1e-6)
            ok = (vi > lo + mv) & (vi < hi - mv) & (ui > rows[0, 0] + mu) & (ui < rows[-1, 0] - mu)
            ok &= np.linalg.norm(points[inside] - on, axis=1) < 0.035
            index = np.nonzero(inside)[0][ok]
            hidden[index] = True
    return hidden


def prepare_body(body, target_triangles, hand_ratio):
    """Makes the undersuit objects from the mannequin's arrays."""
    scene = bpy.context.scene
    head = np.array([name == "head" for name in body.dom])
    foot_weight = sum(body.w[:, body.names.index(name)] for name in body.names if name.startswith(("foot", "ball")))
    hand = np.array([name.startswith(HAND_BONES) for name in body.dom])
    hidden = hidden_vertices(body)
    co = body.co.copy()
    # Boots: the shoes swell by a few millimetres, but never through the ground.
    co += body.normal * (0.006 * smoothstep(0.3, 0.9, foot_weight))[:, None]
    co[:, 2] = np.where(foot_weight > 0.5, np.maximum(co[:, 2], 0.0), co[:, 2])
    keep = ~(head[body.tris].all(axis=1) | hidden[body.tris].all(axis=1))
    is_hand = hand[body.tris].all(axis=1)
    boot = (foot_weight[body.tris] > 0.5).all(axis=1)
    objects = []
    for name, chosen, ratio in (("body", keep & ~is_hand, None), ("hands", keep & is_hand, hand_ratio)):
        tris = body.tris[chosen]
        used = np.unique(tris)
        remap = -np.ones(len(co), dtype=np.int64)
        remap[used] = np.arange(len(used))
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata([tuple(p) for p in co[used]], [], [tuple(int(i) for i in t) for t in remap[tris]])
        mesh.update()
        for slot in SLOT_NAMES:
            mesh.materials.append(bpy.data.materials[slot])
        slot = np.where(boot[chosen], SLOT_NAMES.index("armor_secondary"), SLOT_NAMES.index("rubber" if name == "hands" else "undersuit"))
        mesh.polygons.foreach_set("material_index", slot.astype(np.int32))
        obj = bpy.data.objects.new(name, mesh)
        scene.collection.objects.link(obj)
        groups = [obj.vertex_groups.new(name=n) for n in body.names]
        weights = body.w[used]
        for g, group in enumerate(groups):
            rows = np.nonzero(weights[:, g] > 0.0)[0]
            for row in rows:
                group.add([int(row)], float(weights[row, g]), "REPLACE")
        if ratio is None:
            ratio = min(1.0, target_triangles / max(len(tris), 1))
        if ratio < 0.999:
            apply_modifier(obj, "DECIMATE", ratio=ratio, use_collapse_triangulate=True)
        obj.data.shade_smooth()
        obj.data.set_sharp_from_angle(angle=math.radians(62.0))
        objects.append(obj)
    return objects, int(hidden.sum())


# ----------------------------------------------------------------------------------------------
# Finishing: buckets to one mesh, skin weights, UVs, wear colours.
# ----------------------------------------------------------------------------------------------

def preview_material(name):
    """A material for Blender's own previews that stands in for the game's: the slot's colour, with
    paint chipped to bare metal where Wear is red and grime where it is green."""
    colour, metallic, roughness, glow, paint = SLOTS[name]
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    material.use_backface_culling = True
    tree = material.node_tree
    shader = next(node for node in tree.nodes if node.type == "BSDF_PRINCIPLED")
    shader.inputs["Base Color"].default_value = (*colour, 1.0)
    shader.inputs["Metallic"].default_value = metallic
    shader.inputs["Roughness"].default_value = roughness
    if glow is not None:
        peak = max(glow)
        shader.inputs["Emission Color"].default_value = (glow[0] / peak, glow[1] / peak, glow[2] / peak, 1.0)
        shader.inputs["Emission Strength"].default_value = 3.0
        return material
    wear = tree.nodes.new("ShaderNodeAttribute")
    wear.attribute_name = "Wear"
    split = tree.nodes.new("ShaderNodeSeparateColor")
    tree.links.new(wear.outputs["Color"], split.inputs["Color"])
    noise = tree.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 160.0
    chip = tree.nodes.new("ShaderNodeMath")
    chip.operation = "MULTIPLY_ADD"                      # red * (0.5 + 0.8 * noise) - 0.55, then sharpened: as in the game
    tree.links.new(split.outputs["Red"], chip.inputs[0])
    lift = tree.nodes.new("ShaderNodeMath")
    lift.operation = "MULTIPLY_ADD"
    lift.inputs[1].default_value = 0.8
    lift.inputs[2].default_value = 0.5
    tree.links.new(noise.outputs["Fac"] if "Fac" in noise.outputs else noise.outputs[0], lift.inputs[0])
    tree.links.new(lift.outputs[0], chip.inputs[1])
    chip.inputs[2].default_value = -0.55
    sharp = tree.nodes.new("ShaderNodeMath")
    sharp.operation = "MULTIPLY"
    sharp.use_clamp = True
    sharp.inputs[1].default_value = 5.0 * paint
    tree.links.new(chip.outputs[0], sharp.inputs[0])
    grime = tree.nodes.new("ShaderNodeMix")
    grime.data_type = "RGBA"
    grime.inputs["A"].default_value = (*colour, 1.0)
    grime.inputs["B"].default_value = (colour[0] * 0.4 + 0.01, colour[1] * 0.4 + 0.009, colour[2] * 0.4 + 0.007, 1.0)
    dirt = tree.nodes.new("ShaderNodeMath")
    dirt.operation = "MULTIPLY"
    dirt.inputs[1].default_value = 0.55
    tree.links.new(split.outputs["Green"], dirt.inputs[0])
    tree.links.new(dirt.outputs[0], grime.inputs["Factor"])
    chipped = tree.nodes.new("ShaderNodeMix")
    chipped.data_type = "RGBA"
    chipped.inputs["B"].default_value = (0.50, 0.51, 0.53, 1.0)
    tree.links.new(grime.outputs["Result"], chipped.inputs["A"])
    tree.links.new(sharp.outputs[0], chipped.inputs["Factor"])
    tree.links.new(chipped.outputs["Result"], shader.inputs["Base Color"])
    metal = tree.nodes.new("ShaderNodeMath")
    metal.operation = "MAXIMUM"
    metal.inputs[1].default_value = metallic
    tree.links.new(sharp.outputs[0], metal.inputs[0])
    tree.links.new(metal.outputs[0], shader.inputs["Metallic"])
    return material


def apply_modifier(obj, kind, **settings):
    modifier = obj.modifiers.new(kind, kind)
    for key, value in settings.items():
        setattr(modifier, key, value)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier=modifier.name)


def add_wear_loops(mesh, width=0.003):
    """Gives every sizeable flat face that has no vertex of its own away from its edges (a box's
    side, a cap) an inner ring of vertices a few millimetres in. Without it the Wear colours, which
    live on vertices, could not tell such a face's worn rim from its clean middle."""
    bm = bmesh.new()
    bm.from_mesh(mesh)
    on_edge = set()
    for edge in bm.edges:
        if len(edge.link_faces) != 2 or edge.calc_face_angle(0.0) > math.radians(28.0):
            on_edge.update(v.index for v in edge.verts)
    big = [face for face in bm.faces if face.calc_area() > 0.00025 and face.calc_area() / max(face.calc_perimeter(), 1e-6) > 0.004
           and all(v.index in on_edge for v in face.verts)]
    bmesh.ops.inset_individual(bm, faces=big, thickness=width, depth=0.0, use_even_offset=True)
    bm.to_mesh(mesh)
    bm.free()


def finish_buckets():
    """Turns every bucket into a mesh object: bevel, shade, weighted normals."""
    objects = []
    for kind, bucket in sorted(BUCKETS.items()):
        width, segments, angle, sharp = KINDS[kind]
        mesh = bpy.data.meshes.new(kind)
        points = np.concatenate(bucket["points"])
        mesh.from_pydata([tuple(p) for p in points], [], bucket["faces"])
        mesh.update()
        for name in SLOT_NAMES:
            mesh.materials.append(bpy.data.materials[name])
        mesh.polygons.foreach_set("material_index", np.array(bucket["slots"], dtype=np.int32))
        obj = bpy.data.objects.new(kind, mesh)
        bpy.context.scene.collection.objects.link(obj)
        bones = np.array(bucket["bones"])
        for index in np.unique(bones):
            group = obj.vertex_groups.new(name="__skin" if index < 0 else BONES[index])
            group.add([int(i) for i in np.nonzero(bones == index)[0]], 1.0, "REPLACE")
        if width > 0.0:
            apply_modifier(obj, "BEVEL", width=width, segments=segments, limit_method="ANGLE", angle_limit=math.radians(angle),
                           use_clamp_overlap=True, harden_normals=False)
        if kind in ("plate", "hard"):
            add_wear_loops(obj.data)
        obj.data.shade_smooth()
        obj.data.set_sharp_from_angle(angle=math.radians(sharp))
        apply_modifier(obj, "WEIGHTED_NORMAL", keep_sharp=True, weight=60, mode="FACE_AREA")
        group = obj.vertex_groups.new(name="__wear")
        group.add(list(range(len(obj.data.vertices))), WEAR[kind], "REPLACE")
        print(f"BUCKET {kind}: {sum(len(p.vertices) - 2 for p in obj.data.polygons)} triangles")
        objects.append(obj)
    BUCKETS.clear()
    return objects


def join(objects, name):
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    bpy.ops.object.join()
    joined = bpy.context.view_layer.objects.active
    joined.name = name
    joined.data.name = name
    return joined


def skin(obj, body, bone_names):
    """Final skin weights: hard parts on their one bone, soft parts from the skin beneath them,
    the body its own; at most four bones a vertex, adding up to one."""
    mesh = obj.data
    names = [g.name for g in obj.vertex_groups]
    weights = np.zeros((len(mesh.vertices), len(names)))
    for v in mesh.vertices:
        for e in v.groups:
            weights[v.index, e.group] = e.weight
    wear_scale = weights[:, names.index("__wear")].copy()
    weights[:, names.index("__wear")] = 0.0
    if "__skin" in names:
        soft = names.index("__skin")
        rows = np.nonzero(weights[:, soft] > 0.5)[0]
        points = np.array([mesh.vertices[int(i)].co[:] for i in rows])
        taken = body.weights_at(points)
        weights[rows] = 0.0
        for g, name in enumerate(body.names):
            if name not in names:
                names.append(name)
                weights = np.concatenate((weights, np.zeros((len(weights), 1))), axis=1)
            weights[rows, names.index(name)] = taken[:, g]
        weights[:, soft] = 0.0
    order = np.argsort(-weights, axis=1)[:, :4]
    kept = np.take_along_axis(weights, order, axis=1)
    kept[kept < 0.004] = 0.0
    kept /= np.maximum(kept.sum(axis=1, keepdims=True), 1e-9)
    weights[:] = 0.0
    np.put_along_axis(weights, order, kept, axis=1)
    for group in list(obj.vertex_groups):
        obj.vertex_groups.remove(group)
    used = []
    for g, name in enumerate(names):
        rows = np.nonzero(weights[:, g] > 0.0)[0]
        if len(rows) == 0 or name in ("__skin", "__wear"):
            continue
        if name not in bone_names:
            raise RuntimeError(f"'{name}' is not a bone of the skeleton")
        used.append(name)
        group = obj.vertex_groups.new(name=name)
        whole = rows[weights[rows, g] > 0.9999]
        group.add([int(i) for i in whole], 1.0, "REPLACE")
        for row in rows[weights[rows, g] <= 0.9999]:
            group.add([int(row)], float(weights[row, g]), "REPLACE")
    return used, int((np.count_nonzero(weights, axis=1) == 0).sum()), wear_scale


def box_project_uvs(mesh):
    """A UV map by box projection: every face is flattened along whichever axis it faces most,
    at 1 UV unit = 1 metre."""
    loops = len(mesh.loops)
    corner_vert = np.empty(loops, dtype=np.int32)
    mesh.loops.foreach_get("vertex_index", corner_vert)
    positions = np.empty(len(mesh.vertices) * 3, dtype=np.float32)
    mesh.vertices.foreach_get("co", positions)
    positions = positions.reshape(-1, 3)[corner_vert]
    normals = np.empty(len(mesh.polygons) * 3, dtype=np.float32)
    mesh.polygons.foreach_get("normal", normals)
    normals = normals.reshape(-1, 3)
    totals = np.empty(len(mesh.polygons), dtype=np.int32)
    mesh.polygons.foreach_get("loop_total", totals)
    normals = np.repeat(normals, totals, axis=0)
    axis = np.argmax(np.abs(normals), axis=1)
    sign = np.sign(normals[np.arange(loops), axis])
    sign[sign == 0.0] = 1.0
    uv = np.empty((loops, 2), dtype=np.float32)
    x, y, z = positions[:, 0], positions[:, 1], positions[:, 2]
    uv[:, 0] = np.where(axis == 0, -y * sign, np.where(axis == 1, x * sign, x * sign))
    uv[:, 1] = np.where(axis == 2, y, z)
    layer = mesh.uv_layers.new(name="UVMap") if not mesh.uv_layers else mesh.uv_layers[0]
    layer.data.foreach_set("uv", uv.reshape(-1))


def bake_wear(obj, scale, rays=True):
    """The vertex colour layer "Wear", worked out from the mesh's own shape, as on the ship but at
    a person's scale. Red (paint chips): how sharply the faces round a vertex fold outward; a vertex
    takes the sharpest convex fold among its edges plus half the sharpest at any neighbour closer
    than 4 mm (both rows of a bevel count as the one edge they are). Green (dirt): the same for
    inward folds, or how hemmed-in the vertex is (five short rays cast outward: the more of them hit
    something within 3 cm, the deeper the crevice), plus road dirt toward the soles."""
    mesh = obj.data
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bm.verts.ensure_lookup_table()
    count = len(bm.verts)
    convex, concave = np.zeros(count), np.zeros(count)
    for edge in bm.edges:
        if len(edge.link_faces) != 2:
            continue
        angle = edge.calc_face_angle_signed(0.0)
        for vert in edge.verts:
            if angle > convex[vert.index]:
                convex[vert.index] = angle
            elif -angle > concave[vert.index]:
                concave[vert.index] = -angle
    near_convex, near_concave = np.zeros(count), np.zeros(count)
    for edge in bm.edges:
        if edge.calc_length() < 0.004:
            a, b = edge.verts[0].index, edge.verts[1].index
            near_convex[a], near_convex[b] = max(near_convex[a], convex[b]), max(near_convex[b], convex[a])
            near_concave[a], near_concave[b] = max(near_concave[a], concave[b]), max(near_concave[b], concave[a])
    low, span = math.radians(24.0), math.radians(40.0)
    red = np.clip((convex + 0.5 * near_convex - low) / span, 0.0, 1.0)
    # An ordinary plate edge is only worn through here and there (the game's material breaks the
    # mask up with noise and chips where it is over about a half); corners, where three edges meet,
    # and anything near the ground are worn more.
    folds = np.zeros(count)
    for edge in bm.edges:
        if len(edge.link_faces) == 2:
            angle = max(edge.calc_face_angle_signed(0.0), 0.0)
            folds[edge.verts[0].index] += angle
            folds[edge.verts[1].index] += angle
    corner = np.clip((folds - 1.9) / 1.2, 0.0, 1.0)
    height = np.array([v.co.z for v in bm.verts])
    scuffed = np.clip((0.55 - height) / 0.45, 0.0, 1.0)
    red = np.clip(red * (0.60 + 0.28 * corner + 0.22 * scuffed), 0.0, 1.0) * scale
    green = np.clip((concave + 0.5 * near_concave - low) / span, 0.0, 1.0)
    co = np.array([v.co[:] for v in bm.verts])
    if rays:
        tree = BVHTree.FromBMesh(bm)
        hemisphere = [Vector(d).normalized() for d in ((0, 0, 1), (0.8, 0, 0.6), (-0.8, 0, 0.6), (0, 0.8, 0.6), (0, -0.8, 0.6))]
        reach = 0.03
        hemmed = np.zeros(count)
        for vert in bm.verts:
            n = vert.normal
            e1, e2 = perpendiculars(np.array(n[:]) if n.length > 1e-6 else Z)
            e1, e2 = Vector(e1), Vector(e2)
            start = vert.co + n * 0.0015
            hits = 0.0
            for d in hemisphere:
                hit = tree.ray_cast(start, e1 * d.x + e2 * d.y + n * d.z, reach)
                if hit[0] is not None:
                    hits += 1.0 - hit[3] / reach
            hemmed[vert.index] = hits / len(hemisphere)
        green = np.maximum(green, np.clip((hemmed - 0.15) * 1.7, 0.0, 0.7))
        red = red * (1.0 - np.clip((hemmed - 0.2) * 2.0, 0.0, 1.0))      # a buried edge cannot be rubbed
    bm.free()
    green = np.clip(green + 0.45 * np.clip((0.30 - co[:, 2]) / 0.30, 0.0, 1.0), 0.0, 1.0)
    colours = np.zeros((count, 4), dtype=np.float32)
    colours[:, 0], colours[:, 1], colours[:, 3] = red, green, 1.0
    for layer in list(mesh.color_attributes):
        mesh.color_attributes.remove(layer)
    layer = mesh.color_attributes.new("Wear", "FLOAT_COLOR", "POINT")
    layer.data.foreach_set("color", colours.reshape(-1))
    mesh.color_attributes.active_color = layer
    mesh.color_attributes.render_color_index = mesh.color_attributes.find("Wear")
    return {"red_mean": round(float(red.mean()), 3), "green_mean": round(float(green.mean()), 3),
            "red_over_half": round(float((red > 0.5).mean()), 3), "green_over_half": round(float((green > 0.5).mean()), 3)}


# ----------------------------------------------------------------------------------------------
# Poses and previews.
# ----------------------------------------------------------------------------------------------

def turn_bone(armature, name, axis, degrees):
    """Turns a bone, in pose, about a world axis through its own joint."""
    bpy.context.view_layer.update()
    bone = armature.pose.bones[name]
    world = armature.matrix_world
    here = world @ bone.matrix.translation
    pivot = Matrix.Translation(here) @ Matrix.Rotation(math.radians(degrees), 4, Vector(axis)) @ Matrix.Translation(-here)
    bone.matrix = world.inverted() @ pivot @ world @ bone.matrix
    bpy.context.view_layer.update()


def shift_bone(armature, name, offset):
    bpy.context.view_layer.update()
    bone = armature.pose.bones[name]
    world = armature.matrix_world
    bone.matrix = world.inverted() @ Matrix.Translation(Vector(offset)) @ world @ bone.matrix
    bpy.context.view_layer.update()


POSES = {
    # bone, world axis, degrees; applied in order, parents first.
    "rest": [],
    "idle": [("upperarm_l", (0, 1, 0), 27), ("upperarm_r", (0, 1, 0), -27), ("lowerarm_l", (1, 0, 0), -8), ("lowerarm_r", (1, 0, 0), -8)],
    "rifle": [("spine_03", (0, 0, 1), -10), ("head", (0, 0, 1), 8),
              ("upperarm_r", (0, 1, 0), -30), ("upperarm_r", (1, 0, 0), -20), ("lowerarm_r", (1, 0, 0), -75), ("lowerarm_r", (0, 0, 1), -25),
              ("upperarm_l", (0, 1, 0), 25), ("upperarm_l", (1, 0, 0), -55), ("upperarm_l", (0, 0, 1), -25), ("lowerarm_l", (1, 0, 0), -30),
              ("lowerarm_l", (0, 0, 1), -20)],
    "stride": [("thigh_l", (1, 0, 0), -38), ("calf_l", (1, 0, 0), 46), ("thigh_r", (1, 0, 0), 22), ("calf_r", (1, 0, 0), 18),
               ("foot_r", (1, 0, 0), 16), ("spine_02", (0, 0, 1), 8),
               ("upperarm_l", (0, 1, 0), 36), ("upperarm_r", (0, 1, 0), -36), ("upperarm_l", (1, 0, 0), 28), ("upperarm_r", (1, 0, 0), -32),
               ("lowerarm_l", (1, 0, 0), -30), ("lowerarm_r", (1, 0, 0), -62)],
    "crouch": [("pelvis", None, (0.0, 0.05, -0.40)), ("spine_01", (1, 0, 0), 14), ("spine_03", (1, 0, 0), 12), ("head", (1, 0, 0), -18),
               ("thigh_l", (1, 0, 0), -96), ("calf_l", (1, 0, 0), 118), ("foot_l", (1, 0, 0), -22),
               ("thigh_r", (1, 0, 0), -52), ("calf_r", (1, 0, 0), 126), ("foot_r", (1, 0, 0), -30), ("ball_r", (1, 0, 0), -44),
               ("upperarm_l", (0, 1, 0), 30), ("upperarm_l", (1, 0, 0), -50), ("lowerarm_l", (1, 0, 0), -50),
               ("upperarm_r", (0, 1, 0), -34), ("upperarm_r", (1, 0, 0), -30), ("lowerarm_r", (1, 0, 0), -80)],
    "reach": [("upperarm_l", (0, 1, 0), -70), ("upperarm_r", (1, 0, 0), -150), ("upperarm_r", (0, 1, 0), -20), ("lowerarm_r", (1, 0, 0), -20),
              ("spine_03", (1, 0, 0), -10), ("head", (1, 0, 0), -20)],
}

VIEWS = {
    # name: (pose, camera position, look-at point, lens in mm)
    "front": ("rest", (0.0, -5.2, 1.15), (0.0, 0.0, 0.93), 62),
    "back": ("rest", (0.0, 5.2, 1.25), (0.0, 0.0, 0.93), 62),
    "side": ("rest", (5.2, 0.0, 1.15), (0.0, 0.0, 0.93), 62),
    "threequarter": ("idle", (-2.6, -4.2, 1.55), (0.0, 0.0, 0.95), 62),
    "threequarter_back": ("idle", (2.9, 4.0, 1.6), (0.0, 0.0, 0.95), 62),
    "helmet": ("rest", (-0.62, -1.05, 1.74), (0.0, -0.02, 1.66), 60),
    "helmet_side": ("rest", (1.25, -0.25, 1.72), (0.0, 0.0, 1.66), 60),
    "chest": ("idle", (0.45, -1.35, 1.52), (0.0, -0.05, 1.28), 55),
    "pack": ("idle", (-0.8, 1.45, 1.62), (0.0, 0.1, 1.30), 50),
    "arm": ("rest", (1.25, -0.95, 1.55), (0.40, -0.06, 1.16), 60),
    "legs": ("rest", (0.9, -1.9, 0.75), (0.02, 0.0, 0.50), 50),
    "boots": ("rest", (0.75, -0.95, 0.42), (0.10, -0.05, 0.12), 50),
    "pose_rifle": ("rifle", (-2.3, -3.6, 1.6), (0.0, -0.1, 1.0), 62),
    "pose_rifle_fp": ("rifle", (0.0, -0.10, 1.70), (0.0, -0.75, 1.30), 16),
    "pose_down_fp": ("idle", (0.0, -0.10, 1.70), (0.0, -0.42, 0.9), 16),
    "pose_stride": ("stride", (3.4, -3.2, 1.3), (0.0, 0.0, 0.93), 62),
    "pose_crouch": ("crouch", (-2.6, -3.4, 1.1), (0.0, -0.1, 0.62), 62),
    "pose_reach": ("reach", (-1.6, -4.4, 1.5), (0.0, 0.0, 1.05), 62),
    "wear": ("rest", (-2.6, -4.2, 1.55), (0.0, 0.0, 0.95), 62),
}


def set_pose(armature, name):
    for bone in armature.pose.bones:
        bone.matrix_basis = Matrix.Identity(4)
    for bone, axis, amount in POSES[name]:
        if axis is None:
            shift_bone(armature, bone, amount)
        else:
            turn_bone(armature, bone, axis, amount)
    bpy.context.view_layer.update()


def render_previews(out_dir, armature, views):
    scene = bpy.context.scene
    world = bpy.data.worlds.new("World")
    world.use_nodes = True
    tree = world.node_tree
    background = next(node for node in tree.nodes if node.type == "BACKGROUND")
    coords = tree.nodes.new("ShaderNodeTexCoord")
    split = tree.nodes.new("ShaderNodeSeparateXYZ")
    ramp = tree.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[0].color = 0.42, (0.030, 0.032, 0.036, 1.0)
    ramp.color_ramp.elements[1].position, ramp.color_ramp.elements[1].color = 0.62, (0.42, 0.47, 0.55, 1.0)
    tree.links.new(coords.outputs["Generated"], split.inputs[0])
    remap = tree.nodes.new("ShaderNodeMath")
    remap.operation = "MULTIPLY_ADD"
    remap.inputs[1].default_value, remap.inputs[2].default_value = 0.5, 0.5
    tree.links.new(split.outputs["Z"], remap.inputs[0])
    tree.links.new(remap.outputs[0], ramp.inputs["Fac"])
    tree.links.new(ramp.outputs["Color"], background.inputs["Color"])
    background.inputs["Strength"].default_value = 0.55
    scene.world = world

    ground_mesh = bpy.data.meshes.new("preview_ground")
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=30.0)
    bm.to_mesh(ground_mesh)
    bm.free()
    ground_material = bpy.data.materials.new("preview_ground")
    ground_material.use_nodes = True
    shader = next(node for node in ground_material.node_tree.nodes if node.type == "BSDF_PRINCIPLED")
    shader.inputs["Base Color"].default_value = (0.11, 0.115, 0.12, 1.0)
    shader.inputs["Roughness"].default_value = 0.7
    ground_mesh.materials.append(ground_material)
    ground = bpy.data.objects.new("preview_ground", ground_mesh)
    scene.collection.objects.link(ground)

    lamps = []
    for location, energy, size, colour in (((-2.6, -3.2, 3.6), 420.0, 2.5, (1.0, 0.96, 0.9)), ((3.4, -1.6, 1.8), 110.0, 3.0, (0.8, 0.88, 1.0)),
                                           ((1.5, 3.6, 3.0), 380.0, 2.0, (0.9, 0.95, 1.0)), ((-3.0, 2.6, 1.2), 90.0, 2.5, (1.0, 0.9, 0.8))):
        data = bpy.data.lights.new("preview_lamp", "AREA")
        data.energy, data.size, data.color = energy, size, colour
        lamp = bpy.data.objects.new("preview_lamp", data)
        lamp.location = location
        lamp.rotation_euler = (Vector((0.0, 0.0, 1.0)) - Vector(location)).to_track_quat("-Z", "Y").to_euler()
        scene.collection.objects.link(lamp)
        lamps.append(lamp)

    camera_data = bpy.data.cameras.new("Camera")
    camera = bpy.data.objects.new("Camera", camera_data)
    scene.collection.objects.link(camera)
    scene.camera = camera
    camera_data.clip_start, camera_data.clip_end = 0.02, 100.0
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x, scene.render.resolution_y = 1280, 720
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.exposure = -0.9
    try:
        scene.eevee.taa_render_samples = 24
        scene.eevee.use_raytracing = True
        scene.eevee.use_shadows = True
    except AttributeError:
        pass
    tall = ("front", "back", "side", "threequarter", "threequarter_back", "pose_rifle", "pose_stride", "pose_crouch", "pose_reach", "wear")
    current = None
    for name, (pose, eye, target, lens) in VIEWS.items():
        if views is not None and name not in views:
            continue
        if pose != current:
            set_pose(armature, pose)
            current = pose
        scene.render.resolution_x, scene.render.resolution_y = (760, 1080) if name in tall else (1280, 720)
        camera.location = eye
        camera.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
        camera_data.lens = lens
        # From its own eyes the game draws nothing nearer than 21 cm (so the helmet is not in the way).
        camera_data.clip_start = 0.21 if name.endswith("_fp") else 0.02
        if name == "wear":
            scene.render.engine = "BLENDER_WORKBENCH"
            scene.display.shading.light = "FLAT"
            scene.display.shading.color_type = "VERTEX"
        else:
            scene.render.engine = "BLENDER_EEVEE"
        scene.render.filepath = os.path.join(out_dir, f"preview_{name}.png")
        bpy.ops.render.render(write_still=True)
    set_pose(armature, "rest")
    for obj in lamps + [ground, camera]:
        bpy.data.objects.remove(obj)


# ----------------------------------------------------------------------------------------------
# Main.
# ----------------------------------------------------------------------------------------------

def bone_local_cm(armature, bone, point, directions):
    """A world point (metres) and directions in the space of a bone as Unreal has it: centimetres,
    and Unreal's Y is Blender's -Y."""
    matrix = (armature.matrix_world @ armature.data.bones[bone].matrix_local).inverted()
    flip = np.array((1.0, -1.0, 1.0))
    local = np.array((matrix @ Vector(point))[:]) * flip
    turned = [unit(np.array((matrix.to_3x3() @ Vector(d))[:]) * flip) for d in directions]
    return [round(float(x), 2) for x in local], [[round(float(x), 4) for x in d] for d in turned]


def main():
    arguments = sys.argv[sys.argv.index("--") + 1:]
    manny_path, out_dir = arguments[0], os.path.abspath(arguments[1])
    views = None
    if "--views" in arguments:
        views = arguments[arguments.index("--views") + 1].split(",")
    os.makedirs(out_dir, exist_ok=True)
    started = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    bpy.ops.import_scene.fbx(filepath=manny_path, automatic_bone_orientation=False, ignore_leaf_bones=False)
    armature = next(obj for obj in scene.objects if obj.type == "ARMATURE")
    manny = next(obj for obj in scene.objects if obj.type == "MESH")
    body = Body(manny, armature)
    bone_names = [bone.name for bone in armature.data.bones]
    bpy.data.objects.remove(manny)
    for name in SLOT_NAMES:
        preview_material(name)

    rig = build_all(body)
    print(f"BUILT parts in {time.time() - started:.1f} s; elbow at {rig.elbow_angle:.0f} deg round the forearm")
    parts = finish_buckets()
    armour_triangles = sum(sum(len(p.vertices) - 2 for p in obj.data.polygons) for obj in parts)
    undersuit, hidden = prepare_body(body, target_triangles=20000, hand_ratio=0.45)
    armor = join(parts + undersuit, "armor")
    bpy.ops.object.material_slot_remove_unused()
    used, loose, wear_scale = skin(armor, body, bone_names)
    box_project_uvs(armor.data)
    wear = bake_wear(armor, wear_scale, rays="--no-wear" not in arguments)
    armor.data.calc_loop_triangles()
    triangles = len(armor.data.loop_triangles)
    print(f"MESH {triangles} triangles ({armour_triangles} of them armour), {len(armor.data.vertices)} vertices, {len(used)} bones, "
          f"{hidden} body vertices hidden under plates, {loose} vertices without weights, in {time.time() - started:.1f} s; wear {wear}")
    if loose:
        raise RuntimeError("some vertices have no skin weights")

    modifier = armor.modifiers.new("Armature", "ARMATURE")
    modifier.object = armature
    if views != ["none"]:
        render_previews(out_dir, armature, views)

    if "--no-export" not in arguments:
        H = rig.helmet
        vs = np.linspace(0.0, 360.0, 73)
        shell = np.concatenate([H.point(np.full(vs.shape, u), vs, 0.02) for u in np.linspace(0.0, len(HELMET) - 1.0, 40)])
        holster_point, holster_down, holster_out = rig.holster
        back_point, back_up = rig.back_mount
        holster_local, holster_axes = bone_local_cm(armature, "thigh_r", holster_point, [holster_down, holster_out])
        back_local, back_axes = bone_local_cm(armature, "spine_05", back_point, [back_up, Y])
        report = {
            "name": "armor",
            "triangles": triangles,
            "vertices": len(armor.data.vertices),
            "frame": "Blender, metres: the figure faces -Y, +X is its left, Z up, soles on Z = 0. In Unreal that is (x, -y, z) * 100.",
            "materials": {name: {"base_color": list(SLOTS[name][0]), "metallic": SLOTS[name][1], "roughness": SLOTS[name][2],
                                 "glow_nits": list(SLOTS[name][3]) if SLOTS[name][3] else None, "paint": SLOTS[name][4]}
                          for name in [slot.name for slot in armor.material_slots]},
            "bones": used,
            "height_m": round(float(max(v.co.z for v in armor.data.vertices)), 3),
            "helmet_box_m": {"min": [round(float(x), 3) for x in shell.min(axis=0)], "max": [round(float(x), 3) for x in shell.max(axis=0)]},
            "eye": [0.0, -0.105, 1.700],
            "eye_note": "midway between the wearer's eyes; they are 3.2 cm either side of it in x",
            "holster_pistol": {
                "bone": "thigh_r", "position_cm": holster_local, "muzzle_axis": holster_axes[0], "outward_axis": holster_axes[1],
                "world_point_m": [round(float(x), 4) for x in holster_point],
                "world_muzzle_axis": [round(float(x), 4) for x in holster_down], "world_outward_axis": [round(float(x), 4) for x in holster_out],
                "note": "position is the middle of the holster plate's outer face, in thigh_r's own space as Unreal sees it; lay the pistol's "
                        "slide flat against the plate with its muzzle along muzzle_axis (down the thigh) and its left side along outward_axis",
            },
            "back_rifle": {
                "bone": "spine_05", "position_cm": back_local, "muzzle_axis": back_axes[0], "outward_axis": back_axes[1],
                "world_point_m": [round(float(x), 4) for x in back_point],
                "world_muzzle_axis": [round(float(x), 4) for x in back_up], "world_outward_axis": [0.0, 1.0, 0.0],
                "note": "position is 1.2 cm behind the middle of the mag-lock plate on the pack; lay the rifle flat against it, muzzle along "
                        "muzzle_axis (up and toward the figure's left shoulder), its side along outward_axis (straight back)",
            },
            "wear_layer": {"name": "Wear", "red": "exposed edges", "green": "crevices, and dirt toward the soles", **wear},
            "uv": "box projection, 1 UV unit = 1 metre",
            "notes": [
                "armor.fbx: one skinned mesh 'armor' under an armature object named 'root' (which Unreal turns back into the root bone), "
                "centimetres, the mannequin's skeleton and rest pose untouched; import it onto the mannequin's skeleton with normals imported, "
                "as fit_suit.py's suit.fbx is.",
                "Vertex colours: one layer, 'Wear', written as display (sRGB-encoded) colours, the same as the ship's arrive from its glb, so the "
                "ship's material code (pow 2.2 to undo it) applies unchanged. Import with the vertex colour option set to Replace.",
                "Material slots are named as in 'materials' and appear on the mesh in that order. 'visor' is opaque (a dark mirror); "
                "'light_blue' is the only glowing slot; 'undersuit', 'rubber' and 'webbing' are cloth and rubber with no chipping.",
                "The ship's noise scales suit a hull: for a person, multiply the UV by about 6 before the noise so the patches, chips and "
                "grit are finger-sized, not hand-sized.",
                "Hard plates follow the main bones (upperarm, lowerarm, thigh, calf, hand, head, spine_04...) and never bend; the undersuit "
                "keeps the mannequin's own weights, twist bones included, so it works with or without the mannequin's post-process "
                "animation blueprint.",
                "First person: the helmet is a closed shell round the eye point; with nothing nearer than 21 cm drawn, the wearer sees their "
                "forearms, gloves, chest and gorget. Inside the trunk there is a dark lining that faces inward (the only faces on the mesh "
                "that do), so that looking straight down through the cut-away neck shows the inside of the suit, not the ground.",
                "The head and feet of the mannequin are gone (helmet and boots replace them); the soles still stand on Z = 0.",
                "The pistol's holster plate is on the outside of the right thigh; the rifle's mag-lock plate is on the pack, canted 18 "
                "degrees, top toward the figure's left shoulder.",
            ],
        }
        # Out to Unreal exactly as fit_suit.py does it: no parent, centimetres, armature object named "root".
        armature.name = "root"
        armature.parent = None
        armature.matrix_world = Matrix.Identity(4)
        armor.data.transform(Matrix.Scale(100.0, 4))
        scene.unit_settings.scale_length = 0.01
        armor.parent = armature
        bpy.ops.object.select_all(action="DESELECT")
        armature.select_set(True)
        armor.select_set(True)
        bpy.context.view_layer.objects.active = armature
        bpy.ops.export_scene.fbx(filepath=os.path.join(out_dir, "armor.fbx"), use_selection=True, object_types={"ARMATURE", "MESH"},
                                 add_leaf_bones=False, bake_anim=False, mesh_smooth_type="FACE", colors_type="SRGB")
        with open(os.path.join(out_dir, "report.json"), "w") as handle:
            json.dump(report, handle, indent=2)
        print("REPORT " + json.dumps(report))
    print(f"DONE in {time.time() - started:.1f} s")


main()
