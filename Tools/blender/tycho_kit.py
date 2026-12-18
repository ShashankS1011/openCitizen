"""The toolkit make_tycho.py builds with: Meridian's toolkit (meridian_kit.py) used as it is, with the
surfaces a base on an airless moon needs added to its table (as anchorage_kit.py does with Highport's),
and helpers for what Tycho Deep is made of: many-sided drums and rings, a glazed dome, tube corridors,
barrel-vaulted modules, regolith berms.

* Tycho space, metres: F forward (north), R right (east), U up; the ground is the plane U = 0.
  (f, r, u) is Blender (-r, -f, u), exactly as for the ship, the outpost and Meridian.
* Everything meridian_kit offers is re-exported from here: builders do `from tycho_kit import *`.
* Azimuths are degrees clockwise from north seen from above: 0 is +F, 90 is +R.
"""

import math

import numpy as np

import meridian_kit as base
from meridian_kit import *                                      # noqa: F401,F403
from meridian_kit import SURFACES, SLOTS, KINDS, TRI_FACTOR, TOP, _collide
from mathutils import Vector

# slot: (preview colour, base colour (linear), metallic, roughness, glow in nits or None, paint 0..1, new?)
TYCHO_SURFACES = {
    "regolith": ((0.43, 0.43, 0.42), (0.20, 0.20, 0.195), 0.00, 0.96, None, 0.0, True),
    "regolith_dark": ((0.28, 0.28, 0.28), (0.10, 0.10, 0.10), 0.00, 0.95, None, 0.0, True),
    "sintered": ((0.21, 0.21, 0.22), (0.07, 0.07, 0.075), 0.00, 0.85, None, 0.0, True),
    "hab_white": ((0.86, 0.86, 0.83), (0.66, 0.66, 0.62), 0.00, 0.50, None, 0.3, True),
    "hab_grey": ((0.60, 0.62, 0.64), (0.36, 0.38, 0.40), 0.05, 0.50, None, 0.3, True),
    "concord_blue": ((0.35, 0.62, 1.00), (0.10, 0.33, 0.90), 0.05, 0.45, None, 1.0, True),
    "deck_pale": ((0.55, 0.56, 0.57), (0.30, 0.31, 0.32), 0.00, 0.60, None, 0.0, True),
    "fabric_blue": ((0.16, 0.28, 0.55), (0.04, 0.10, 0.30), 0.00, 0.90, None, 0.0, True),
    "foil_gold": ((0.85, 0.62, 0.22), (0.80, 0.55, 0.18), 1.00, 0.36, None, 0.0, True),
    "ice": ((0.70, 0.82, 0.90), (0.50, 0.66, 0.76), 0.00, 0.22, None, 0.0, True),
    "grow_light": ((1.00, 0.45, 0.85), (0.40, 0.10, 0.30), 0.0, 0.5, (14000.0, 3500.0, 11000.0), 0.0, True),
    "strip_blue": ((0.45, 0.70, 1.00), (0.00, 0.15, 0.30), 0.0, 0.4, (900.0, 2200.0, 4800.0), 0.0, True),
}
USED_FOR = {
    "regolith": "the berms and mounds banked against the modules: it should match the moon's own ground where the two meet",
    "regolith_dark": "disturbed and compacted regolith: stockpiles, the conveyor's load, joints in the sintered paving, wheel ruts",
    "sintered": "sintered (fused) regolith: the pads, the roads, the blast walls, aprons",
    "hab_white": "the off-white shell of the pressure modules, the dome's frame, the tubes' ribs",
    "hab_grey": "pale grey: plinths, sills, door frames, equipment housings, the mast",
    "concord_blue": "the Concord's blue paint: bands on modules, every fourth tube rib, door surrounds, pad numbers",
    "deck_pale": "the pale indoor floor of every pressurised room and tube",
    "fabric_blue": "blue cloth: bench cushions, stools, the vendor's canopy",
    "foil_gold": "gold thermal foil: tanks, the processing plant's ducts, antenna feeds",
    "ice": "cut blocks of ice from the processing shed",
    "grow_light": "the magenta grow lamps over the hall's planters and in the hydroponics bay",
    "strip_blue": "architectural light in the Concord's blue: wayfinding lines in the corridors, counter edges, lettering",
}
for _name, _value in TYCHO_SURFACES.items():
    SURFACES[_name] = _value
