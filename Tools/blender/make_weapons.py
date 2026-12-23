"""Builds the two hand weapons, a sci-fi carbine and a sidearm, from code with headless Blender.
Nothing is hand-modelled and nothing is downloaded: both are original designs.

    blender -b --factory-startup --python-exit-code 1 -P Tools/blender/make_weapons.py -- out_dir [options]

    options:  --only rifle|pistol     build one weapon only (report.json then only lists that one)
              --views left,fp         render only these previews ("none" for none; default: all)
              --no-export             skip the .glb files and report.json (quick look while iterating)

Writes rifle.glb, pistol.glb, report.json and preview_<weapon>_<view>.png into out_dir.

How a weapon is put together
----------------------------
* Weapon space, the same in Blender and in the game: +X toward the muzzle, +Z up, +Y the weapon's
  left side. The origin is the grip point: on the centreline of the pistol grip, where the palm of
  the firing hand sits, about 3 cm behind and 3.5 cm below the middle of the trigger (the same
  place Tools/blender/prepare_weapon.py puts it for downloaded guns).
* Parts are modelled in millimetres (the numbers in this file) and the finished mesh is scaled to
  metres at the end.
* A weapon is a pile of closed solids: side profiles extruded across the weapon and chamfered,
  turned parts, and boxes, with pockets, vents and panel lines cut by booleans. Every part gets a
  small rounded bevel on its hard edges, then all parts are joined into the one mesh exported.
* No textures. Faces carry one of eight material slots (see PALETTE); the game builds a material
  for each from PALETTE's numbers with the same procedural shader it uses for the ship. For that
  the mesh carries box-projected UVs (1 UV unit = 0.1 m) and a vertex colour layer "Wear":
  red = exposed convex edges (where a coating chips to bare metal), green = crevices (dirt).
  Because those colours live on vertices, every big flat face is given an inner ring of vertices
  a millimetre or two in from its border, so the wear hugs the edge instead of crossing the face.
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
from mathutils.geometry import tessellate_polygon

# The material slots both weapons share. colour is linear RGB; glow is nits (the game's camera is
# exposed for daylight, so the glows are much brighter than a real display); paint 1 means a
# coating that chips to bare metal on worn edges.
PALETTE = {
    "gun_body": {"color": (0.215, 0.23, 0.245), "metallic": 0.35, "roughness": 0.46, "glow": None, "paint": 1.0,
                 "note": "grey ceramic coating on the metal shell parts"},
    "gun_dark": {"color": (0.028, 0.03, 0.034), "metallic": 0.55, "roughness": 0.50, "glow": None, "paint": 1.0,
                 "note": "black anodised metal: frames, rails, sights, muzzle device"},
    "gun_accent": {"color": (0.72, 0.21, 0.015), "metallic": 0.10, "roughness": 0.42, "glow": None, "paint": 1.0,
                   "note": "orange paint on controls and markings"},
    "gun_metal": {"color": (0.40, 0.41, 0.43), "metallic": 1.00, "roughness": 0.30, "glow": None, "paint": 0.0,
                  "note": "bare machined steel: barrel, bolt, pins, screws, trigger"},
    "gun_rubber": {"color": (0.014, 0.014, 0.016), "metallic": 0.00, "roughness": 0.82, "glow": None, "paint": 0.0,
                   "note": "matte polymer and rubber: grips, pads, cables, the black inside of pockets and bores"},
    "gun_glass": {"color": (0.02, 0.05, 0.06), "metallic": 0.00, "roughness": 0.05, "glow": None, "paint": 0.0,
                  "note": "sight window and lamp lens; meant to be translucent (opacity about 0.2), seen from both sides"},
    "gun_screen": {"color": (0.0, 0.0, 0.0), "metallic": 0.00, "roughness": 0.20, "glow": (60.0, 900.0, 1050.0), "paint": 0.0,
                   "note": "lit segments of the ammunition counters"},
    "gun_light": {"color": (0.25, 0.08, 0.0), "metallic": 0.00, "roughness": 0.40, "glow": (900.0, 250.0, 18.0), "paint": 0.0,
                  "note": "amber indicator lamps: charge pips, sight dots"},
}
SLOTS = list(PALETTE)
UV_UNIT_M = 0.1
MM = 0.001


# ----------------------------------------------------------------------------------------------
# Solids. Each of these returns a bmesh in millimetres, in weapon space.
# ----------------------------------------------------------------------------------------------

def slot_index(slot):
    return SLOTS.index(slot)


def paint(bm, slot, where=None):
    """Gives faces a material: all of them, or those `where(centre, normal)` picks."""
    index = slot_index(slot)
    bm.normal_update()
    for face in bm.faces:
        if where is None or where(face.calc_center_median(), face.normal):
            face.material_index = index
    return bm


def _point(plane, a, b, t):
    if plane == "xz":
        return (a, t, b)
    if plane == "xy":
        return (a, b, t)
    return (t, a, b)


def prism(outline, lo, hi, slot="gun_body", plane="xz"):
    """A flat outline pushed through from lo to hi. plane "xz" is a side profile pushed along Y,
    "xy" a plan pushed along Z, "yz" a cross-section pushed along X."""
    bm = bmesh.new()
    near = [bm.verts.new(_point(plane, p[0], p[1], lo)) for p in outline]
    far = [bm.verts.new(_point(plane, p[0], p[1], hi)) for p in outline]
    count = len(near)
    for i in range(count):
        bm.faces.new((near[i], near[(i + 1) % count], far[(i + 1) % count], far[i]))
    bm.faces.new(near)
    bm.faces.new(far)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return paint(bm, slot)


def box(lo, hi, slot="gun_body"):
    return prism([(lo[0], lo[2]), (hi[0], lo[2]), (hi[0], hi[2]), (lo[0], hi[2])], lo[1], hi[1], slot)


def perpendiculars(axis):
    axis = Vector(axis).normalized()
    helper = Vector((0.0, 0.0, 1.0)) if abs(axis.z) < 0.9 else Vector((1.0, 0.0, 0.0))
    e1 = (helper - axis * helper.dot(axis)).normalized()
    return e1, axis.cross(e1)


def revolve(origin, axis, profile, n=24, slot="gun_metal", phase=0.0):
    """A turned part: profile is (distance along the axis, radius) pairs; radius 0 closes to a point."""
    axis = Vector(axis).normalized()
    e1, e2 = perpendiculars(axis)
    bm = bmesh.new()
    rings = []
    for t, r in profile:
        centre = Vector(origin) + axis * t
        if r <= 1e-9:
            rings.append([bm.verts.new(centre)])
        else:
            rings.append([bm.verts.new(centre + (e1 * math.cos(phase + math.tau * i / n) + e2 * math.sin(phase + math.tau * i / n)) * r)
                          for i in range(n)])
    for a, b in zip(rings, rings[1:]):
        if len(a) == 1 and len(b) == 1:
            continue
        for i in range(n):
            j = (i + 1) % n
            if len(a) == 1:
                face = bm.faces.new((a[0], b[i], b[j]))
            elif len(b) == 1:
                face = bm.faces.new((a[i], a[j], b[0]))
            else:
                face = bm.faces.new((a[i], a[j], b[j], b[i]))
            face.smooth = abs(profile[rings.index(b)][0] - profile[rings.index(a)][0]) > 1e-6     # flat steps are faces with edges
    for ring in (rings[0], rings[-1]):
        if len(ring) > 1:
            bm.faces.new(ring)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return paint(bm, slot)


def cyl(p0, p1, r, n=24, slot="gun_metal", r1=None, phase=0.0):
    axis = Vector(p1) - Vector(p0)
    return revolve(p0, axis, [(0.0, r), (axis.length, r if r1 is None else r1)], n, slot, phase)


def tube(points, r, n=8, slot="gun_rubber", steps=6):
    """A cable: a round section swept along a smooth curve through the points."""
    pts = [Vector(p) for p in points]
    ext = [pts[0] * 2 - pts[1]] + pts + [pts[-1] * 2 - pts[-2]]
    path = []
    for i in range(1, len(ext) - 2):
        p0, p1, p2, p3 = ext[i - 1], ext[i], ext[i + 1], ext[i + 2]
        for k in range(steps):
            t = k / steps
            path.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    path.append(pts[-1])
    bm = bmesh.new()
    rings = []
    e1 = None
    for i, p in enumerate(path):
        tangent = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
        if e1 is None:
            e1, _ = perpendiculars(tangent)
        e1 = (e1 - tangent * e1.dot(tangent)).normalized()
        e2 = tangent.cross(e1)
        rings.append([bm.verts.new(p + (e1 * math.cos(math.tau * k / n) + e2 * math.sin(math.tau * k / n)) * r) for k in range(n)])
    for a, b in zip(rings, rings[1:]):
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((a[i], a[j], b[j], b[i])).smooth = True
    bm.faces.new(rings[0])
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return paint(bm, slot)


def merge(*bms):
    """Several solids as one bmesh (side by side, nothing is cut)."""
    first = bms[0]
    for other in bms[1:]:
        temp = bpy.data.meshes.new("temp")
        other.to_mesh(temp)
        other.free()
        first.from_mesh(temp)
        bpy.data.meshes.remove(temp)
    return first


def move(bm, dx=0.0, dy=0.0, dz=0.0):
    bmesh.ops.translate(bm, verts=bm.verts, vec=(dx, dy, dz))
    return bm


def turn(bm, axis, degrees, pivot=(0.0, 0.0, 0.0)):
    bmesh.ops.rotate(bm, verts=bm.verts, cent=pivot, matrix=Matrix.Rotation(math.radians(degrees), 3, axis))
    return bm


def shear_x(bm, per_z, z0=0.0):
    """Leans a part: every point moves along X by per_z for each millimetre it is above z0."""
    for v in bm.verts:
        v.co.x += (v.co.z - z0) * per_z
    return bm


def orient(bm, origin, xdir, normal):
    """Places a part built flat (local X right, Y up, Z out of the surface) onto a surface."""
    z = Vector(normal).normalized()
    x = Vector(xdir)
    x = (x - z * x.dot(z)).normalized()
    y = z.cross(x)
    m = Matrix.Identity(4)
    for row in range(3):
        m[row][0], m[row][1], m[row][2], m[row][3] = x[row], y[row], z[row], origin[row]
    bm.transform(m)
    bm.normal_update()
    return bm


# Picking edges to chamfer.

def mid(edge):
    return (edge.verts[0].co + edge.verts[1].co) * 0.5


def rim(bm, axis, value, where=None, tol=1e-3):
    """The edges round the flat end faces at |coordinate[axis]| = value (not the lines inside them)."""
    found = []
    for e in bm.edges:
        a, b = e.verts[0].co[axis], e.verts[1].co[axis]
        if abs(abs(a) - value) > tol or abs(a - b) > tol:
            continue
        if all(abs(f.normal[axis]) > 0.99 for f in e.link_faces):
            continue
        if where is None or where(mid(e)):
            found.append(e)
    return found


def along(bm, axis, where=None, tol=1e-3):
    """The edges that run parallel to an axis."""
    found = []
    for e in bm.edges:
        d = e.verts[1].co - e.verts[0].co
        if d.length < 1e-9 or abs(abs(d.normalized()[axis]) - 1.0) > tol:
            continue
        if where is None or where(mid(e)):
            found.append(e)
    return found


def chamfer(bm, edges, width, segs=1, profile=0.5):
    edges = [e for e in edges if e.is_valid]
    if edges and width > 0.0:
        bmesh.ops.bevel(bm, geom=edges, offset=width, offset_type="OFFSET", segments=segs, profile=profile,
                        affect="EDGES", clamp_overlap=True)
    return bm


def slab(outline, w, slot="gun_body", cham=0.0, segs=1, where=None, corners=0.0, corner_segs=2, corner_where=None, y=0.0):
    """The workhorse: a side profile pushed across the weapon from -w to +w (then moved y sideways),
    its outline corners optionally rounded and the rims of its two flat sides chamfered."""
    bm = prism(outline, -w, w, slot, "xz")
    if corners:
        chamfer(bm, along(bm, 1, corner_where), corners, corner_segs)
    if cham:
        chamfer(bm, rim(bm, 1, w, where), cham, segs)
    if y:
        move(bm, 0.0, y, 0.0)
    return bm


def cbox(lo, hi, slot="gun_body", cham=1.0, axes="xyz", segs=1):
    """A box with the edges that run along the given axes chamfered."""
    bm = box(lo, hi, slot)
    edges = []
    for axis in axes:
        edges += along(bm, "xyz".index(axis))
    return chamfer(bm, edges, cham, segs)


def loft(rings, slot="gun_body"):
    """A solid skinned over a row of outlines that all have the same number of corners."""
    bm = bmesh.new()
    made = [[bm.verts.new(p) for p in ring] for ring in rings]
    count = len(rings[0])
    for a, b in zip(made, made[1:]):
        for i in range(count):
            j = (i + 1) % count
            bm.faces.new((a[i], a[j], b[j], b[i]))
    bm.faces.new(made[0])
    bm.faces.new(made[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return paint(bm, slot)


def ring_prism(outer, inner, lo, hi, slot="gun_body", plane="xz"):
    """A frame: the band between two outlines with the same number of corners, pushed from lo to hi."""
    bm = bmesh.new()
    count = len(outer)
    rows = [[bm.verts.new(_point(plane, p[0], p[1], t)) for p in loop] for loop in (outer, inner) for t in (lo, hi)]
    o_lo, o_hi, i_lo, i_hi = rows
    for a, b in ((o_lo, o_hi), (i_hi, i_lo), (i_lo, o_lo), (o_hi, i_hi)):
        for i in range(count):
            j = (i + 1) % count
            bm.faces.new((a[i], a[j], b[j], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return paint(bm, slot)


def offset(outline, d):
    """An outline moved inward by d (outward if negative), with mitred corners."""
    pts = [Vector((p[0], p[1])) for p in outline]
    n = len(pts)
    area = sum(p.x * q.y - q.x * p.y for p, q in zip(pts, pts[1:] + pts[:1]))
    sign = 1.0 if area > 0.0 else -1.0
    out = []
    for i in range(n):
        u1 = (pts[i] - pts[i - 1]).normalized()
        u2 = (pts[(i + 1) % n] - pts[i]).normalized()
        n1 = Vector((-u1.y, u1.x)) * sign
        n2 = Vector((-u2.y, u2.x)) * sign
        out.append(tuple(pts[i] + (n1 + n2) / max(1.0 + n1.dot(n2), 0.25) * d))
    return out


def stroke(points, width):
    """The outline of a line of the given width drawn through the points (for panel lines)."""
    pts = [Vector((p[0], p[1])) for p in points]
    left, right = [], []
    for i, p in enumerate(pts):
        u1 = (p - pts[i - 1]).normalized() if i > 0 else None
        u2 = (pts[i + 1] - p).normalized() if i < len(pts) - 1 else None
        u1 = u1 or u2
        u2 = u2 or u1
        n1 = Vector((-u1.y, u1.x))
        n2 = Vector((-u2.y, u2.x))
        m = (n1 + n2) / max(1.0 + n1.dot(n2), 0.25) * (width * 0.5)
        left.append(tuple(p + m))
        right.append(tuple(p - m))
    return left + right[::-1]


def curve(points, steps=4):
    """A smooth run of outline points through the given ones (for the swell of a grip)."""
    pts = [Vector((p[0], p[1])) for p in points]
    ext = [pts[0] * 2 - pts[1]] + pts + [pts[-1] * 2 - pts[-2]]
    out = []
    for i in range(1, len(ext) - 2):
        p0, p1, p2, p3 = ext[i - 1], ext[i], ext[i + 1], ext[i + 2]
        for k in range(steps):
            t = k / steps
            out.append(tuple(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3)))
    out.append(tuple(pts[-1]))
    return out


def shifted(outline, dx=0.0, dz=0.0):
    return [(p[0] + dx, p[1] + dz) for p in outline]


def rect(x0, z0, x1, z1):
    return [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]


def para(x0, z0, x1, z1, lean):
    """A parallelogram: a rectangle whose top is pushed along by lean for every unit of height."""
    d = (z1 - z0) * lean
    return [(x0, z0), (x1, z0), (x1 + d, z1), (x0 + d, z1)]


def stadium(x0, z0, x1, z1, n=5):
    """A slot with round ends."""
    r = (z1 - z0) / 2
    pts = []
    for cx, start in ((x1 - r, -90.0), (x0 + r, 90.0)):
        for i in range(n + 1):
            a = math.radians(start + 180.0 * i / n)
            pts.append((cx + r * math.cos(a), z0 + r + r * math.sin(a)))
    return pts


def cutter(outline, a, b, plane="xz", flare_a=0.0, flare_b=0.0, over=4.0):
    """A solid for cutting an opening shaped like `outline` from a to b. An end given a flare is
    where the cut breaks out through a flat face: the opening widens there at 45 degrees, which
    leaves the rim chamfered, and the cutter carries on `over` beyond the face. (Bevelling after a
    boolean cut tangles the faces the cut leaves, so parts are bevelled first and cut afterwards.)"""
    d = 1.0 if b > a else -1.0
    stations = []
    if flare_a:
        wide = offset(outline, -flare_a)
        stations += [(wide, a - d * over), (wide, a), (outline, a + d * flare_a)]
    else:
        stations.append((outline, a))
    if flare_b:
        wide = offset(outline, -flare_b)
        stations += [(outline, b - d * flare_b), (wide, b), (wide, b + d * over)]
    else:
        stations.append((outline, b))
    return loft([[_point(plane, p[0], p[1], t) for p in ring] for ring, t in stations], "gun_rubber")


def pocket(outline, surface, depth, s=1, plane="xz", flare=0.45):
    """A cutter for a pocket `depth` deep in the flat face at coordinate s * surface."""
    return cutter(outline, s * (surface - depth), s * surface, plane, 0.0, flare)


def through(outline, w, plane="xz", flare=0.45):
    """A cutter for an opening right through a part whose flat faces are at -w and +w."""
    return cutter(outline, -w, w, plane, flare, flare)


def bore(p0, direction, depth, r, n=24, flare=0.45, over=4.0):
    """A cutter for a round hole drilled from p0 (on a flat face) along direction, its mouth chamfered."""
    return revolve(p0, direction, [(-over, r + flare), (0.0, r + flare), (flare, r), (depth, r)], n, "gun_rubber")


def side_line(points, y, s, width=0.55, depth=0.6):
    """A cutter for a panel line drawn on a flat side of the weapon (side s = +1 left, -1 right) at |Y| = y."""
    return pocket(stroke(points, width), y, depth, s, flare=0.22)


def label(x, z, w, h, y, s, seed=1):
    """A cutter for a block of stencilled lettering on a flat side: rows of short shallow bars."""
    bars = []
    rows = max(1, int(h // 1.7))
    state = seed * 7919 + 13
    for row in range(rows):
        at = x
        top = z + h - row * 1.7
        while at < x + w - 1.0:
            state = (state * 1103515245 + 12345) % 2147483648
            length = min(1.2 + (state >> 8) % 5 * 0.9, x + w - at)
            bars.append(pocket(rect(at, top - 1.0, at + length, top), y, 0.25, s, flare=0.0))
            at += length + 0.7
    return merge(*bars)


def screw(pos, normal, r=2.2, slot="gun_metal", proud=0.5):
    """A socket-head screw let into a surface: the head stands `proud` of it."""
    n = 12
    socket = r * 0.56
    bm = revolve((0, 0, 0), (0, 0, 1), [(-1.0, r), (proud - 0.3, r), (proud, r - 0.3), (proud, socket), (proud - 0.8, socket)], n, slot)
    # The hexagonal socket: every other vertex of its rings is pulled onto the hexagon's flats.
    for v in bm.verts:
        if abs(math.hypot(v.co.x, v.co.y) - socket) < 1e-6:
            step = round(math.atan2(v.co.y, v.co.x) / (math.tau / n))
            if step % 2:
                v.co.xy = v.co.xy * math.cos(math.radians(30.0))
    paint(bm, "gun_rubber", lambda c, nrm: abs(c.z - (proud - 0.8)) < 1e-4)
    return orient(bm, pos, perpendiculars(normal)[0], normal)


def pin(pos, normal, r=3.4, proud=0.4):
    """A cross pin's end: a low disc with a turned ring."""
    bm = revolve((0, 0, 0), (0, 0, 1), [(-1.0, r), (proud - 0.25, r), (proud, r - 0.25), (proud, r * 0.62), (proud - 0.4, r * 0.55),
                                         (proud - 0.4, 0.0)], 16, "gun_metal")
    return orient(bm, pos, perpendiculars(normal)[0], normal)