SLOTS[:] = list(SURFACES)

Z = Vector((0.0, 0.0, 1.0))
FLOORS = []          # {name, shape, ...}: every walkable floor, for the report


# ----------------------------------------------------------------------------------------------
# Many-sided drums and rings.
# ----------------------------------------------------------------------------------------------

def at(centre, az_deg, radius, u=0.0):
    """A point `radius` from `centre` (f, r) at an azimuth (0 north, 90 east)."""
    a = math.radians(az_deg)
    return Vector((centre[0] + radius * math.cos(a), centre[1] + radius * math.sin(a), u))


def out_dir(az_deg):
    a = math.radians(az_deg)
    return Vector((math.cos(a), math.sin(a), 0.0))


def poly_radius(apothem, az, n, phase=0.0):
    """The radius at azimuth `az` of a regular n-sided outline that has a flat centred on azimuth `phase`."""
    step = 360.0 / n
    d = (az - phase + step / 2) % step - step / 2
    return apothem / math.cos(math.radians(d))


def poly_breaks(az0, az1, n, phase=0.0):
    """az0, the outline's corners between, az1."""
    step = 360.0 / n
    out = [az0]
    v = phase + step / 2 + math.floor((az0 - phase - step / 2) / step) * step
    while v < az1 - 1e-6:
        if v > az0 + 1e-6:
            out.append(v)
        v += step
    out.append(az1)
    return out


def poly_ring(centre, n, apothem, u, phase=0.0):
    """The corners of a regular n-sided outline."""
    step = 360.0 / n
    radius = apothem / math.cos(math.radians(step / 2))
    return [at(centre, phase + step / 2 + k * step, radius, u) for k in range(n)]


def poly_wall(centre, n, a_in, a_out, az0, az1, u0, u1, slot, inner=None, outer=None, top=None, kind="raw", phase=0.0, collide=None):
    """A wall (or a floor, or a roof) that follows a regular n-sided outline from azimuth az0 to az1:
    the solid between apothems a_in and a_out, from u0 up to u1. `inner`, `outer` and `top` may name
    other slots for those faces."""
    azs = poly_breaks(az0, az1, n, phase)
    for a, b in zip(azs, azs[1:]):
        if b - a < 1e-4:
            continue
        points = []
        for az in (a, b):
            ri, ro = poly_radius(a_in, az, n, phase), poly_radius(a_out, az, n, phase)
            points += [at(centre, az, ri, u0), at(centre, az, ro, u0), at(centre, az, ro, u1), at(centre, az, ri, u1)]
        emit(kind, points, [(0, 1, 2, 3), (7, 6, 5, 4), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)],
             [slot, slot, slot, outer or slot, top or slot, inner or slot])
        if collide:
            chexa(points, tag=collide)