SEGMENTS = {"0": "abcdef", "1": "bc", "2": "abged", "3": "abgcd", "4": "fgbc", "5": "afgcd", "6": "afgedc", "7": "abc",
            "8": "abcdefg", "9": "abcdfg", "-": "g"}


def readout(text, height, bars=0, lit=0):
    """Seven-segment digits (and a row of bar pips under them) as thin lit solids, built flat about
    the middle of the display: local X right, Y up, Z out."""
    dh = height
    dw = dh * 0.52
    t = dh * 0.13
    gap = dh * 0.24
    lean = 0.12
    total = len(text) * dw + (len(text) - 1) * gap
    parts = []

    def bar(x0, y0, x1, y1, slot="gun_screen"):
        b = box((x0, y0, -0.3), (x1, y1, 0.25), slot)
        for v in b.verts:
            v.co.x += v.co.y * lean
        parts.append(b)

    for i, ch in enumerate(text):
        x = -total / 2 + i * (dw + gap)
        on = SEGMENTS[ch]
        e = t * 0.35
        if "a" in on:
            bar(x + e, dh / 2 - t, x + dw - e, dh / 2)
        if "g" in on:
            bar(x + e, -t / 2, x + dw - e, t / 2)
        if "d" in on:
            bar(x + e, -dh / 2, x + dw - e, -dh / 2 + t)
        if "f" in on:
            bar(x, e, x + t, dh / 2 - e)
        if "b" in on:
            bar(x + dw - t, e, x + dw, dh / 2 - e)
        if "e" in on:
            bar(x, -dh / 2 + e, x + t, -e)
        if "c" in on:
            bar(x + dw - t, -dh / 2 + e, x + dw, -e)
    if bars:
        width = total / bars
        for i in range(bars):
            bar(-total / 2 + i * width + width * 0.12, -dh / 2 - t * 2.6, -total / 2 + (i + 1) * width - width * 0.12, -dh / 2 - t * 1.2,
                "gun_screen" if i < lit else "gun_dark")
    return merge(*parts)


# ----------------------------------------------------------------------------------------------
# Parts: a solid as a Blender object, which can have pieces cut out of it and its edges finished.
# ----------------------------------------------------------------------------------------------

PARTS = []
IN_MAGAZINE = [False]      # parts made while this is set belong to the magazine, which a reload takes out
MATERIALS = {}


def make_materials():
    for slot, look in PALETTE.items():
        material = bpy.data.materials.new(slot)
        material.diffuse_color = (*look["color"], 1.0)
        material.metallic = look["metallic"]
        material.roughness = look["roughness"]
        MATERIALS[slot] = material


def to_object(bm, name="part"):
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for slot in SLOTS:
        mesh.materials.append(MATERIALS[slot])
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def apply_modifier(obj, kind, **settings):
    modifier = obj.modifiers.new(kind, kind)
    for key, value in settings.items():
        setattr(modifier, key, value)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier=modifier.name)


class Part:
    """One solid of the weapon. Its hard edges are rounded straight away; pieces are cut out of it afterwards."""

    def __init__(self, bm, bevel=0.5, segs=2, angle=30.0):
        self.obj = to_object(bm)
        self.obj["magazine"] = IN_MAGAZINE[0]
        if bevel > 0.0:
            apply_modifier(self.obj, "BEVEL", width=bevel, segments=segs, limit_method="ANGLE", angle_limit=math.radians(angle),
                           use_clamp_overlap=True, harden_normals=False, miter_outer="MITER_ARC")
        PARTS.append(self.obj)

    def cut(self, *bms, slot="gun_rubber"):
        """Cuts solids out of the part; the cut surfaces get `slot` (None keeps each cutter's own)."""
        for bm in bms:
            if slot is not None:
                paint(bm, slot)
            tool = to_object(bm, "cutter")
            apply_modifier(self.obj, "BOOLEAN", operation="DIFFERENCE", object=tool, solver="EXACT", material_mode="INDEX")
            mesh = tool.data
            bpy.data.objects.remove(tool)
            bpy.data.meshes.remove(mesh)
        return self


def add(bm, bevel=0.5, segs=2, angle=30.0):
    return Part(bm, bevel, segs, angle)


# ----------------------------------------------------------------------------------------------
# Things both weapons have.
# ----------------------------------------------------------------------------------------------

def rail(x0, x1, z, slot="gun_dark", pitch=10.0, groove=5.0):
    """An accessory rail along the top, with its cross slots."""
    section = [(-7.6, 0.0), (-7.6, 1.4), (-10.6, 3.0), (-10.6, 4.0), (-9.4, 5.2), (9.4, 5.2), (10.6, 4.0), (10.6, 3.0), (7.6, 1.4), (7.6, 0.0)]
    part = Part(prism(shifted(section, 0.0, z), x0, x1, slot, "yz"), 0.3, 1)
    count = int((x1 - x0 - groove) // pitch)
    start = x0 + ((x1 - x0) - (count - 1) * pitch - groove) * 0.5
    part.cut(merge(*[box((start + i * pitch, -12.0, z + 2.6), (start + i * pitch + groove, 12.0, z + 7.0)) for i in range(count)]), slot=slot)
    return part


def grip_texture(outline, y0, y1, s, slot="gun_rubber", pitch=4.6, angles=(55.0, -55.0), width=1.1, depth=0.9):
    """A raised panel on one side of a grip, cut into a knurl of small diamonds."""
    xs = [p[0] for p in outline]
    zs = [p[1] for p in outline]
    cx, cz = (min(xs) + max(xs)) / 2, (min(zs) + max(zs)) / 2
    reach = math.hypot(max(xs) - min(xs), max(zs) - min(zs)) * 0.6
    panel = Part(prism(outline, s * y0, s * y1, slot, "xz"), 0.0)
    for angle in angles:
        d = Vector((math.cos(math.radians(angle)), math.sin(math.radians(angle))))
        across = Vector((-d.y, d.x))
        lines = []
        k = -int(reach / pitch)
        while k * pitch <= reach:
            c = Vector((cx, cz)) + across * (k * pitch)
            lines.append(pocket(stroke([tuple(c - d * reach), tuple(c + d * reach)], width), y1, depth, s, flare=0.3))
            k += 1
        panel.cut(merge(*lines), slot=slot)
    return panel


def screen(host, origin, xdir, normal, w, h, text, digit_height, bars=0, lit=0, depth=0.9):
    """A small display let into a flat face of a part: cuts its pocket in `host` and adds the lit digits."""
    outline = offset(rect(-w / 2, -h / 2, w / 2, h / 2), 0.0)
    hole = chamfer_outline(outline, 1.2)
    host.cut(orient(pocket(hole, 0.0, depth, 1, "xy", 0.4), origin, xdir, normal), slot="gun_rubber")
    digits = readout(text, digit_height, bars, lit)
    floor = Vector(origin) - Vector(normal).normalized() * depth
    move(digits, 0.0, digit_height * 0.14 if bars else 0.0, 0.0)
    add(orient(digits, floor, xdir, normal), 0.0)


def chamfer_outline(outline, c):
    """An outline with every corner cut off by c."""
    pts = [Vector((p[0], p[1])) for p in outline]
    out = []
    for i, p in enumerate(pts):
        before, after = pts[i - 1], pts[(i + 1) % len(pts)]
        out.append(tuple(p + (before - p).normalized() * c))
        out.append(tuple(p + (after - p).normalized() * c))
    return out


# ----------------------------------------------------------------------------------------------
# The rifle: a compact gas-operated carbine with a hooded handguard and a built-in reflex sight.
# ----------------------------------------------------------------------------------------------

def build_rifle():
    bore_z = 92.0
    info = {}
    sides = (1, -1)

    # Upper receiver: the long grey body. Flat sides, a deck on top with wide chamfers.
    upper = slab([(-76, 62), (-82, 100), (-74, 122), (176, 122), (176, 62)], 21.0, "gun_body")
    chamfer(upper, rim(upper, 1, 21.0, lambda m: m.z > 121.0), 8.0)
    chamfer(upper, rim(upper, 1, 21.0, lambda m: m.x < -73.0), 3.0)
    upper = Part(upper, 0.6)
    port = rect(58, 84, 108, 102)
    handle_slot = rect(96, 100, 169, 105.5)
    upper.cut(pocket(port, 21.0, 6.0, -1, flare=0.0), pocket(handle_slot, 21.0, 5.0, 1, flare=0.0))
    upper.cut(pocket(rect(-58, 98.5, -30, 104.5), 21.0, 1.3, 1, flare=0.4))                 # window for the charge pips
    for s in sides:
        upper.cut(side_line([(28, 50), (28, 96), (40, 121)], 21.0, s), side_line([(-90, 88), (-22, 88), (-14, 80), (28, 80)], 21.0, s))
        upper.cut(label(-62, 66, 26, 5.2, 21.0, s, 3 + s), slot="gun_dark")
        add(screw((-66, s * 21.0, 108), (0, s, 0)), 0.0)
        add(screw((16, s * 21.0, 70), (0, s, 0)), 0.0)
    upper.cut(pocket(stroke([(-60, 0), (-34, 0)], 0.55), 122.0, 0.6, 1, "xy", 0.22), pocket(stroke([(-60, -9), (-60, 9)], 0.55), 122.0, 0.6, 1, "xy", 0.22))
    # A thicker plate over the bolt on each side: the ejection port on the right, the charging handle on the left.
    for s in sides:
        plate = prism([(38, 78), (50, 108), (160, 108), (171, 95), (171, 78)], s * 18.0, s * 23.2, "gun_body")
        chamfer(plate, rim(plate, 1, 23.2), 1.6)
        plate = Part(plate, 0.5)
        plate.cut(cutter(port if s < 0 else handle_slot, s * 16.0, s * 23.2, flare_b=0.5))
        plate.cut(side_line([(128, 70), (128, 96)], 23.2, s) if s > 0 else side_line([(116, 70), (116, 84)], 23.2, s))
        add(screw((163, s * 23.2, 85), (0, s, 0)), 0.0)
        add(screw((47, s * 23.2, 84), (0, s, 0)), 0.0)
    add(box((60, -18.6, 86), (106, -14, 100), "gun_metal"), 0.4)                             # the bolt, seen through the port
    add(cbox((62, -19.2, 88.5), (80, -18, 97.5), "gun_dark", 1.0, "y"), 0.0)
    add(slab([(110, 90), (121, 104), (125, 104), (125, 90)], 2.2, "gun_dark", 0.6, y=-24.6), 0.3, 1)   # case deflector
    handle = Part(cbox((151, 17, 98.6), (163, 30.5, 107), "gun_dark", 1.5, "z"), 0.4)                  # charging handle
    handle.cut(*[box((149, 24 + i * 2.2, 96), (152.0, 25.0 + i * 2.2, 110)) for i in range(3)], slot="gun_dark")
    for i in range(5):
        add(cbox((-56.9 + i * 5.3, 19.5, 99.6), (-52.6 + i * 5.3, 20.4, 103.4), "gun_light" if i < 4 else "gun_dark", 0.4, "y"), 0.0)

    # Lower receiver with the magazine well, black, and a grey plate on each side of the well.
    lower = Part(slab([(-72, 64.5), (-72, 52), (-52, 44), (86, 44), (84, -6), (160, 2), (168, 12), (172, 44), (176, 50), (176, 64.5)],
                      19.5, "gun_dark", 2.2), 0.6)
    rake = 0.14
    mag_back = lambda z: 90.0 + (30.0 - z) * rake
    mag_front = lambda z: mag_back(z) + 58.0
    lower.cut(prism([(mag_back(-10) - 1.3, -10), (mag_front(-10) + 1.3, -10), (mag_front(40) + 1.3, 40), (mag_back(40) - 1.3, 40)], -14.3, 14.3))
    for s in sides:
        lower.cut(side_line([(-80, 58), (-30, 58), (-24, 52), (60, 52)], 19.5, s))
        plate = prism([(95, 40), (166, 40), (163, 17), (155, 8.5), (97.5, 2.5)], s * 17.0, s * 21.2, "gun_body")
        chamfer(plate, rim(plate, 1, 21.2), 1.3)
        plate = Part(plate, 0.45)
        plate.cut(side_line([(90, 30), (150, 30), (170, 10)], 21.2, s))
        plate.cut(label(104, 33, 30, 3.4, 21.2, s, 11 + s), slot="gun_dark")
        add(screw((158, s * 21.2, 34), (0, s, 0), 1.9), 0.0)
        add(screw((104, s * 21.2, 10), (0, s, 0), 1.9), 0.0)
        add(pin((-56, s * 19.5, 51), (0, s, 0)), 0.0)
        add(pin((166, s * 19.5, 54), (0, s, 0)), 0.0)
    # Selector, left, with its two marks; bolt catch, left; magazine release, right; release paddle behind the magazine.
    add(merge(cyl((-8, 19.5, 55), (-8, 22.6, 55), 5.2, 16, "gun_metal"),
              turn(cbox((-11, 21.4, 53), (6, 23.6, 57), "gun_metal", 0.8, "y"), (0, 1, 0), 20.0, (-8, 22, 55))), 0.3, 1)
    add(cyl((5, 19.5, 59.5), (5, 19.9, 59.5), 1.3, 10, "gun_accent"), 0.0)
    add(cyl((8, 19.5, 48.5), (8, 19.9, 48.5), 1.3, 10, "gun_body"), 0.0)
    add(cbox((54, 19.5, 54), (68, 21.6, 63), "gun_metal", 1.0, "y"), 0.3, 1)
    add(cyl((70, -19.5, 54), (70, -22.0, 54), 4.2, 16, "gun_accent"), 0.3, 1)
    add(slab([(87.5, 8), (87.5, 24), (91.5, 24), (93.0, 4), (90, -9), (87, -9)], 7.0, "gun_accent", 0.8), 0.3, 1)

    # Trigger guard and trigger.
    guard = ring_prism([(8, 46), (8, -2), (78, -2), (88, 8), (88, 46)], [(27, 41), (17.5, 4), (76, 4), (82, 10), (82, 41)], -6.5, 6.5, "gun_dark")
    chamfer(guard, rim(guard, 1, 6.5), 1.3)
    add(guard, 0.5)
    add(slab([(31, 43), (37, 43), (36, 34), (36.5, 26), (39.5, 18), (37, 16.5), (33.5, 25), (32.2, 34)], 3.2, "gun_metal", 1.0, 2), 0.3, 1)

    # Pistol grip, raked 15 degrees, with knurled panels and a metal cap.
    grip = slab([(25, 50), (24, 44)] + curve([(13.5, 5), (10, -6), (5.5, -24), (0, -44), (-1.5, -50), (1, -57)]) + [(0, -66), (-56, -66)] +
                curve([(-58, -57), (-50, -32), (-43.5, -10), (-36, 14), (-31, 32), (-34, 39)], 5) + [(-46, 45), (-48, 50)],
                15.0, "gun_rubber", corners=3.0, corner_segs=3, corner_where=lambda m: m.z < -62.0)
    chamfer(grip, rim(grip, 1, 15.0), 6.5, 4)
    add(grip, 0.0)
    for s in sides:
        grip_texture(offset([(8, -2), (-5, -50), (-45, -50), (-33, -6), (-22, 26), (15, 26)], 1.5), 13.0, 15.8, s)
    add(slab([(2, -66), (-58, -66), (-58, -71), (4, -71)], 14.0, "gun_dark", 1.5), 0.4)
    add(screw((-27, 0, -71), (0, 0, -1), 2.6), 0.0)

    # Magazine: a raked box with channelled sides and a rubber floor plate.
    IN_MAGAZINE[0] = True
    mag_bottom = -80.0
    mag = Part(slab([(mag_back(30), 30), (mag_front(30), 30), (mag_front(mag_bottom), mag_bottom), (mag_back(mag_bottom), mag_bottom)], 13.0, "gun_dark", 1.6), 0.5)
    for s in sides:
        for a, b in ((0.13, 0.44), (0.56, 0.87)):
            mag.cut(pocket([(mag_back(-14) + 58 * a, -14), (mag_back(-14) + 58 * b, -14), (mag_back(-70) + 58 * b, -70), (mag_back(-70) + 58 * a, -70)],
                           13.0, 1.0, s, flare=0.5), slot="gun_dark")
        mag.cut(label(mag_back(-6) + 8, -8.4, 22, 3.4, 13.0, s, 5), slot="gun_body")
    add(slab([(mag_back(-77), -77), (mag_front(-77), -77), (mag_front(-80.5), -80.5), (mag_back(-80.5), -80.5)], 13.5, "gun_accent", 0.5), 0.3, 1)
    add(slab([(mag_back(-80) - 2.5, -80), (mag_front(-80) + 2.5, -80), (mag_front(-90) + 7, -86), (mag_front(-90) + 2, -93),
              (mag_back(-90) - 2, -93), (mag_back(-90) - 4, -87)], 14.5, "gun_rubber", 2.0), 0.5)
    loop = ring_prism([(mag_back(-84) - 14, -80), (mag_back(-84) - 14, -92), (mag_back(-84) - 1, -92), (mag_back(-84) - 1, -80)],
                      [(mag_back(-84) - 10.5, -83), (mag_back(-84) - 10.5, -89), (mag_back(-84) - 2, -89), (mag_back(-84) - 2, -83)], -2.5, 2.5, "gun_accent")
    add(loop, 0.5)                                                                                # pull loop
    # What only shows with the magazine out: the feed lips with a charge cell between them, and its contacts.
    mag.cut(box((mag_back(24) + 7, -8.6, 21.5), (mag_front(24) - 5, 8.6, 34)), slot="gun_metal")
    add(cyl((mag_back(24) + 10, 0, 26.5), (mag_front(24) - 9, 0, 26.5), 6.6, 20, "gun_metal"), 0.4)
    add(revolve((mag_front(24) - 9, 0, 26.5), (1, 0, 0), [(0, 5.4), (2.0, 5.4), (3.4, 3.0), (3.4, 0.0)], 20, "gun_light"), 0.0)
    for s in sides:
        add(cbox((mag_back(12) + 12, s * 12.4, 6), (mag_back(12) + 15, s * 13.5, 18), "gun_accent", 0.4, "y"), 0.0)
        add(cbox((mag_back(12) + 20, s * 12.4, 6), (mag_back(12) + 23, s * 13.5, 18), "gun_accent", 0.4, "y"), 0.0)
    IN_MAGAZINE[0] = False

    # Handguard: a black core that the support hand holds, under a grey hooded shell with vents.
    vents = [para(x, 86, x + 9, 108, 0.5) for x in [244 + 17 * i for i in range(6)]]
    core = Part(slab([(168, 118), (168, 48), (174, 42), (298, 42), (305, 22), (322, 22), (338, 50), (398, 58), (406, 70), (406, 118)],
                     20.0, "gun_dark", 3.0), 0.7)
    for s in sides:
        core.cut(*[cutter(v, s * 5.5, s * 26.0) for v in vents])
        core.cut(*[pocket(stadium(x, 49.5, x + 28, 55.5), 20.0, 1.8, s, flare=0.5) for x in (196, 232, 268)])       # accessory slots
        core.cut(side_line([(350, 66), (396, 72)], 20.0, s))
    shell = slab([(172, 124), (172, 62), (326, 62), (346, 76), (416, 76), (440, 124)], 23.5, "gun_body")
    chamfer(shell, rim(shell, 1, 23.5, lambda m: m.z > 123.0), 9.0)
    chamfer(shell, rim(shell, 1, 23.5), 2.6)
    shell = Part(shell, 0.7)
    for s in sides:
        shell.cut(*[cutter(v, s * 5.5, s * 23.5, flare_b=0.6) for v in vents])
        shell.cut(*[pocket(para(x, 80, x + 7, 104, 0.5), 23.5, 0.35, s, flare=0.0) for x in (196, 210)], slot="gun_accent")
        shell.cut(side_line([(160, 69), (322, 69), (340, 81.5), (450, 81.5)], 23.5, s), side_line([(232, 55), (232, 100), (243, 122)], 23.5, s),
                  side_line([(366, 68), (366, 100), (377, 122)], 23.5, s))
        shell.cut(label(380, 100, 24, 5.2, 23.5, s, 7 + s), slot="gun_dark")
        for p in ((182, 76), (182, 106), (316, 75), (404, 90)):
            add(screw((p[0], s * 23.5, p[1]), (0, s, 0)), 0.0)
    shell.cut(cyl((396, 0, bore_z), (450, 0, bore_z), 11.5, 24))
    # Rubber ribs under the core + sculpted ergonomic angled foregrip & handstop for zero-gap Lyra support-hand cradle.
    add(merge(*[cbox((x, -16.5, 39.4), (x + 4.6, 16.5, 43.0), "gun_rubber", 1.0, "y") for x in [196 + 8 * i for i in range(13)]]), 0.0)
    afg = Part(slab([(200, 43.0), (206, 25.0), (274, 21.0), (288, 13.0), (298, 13.0), (304, 26.0), (304, 43.0)],
                    15.5, "gun_dark", 2.8), 0.5)
    add(merge(*[cbox((x, -16.2, 20.5), (x + 4.4, 16.2, 26.5), "gun_rubber", 1.0, "y") for x in [214 + 9 * i for i in range(7)]]), 0.0)
    info["grip"] = {"rake_degrees": 15.0, "thickness": 0.030, "front_to_back": 0.050, "height": 0.110,
                    "note": "centered on firing palm hollow (0,0,0) after +14mm X / +15mm Z grip-alignment shift"}
    info["left_hand"] = {"point": [0.258, 0.0, 0.062], "axis": [1.0, 0.0, 0.0],
                         "note": "sculpted angled foregrip & handguard core cradle ahead of magazine, matched to Lyra hand_l & SpaceMetaHuman.cpp"}

    # Barrel with its heat sink (seen through the vents), barrel nut and muzzle brake.
    profile = [(0.0, 8.5), (68.0, 8.5)]
    for i in range(20):
        t = 70.0 + i * 6.0
        profile += [(t, 7.5), (t, 12.0), (t + 2.6, 12.0), (t + 2.6, 7.5)]
    profile += [(190.0, 7.5), (190.0, 8.5), (276.0, 8.5)]
    add(revolve((172, 0, bore_z), (1, 0, 0), profile, 16, "gun_metal"), 0.0)
    add(revolve((424, 0, bore_z), (1, 0, 0), [(0, 10.5), (10, 10.5), (10, 12.2), (17, 12.2), (17, 10.0), (22, 10.0)], 20, "gun_dark"), 0.3, 1)
    section = [(-8, bore_z - 15), (8, bore_z - 15), (12.5, bore_z - 9), (12.5, bore_z + 9), (8, bore_z + 15), (-8, bore_z + 15), (-12.5, bore_z + 9), (-12.5, bore_z - 9)]
    brake = prism(section, 446, 496, "gun_dark", "yz")
    shear_x(brake, 0.2, bore_z)
    chamfer(brake, [e for e in brake.edges if all(v.co.x > 480 for v in e.verts)], 2.0)
    brake = Part(brake, 0.5)
    brake.cut(revolve((502, 0, bore_z), (-1, 0, 0), [(0, 7.2), (5.5, 7.2), (7.5, 5.2), (40, 5.2)], 20, "gun_rubber"))
    brake.cut(*[through(para(x, bore_z - 6, x + 5.5, bore_z + 6, 0.2), 12.5, flare=0.5) for x in (455, 466, 477)])
    brake.cut(*[bore((x + (15 * 0.2), 0, bore_z + 15), (0, 0, -1), 12, 2.2, 12, 0.4) for x in (460.5, 471.5)])
    info["muzzle"] = [0.496, 0.0, round(bore_z * MM, 4)]
    info["ejection"] = [0.083, -0.024, 0.093]

    # Top rails, front sight.
    rail(-24, 170, 122.0)
    rail(180, 410, 124.0)
    front = Part(slab([(388, 128.8), (388, 135), (392, 143), (400, 143), (404, 135), (404, 128.8)], 9.0, "gun_dark", 1.2), 0.4)
    front.cut(box((380, -5.2, 133.5), (410, 5.2, 150)), slot="gun_dark")
    add(cyl((396, 0, 131), (396, 0, 141.2), 1.1, 10, "gun_metal"), 0.0)

    # Reflex sight on a riser: the window is the sight line; the counter faces the shooter.
    base = Part(slab([(-34, 127), (-20, 141), (98, 141), (104, 133), (104, 127)], 14.0, "gun_dark", 2.4), 0.5)
    for s in sides:
        base.cut(pocket(para(-6, 131, 62, 137, 0.6), 14.0, 1.0, s, flare=0.4), slot="gun_dark")
    screen(base, (-27, 0, 134), (0, -1, 0), (-1, 0, 1), 22.0, 14.0, "30", 7.4, bars=6, lit=5)
    hood_outer = [(-18, 139), (18, 139), (18, 166), (13, 173), (-13, 173), (-18, 166)]
    hood_inner = [(-15, 142), (15, 142), (15, 165), (11.6, 170), (-11.6, 170), (-15, 165)]
    hood = ring_prism(hood_outer, hood_inner, 46, 92, "gun_dark", "yz")
    for v in hood.verts:                                   # the top reaches forward as a shade, the back leans with it
        v.co.x += (v.co.z - 139.0) * (0.22 if v.co.x > 60 else 0.45)
    hood = Part(hood, 0.5)
    for s in sides:
        hood.cut(pocket([(60, 146), (84, 146), (87, 160), (66, 160)], 18.0, 0.8, s, flare=0.4), slot="gun_dark")
    add(shear_x(prism(offset(hood_inner, -0.6), 84.0, 85.4, "gun_glass", "yz"), 0.22, 139.0), 0.0)
    add(cbox((40, -4, 141), (52, 4, 146), "gun_dark", 1.2, "y"), 0.3, 1)                       # the emitter
    add(cyl((51.9, 0, 144), (52.4, 0, 144), 1.3, 10, "gun_light"), 0.0)
    knob = [(0, 5.2), (3.6, 5.2), (4.2, 4.6), (4.2, 0)]
    add(revolve((20, 0, 141), (0, 0, 1), knob, 12, "gun_metal"), 0.0)
    add(revolve((20, -14, 134), (0, -1, 0), knob, 12, "gun_metal"), 0.0)
    for s in sides:
        for x in (-12, 78):
            add(screw((x, s * 14.0, 134), (0, s, 0), 2.4), 0.0)
    info["sight"] = {"point": [0.060, 0.0, 0.1545], "height": 0.1545,
                     "note": "middle of the reflex sight's window; the sight line runs along +X through it"}
    # Its cable to the handguard.
    add(cbox((186, 12.5, 119.5), (204, 21.5, 127.5), "gun_dark", 1.4, "x"), 0.4, 1)
    add(tube([(100, 9, 131.5), (112, 11, 131.5), (135, 15.5, 129), (165, 17.5, 126), (187, 17, 124.5)], 1.7, 8), 0.0)
    add(cyl((98, 9, 131.5), (106, 9.6, 131.5), 2.6, 10, "gun_metal"), 0.0)

    # Compact tactical stock matched to Lyra/MetaHuman length-of-pull (-210 mm pre-shift -> -196 mm post-shift)
    # so the rubber buttpad presses cleanly against the right shoulder pocket with ZERO chest/deltoid clipping!
    stock = Part(slab([(-68, 122), (-188, 118), (-196, 110), (-196, -8), (-190, -14), (-170, -14), (-124, 30), (-100, 44), (-68, 46)],
                      15.0, "gun_body", 3.0), 0.7)
    stock.cut(through([(-124, 96), (-180, 94), (-180, 6), (-170, 3), (-134, 38), (-124, 52)], 15.0, flare=1.6), slot="gun_body")
    for s in sides:
        stock.cut(pocket([(-80, 110), (-116, 108.8), (-116, 60), (-106, 52), (-80, 56)], 15.0, 1.2, s, flare=0.5), slot="gun_dark")
        stock.cut(side_line([(-120, 108), (-205, 105.3)], 15.0, s))
        stock.cut(label(-112, 98, 22, 5.2, 13.8, s, 21 + s), slot="gun_body")
        for p in ((-88, 64), (-88, 102), (-186, 104), (-186, -2)):
            add(screw((p[0], s * (13.8 if p[0] > -96 else 15.0), p[1]), (0, s, 0)), 0.0)
    rod = [(0.0, 3.4), (6.0, 3.4), (6.0, 6.0), (9.0, 6.0)]
    for i in range(6):
        rod += [(10.0 + i * 3.4, 4.6), (10.0 + i * 3.4, 6.0), (11.5 + i * 3.4, 6.0), (11.5 + i * 3.4, 4.6)]
    rod += [(32.0, 4.6), (32.0, 3.4), (60.0, 3.4)]
    add(revolve((-122, 0, 72), (-1, 0, 0), rod, 14, "gun_metal"), 0.0)
    add(slab([(-86, 46), (-86, 124), (-70, 124), (-66, 110), (-66, 46)], 20.5, "gun_dark", 2.4), 0.6)       # the joint to the receiver
    pad = slab([(-194, 120), (-204, 118), (-210, 108), (-210, -6), (-205, -16), (-194, -18)], 17.0, "gun_rubber", 3.0, 2)
    pad = Part(pad, 0.0)
    pad.cut(merge(*[box((-216, -30, z), (-208.6, 30, z + 2.4)) for z in [-2 + 9 * i for i in range(12)]]))
    cheek = slab([(-184, 117.5), (-176, 126), (-118, 128), (-108, 120.5)], 16.5, "gun_rubber")
    chamfer(cheek, rim(cheek, 1, 16.5, lambda m: m.z > 121.0), 4.0, 2)
    cheek = Part(cheek, 0.0)
    cheek.cut(merge(*[prism(rect(-172, y - 0.8, -122, y + 0.8), 126.2, 135.0, "gun_rubber", "xy") for y in (-7.0, -3.5, 0.0, 3.5, 7.0)]))
    # A low rear sight on the deck, for when the reflex sight is off.
    notch = Part(slab([(-70, 122), (-70, 131), (-58, 131), (-50, 122)], 9.0, "gun_dark", 1.2), 0.4)
    notch.cut(box((-80, -2.4, 126.5), (-40, 2.4, 140)), slot="gun_dark")
    for s in sides:
        add(screw((-96, s * 8.0, 122), (0, 0, 1), 2.0), 0.0)
        add(pin((-180, s * 15.0, 108), (0, s, 0), 4.2), 0.0)
        add(pin((200, s * 20.0, 62), (0, s, 0), 3.2), 0.0)
    info["muzzle"] = [round((496.0 + 14.0) * MM, 4), 0.0, round((bore_z + 15.0) * MM, 4)]
    info["origin_shift_mm"] = [14.0, 0.0, 15.0]
    return info


# ----------------------------------------------------------------------------------------------
# The pistol: a heavy slab-sided sidearm with a lamp block under the barrel.
# ----------------------------------------------------------------------------------------------

def build_pistol():
    bore_z = 72.0
    info = {}
    sides = (1, -1)
    w = 15.5

    # Upper: the grey slab that houses the barrel.
    upper = slab([(-66, 54), (-72, 70), (-69, 95), (-34, 95), (-22, 90), (146, 90), (158, 80), (158, 58), (154, 54)], w, "gun_body")
    chamfer(upper, rim(upper, 1, w, lambda m: m.z > 89.0 and -68.5 < m.x < 146.0), 5.5)
    chamfer(upper, rim(upper, 1, w, lambda m: m.x > 146.0 or m.x < -66.0), 2.5)
    upper = Part(upper, 0.6)
    lean = 0.45
    for s in sides:
        upper.cut(*[cutter(para(x, 63, x + 9, 80, lean), s * 5.0, s * w, flare_b=0.5) for x in (66, 84, 102)])
        upper.cut(pocket(rect(-58, 50, 128, 58.0), w, 1.0, s, flare=0.35), slot="gun_body")          # the step along the bottom
        upper.cut(*[pocket(stroke([(x, 61), (x + 24 * lean, 85)], 2.2), w, 1.2, s, flare=0.3) for x in [-58 + 6.2 * i for i in range(6)]],
                  slot="gun_body")
        upper.cut(side_line([(-12, 50), (-12, 68), (46, 68), (55, 50)], w, s))
        upper.cut(*[pocket(para(x, 63, x + 4.2, 80, lean), w, 0.35, s, flare=0.0) for x in (123, 130.5)], slot="gun_accent")
        upper.cut(label(-6, 60.5, 24, 5.2, w, s, 31 + s), slot="gun_dark")
    upper.cut(box((2, -30, 68), (42, -8, 100)))                                    # ejection port: right side and top corner
    upper.cut(bore((158, 0, bore_z), (-1, 0, 0), 9.0, 9.6, 24, 0.6))               # counterbore round the muzzle
    upper.cut(pocket(rect(-14, -3.0, 70, 3.0), 90.0, 1.4, 1, "xy", 0.4), slot="gun_dark")   # sight channel along the top
    upper.cut(*[pocket(rect(x, -6.5, x + 4, 6.5), 90.0, 12.0, 1, "xy", 0.4) for x in (82, 94, 106, 118)])
    screen(upper, (-70.5, 0, 82.5), (0, -1, 0), (-25, 0, 3), 21.0, 15.0, "12", 7.6, bars=6, lit=4)
    # Barrel and chamber, seen through the vents, the port and at the muzzle.
    barrel = Part(revolve((8, 0, bore_z), (1, 0, 0), [(0, 7.2), (52, 7.2), (52, 6.2)] +
                          [p for i in range(13) for p in ((54 + i * 6.0, 6.2), (54 + i * 6.0, 8.2), (57 + i * 6.0, 8.2), (57 + i * 6.0, 6.2))] +
                          [(134, 6.2), (134, 7.4), (150.5, 7.4), (152, 6.4)], 24, "gun_metal"), 0.0)
    barrel.cut(cyl((140, 0, bore_z), (165, 0, bore_z), 4.4, 24))
    add(cbox((3, -13.5, 62), (43, 13.5, 88.4), "gun_metal", 2.0, "x"), 0.4, 1)
    add(cbox((6, -15.0, 76), (16, -13, 84), "gun_dark", 0.8, "y"), 0.0)            # extractor
    info["muzzle"] = [0.160, 0.0, round(bore_z * MM, 4)]
    info["ejection"] = [0.022, -0.016, 0.082]

    # Sights: a notch at the back with two dots, a blade at the front with one.
    rear = Part(slab([(-67, 94), (-67, 101.5), (-54, 101.5), (-50, 94)], 10.0, "gun_dark", 1.2), 0.4)
    rear.cut(box((-70, -2.2, 97.6), (-40, 2.2, 105)), slot="gun_dark")
    for s in sides:
        add(cyl((-67.3, s * 5.4, 98.6), (-66.8, s * 5.4, 98.6), 0.9, 10, "gun_light"), 0.0)
    add(slab([(124, 89), (131, 101.5), (139, 101.5), (141, 89)], 2.0, "gun_dark", 0.5), 0.3, 1)
    add(cyl((128.2, 0, 99.0), (131.6, 0, 99.0), 0.8, 10, "gun_light"), 0.0)
    info["sight"] = {"point": [-0.060, 0.0, 0.1005], "height": 0.1005,
                     "note": "top of the rear sight notch; the sight line runs along +X over the front blade"}

    # Frame with the lamp block under the barrel, black.
    frame = Part(slab([(-54, 56), (-54, 47), (-36, 44), (60, 44), (66, 14), (72, 10), (144, 10), (158, 23), (158, 56)], 14.5, "gun_dark", 2.0), 0.6)
    frame.cut(bore((158, 0, 35.5), (-1, 0, 0), 8.0, 8.2, 24, 0.5))                 # lamp
    frame.cut(bore((158, 0, 50), (-1, 0, 0), 5.0, 2.4, 12, 0.35))                  # laser
    for s in sides:
        frame.cut(pocket([(78, 16), (138, 16), (148, 26), (148, 38), (78, 38)], 14.5, 1.1, s, flare=0.5), slot="gun_dark")
        frame.cut(*[pocket(rect(x, 20, x + 2.4, 34), 13.4, 1.0, s, flare=0.0) for x in [96 + 6 * i for i in range(7)]])
        frame.cut(side_line([(-60, 50.5), (8, 50.5)], 14.5, s))
    add(revolve((150.5, 0, 35.5), (1, 0, 0), [(0, 8.1), (3.0, 8.1), (3.0, 7.2), (0.6, 2.2), (0.6, 0.0)], 24, "gun_metal"), 0.0)   # reflector
    add(revolve((151.0, 0, 35.5), (1, 0, 0), [(0, 2.4), (1.2, 2.4), (2.0, 1.4), (2.0, 0.0)], 12, "gun_glass"), 0.0)
    add(cyl((154.6, 0, 35.5), (155.8, 0, 35.5), 8.1, 24, "gun_glass"), 0.0)
    add(cyl((154.4, 0, 50), (155.2, 0, 50), 2.35, 12, "gun_glass"), 0.0)
    for s in sides:
        add(cbox((68.5, s * 14.5, 24), (75.5, s * 16.4, 36), "gun_accent", 0.8, "y"), 0.3, 1)        # lamp switch
        add(screw((84, s * 13.4, 21), (0, s, 0), 1.7), 0.0)
        add(screw((142, s * 13.4, 33), (0, s, 0), 1.7), 0.0)
        add(pin((50, s * 14.5, 49.5), (0, s, 0), 2.8), 0.0)
        add(pin((-42, s * 14.5, 51), (0, s, 0), 2.4), 0.0)
    # Slide stop and safety, left; the safety's mark.
    add(slab([(14, 46.5), (14, 51.5), (44, 52.5), (48, 49), (44, 46.5)], 1.0, "gun_metal", 0.5, y=15.3), 0.0)
    add(merge(cyl((-30, 14.5, 49), (-30, 17.0, 49), 4.0, 14, "gun_metal"), cbox((-34, 15.4, 47), (-14, 17.4, 51), "gun_metal", 0.8, "y")), 0.0)
    add(cyl((-10, 14.5, 46.8), (-10, 14.9, 46.8), 1.2, 10, "gun_accent"), 0.0)

    # Trigger guard and trigger.
    guard = ring_prism([(10, 46), (10, -3), (64, -3), (75, 3), (75, 13), (63, 46)], [(27.5, 41), (17.0, 3.5), (61, 3.5), (65, 6), (65, 12.5), (60.5, 41)],
                       -6.5, 6.5, "gun_dark")
    chamfer(guard, rim(guard, 1, 6.5), 1.3)
    add(guard, 0.5)
    add(slab([(31, 43), (37, 43), (36, 34), (36.5, 26), (39.5, 18), (37, 16.5), (33.5, 25), (32.2, 34)], 3.2, "gun_metal", 1.0, 2), 0.3, 1)
    for s in sides:
        add(cyl((19, s * 13.5, 29), (19, s * 16.6, 29), 3.6, 14, "gun_metal"), 0.3, 1)      # magazine release

    # Grip, raked 16 degrees, with knurled rubber panels and a floor plate.
    grip = slab([(25, 50), (24, 44)] + curve([(12.5, 4), (9.5, -4), (6, -18), (1.5, -34), (-2.5, -48), (-3, -54)]) + [(0, -60), (-57, -60)] +
                curve([(-58, -54), (-53, -40), (-47, -22), (-42, -4), (-36, 16), (-33, 32), (-36, 40)], 5) + [(-54, 46), (-60, 50), (-60, 56)],
                14.5, "gun_rubber", corners=2.5, corner_segs=3, corner_where=lambda m: m.z < -57.0)
    chamfer(grip, rim(grip, 1, 14.5), 6.0, 4)
    grip = add(grip, 0.0)
    lean = 0.287 / 0.958
    well = lambda z, grow=0.0: (-47.5 + (z + 60.0) * lean - grow, -11.5 + (z + 60.0) * lean + grow)
    grip.cut(prism([(well(-75, 1)[0], -75), (well(-75, 1)[1], -75), (well(30, 1)[1], 30), (well(30, 1)[0], 30)], -10.4, 10.4), slot="gun_dark")
    for s in sides:
        grip_texture(offset([(6, 2), (-6, -48), (-49, -48), (-43.5, -22), (-38, -4), (-29, 26), (13, 26)], 1.5), 12.5, 15.4, s)
    IN_MAGAZINE[0] = True
    body = Part(slab([(well(-62)[0], -62), (well(-62)[1], -62), (well(27)[1], 27), (well(27)[0], 27)], 9.6, "gun_metal", 1.4), 0.4)
    body.cut(box((well(24)[0] + 6, -6.0, 19), (well(24)[1] - 4, 6.0, 32)), slot="gun_dark")
    add(cyl((well(24)[0] + 9, 0, 23.0), (well(24)[1] - 7, 0, 23.0), 4.6, 16, "gun_metal"), 0.3)
    for s in sides:
        body.cut(*[cutter(stadium(well(z)[1] - 17, z - 1.5, well(z)[1] - 10, z + 1.5), s * 8.6, s * 9.6) for z in (-40, -26, -12, 2)], slot="gun_light")
    add(slab([(3, -60), (6, -64), (3, -67.5), (-57, -67.5), (-61, -63), (-59, -60)], 14.5, "gun_dark", 1.5), 0.4)
    add(slab([(3.4, -61.5), (6.6, -64), (4.2, -66.5), (-6, -66.5), (-6, -61.5)], 14.8, "gun_accent", 0.6), 0.0)
    IN_MAGAZINE[0] = False
    info["grip"] = {"rake_degrees": 16.0, "thickness": 0.029, "front_to_back": 0.052, "height": 0.104,
                    "note": "centered on firing palm hollow (0,0,0) after +15mm X / +15mm Z grip-alignment shift"}
    info["left_hand"] = {"point": [-0.004, 0.006, -0.008], "axis": [-0.276, 0.0, -0.961],
                         "note": "support hand wraps flush over firing hand knuckles in Lyra Weaver stance"}
    info["muzzle"] = [round((160.0 + 15.0) * MM, 4), 0.0, round((bore_z + 15.0) * MM, 4)]
    info["origin_shift_mm"] = [15.0, 0.0, 15.0]
    return info


# ----------------------------------------------------------------------------------------------
# Finishing: join, wear loops, shading, UVs, wear colours.
# ----------------------------------------------------------------------------------------------

def ring_points(points, t, tiny=0.0009):
    """Where the corners of one boundary loop of a flat region go when an inner ring is drawn t in
    from the border. The loop runs with the region on its left. A side between two convex corners
    shrinks as the ring moves in; one that would shrink to nothing (the arc a bevel leaves at a
    corner, a short facet of a rounded outline) is dropped, and the corners at its ends share one
    inner point. Returns (which inner point each corner uses, the inner points, for each inner
    point the sides it belongs to), or None if no proper ring is left."""
    n = len(points)
    d = np.roll(points, -1, axis=0) - points                  # side i runs from corner i to corner i + 1
    length = np.linalg.norm(d, axis=1)
    if n < 3:
        return None
    u = d / np.maximum(length, 1e-12)[:, None]
    nothing = [i for i in range(n) if length[i] < 1e-8]       # two corners in one place: a side of no length
    for i in nothing:
        u[i] = u[i - 1]
    normal = np.stack([-u[:, 1], u[:, 0]], axis=1)            # points into the region
    turn_in = np.roll(u, 1, axis=0)[:, 0] * u[:, 1] - np.roll(u, 1, axis=0)[:, 1] * u[:, 0]
    convex = turn_in > -1e-6
    dropped = {i for i in range(n) if length[i] < tiny and convex[i] and convex[(i + 1) % n]} | set(nothing)
    while True:
        long_sides = [i for i in range(n) if i not in dropped]
        if len(long_sides) < 3:
            return None
        owner = np.zeros(n, dtype=np.int32)
        inner, touches = [], []
        for k, side in enumerate(long_sides):                 # the corner (or run of corners) after long side `side`
            following = long_sides[(k + 1) % len(long_sides)]
            mine = [side]
            i = (side + 1) % n
            while True:
                owner[i] = k
                mine.append(i)
                if i == following:
                    break
                i = (i + 1) % n
            touches.append(mine)
            p, q = points[(side + 1) % n] + normal[side] * t, points[following] + normal[following] * t
            cross = u[side][0] * u[following][1] - u[side][1] * u[following][0]
            if abs(cross) < 0.05:
                if float(np.dot(u[side], u[following])) < 0.0:
                    return None
                inner.append((p + q) * 0.5)
            else:
                w = q - p
                inner.append(p + u[side] * ((w[0] * u[following][1] - w[1] * u[following][0]) / cross))
        inner = np.array(inner)
        flipped = [side for k, side in enumerate(long_sides) if float(np.dot(inner[k] - inner[k - 1], u[side])) <= 0.1 * t]
        if not flipped:
            return owner, inner, touches
        dropped.update(flipped)


def point_side_distance(points, starts, sides, side_length):
    """The distance from each point to each side (a start and a vector), as a points x sides array."""
    rel = points[:, None, :] - starts[None, :, :]
    along_side = np.clip(np.sum(rel * sides[None, :, :], axis=2) / side_length[None, :] ** 2, 0.0, 1.0)
    return np.linalg.norm(rel - sides[None, :, :] * along_side[:, :, None], axis=2)


def flat_regions(bm):
    """The mesh's faces gathered into flat patches: neighbours in one plane with one material."""
    seen = set()
    for seed in bm.faces:
        if seed in seen or seed.normal.length < 0.5:
            continue
        region = [seed]
        seen.add(seed)
        stack = [seed]
        while stack:
            face = stack.pop()
            for edge in face.edges:
                if len(edge.link_faces) != 2:
                    continue
                other = edge.link_faces[0] if edge.link_faces[1] is face else edge.link_faces[1]
                if other in seen or other.material_index != seed.material_index or other.smooth != seed.smooth or other.normal.dot(seed.normal) < 0.99995:
                    continue
                seen.add(other)
                region.append(other)
                stack.append(other)
        yield region


def region_loops(region):
    """The boundary of a flat region as closed loops of (vertex, edge), each running with the region on its left."""
    inside = set(region)
    following = {}
    for face in region:
        for loop in face.loops:
            if sum(1 for f in loop.edge.link_faces if f in inside) == 1:
                if loop.vert in following:
                    return None                               # the region touches itself at a point
                following[loop.vert] = (loop.link_loop_next.vert, loop.edge)
    loops = []
    while following:
        start = next(iter(following))
        loop = []
        vert = start
        while True:
            if vert not in following:
                return None
            after, edge = following.pop(vert)
            loop.append((vert, edge))
            vert = after
            if vert is start:
                break
        loops.append(loop)
    return loops


def add_wear_loops(bm, thicknesses=(0.0016, 0.0010, 0.0006)):
    """Gives every flat patch of any size an inner ring of vertices just in from its border (and
    from the border of every opening in it), so the Wear colours, which live on vertices, can tell a
    face's worn rim from its clean middle. The new vertices are marked in the vertex layer "inner"."""
    skip = {slot_index("gun_glass"), slot_index("gun_screen"), slot_index("gun_light")}
    mark = bm.verts.layers.int.new("inner")
    bm.normal_update()
    made = 0
    for region in list(flat_regions(bm)):
        if region[0].material_index in skip or region[0].smooth:      # smooth: a strip of a turned surface, not a face with edges
            continue
        area = sum(f.calc_area() for f in region)
        if area < 8.0e-6:
            continue
        loops = region_loops(region)
        if not loops:
            continue
        perimeter = sum(e.calc_length() for loop in loops for _, e in loop)
        normal = region[0].normal.copy()
        e1, e2 = perpendiculars(normal)
        base = region[0].verts[0].co.dot(normal)
        flats = [np.array([(v.co.dot(e1), v.co.dot(e2)) for v, _ in loop]) for loop in loops]
        starts = np.concatenate(flats)
        sides = np.concatenate([np.roll(flat, -1, axis=0) - flat for flat in flats])
        side_length = np.maximum(np.linalg.norm(sides, axis=1), 1e-12)
        first = np.cumsum([0] + [len(flat) for flat in flats])
        gaps = [[0.0] * len(flats) for _ in flats]             # how near each pair of loops come to each other
        for i in range(len(flats)):
            for j in range(i + 1, len(flats)):
                gap = min(float(point_side_distance(flats[i], starts[first[j]:first[j + 1]], sides[first[j]:first[j + 1]], side_length[first[j]:first[j + 1]]).min()),
                          float(point_side_distance(flats[j], starts[first[i]:first[i + 1]], sides[first[i]:first[i + 1]], side_length[first[i]:first[i + 1]]).min()))
                gaps[i][j] = gaps[j][i] = gap
        loop_area = [abs(float(np.sum(flat[:, 0] * np.roll(flat[:, 1], -1) - np.roll(flat[:, 0], -1) * flat[:, 1]))) * 0.5 for flat in flats]
        outer = max(range(len(flats)), key=lambda i: loop_area[i])
        for t in thicknesses:
            if area / perimeter < 1.1 * t:
                continue
            # A loop gets a ring unless the ring would cross itself, or the loop is too near another for
            # both to have one (then the smaller goes without, and the rim of a small opening crowded
            # by others, say, is left as it is). A ring must also stay clear of any loop without one.
            rings = [ring_points(flat, t) for flat in flats]
            for number, ring in enumerate(rings):
                if ring is None:
                    continue
                owner, inner, touches = ring
                lo, hi = first[number], first[number + 1]
                dist = point_side_distance(inner, starts[lo:hi], sides[lo:hi], side_length[lo:hi])
                for k, mine in enumerate(touches):
                    dist[k, mine] = 1e9
                if not np.all(dist > t * 0.9):
                    rings[number] = None
            changed = True
            while changed:
                changed = False
                for i in range(len(rings)):
                    for j in range(len(rings)):
                        if i == j or rings[i] is None:
                            continue
                        if rings[j] is None and gaps[i][j] < 1.15 * t:
                            rings[i] = None
                            changed = True
                            break
                        if rings[j] is not None and gaps[i][j] < 2.1 * t and loop_area[i] <= loop_area[j]:
                            rings[i] = None
                            changed = True
                            break
            if rings[outer] is None:
                continue
            # Every opening of any size should get its ring too: if one cannot at this thickness, try a
            # thinner ring; with the thinnest, settle for what fits.
            if t != thicknesses[-1] and any(ring is None and loop_area[i] > 6.0e-6 for i, ring in enumerate(rings)):
                continue
            material, smooth = region[0].material_index, region[0].smooth
            new_faces, new_verts, inner_loops, kept = [], [], [], set()
            try:
                for loop, flat, ring in zip(loops, flats, rings):
                    if ring is None:
                        inner_loops.append(([v for v, _ in loop], flat))
                        continue
                    owner, inner, touches = ring
                    verts = []
                    for point in inner:
                        vert = bm.verts.new(e1 * float(point[0]) + e2 * float(point[1]) + normal * base)
                        vert[mark] = 1
                        verts.append(vert)
                    new_verts += verts
                    inner_loops.append((verts, inner))
                    count = len(loop)
                    for i in range(count):
                        j = (i + 1) % count
                        a, b = verts[owner[i]], verts[owner[j]]
                        new_faces.append(bm.faces.new((loop[i][0], loop[j][0], a) if a is b else (loop[i][0], loop[j][0], b, a)))
                if len(inner_loops) == 1:
                    new_faces.append(bm.faces.new(inner_loops[0][0]))
                else:
                    flat_verts = [v for verts, _ in inner_loops for v in verts]
                    for triangle in tessellate_polygon([[Vector((p[0], p[1], 0.0)) for p in inner] for _, inner in inner_loops]):
                        corners = [flat_verts[i] for i in triangle]
                        if len(set(corners)) < 3:
                            continue
                        existing = bm.faces.get(corners)
                        if existing is not None:              # a triangle of the old patch, as it was: it stays
                            kept.add(existing)
                            continue
                        face = bm.faces.new(corners)
                        face.normal_update()
                        if face.normal.dot(normal) < 0.0:
                            face.normal_flip()
                        new_faces.append(face)
            except ValueError:
                for face in new_faces:
                    if face.is_valid:
                        bm.faces.remove(face)
                for vert in new_verts:
                    if vert.is_valid:
                        bm.verts.remove(vert)
                continue
            for face in new_faces:
                face.material_index = material
                face.smooth = smooth
            bmesh.ops.delete(bm, geom=[f for f in region if f not in kept], context="FACES")
            made += 1
            break
    bmesh.ops.delete(bm, geom=[e for e in bm.edges if not e.link_faces], context="EDGES")
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_edges], context="VERTS")
    bm.normal_update()
    return made