def poly_disc(centre, n, apothem, u0, u1, slot, top=None, bottom=None, kind="raw", phase=0.0, collide=None):
    """A solid n-sided disc; `top` and `bottom` may name other slots for its two faces."""
    low, high = poly_ring(centre, n, apothem, u0, phase), poly_ring(centre, n, apothem, u1, phase)
    faces = [list(range(n)), list(range(2 * n - 1, n - 1, -1))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    emit(kind, low + high, faces, [bottom or slot, top or slot] + [slot] * n)
    if collide:
        cprism(low, (0, 0, u1 - u0), tag=collide)


def ring_loft(rings, slot, kind="raw"):
    """A closed band through a run of closed rings that itself closes on its first ring (a lumpy torus)."""
    count, n = len(rings), len(rings[0])
    points = [Vector(p) for ring in rings for p in ring]
    faces = []
    for s in range(count):
        t = (s + 1) % count
        for i in range(n):
            j = (i + 1) % n
            faces.append((s * n + i, s * n + j, t * n + j, t * n + i))
    emit(kind, points, faces, slot)


def shell_run(a_outer, a_inner, b_outer, b_inner, outer_slot, inner_slot=None, edge_slot=None, kind="raw"):
    """The solid between an outer and an inner open outline (the same number of points each) at end a,
    carried to the matching pair at end b: a length of vaulted shell, a rib, a curved pane."""
    n = len(a_outer)
    inner_slot = inner_slot or outer_slot
    edge_slot = edge_slot or outer_slot
    points = [Vector(p) for p in list(a_outer) + list(a_inner) + list(b_outer) + list(b_inner)]
    faces, slots = [], []
    for i in range(n - 1):
        j = i + 1
        faces += [(i, j, n + j, n + i), (2 * n + i, 2 * n + j, 3 * n + j, 3 * n + i), (i, j, 2 * n + j, 2 * n + i), (n + i, n + j, 3 * n + j, 3 * n + i)]
        slots += [edge_slot, edge_slot, outer_slot, inner_slot]
    faces += [(0, n, 3 * n, 2 * n), (n - 1, 2 * n - 1, 4 * n - 1, 3 * n - 1)]
    slots += [edge_slot, edge_slot]
    emit(kind, points, faces, slots)


def arch(half, wall_h, crown, steps=6, grow=0.0):
    """An arched outline in (y, z), from the foot of one wall over the crown to the foot of the other."""
    pts = [(-half - grow, 0.0)]
    for k in range(steps + 1):
        t = math.pi * (1.0 - k / steps)
        pts.append(((half + grow) * math.cos(t), wall_h + (crown - wall_h + grow) * math.sin(t)))
    pts.append((half + grow, 0.0))
    return pts


def arch_height(half, wall_h, crown, y):
    y = min(abs(y), half)
    return wall_h + (crown - wall_h) * math.sqrt(max(0.0, 1.0 - (y / half) ** 2))


def arch_wall(x, thick, profile, openings=(), slot="hab_white", near=None, far=None, kind="raw"):
    """An end wall filling an arched outline (points (y, z)) at local F = x, `thick` deep toward +F, with
    rectangular openings [(y0, y1, z0, z1)] left out of it (z0 = 0 for a doorway). `near` and `far`
    name the slots of its faces at x and at x + thick."""
    outline = [Vector((x, y, z)) for y, z in profile]
    pieces = []
    edges = sorted(openings)
    if not edges:
        pieces.append(outline)
    else:
        pieces.append(clip_polygon(outline, 1, edges[0][0], True))
        for index, (y0, y1, z0, z1) in enumerate(edges):
            column = clip_polygon(clip_polygon(outline, 1, y0, False), 1, y1, True)
            pieces.append(clip_polygon(column, 2, z1, False))
            if z0 > 0.0:
                pieces.append(clip_polygon(column, 2, z0, True))
            rest = clip_polygon(outline, 1, y1, False)
            if index + 1 < len(edges):
                rest = clip_polygon(rest, 1, edges[index + 1][0], True)
            pieces.append(rest)
    for piece in pieces:
        if len(piece) < 3:
            continue
        n = len(piece)
        points = [Vector(p) for p in piece] + [Vector(p) + Vector((thick, 0, 0)) for p in piece]
        faces = [list(range(n)), list(range(2 * n - 1, n - 1, -1))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
        emit(kind, points, faces, [near or slot, far or slot] + [slot] * n)


def dome(centre, n, apothem, u0, rise, tiers, rng=None, glass="glass", frame="hab_white", accent="concord_blue", phase=0.0, cap=1):
    """A glazed dome on an n-sided ring: a cap of a sphere springing from (apothem, u0) and rising `rise`.
    Flat panes between meridian ribs and ring beams; the top `cap` tiers are a solid crown.
    Returns the function (tier) -> (apothem, u) of the ring beams."""
    sphere = (apothem * apothem + rise * rise) / (2.0 * rise)
    low = u0 + rise - sphere
    theta0 = math.asin(apothem / sphere)

    def level(k):
        theta = theta0 * (1.0 - k / tiers)
        return sphere * math.sin(theta), low + sphere * math.cos(theta)

    step = 360.0 / n
    for k in range(tiers - cap):
        (a0, ua), (a1, ub) = level(k), level(k + 1)
        ring_a, ring_b = poly_ring(centre, n, a0, ua, phase), poly_ring(centre, n, a1, ub, phase)
        for i in range(n):
            j = (i + 1) % n
            quad = [ring_a[i], ring_a[j], ring_b[j], ring_b[i]]
            normal = (quad[1] - quad[0]).cross(quad[3] - quad[0]).normalized()
            mid = (quad[0] + quad[2]) / 2
            if normal.dot(mid - Vector((centre[0], centre[1], low))) > 0:
                normal = -normal
            hexa(quad + [p + normal * 0.03 for p in quad], glass, kind="raw")
            # the ring beam along the pane's foot, the rib up its edge
            radial = (ring_a[i] - Vector((centre[0], centre[1], ring_a[i][2]))).normalized()
            bar(ring_a[i], ring_a[j], 0.13, 0.17, accent if k == 0 else frame, kind="raw", up=(mid - Vector((centre[0], centre[1], low))))
            bar(ring_a[i], ring_b[i], 0.13, 0.2, frame, kind="raw", up=radial + Z * 0.5)
    a_top, u_top = level(tiers - cap)
    ring = poly_ring(centre, n, a_top + 0.12, u_top - 0.1, phase)
    prism(ring, (0, 0, 0.22), frame, kind="raw")
    return level, sphere, low


# ----------------------------------------------------------------------------------------------
# Regolith.
# ----------------------------------------------------------------------------------------------

def berm(path, rng, inner=0.0, crest=2.0, reach=3.6, lip=0.7, slot="regolith", step=2.5, side=1.0, taper=(True, True), wobble=0.22):
    """A bank of regolith along a line of ground points [(f, r)], running out to the left of the line
    (side = 1) or to its right (side = -1): `inner` is how far from the line the bank starts (against
    whatever it is heaped on), `crest` its height there, `lip` the width of its top, `reach` how far its
    toe runs out."""
    pts = [Vector((p[0], p[1], 0.0)) for p in path]
    samples = []
    for a, b in zip(pts, pts[1:]):
        count = max(1, int(round((b - a).length / step)))
        for i in range(count):
            samples.append((a.lerp(b, i / count), (b - a).normalized()))
    samples.append((pts[-1], (pts[-1] - pts[-2]).normalized()))
    rings = []
    total = len(samples)
    for index, (p, along) in enumerate(samples):
        out = Vector((along[1], -along[0], 0.0)) * side
        scale = 1.0
        if taper[0] and index == 0 or taper[1] and index == total - 1:
            scale = 0.12
        elif taper[0] and index == 1 or taper[1] and index == total - 2:
            scale = 0.7
        h = crest * scale * (1.0 + rng.uniform(-wobble, wobble))
        w = reach * (0.5 + 0.5 * scale) * (1.0 + rng.uniform(-wobble, wobble))
        rings.append([p + out * inner - Z * 0.25, p + out * inner + Z * h, p + out * (inner + lip * scale) + Z * (h * rng.uniform(0.9, 1.0)),
                      p + out * (inner + lip * scale + w * 0.55) + Z * (h * rng.uniform(0.3, 0.42)), p + out * (inner + lip * scale + w) - Z * 0.12,
                      p + out * (inner + lip * scale + w) - Z * 0.25])
    loft_solid(rings, slot, kind="smooth")


def mound(centre, radius, height, rng, slot="regolith", n=10):
    """A heap of loose regolith standing on the ground."""
    rings = []
    levels = [(1.0, -0.2), (1.0, 0.0), (0.72, 0.45), (0.38, 0.82), (0.1, 1.0)]
    turn = rng.uniform(0, 360)
    wob = [rng.uniform(0.8, 1.15) for _ in range(n)]
    for scale, lift in levels:
        rings.append([at(centre, turn + 360.0 * i / n, radius * scale * wob[i], height * lift) for i in range(n)])
    loft_solid(rings, slot, kind="smooth")


def boulder(centre, size, rng, slot="regolith_dark"):
    c = Vector((centre[0], centre[1], size * 0.2))
    rings = []
    for lift, scale in ((-0.5, 0.6), (0.0, 1.0), (0.45, 0.7), (0.7, 0.25)):
        turn = rng.uniform(0, 60)
        rings.append([at((c[0], c[1]), turn + 60.0 * i, size * scale * rng.uniform(0.7, 1.1), c[2] + size * lift) for i in range(6)])
    loft_solid(rings, slot, kind="raw")


# ----------------------------------------------------------------------------------------------
# Tube corridors.
# ----------------------------------------------------------------------------------------------

RIB_IN = [(-1.5, 1.0), (-1.5, 1.9), (-1.12, 2.42), (-0.42, 2.7), (0.42, 2.7), (1.12, 2.42), (1.5, 1.9), (1.5, 1.0)]
RIB_OUT = [(-1.82, 1.0), (-1.82, 1.98), (-1.34, 2.68), (-0.5, 3.0), (0.5, 3.0), (1.34, 2.68), (1.82, 1.98), (1.82, 1.0)]
GLASS_IN = [(1.62, 1.0), (1.62, 1.93), (1.2, 2.52), (0.46, 2.82)]
GLASS_OUT = [(1.65, 1.0), (1.65, 1.95), (1.22, 2.55), (0.46, 2.85)]


def tube_rib(x, slot="hab_white", half=0.07):
    shell_run([(x - half, y, z) for y, z in RIB_OUT], [(x - half, y, z) for y, z in RIB_IN],
              [(x + half, y, z) for y, z in RIB_OUT], [(x + half, y, z) for y, z in RIB_IN], slot, kind="raw")


def glazed_tube(p0, p1, rng, name, bay=2.0, lamps=True, blue_every=4, start_rib=True, end_rib=True, floor_slot="deck_pale"):
    """A glazed walkway from p0 to p1 (f, r) on the ground: a floor, waist-high solid walls with a sill
    to lean on, glass from the sill over the shoulders, a solid spine along the crown with a line of
    light under it, ribs every `bay` metres. It collides as a floor, two walls and a roof."""
    a, b = Vector((p0[0], p0[1], 0.0)), Vector((p1[0], p1[1], 0.0))
    length = (b - a).length
    bays = max(1, int(round(length / bay)))
    with placed(a, forward=b - a):
        box((0.0, -1.5, -0.3), (length, 1.5, TOP), floor_slot, kind="raw")
        cbox((0.0, -1.85, -0.3), (length, 1.85, TOP), tag="floor")
        for side in (-1, 1):
            # the waist wall, its plinth outside, its sill
            box((0.0, side * 1.5, -0.3), (length, side * 1.78, 0.96), "hab_white", kind="raw", faces={"-r" if side > 0 else "+r": "hab_white"})
            box((0.0, side * 1.78, -0.3), (length, side * 1.95, 0.3), "hab_grey", kind="raw")
            box((0.0, side * 1.44, 0.96), (length, side * 1.84, 1.02), "hab_grey", kind="raw")
            box((0.0, side * 1.495, 0.06), (length, side * 1.5, 0.16), "strip_blue", kind="raw")
            box((0.0, side * 1.78, 0.62), (length, side * 1.79, 0.8), "concord_blue", kind="raw")
            cbox((0.0, side * 1.5, 0.0), (length, side * 1.85, TUBE_TOP_U), tag="wall")
        # the spine and its light
        box((0.0, -0.5, 2.72), (length, 0.5, 2.98), "hab_white", kind="raw")
        box((0.0, -0.1, 2.69), (length, 0.1, 2.72), "light_white", kind="raw")
        cbox((0.0, -1.85, 2.72), (length, 1.85, TUBE_TOP_U), tag="ceiling")
        for k in range(bays + 1):
            x = length * k / bays
            if (k == 0 and not start_rib) or (k == bays and not end_rib):
                continue
            slot = "concord_blue" if blue_every and k % blue_every == 2 else "hab_white"
            tube_rib(min(max(x, 0.07), length - 0.07), slot)
        for k in range(bays):
            x0, x1 = length * k / bays + 0.07, length * (k + 1) / bays - 0.07
            for side in (-1, 1):
                shell_run([(x0, side * y, z) for y, z in GLASS_OUT], [(x0, side * y, z) for y, z in GLASS_IN],
                          [(x1, side * y, z) for y, z in GLASS_OUT], [(x1, side * y, z) for y, z in GLASS_IN], "glass", kind="raw")
        if lamps:                                             # small blue markers along the plinth outside, every other rib
            for k in range(1, bays, 2):
                x = length * k / bays
                for side in (-1, 1):
                    box((x - 0.09, side * 1.8, 0.3), (x + 0.09, side * 1.93, 0.37), "light_blue", kind="raw")
        # a line down the middle of the floor, and joints
        box((0.0, -0.06, TOP - 0.012), (length, 0.06, TOP + 0.003), "concord_blue", kind="raw")
        for k in range(1, bays):
            x = length * k / bays
            box((x - 0.012, -1.5, TOP - 0.012), (x + 0.012, 1.5, TOP + 0.002), "hab_grey", kind="raw")
    FLOORS.append({"name": name, "kind": "tube", "from": [round(p0[0], 2), round(p0[1], 2)], "to": [round(p1[0], 2), round(p1[1], 2)], "half_width": 1.5, "top": TOP})
    return length


TUBE_TOP_U = 3.0


def portal(centre, facing, width=3.0, height=2.5, slot="hab_grey", accent="concord_blue", depth=0.36, collide=True, jamb=0.42, label=None, label_slot="strip_blue"):
    """A doorway frame standing at `centre` (the middle of its threshold), looking along `facing`:
    two jambs and a lintel with a line of light. The door itself is open (slid away)."""
    with on_wall((centre[0], centre[1], 0.0), facing):
        h = width / 2
        d = depth / 2
        for side in (-1, 1):
            box((side * h, -d, 0.0), (side * (h + jamb), d, height + 0.55), slot, kind="hard")
            box((side * h - 0.004 * side, -d - 0.004, 0.9), (side * (h + 0.012), d + 0.004, 1.05), accent, kind="raw")
            if collide:
                cbox((side * h, -d, 0.0), (side * (h + jamb), d, height + 0.55), tag="wall")
        box((-h - jamb, -d, height), (h + jamb, d, height + 0.55), slot, kind="hard")
        box((-h + 0.2, -d - 0.004, height + 0.02), (h - 0.2, d + 0.004, height + 0.07), "light_white" if not label else accent, kind="raw")
        box((-h, -d, TOP - 0.02), (h, d, TOP + 0.004), "metal_bare", kind="raw")
        if collide:
            cbox((-h - jamb, -d, height), (h + jamb, d, height + 0.55), tag="wall")
    if label:
        # (lettering is dear, about a hundred triangles a letter: one face only, the one the portal looks out of)
        out = Vector((facing[0], facing[1], 0.0)).normalized()
        pixel = min(0.036, (width + 0.3) / text_width(label, 1.0))
        sign(label, (centre[0] + out[0] * (depth / 2), centre[1] + out[1] * (depth / 2), height + 0.3 - 3.5 * pixel), tuple(out), pixel, label_slot, depth=0.012, sink=0.005)


# ----------------------------------------------------------------------------------------------
# Small fittings.
# ----------------------------------------------------------------------------------------------

def spot(role, local, facing, pose="stand", note=""):
    """Records an NPC spot given in the frame being built in."""
    p = world(local)
    d = world_dir((facing[0], facing[1], 0.0))
    note_spot(role, (p[0], p[1], p[2]), (d[0], d[1]), pose=pose, note=note)


def ceiling_panel(lo, hi, slot="light_white", frame="hab_grey", drop=0.05):
    """A luminous panel let into a ceiling whose underside is hi[2]."""
    box((lo[0] - 0.06, lo[1] - 0.06, hi[2] - drop), (hi[0] + 0.06, hi[1] + 0.06, hi[2]), frame, kind="raw")
    box((lo[0], lo[1], hi[2] - drop - 0.012), (hi[0], hi[1], hi[2] - drop + 0.01), slot, kind="raw")


def rail(p0, p1, height=1.08, slot="hab_grey", post="metal_dark", pitch=1.6, glass=False, collide=True, top_w=0.09):
    """A leaning rail (or, with glass, a balustrade) from p0 to p1 (f, r, u at its foot)."""
    p0, p1 = Vector(p0), Vector(p1)
    length = (p1 - p0).length
    if length < 0.05:
        return
    count = max(1, int(round(length / pitch)))
    for i in range(count + 1):
        q = p0.lerp(p1, i / count)
        bar(q, q + Z * (height - 0.03), 0.05, 0.05, post, kind="trim", up=(p1 - p0))
    bar(p0 + Z * (height - 0.025), p1 + Z * (height - 0.025), top_w, 0.05, slot, kind="trim")
    side = (p1 - p0).normalized().cross(Z)
    if glass:
        a, b = p0 + Z * 0.1, p1 + Z * 0.1
        up = Z * (height - 0.2)
        hexa([a - side * 0.008, a + side * 0.008, a + side * 0.008 + up, a - side * 0.008 + up, b - side * 0.008, b + side * 0.008, b + side * 0.008 + up, b - side * 0.008 + up], "glass", kind="raw")
    else:
        bar(p0 + Z * (height * 0.5), p1 + Z * (height * 0.5), 0.03, 0.03, post, kind="raw")
    if collide:
        up = Z * (height + 0.04)
        chexa([p0 - side * 0.05, p0 + side * 0.05, p0 + side * 0.05 + up, p0 - side * 0.05 + up, p1 - side * 0.05, p1 + side * 0.05, p1 + side * 0.05 + up, p1 - side * 0.05 + up], tag="rail")


def bench(p, yaw_deg=0.0, length=2.2, back=True, cushion="fabric_blue", collide=True):
    """A hab bench: a pale box base, a blue cushion 0.47 m up, a low back. It faces +R of its frame."""
    a = math.radians(yaw_deg)
    with placed(p, forward=(math.cos(a), math.sin(a), 0.0)):
        h = length / 2
        box((-h + 0.1, -0.22, 0.0), (h - 0.1, 0.22, 0.36), "hab_grey", kind="trim")
        box((-h, -0.28, 0.36), (h, 0.28, 0.47), cushion, kind="soft")
        box((-h + 0.12, -0.235, 0.05), (h - 0.12, -0.22, 0.09), "strip_blue", kind="raw")
        if back:
            box((-h, -0.36, 0.3), (h, -0.27, 0.92), "hab_white", kind="trim")
            box((-h + 0.05, -0.28, 0.5), (h - 0.05, -0.24, 0.86), cushion, kind="soft")
        if collide:
            cbox((-h, -0.36 if back else -0.28, 0.0), (h, 0.28, 0.92 if back else 0.47), tag="furniture")


def stool(p, seat="fabric_blue", height=0.74):
    f, r, u = p
    cyl((f, r, u), (f, r, u + 0.03), 0.21, "metal_bare", n=10, kind="raw")
    cyl((f, r, u + 0.03), (f, r, u + height - 0.08), 0.035, "metal_bare", n=6, kind="raw")
    cyl((f, r, u + 0.26), (f, r, u + 0.28), 0.15, "hab_grey", n=10, kind="raw")
    cyl((f, r, u + height - 0.08), (f, r, u + height), 0.19, seat, n=10, kind="round")


def crate(lo, hi, slot="hab_grey", band="concord_blue", collide=True, kind="hard"):
    box(lo, hi, slot, kind=kind)
    mid = (lo[2] + hi[2]) / 2
    box((lo[0] - 0.006, lo[1] - 0.006, mid - 0.04), (hi[0] + 0.006, hi[1] + 0.006, mid + 0.04), band, kind="raw")
    if collide:
        cbox(lo, hi, tag="cargo")


def wheel(centre, axis, radius=0.5, width=0.4, hub="hab_grey", n=12):
    """A rover's wire-mesh wheel: a wide dark tyre with a pale hub."""
    c, a = Vector(centre), Vector(axis).normalized()
    revolve(c - a * width / 2, a, [(0.0, radius * 0.84), (width * 0.15, radius), (width * 0.85, radius), (width, radius * 0.84)], "metal_dark", n=n, kind="raw")
    revolve(c - a * (width / 2 + 0.02), a, [(0.0, radius * 0.5), (width + 0.04, radius * 0.5)], hub, n=8, kind="raw")


def dish(centre, aim, diameter, slot="hab_white", back="hab_grey", feed="foil_gold"):
    """A dish antenna whose rim's middle is `centre`, looking along `aim`."""
    c, a = Vector(centre), Vector(aim).normalized()
    r = diameter / 2
    depth = diameter * 0.16
    profile = [(-depth, 0.0), (-depth * 0.92, r * 0.3), (-depth * 0.6, r * 0.62), (-depth * 0.25, r * 0.86), (0.0, r), (0.03, r), (-depth * 0.2, r * 0.84), (-depth * 0.55, r * 0.6), (-depth * 0.86, r * 0.29), (-depth * 0.93, 0.0)]
    revolve(c, a, profile, [back] * 4 + [slot] * 5, n=16, kind="raw")
    e1, e2 = perpendiculars(a)
    tip = c + a * (diameter * 0.32)
    for k in range(3):
        ang = 2 * math.pi * k / 3
        bar(c + (e1 * math.cos(ang) + e2 * math.sin(ang)) * r * 0.92, tip, 0.03, 0.03, back, kind="raw")
    cyl(tip - a * 0.12, tip + a * 0.1, diameter * 0.05, feed, n=8, kind="raw")


def dust_pass(obj, indoors, reach=2.6, strength=0.42):
    """Dust on everything near the ground outside: adds to the Wear layer's green, most at the ground
    and on faces that look up, fading out `reach` metres up. `indoors(f, r)` says where not to; there
    the bake's own wear is turned down instead (a base's rooms are kept clean)."""
    mesh = obj.data
    layer = mesh.color_attributes.get("Wear")
    if layer is None:
        return 0.0
    count = len(mesh.vertices)
    colours = np.empty(count * 4, dtype=np.float32)
    layer.data.foreach_get("color", colours)
    colours = colours.reshape(-1, 4)
    co = np.empty(count * 3, dtype=np.float32)
    mesh.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    normal = np.empty(count * 3, dtype=np.float32)
    mesh.vertices.foreach_get("normal", normal)
    normal = normal.reshape(-1, 3)
    clean = np.zeros(count, dtype=bool)
    names = [slot.name for slot in obj.material_slots]
    skip = {i for i, name in enumerate(names) if name == "glass" or SURFACES[name][4] is not None or name.startswith("regolith")}
    slot_of = np.empty(len(mesh.polygons), dtype=np.int32)
    mesh.polygons.foreach_get("material_index", slot_of)
    starts = np.empty(len(mesh.polygons), dtype=np.int32)
    totals = np.empty(len(mesh.polygons), dtype=np.int32)
    mesh.polygons.foreach_get("loop_start", starts)
    mesh.polygons.foreach_get("loop_total", totals)
    corner_vert = np.empty(len(mesh.loops), dtype=np.int32)
    mesh.loops.foreach_get("vertex_index", corner_vert)
    poly_of_loop = np.repeat(np.arange(len(mesh.polygons)), totals)
    bad = np.isin(slot_of[poly_of_loop], list(skip))
    clean[corner_vert[bad]] = True
    swept = np.zeros(count, dtype=bool)          # the pads and roads are driven on and blown clear: half the dust
    swept[corner_vert[np.isin(slot_of[poly_of_loop], [i for i, name in enumerate(names) if name in ("sintered", "tarmac_paint")])]] = True
    f, r, u = -co[:, 1], -co[:, 0], co[:, 2]
    inside = np.fromiter((indoors(float(a), float(b)) for a, b in zip(f, r)), dtype=bool, count=count)
    fade = np.clip((reach - u) / reach, 0.0, 1.0) * (u > 0.03)
    noise = np.random.default_rng(11).random(count)
    add = fade * fade * strength * (0.55 + 0.45 * noise) * (0.6 + 0.4 * np.clip(normal[:, 2], 0.0, 1.0))
    add[inside | clean] = 0.0
    add[swept] *= 0.45
    # indoors is kept clean: big plain walls that abut one another read as crevices to the bake, so its grime is turned well down there
    colours[inside, 1] *= 0.45
    colours[inside, 0] *= 0.75
    colours[:, 1] = np.clip(colours[:, 1] + add, 0.0, 1.0)
    layer.data.foreach_set("color", colours.reshape(-1))
    return round(float(add.mean()), 4)