def box_project_uvs(mesh):
    """A UV map by box projection: every face is flattened along whichever axis it faces most,
    at 1 UV unit = UV_UNIT_M metres."""
    loops = len(mesh.loops)
    corner_vert = np.empty(loops, dtype=np.int32)
    mesh.loops.foreach_get("vertex_index", corner_vert)
    positions = np.empty(len(mesh.vertices) * 3, dtype=np.float32)
    mesh.vertices.foreach_get("co", positions)
    positions = positions.reshape(-1, 3)[corner_vert] / UV_UNIT_M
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
    uv[:, 0] = np.where(axis == 0, y * sign, np.where(axis == 1, -x * sign, x * sign))
    uv[:, 1] = np.where(axis == 2, y, z)
    layer = mesh.uv_layers.new(name="UVMap") if not mesh.uv_layers else mesh.uv_layers[0]
    layer.data.foreach_set("uv", uv.reshape(-1))


def bake_wear(weapon):
    """The vertex colour layer "Wear", worked out from the mesh's own shape.
    Every vertex looks at the faces round it and round the vertices it reaches along edges shorter
    than 0.9 mm (the rows of one bevel, so a bevelled edge counts as the one fold it is): the widest
    angle between two of those faces is how sharply the surface folds there. 28 degrees or less is
    0, 60 or more is 1. Red (paint chips) takes that where the fold is outward, less if the spot is
    hemmed in by other parts; green (dirt) takes it where the fold is inward, or how hemmed in the
    vertex is (five short rays cast outward: the more hit something within 6 mm, the deeper)."""
    mesh = weapon.data
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bm.verts.ensure_lookup_table()
    bm.normal_update()
    count = len(bm.verts)
    convex = np.zeros(count)
    concave = np.zeros(count)
    for edge in bm.edges:
        if len(edge.link_faces) != 2:
            continue
        angle = edge.calc_face_angle_signed(0.0)
        for vert in edge.verts:
            if angle > 0.0:
                convex[vert.index] += angle
            else:
                concave[vert.index] -= angle
    mark = bm.verts.layers.int.get("inner")
    short = [[] for _ in range(count)]
    for edge in bm.edges:
        if edge.calc_length() < 0.0009 and not (mark and (edge.verts[0][mark] or edge.verts[1][mark])):
            a, b = edge.verts[0].index, edge.verts[1].index
            short[a].append(b)
            short[b].append(a)
    fold = np.zeros(count)
    outward = np.zeros(count)
    for vert in bm.verts:
        cluster = {vert.index}
        frontier = [vert.index]
        for _ in range(3):
            frontier = [n for i in frontier for n in short[i] if n not in cluster]
            cluster.update(frontier)
            if not frontier or len(cluster) > 24:
                break
        normals = {tuple(round(c, 3) for c in f.normal) for i in cluster for f in bm.verts[i].link_faces if f.calc_area() > 1e-9}
        if len(normals) < 2:
            continue
        arr = np.array(list(normals))
        fold[vert.index] = math.acos(float(np.clip((arr @ arr.T).min(), -1.0, 1.0)))
        cv = sum(convex[i] for i in cluster)
        cc = sum(concave[i] for i in cluster)
        outward[vert.index] = cv / (cv + cc) if cv + cc > 1e-9 else 0.0
    sharp = np.clip((fold - math.radians(28.0)) / math.radians(32.0), 0.0, 1.0)
    red = sharp * outward ** 2
    green = sharp * (1.0 - outward) ** 1.5

    skip = {slot_index("gun_glass")}
    solid = bm.copy()
    bmesh.ops.delete(solid, geom=[f for f in solid.faces if f.material_index in skip], context="FACES")
    tree = BVHTree.FromBMesh(solid)
    solid.free()
    hemisphere = [Vector(d).normalized() for d in ((0, 0, 1), (0.8, 0, 0.6), (-0.8, 0, 0.6), (0, 0.8, 0.6), (0, -0.8, 0.6))]
    reach = 0.006
    hemmed = np.zeros(count)
    for vert in bm.verts:
        n = vert.normal
        if n.length < 0.5:
            continue
        e1, e2 = perpendiculars(n)
        start = vert.co + n * 0.0004
        hits = 0.0
        for d in hemisphere:
            hit = tree.ray_cast(start, e1 * d.x + e2 * d.y + n * d.z, reach)
            if hit[0] is not None:
                hits += 1.0 - hit[3] / reach
        hemmed[vert.index] = hits / len(hemisphere)
    bm.free()
    green = np.clip(np.maximum(green, np.clip((hemmed - 0.12) * 1.6, 0.0, 0.7)), 0.0, 1.0)
    red = np.clip(red * (1.0 - np.clip((hemmed - 0.12) * 2.2, 0.0, 1.0)), 0.0, 1.0)

    colours = np.zeros((count, 4), dtype=np.float32)
    colours[:, 0], colours[:, 1], colours[:, 3] = red, green, 1.0
    if "inner" in mesh.attributes:
        mesh.attributes.remove(mesh.attributes["inner"])
    layer = mesh.color_attributes.new("Wear", "FLOAT_COLOR", "POINT")
    layer.data.foreach_set("color", colours.reshape(-1))
    mesh.color_attributes.active_color = layer
    mesh.color_attributes.render_color_index = mesh.color_attributes.find("Wear")
    return {"red_mean": round(float(red.mean()), 3), "green_mean": round(float(green.mean()), 3),
            "red_over_half": round(float((red > 0.5).mean()), 3), "green_over_half": round(float((green > 0.5).mean()), 3)}


def finish_weapon(name, origin_shift_mm=(0.0, 0.0, 0.0), magazine=None):
    """Joins the parts into the one mesh, in metres, with wear loops, shading, UVs and Wear colours.

    magazine: None keeps everything, False leaves the magazine out and True makes only the magazine."""
    if magazine is not None:
        for obj in [o for o in PARTS if bool(o["magazine"]) != magazine]:
            PARTS.remove(obj)
            bpy.data.objects.remove(obj)
    bpy.ops.object.select_all(action="DESELECT")
    for obj in PARTS:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = PARTS[0]
    bpy.ops.object.join()
    weapon = bpy.context.view_layer.objects.active
    PARTS.clear()
    weapon.name = name
    weapon.data.name = name
    bm = bmesh.new()
    bm.from_mesh(weapon.data)
    if any(abs(c) > 1e-6 for c in origin_shift_mm):
        bmesh.ops.translate(bm, vec=Vector(origin_shift_mm), verts=bm.verts)
    bmesh.ops.scale(bm, vec=(MM, MM, MM), verts=bm.verts)
    bmesh.ops.dissolve_degenerate(bm, dist=1e-7, edges=bm.edges)
    loops = add_wear_loops(bm)
    open_edges = sum(1 for e in bm.edges if len(e.link_faces) != 2)
    bm.to_mesh(weapon.data)
    bm.free()
    weapon.data.shade_smooth()
    weapon.data.set_sharp_from_angle(angle=math.radians(38.0))
    apply_modifier(weapon, "WEIGHTED_NORMAL", keep_sharp=True, weight=60, mode="FACE_AREA")
    box_project_uvs(weapon.data)
    wear = bake_wear(weapon)
    weapon.data.calc_loop_triangles()
    used = sorted({SLOTS[p.material_index] for p in weapon.data.polygons}, key=SLOTS.index)
    stats = {"triangles": len(weapon.data.loop_triangles), "vertices": len(weapon.data.vertices), "wear_loops": loops,
             "open_edges": open_edges, "wear": wear, "slots": used}
    return weapon, stats


# ----------------------------------------------------------------------------------------------
# Previews: studio renders with materials that imitate what the game's shader does.
# ----------------------------------------------------------------------------------------------

def preview_material(slot, look):
    material = MATERIALS[slot]
    material.use_nodes = True
    tree = material.node_tree
    tree.nodes.clear()
    new = tree.nodes.new
    out = new("ShaderNodeOutputMaterial")
    shader = new("ShaderNodeBsdfPrincipled")
    tree.links.new(shader.outputs["BSDF"], out.inputs["Surface"])
    base = look["color"]
    if look["glow"] is not None:
        peak = max(look["glow"])
        shader.inputs["Base Color"].default_value = (*base, 1.0)
        shader.inputs["Emission Color"].default_value = (*[c / peak for c in look["glow"]], 1.0)
        shader.inputs["Emission Strength"].default_value = peak / 260.0
        return
    if slot == "gun_glass":
        shader.inputs["Base Color"].default_value = (0.05, 0.16, 0.2, 1.0)
        shader.inputs["Roughness"].default_value = 0.05
        shader.inputs["Alpha"].default_value = 0.28
        material.surface_render_method = "BLENDED"
        return

    def math_node(operation, a, b=None, clamp=False, c=None):
        node = new("ShaderNodeMath")
        node.operation = operation
        node.use_clamp = clamp
        for socket, value in zip(node.inputs, (a, b, c)):
            if value is None:
                continue
            if isinstance(value, (int, float)):
                socket.default_value = value
            else:
                tree.links.new(value, socket)
        return node.outputs[0]

    def mix_colour(factor, a, b):
        node = new("ShaderNodeMix")
        node.data_type = "RGBA"
        for socket, value in ((node.inputs[0], factor), (node.inputs[6], a), (node.inputs[7], b)):
            if isinstance(value, (int, float)):
                socket.default_value = value
            elif isinstance(value, tuple):
                socket.default_value = (*value, 1.0)
            else:
                tree.links.new(value, socket)
        return node.outputs[2]

    wear = new("ShaderNodeAttribute")
    wear.attribute_name = "Wear"
    split = new("ShaderNodeSeparateColor")
    tree.links.new(wear.outputs["Color"], split.inputs[0])
    worn, dirty = split.outputs[0], split.outputs[1]
    coords = new("ShaderNodeTexCoord")
    fine = new("ShaderNodeTexNoise")
    fine.inputs["Scale"].default_value = 420.0
    fine.inputs["Detail"].default_value = 3.0
    tree.links.new(coords.outputs["Object"], fine.inputs["Vector"])
    broad = new("ShaderNodeTexNoise")
    broad.inputs["Scale"].default_value = 45.0
    tree.links.new(coords.outputs["Object"], broad.inputs["Vector"])
    fine_value, broad_value = fine.outputs[0], broad.outputs[0]
    chipped = math_node("MULTIPLY", math_node("MULTIPLY", math_node("SUBTRACT", math_node("MULTIPLY", worn, math_node("ADD", 0.5, math_node("MULTIPLY", fine_value, 0.8))), 0.55), 5.0, True), look["paint"])
    grime = math_node("MULTIPLY", math_node("SUBTRACT", dirty, 0.2, True), 0.75)
    tint = math_node("ADD", 0.86, math_node("MULTIPLY", broad_value, 0.26))
    scale = new("ShaderNodeVectorMath")
    scale.operation = "SCALE"
    scale.inputs[0].default_value = base
    tree.links.new(tint, scale.inputs[3])
    colour = mix_colour(grime, scale.outputs[0], tuple(c * 0.45 + 0.01 for c in base))
    colour = mix_colour(chipped, colour, (0.50, 0.51, 0.53))
    tree.links.new(colour, shader.inputs["Base Color"])
    tree.links.new(math_node("ADD", look["metallic"], math_node("MULTIPLY", chipped, 1.0 - look["metallic"])), shader.inputs["Metallic"])
    rough = math_node("ADD", look["roughness"] - 0.11, math_node("MULTIPLY", fine_value, 0.22))
    rough = math_node("ADD", rough, math_node("MULTIPLY", grime, 0.28))
    rough = math_node("SUBTRACT", rough, math_node("MULTIPLY", chipped, 0.12), True)
    tree.links.new(rough, shader.inputs["Roughness"])


def wear_material():
    material = bpy.data.materials.new("wear_view")
    material.use_nodes = True
    tree = material.node_tree
    tree.nodes.clear()
    out = tree.nodes.new("ShaderNodeOutputMaterial")
    emit = tree.nodes.new("ShaderNodeEmission")
    wear = tree.nodes.new("ShaderNodeAttribute")
    wear.attribute_name = "Wear"
    tree.links.new(wear.outputs["Color"], emit.inputs["Color"])
    tree.links.new(emit.outputs[0], out.inputs["Surface"])
    return material


VIEWS = {
    # name: (camera position, look-at point, lens in mm), metres
    "rifle": {
        "left": ((0.11, 1.75, 0.035), (0.11, 0.0, 0.035), 68),
        "right": ((0.11, -1.75, 0.035), (0.11, 0.0, 0.035), 68),
        "top": ((0.11, 0.0, 1.75), (0.11, 0.0, 0.0), 68),
        "fp": ((-0.34, 0.12, 0.23), (0.70, -0.06, 0.0), 24),
        "rear34": ((-0.78, -0.50, 0.42), (0.06, 0.0, 0.05), 50),
        "front34": ((0.98, 0.62, 0.36), (0.12, 0.0, 0.04), 50),
        "close_receiver": ((-0.24, 0.27, 0.25), (0.03, 0.0, 0.10), 50),
        "close_muzzle": ((0.66, 0.25, 0.17), (0.33, 0.0, 0.08), 50),
        "wear": ((0.11, 1.75, 0.035), (0.11, 0.0, 0.035), 68),
    },
    "pistol": {
        "left": ((0.045, 0.62, 0.017), (0.045, 0.0, 0.017), 66),
        "right": ((0.045, -0.62, 0.017), (0.045, 0.0, 0.017), 66),
        "top": ((0.045, 0.0, 0.62), (0.045, 0.0, 0.0), 70),
        "fp": ((-0.30, 0.085, 0.15), (0.70, -0.05, -0.02), 28),
        "rear34": ((-0.30, -0.22, 0.20), (0.03, 0.0, 0.025), 50),
        "front34": ((0.38, 0.27, 0.15), (0.05, 0.0, 0.02), 50),
        "close_rear": ((-0.17, 0.085, 0.145), (-0.02, 0.0, 0.07), 50),
        "close_front": ((0.25, 0.115, 0.075), (0.10, 0.0, 0.045), 50),
        "wear": ((0.045, 0.62, 0.017), (0.045, 0.0, 0.017), 66),
    },
}


def setup_studio():
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x, scene.render.resolution_y = 1280, 720
    scene.eevee.taa_render_samples = 32
    for key, value in (("use_raytracing", True), ("use_shadows", True)):
        if hasattr(scene.eevee, key):
            setattr(scene.eevee, key, value)
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except TypeError:
        pass
    world = bpy.data.worlds.new("studio")
    world.use_nodes = True
    tree = world.node_tree
    tree.nodes.clear()
    out = tree.nodes.new("ShaderNodeOutputWorld")
    mix = tree.nodes.new("ShaderNodeMixShader")
    path = tree.nodes.new("ShaderNodeLightPath")
    lit = tree.nodes.new("ShaderNodeBackground")
    backdrop = tree.nodes.new("ShaderNodeBackground")
    backdrop.inputs["Color"].default_value = (0.045, 0.047, 0.052, 1.0)
    image_path = os.path.join(bpy.utils.system_resource("DATAFILES"), "studiolights", "world", "studio.exr")
    if os.path.exists(image_path):
        env = tree.nodes.new("ShaderNodeTexEnvironment")
        env.image = bpy.data.images.load(image_path)
        tree.links.new(env.outputs[0], lit.inputs["Color"])
    lit.inputs["Strength"].default_value = 0.55
    tree.links.new(path.outputs["Is Camera Ray"], mix.inputs[0])
    tree.links.new(lit.outputs[0], mix.inputs[1])
    tree.links.new(backdrop.outputs[0], mix.inputs[2])
    tree.links.new(mix.outputs[0], out.inputs["Surface"])
    scene.world = world
    camera_data = bpy.data.cameras.new("Camera")
    camera = bpy.data.objects.new("Camera", camera_data)
    scene.collection.objects.link(camera)
    scene.camera = camera
    lamps = []
    for name, power, size in (("key", 1.0, 1.0), ("fill", 0.35, 1.6), ("rim", 0.8, 0.8)):
        data = bpy.data.lights.new(name, "AREA")
        data.size = size
        lamp = bpy.data.objects.new(name, data)
        scene.collection.objects.link(lamp)
        lamps.append((lamp, power))
    return camera, lamps


def render_previews(weapon, name, out_dir, views, camera, lamps):
    scene = bpy.context.scene
    low = min(v.co.z for v in weapon.data.vertices)
    size = max(v.co.x for v in weapon.data.vertices) - min(v.co.x for v in weapon.data.vertices)
    floor_mesh = bpy.data.meshes.new("floor")
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=30.0)
    bmesh.ops.translate(bm, verts=bm.verts, vec=(0.0, 0.0, low - 0.12 * size))
    bm.to_mesh(floor_mesh)
    bm.free()
    floor_material = bpy.data.materials.new("floor")
    floor_material.use_nodes = True
    floor_shader = floor_material.node_tree.nodes["Principled BSDF"]
    floor_shader.inputs["Base Color"].default_value = (0.035, 0.037, 0.042, 1.0)
    floor_shader.inputs["Roughness"].default_value = 0.75
    floor_mesh.materials.append(floor_material)
    floor = bpy.data.objects.new("floor", floor_mesh)
    scene.collection.objects.link(floor)
    originals = [slot.material for slot in weapon.material_slots]
    wear_view = wear_material()
    for view, (eye, target, lens) in VIEWS[name].items():
        if views is not None and view not in views:
            continue
        eye, target = Vector(eye), Vector(target)
        camera.location = eye
        direction = target - eye
        if abs(direction.normalized().z) > 0.999:
            camera.rotation_euler = (0.0, 0.0, math.radians(180.0))        # straight down, muzzle to the left
        else:
            camera.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        camera.data.lens = lens
        camera.data.clip_start = 0.01
        camera.data.clip_end = 100.0
        # Lights ride with the camera: key up and to one side of it, fill on the other, rim from behind the weapon.
        forward = direction.normalized()
        right = forward.cross(Vector((0, 0, 1))) if abs(forward.z) < 0.99 else Vector((0, 1, 0))
        right.normalize()
        up = right.cross(forward)
        reach = size * 2.2
        spots = (target - forward * reach * 0.7 - right * reach * 0.6 + up * reach * 0.9,
                 target - forward * reach * 0.8 + right * reach * 0.9 + up * reach * 0.1,
                 target + forward * reach * 0.8 + right * reach * 0.4 + up * reach * 0.8)
        for (lamp, power), spot in zip(lamps, spots):
            lamp.location = spot
            lamp.rotation_euler = (target - spot).to_track_quat("-Z", "Y").to_euler()
            lamp.data.size = size * (1.2 if lamp.name != "rim" else 0.7)
            lamp.data.energy = power * 9.0 * reach * reach
        floor.hide_render = view in ("top",)
        for slot, original in zip(weapon.material_slots, originals):
            slot.material = wear_view if view == "wear" else original
        scene.render.filepath = os.path.join(out_dir, f"preview_{name}_{view}.png")
        bpy.ops.render.render(write_still=True)
    for slot, original in zip(weapon.material_slots, originals):
        slot.material = original
    bpy.data.objects.remove(floor)


# ----------------------------------------------------------------------------------------------
# Main.
# ----------------------------------------------------------------------------------------------

BUILDERS = {"pistol": build_pistol, "rifle": build_rifle}
# Every weapon comes whole, with an empty well, and as the magazine alone in the same axes. The game shows
# the last two only while a magazine is being changed.
PIECES = {"": None, "_open": False, "_mag": True}
TRIANGLE_BUDGET = {"pistol": (15000, 40000), "rifle": (30000, 70000), "pistol_open": (15000, 40000), "rifle_open": (30000, 70000),
                   "pistol_mag": (300, 6000), "rifle_mag": (300, 6000)}


def main():
    arguments = sys.argv[sys.argv.index("--") + 1:]
    out_dir = os.path.abspath(arguments[0])
    only = arguments[arguments.index("--only") + 1] if "--only" in arguments else None
    views = arguments[arguments.index("--views") + 1].split(",") if "--views" in arguments else None
    export = "--no-export" not in arguments
    os.makedirs(out_dir, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    make_materials()

    weapons = {}
    report = {
        "comment": "Weapon space, metres: +X toward the muzzle, +Z up, +Y the weapon's left side; the origin is the grip point "
                   "(palm of the firing hand on the grip's centreline, about 3 cm behind and 3.5 cm below the trigger). "
                   "The .glb files are written +Y up, as Blender's exporter does by default.",
        "uv": f"box projection, 1 UV unit = {UV_UNIT_M} m",
        "wear_layer": {"name": "Wear", "exported_as": "COLOR_0", "red": "exposed convex edges (paint chips)", "green": "crevices (dirt)"},
        "materials": {slot: {"color": list(look["color"]), "metallic": look["metallic"], "roughness": look["roughness"],
                             "glow": list(look["glow"]) if look["glow"] else None, "paint": look["paint"], "note": look["note"]}
                      for slot, look in PALETTE.items()},
        "weapons": {},
    }
    for name, builder, magazine in [(base + end, builder, part) for base, builder in BUILDERS.items() for end, part in PIECES.items()]:
        if only and name != only and name not in [only + end for end in PIECES]:
            continue
        started = time.time()
        info = builder()
        shift_mm = tuple(info.get("origin_shift_mm", (0.0, 0.0, 0.0)))
        weapon, stats = finish_weapon(name, origin_shift_mm=shift_mm, magazine=magazine)
        low = [min(v.co[i] for v in weapon.data.vertices) for i in range(3)]
        high = [max(v.co[i] for v in weapon.data.vertices) for i in range(3)]
        print(f"BUILT {name}: {stats} in {time.time() - started:.1f} s; from {[round(v, 3) for v in low]} to {[round(v, 3) for v in high]}")
        budget = TRIANGLE_BUDGET[name]
        if not budget[0] <= stats["triangles"] <= budget[1]:
            print(f"WARNING {name} has {stats['triangles']} triangles, outside {budget}")
        if stats["open_edges"]:
            print(f"WARNING {name} has {stats['open_edges']} edges that do not join exactly two faces")
        entry = {"file": f"{name}.glb", "triangles": stats["triangles"], "vertices": stats["vertices"],
                 "bounds": {"low": [round(v, 4) for v in low], "high": [round(v, 4) for v in high]},
                 "size_m": [round(high[i] - low[i], 4) for i in range(3)],
                 "slots": stats["slots"], "wear": stats["wear"], **info}
        report["weapons"][name] = entry
        weapons[name] = weapon
        if export:
            bpy.ops.object.select_all(action="DESELECT")
            weapon.select_set(True)
            bpy.context.view_layer.objects.active = weapon
            bpy.ops.object.material_slot_remove_unused()
            bpy.ops.export_scene.gltf(filepath=os.path.join(out_dir, f"{name}.glb"), export_format="GLB", use_selection=True,
                                      export_apply=True, export_image_format="NONE", export_yup=True, export_normals=True,
                                      export_texcoords=True, export_materials="EXPORT", export_vertex_color="ACTIVE",
                                      export_all_vertex_colors=False, export_active_vertex_color_when_no_material=True)
        weapon.hide_render = True
    if export:
        with open(os.path.join(out_dir, "report.json"), "w") as handle:
            json.dump(report, handle, indent=2)
        print("REPORT " + json.dumps(report))

    if views != ["none"]:
        for slot, look in PALETTE.items():
            preview_material(slot, look)
        camera, lamps = setup_studio()
        for name, weapon in weapons.items():
            if name not in VIEWS:
                VIEWS[name] = VIEWS[name.split("_")[0]]
            for other in weapons.values():
                other.hide_render = other is not weapon
            render_previews(weapon, name, out_dir, views, camera, lamps)
    print("DONE")


main()
