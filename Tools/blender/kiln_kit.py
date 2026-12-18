"""The toolkit make_kiln.py builds with: Tycho Deep's toolkit (tycho_kit.py, itself Meridian's) used as it
is, with the surfaces a mine on a scorched world needs added to its table, and helpers for what the Kiln
is made of: trussed masts, tilted mirrored sun-shades, radiator ranks, ceramic tiling, counters and
shelves, survey marks, cable runs.

* Kiln space, metres: F forward (north), R right (east), U up; the ground is the plane U = 0.
  (f, r, u) is Blender (-r, -f, u), exactly as for the ship, the outpost, Meridian and Tycho Deep.
* Everything tycho_kit offers is re-exported from here: builders do `from kiln_kit import *`.
"""

import math

import tycho_kit as tycho
from tycho_kit import *                                         # noqa: F401,F403
from tycho_kit import SURFACES, SLOTS, TOP, Z, FLOORS, _collide  # noqa: F401
from mathutils import Vector

# slot: (preview colour, base colour (linear), metallic, roughness, glow in nits or None, paint 0..1, new?)
KILN_SURFACES = {
    "regolith_cinder": ((0.42, 0.24, 0.15), (0.21, 0.10, 0.055), 0.00, 0.96, None, 0.0, True),
    "regolith_lava": ((0.10, 0.09, 0.09), (0.030, 0.027, 0.026), 0.00, 0.90, None, 0.0, True),
    "ceramic_white": ((0.90, 0.88, 0.82), (0.74, 0.72, 0.66), 0.00, 0.34, None, 0.2, True),
    "ceramic_scorched": ((0.33, 0.21, 0.14), (0.14, 0.08, 0.05), 0.00, 0.55, None, 0.2, True),
    "shade_mirror": ((0.88, 0.92, 0.96), (0.90, 0.90, 0.88), 1.00, 0.08, None, 0.0, True),
    "lumenite_ore": ((0.07, 0.26, 0.25), (0.02, 0.10, 0.095), 0.10, 0.35, None, 0.0, True),
    "radiator_glow": ((0.66, 0.11, 0.05), (0.20, 0.02, 0.01), 0.0, 0.6, (1500.0, 130.0, 25.0), 0.0, True),
    "lumenite_glow": ((0.25, 0.95, 0.85), (0.0, 0.30, 0.26), 0.0, 0.25, (500.0, 7500.0, 6200.0), 0.0, True),
    "molten_glow": ((1.00, 0.52, 0.10), (0.5, 0.15, 0.0), 0.0, 0.5, (42000.0, 11000.0, 900.0), 0.0, True),
}
USED_FOR = {
    "regolith_cinder": "Cinder's rust-brown dust: the berms banked against the hall and the modules, drifts, the lighter spoil. It should match the world's own ground where the two meet",
    "regolith_lava": "black lava rock: boulders, the dark spoil heaps from the shaft, the ore on the conveyor, joints in the paving",
    "ceramic_white": "white ceramic heat tile: the cladding of everything that stands in the sun (hall block, modules, smelter, store, winch house)",
    "ceramic_scorched": "the same tile burnt brown: copings, corners and rims (the heat-scorched edges), odd tiles in a wall, the smelter's mouth, the shades' rims",
    "shade_mirror": "the polished upper face of the sun-shades and the covered ways' roofs: a mirror (metallic 1, roughness 0.08)",
    "lumenite_ore": "raw lumenite in the rock: dark teal, glassy, not glowing (lumps in the hopper and on the conveyor, samples on the assay counter)",
    "radiator_glow": "the radiator panels' faces: a dull red glow (about 1500 nits)",
    "lumenite_glow": "cut lumenite crystal, which glows teal: the store behind its grille, the assay counter's display case",
    "molten_glow": "melt: the smelter's crucible mouth, the pour channel, hot ingots",
}
for _name, _value in KILN_SURFACES.items():
    SURFACES[_name] = _value
SLOTS[:] = list(SURFACES)

DUST = "regolith_cinder"
LAVA = "regolith_lava"
TILE = "ceramic_white"
BURNT = "ceramic_scorched"
PAVING = "sintered"
JOINT = "regolith_lava"


def rect_floor(name, rect, outdoors=True):
    FLOORS.append({"name": name, "kind": "rect", "f": list(rect["f"]), "r": list(rect["r"]), "top": TOP, "outdoors": outdoors})


def road(name, rect, chamfer="nsew", pitch=5.0):
    """A paved slab of fused basalt with its top at TOP."""
    (f0, f1), (r0, r1) = rect["f"], rect["r"]
    pave(name, f0, f1, r0, r1, chamfer=chamfer, slot=PAVING, joint=JOINT, pitch=pitch, record=False, joint_width=0.05)
    rect_floor(name, rect)


# ----------------------------------------------------------------------------------------------
# Masts and sun-shades.
# ----------------------------------------------------------------------------------------------

def lattice_mast(f, r, height, half=0.8, top_half=0.35, bays=9, slot="hab_grey", accent="hull_accent", footing=1.3, collide=True, u0=0.5, lamp=True):
    """A square trussed mast on a block: four legs, a zigzag of braces on each face, a ring at every bay."""
    box((f - footing, r - footing, -0.3), (f + footing, r + footing, u0), PAVING, kind="raw")
    leg = max(0.07, half * 0.13)
    for sf in (-1, 1):
        for sr in (-1, 1):
            bar((f + sf * half, r + sr * half, u0), (f + sf * top_half, r + sr * top_half, height), leg, leg, slot, kind="raw")
    corners = ((-1, -1), (1, -1), (1, 1), (-1, 1))
    for i in range(bays):
        u_a, u_b = lerp(u0, height, i / bays), lerp(u0, height, (i + 1) / bays)
        s_a, s_b = lerp(half, top_half, i / bays), lerp(half, top_half, (i + 1) / bays)
        for k in range(4):
            a, b = corners[k], corners[(k + 1) % 4]
            first, second = (a, b) if i % 2 == 0 else (b, a)
            bar((f + first[0] * s_a, r + first[1] * s_a, u_a), (f + second[0] * s_b, r + second[1] * s_b, u_b), leg * 0.6, leg * 0.6, slot, kind="raw")
            bar((f + a[0] * s_b, r + a[1] * s_b, u_b), (f + b[0] * s_b, r + b[1] * s_b, u_b), leg * 0.6, leg * 0.6, accent if i % 3 == 2 else slot, kind="raw")
    box((f - top_half - 0.1, r - top_half - 0.1, height), (f + top_half + 0.1, r + top_half + 0.1, height + 0.14), slot, kind="raw")
    if lamp:
        ball((f, r, height + 0.34), 0.16, "light_red", n=6, kind="raw")
    if collide:
        cbox((f - half, r - half, 0.0), (f + half, r + half, min(height, 6.0)), tag="mast")


def sun_shade(low, length, width, tilt, masts, mast_h, yaw=0.0, props=(), name="shade", panel=3.8, truss=True, back=3.4):
    """A tilted reflective sun-shade: a flat canopy of mirror panels (gold foil underneath) whose low edge's
    middle is `low` (f, r, u), rising `tilt` degrees along the plan direction `yaw` (0 = north, 90 = east)
    for `length`, `width` across. It hangs from trussed masts that stand just outside its low edge at the
    offsets `masts` along that edge, by stays from their heads; `props` are (along, across) places where a
    lighter mast props it from below. Returns the world points of its four corners."""
    a, t = math.radians(yaw), math.radians(tilt)
    ahead = Vector((math.cos(a), math.sin(a), 0.0))
    across = Vector((-math.sin(a), math.cos(a), 0.0))
    slope = ahead * math.cos(t) + Z * math.sin(t)
    normal = -ahead * math.sin(t) + Z * math.cos(t)
    origin = Vector(low)
    h = width / 2

    def at_(x, y, z=0.0):
        return origin + slope * x + across * y + normal * z

    nx, ny = max(2, int(round(length / panel))), max(2, int(round(width / panel)))
    with section(name), placed(origin, forward=slope, up=normal):
        # the mirror panels: polished on top, gold foil underneath
        gap = 0.06
        for i in range(nx):
            for j in range(ny):
                x0, x1 = length * i / nx, length * (i + 1) / nx
                y0, y1 = -h + width * j / ny, -h + width * (j + 1) / ny
                box((x0 + gap, y0 + gap, 0.0), (x1 - gap, y1 - gap, 0.07), "foil_gold", kind="raw", faces={"+u": "shade_mirror"})
        # purlins across, ribs up the slope, a burnt rim
        for i in range(nx + 1):
            x = length * i / nx
            box((x - 0.07, -h, -0.2), (x + 0.07, h, 0.0), "hab_grey", kind="raw")
        for j in range(ny + 1):
            y = -h + width * j / ny
            box((0.0, y - 0.06, -0.42), (length, y + 0.06, -0.2), "hab_grey", kind="raw")
        for x0, x1, y0, y1 in ((-0.14, 0.0, -h - 0.14, h + 0.14), (length, length + 0.14, -h - 0.14, h + 0.14), (0.0, length, -h - 0.14, -h), (0.0, length, h, h + 0.14)):
            box((x0, y0, -0.3), (x1, y1, 0.13), BURNT, kind="raw")
        # a trussed spine under the canopy on each mast's line
        if truss:
            for y in masts:
                depth = 1.2
                bar((0.3, y, -depth), (length - 0.3, y, -depth), 0.16, 0.16, "hab_grey", kind="raw", up=(0, 0, 1))
                bays = nx * 2
                for k in range(bays):
                    x0, x1 = lerp(0.3, length - 0.3, k / bays), lerp(0.3, length - 0.3, (k + 1) / bays)
                    lo_, hi_ = (-depth, -0.42) if k % 2 == 0 else (-0.42, -depth)
                    bar((x0, y, lo_), (x1, y, hi_), 0.08, 0.08, "hab_grey", kind="raw", up=(0, 1, 0))
    corners = [at_(0.0, -h), at_(length, -h), at_(length, h), at_(0.0, h)]
    chexa([c - normal * 0.3 for c in corners] + [c + normal * 0.1 for c in corners], tag="shade")
    with section(name + "_masts"):
        for y in masts:
            foot = origin + across * y - ahead * 1.15
            lattice_mast(foot[0], foot[1], mast_h)
            head = Vector((foot[0], foot[1], mast_h))
            # a bracket to the low edge, stays to the canopy, backstays to anchor blocks
            edge = at_(0.0, y, -0.2)
            bar(Vector((foot[0], foot[1], edge[2])), edge, 0.22, 0.3, "hab_grey", kind="raw")
            bar(Vector((foot[0], foot[1], edge[2] - 2.2)), at_(1.6, y, -0.5), 0.12, 0.12, "hab_grey", kind="raw")
            spread = min(width * 0.2, 4.0)
            for x, dy in ((0.5, 0.0), (0.97, 0.0), (0.74, -spread), (0.74, spread), (0.26, -spread), (0.26, spread)):
                bar(head - Z * 0.3, at_(length * x, y + dy, 0.1), 0.05, 0.05, "metal_dark", kind="raw")
            for side in (-1, 1):
                anchor = foot - ahead * back + across * side * 2.6
                box((anchor[0] - 0.55, anchor[1] - 0.55, -0.3), (anchor[0] + 0.55, anchor[1] + 0.55, 0.4), PAVING, kind="raw", faces={"+u": "hull_accent"})
                bar(Vector((anchor[0], anchor[1], 0.4)), head - Z * 0.3, 0.05, 0.05, "metal_dark", kind="raw")
                cbox((anchor[0] - 0.55, anchor[1] - 0.55, 0.0), (anchor[0] + 0.55, anchor[1] + 0.55, 0.4), tag="anchor")
        for x, y in props:
            top = at_(x, y, -0.42)
            lattice_mast(top[0], top[1], top[2], half=0.5, top_half=0.28, bays=6, footing=0.9, lamp=False)
    return corners


# ----------------------------------------------------------------------------------------------
# Radiators.
# ----------------------------------------------------------------------------------------------

def radiator_rank(rect, count, height, name="radiators", feed=None, light=True):
    """A rank of radiator panels standing edge-on to the south: each a thin upright panel in a north-south
    plane, glowing a dull red, between two posts, with header pipes along its top and foot and a manifold
    joining the rank along its south end. `feed` is a ground point the coolant mains run to."""
    (f0, f1), (r0, r1) = rect["f"], rect["r"]
    with section(name):
        for k in range(count):
            r = lerp(r0, r1, k / (count - 1)) if count > 1 else (r0 + r1) / 2
            for f in (f0, f1):
                box((f - 0.3, r - 0.3, -0.3), (f + 0.3, r + 0.3, 0.25), PAVING, kind="raw")
                cyl((f, r, 0.25), (f, r, height + 0.25), 0.09, "hab_grey", n=6, kind="raw")
            cyl((f0 - 0.3, r, 0.75), (f1 + 0.3, r, 0.75), 0.12, "metal_bare", n=6, kind="raw")
            cyl((f0 - 0.3, r, height + 0.05), (f1 + 0.3, r, height + 0.05), 0.12, "metal_bare", n=6, kind="raw")
            box((f0 + 0.12, r - 0.035, 0.9), (f1 - 0.12, r + 0.035, height - 0.1), "radiator_glow", kind="raw")
            bays = max(2, int(round((f1 - f0) / 1.5)))
            for i in range(bays + 1):
                f = lerp(f0 + 0.12, f1 - 0.12, i / bays)
                box((f - 0.04, r - 0.06, 0.85), (f + 0.04, r + 0.06, height - 0.05), "metal_dark", kind="raw")
            box((f0, r - 0.07, height - 0.12), (f1, r + 0.07, height + 0.0), BURNT, kind="raw")
        # the manifold along the south end, on saddles
        pipe([(f0 - 0.3, r0 - 0.6, 0.75), (f0 - 0.3, r1 + 0.6, 0.75)], 0.16, "hull_accent", n=8, kind="raw")
        pipe([(f0 - 0.75, r0 - 0.6, 0.45), (f0 - 0.75, r1 + 0.6, 0.45)], 0.13, "hab_white", n=8, kind="raw")
        for r in (r0 - 0.3, (r0 + r1) / 2 + 0.4, r1 + 0.3):
            box((f0 - 1.0, r - 0.12, -0.2), (f0 - 0.05, r + 0.12, 0.6), PAVING, kind="raw")
        if feed:
            start = Vector((f0 - 0.5, r1 + 0.6 if feed[1] > r1 else r0 - 0.6, 0.45))
            end = Vector((feed[0], feed[1], 0.45))
            knee = Vector((start[0], end[1], 0.45))
            for off, slot, rad in ((0.0, "hull_accent", 0.14), (0.4, "hab_white", 0.11)):
                pipe([start + Vector((off, 0, 0)), knee + Vector((off, 0, 0)), end + Vector((off, 0, 0)), end + Vector((off, 0, 1.4))], rad, slot, n=6, kind="raw")
        cbox((f0 - 1.0, r0 - 0.7, 0.0), (f1 + 0.4, r1 + 0.7, height + 0.2), tag="radiators")
        if light:
            note_light(name, ((f0 + f1) / 2, (r0 + r1) / 2, height * 0.6), colour=(1.0, 0.22, 0.1), lumens=12000, radius=16.0)


# ----------------------------------------------------------------------------------------------
# Ceramic tiling and scorched trim.
# ----------------------------------------------------------------------------------------------

def tiles(a, b, u0, u1, out, rng, size=1.5, burnt=0.08, slot=TILE, proud=0.05):
    """Heat tiles over an upright wall face from ground point a to b (f, r), from u0 up to u1; `out` is
    the way the wall looks. A few are burnt."""
    a3, b3 = Vector((a[0], a[1], 0.0)), Vector((b[0], b[1], 0.0))
    length = (b3 - a3).length
    cols, rows = max(1, int(round(length / size))), max(1, int(round((u1 - u0) / size)))
    clad([a3 + Z * u0, b3 + Z * u0, b3 + Z * u1, a3 + Z * u1], out, rng, slot=slot, alt=((BURNT, burnt),), grid=(cols, rows), height=proud, gap=0.04, sink=0.02, vary=0.0)


def coping(a, b, u, width=0.5, thick=0.16, slot=BURNT):
    """A burnt coping strip along the top of a wall from a to b (f, r) at height u."""
    bar((a[0], a[1], u + thick / 2), (b[0], b[1], u + thick / 2), width, thick, slot, kind="raw")


# ----------------------------------------------------------------------------------------------
# Fit-out.
# ----------------------------------------------------------------------------------------------

def counter(lo, hi, height=1.06, body="hab_white", top="hab_grey", accent="hull_accent", front=None, flush="", kind="hard", collide=True):
    """A counter between two ground corners (f, r): a body, a top that oversails by 5 cm (but not on the
    sides named in `flush`, where it meets a wall or another counter), and on the faces named in `front`
    (some of "nsew") a dark panel, a coloured stripe and a kick strip of light."""
    f0, f1, r0, r1 = min(lo[0], hi[0]), max(lo[0], hi[0]), min(lo[1], hi[1]), max(lo[1], hi[1])
    over = {side: (0.0 if side in flush else 0.05) for side in "nsew"}
    box((f0, r0, TOP - 0.02), (f1, r1, height - 0.05), body, kind=kind)
    box((f0 - over["s"], r0 - over["w"], height - 0.05), (f1 + over["n"], r1 + over["e"], height), top, kind=kind)
    for side in front or "":
        for u0, u1, slot, proud in ((0.72, 0.8, accent, 0.012), (0.09, 0.15, "sign_glow", 0.008), (0.2, 0.66, "interior_dark", 0.006)):
            if side == "n":
                box((f1, r0 + 0.06, u0), (f1 + proud, r1 - 0.06, u1), slot, kind="raw")
            elif side == "s":
                box((f0 - proud, r0 + 0.06, u0), (f0, r1 - 0.06, u1), slot, kind="raw")
            elif side == "e":
                box((f0 + 0.06, r1, u0), (f1 - 0.06, r1 + proud, u1), slot, kind="raw")
            else:
                box((f0 + 0.06, r0 - proud, u0), (f1 - 0.06, r0, u1), slot, kind="raw")
    if collide:
        cbox((f0 - over["s"], r0 - over["w"], 0.0), (f1 + over["n"], r1 + over["e"], height), tag="counter")


def fascia(a, b, name, facing, u0=2.72, u1=3.22, ceiling=3.4, slot="decal_dark", glow="sign_glow", accent="hull_accent", thick=0.1, lamps="light_warm"):
    """A name board hung from the ceiling over a counter, from a to b (f, r), read from the side `facing` (f, r)."""
    a3, b3 = Vector((a[0], a[1], 0.0)), Vector((b[0], b[1], 0.0))
    out = Vector((facing[0], facing[1], 0.0)).normalized()
    length = (b3 - a3).length
    bar(a3 + Z * (u0 + u1) / 2, b3 + Z * (u0 + u1) / 2, thick, u1 - u0, slot, kind="trim")
    bar(a3 + Z * (u0 - 0.03) + out * 0.01, b3 + Z * (u0 - 0.03) + out * 0.01, thick + 0.04, 0.06, accent, kind="raw")
    for t in (0.06, 0.94):
        p = a3.lerp(b3, t)
        bar(p + Z * u1, p + Z * ceiling, 0.05, 0.05, "metal_dark", kind="raw", up=out)
    if lamps:
        for t in (0.2, 0.5, 0.8):
            p = a3.lerp(b3, t) - out * 0.35
            box((p[0] - 0.22, p[1] - 0.22, u0 - 0.1), (p[0] + 0.22, p[1] + 0.22, u0 - 0.04), "metal_dark", kind="raw")
            box((p[0] - 0.17, p[1] - 0.17, u0 - 0.125), (p[0] + 0.17, p[1] + 0.17, u0 - 0.1), lamps, kind="raw")
            bar(p + Z * (u0 - 0.04), p + Z * ceiling, 0.03, 0.03, "metal_dark", kind="raw", up=out)
    mid = (a3 + b3) / 2 + out * (thick / 2)
    pixel = min(0.062, (length - 0.4) / text_width(name, 1.0))
    sign(name, (mid[0], mid[1], (u0 + u1) / 2 - 3.5 * pixel), (out[0], out[1], 0.0), pixel, glow, depth=0.015, sink=0.0)


def terminal(p, facing):
    """A desk screen on a stalk at p (on a counter's top), its face turned toward `facing` (f, r)."""
    d = Vector((facing[0], facing[1], 0.0)).normalized()
    p = Vector(p)
    box((p[0] - 0.07, p[1] - 0.07, p[2]), (p[0] + 0.07, p[1] + 0.07, p[2] + 0.03), "metal_dark", kind="raw")
    box((p[0] - 0.02, p[1] - 0.02, p[2] + 0.03), (p[0] + 0.02, p[1] + 0.02, p[2] + 0.2), "metal_dark", kind="raw")
    with placed(p + Z * 0.33, forward=(d + Z * 0.3).normalized()):
        box((-0.025, -0.25, -0.16), (0.015, 0.25, 0.16), "hab_grey", kind="trim")
        box((0.015, -0.225, -0.135), (0.021, 0.225, 0.135), "screen", kind="raw")


def board(x0, x1, z0, z1, rng, y=0.0, rows=5, slot="screen", other="sign_glow", depth=0.07):
    """A display board on the wall being built on (kit.on_wall frame): a dark frame with rows of glowing bars like text."""
    box((x0, y, z0), (x1, y + depth, z1), "decal_dark", kind="trim")
    step = (z1 - z0 - 0.16) / rows
    for i in range(rows):
        z = z1 - 0.08 - (i + 0.5) * step
        x = x0 + 0.1
        while x < x1 - 0.3:
            w = rng.uniform(0.15, 0.55)
            if x + w > x1 - 0.1:
                break
            box((x, y + depth, z - step * 0.28), (x + w, y + depth + 0.006, z + step * 0.28), slot if rng.random() < 0.75 else other, kind="raw")
            x += w + rng.uniform(0.06, 0.25)


def shelves(x0, x1, rng, goods="boxes", levels=(0.5, 1.1, 1.7, 2.3), depth=0.42, top=2.85, edge="sign_glow"):
    """Shelving against the wall being built on (kit.on_wall frame), stocked with bottles, parts, boxes or ore."""
    for x in (x0, (x0 + x1) / 2, x1):
        box((x - 0.03, 0.0, 0.0), (x + 0.03, depth, top), "metal_dark", kind="raw")
    for u in levels:
        box((x0, 0.0, u - 0.04), (x1, depth, u), "hab_grey", kind="raw")
        box((x0 + 0.05, depth - 0.03, u - 0.06), (x1 - 0.05, depth, u - 0.04), edge, kind="raw")
        x = x0 + 0.1
        while x < x1 - 0.3:
            if goods == "bottles":
                if rng.random() < 0.85:
                    hgt = rng.uniform(0.2, 0.34)
                    slot = rng.choice(("glass_tower_pale", "hull_accent", "canvas_awning", "hab_white", "plant_dark", "produce", "foil_gold", "brass"))
                    cyl((x + 0.045, depth * 0.55, u), (x + 0.045, depth * 0.55, u + hgt), 0.04, slot, n=6, kind="raw")
                x += 0.1 + rng.uniform(0.03, 0.1)
                continue
            w = rng.uniform(0.3, 0.7)
            if x + w > x1 - 0.08:
                break
            roll = rng.random()
            if goods == "parts":
                if roll < 0.4:
                    cyl((x + w / 2, depth * 0.5, u), (x + w / 2, depth * 0.5, u + rng.uniform(0.2, 0.4)), w * 0.36, rng.choice(("metal_bare", "metal_dark", "hab_grey")), n=8, kind="raw", radius1=w * rng.uniform(0.2, 0.36))
                elif roll < 0.85:
                    box((x, 0.08, u), (x + w, depth - 0.06, u + rng.uniform(0.15, 0.38)), rng.choice(("hab_grey", "hab_white", "hull_accent", "hazard", "metal_dark")), kind="raw")
            elif goods == "ore":
                if roll < 0.8:
                    box((x, 0.06, u), (x + w, depth - 0.05, u + 0.12), "metal_dark", kind="raw")
                    box((x + 0.04, 0.1, u + 0.12), (x + w - 0.04, depth - 0.09, u + rng.uniform(0.18, 0.3)), rng.choice(("lumenite_ore", "lumenite_ore", "regolith_lava", "lumenite_glow")), kind="raw")
            elif roll < 0.88:
                slot = rng.choice(("hab_white", "canvas_awning", "cargo_teal", "hab_grey", "canvas_light", "hull_accent", "cargo_rust", "hazard"))
                box((x, 0.08, u), (x + w, depth - 0.06, u + rng.uniform(0.2, 0.45)), slot, kind="raw")
            x += w + rng.uniform(0.05, 0.25)


def pendant(p, drop=0.9, slot="light_warm", radius=0.26):
    """A lamp hung from the ceiling point p."""
    f, r, u = p
    cyl((f, r, u - drop + 0.2), (f, r, u), 0.015, "metal_dark", n=4, kind="raw")
    revolve((f, r, u - drop), Z, [(0.0, radius), (0.16, radius * 0.45), (0.2, radius * 0.2)], "hull_accent", n=10, kind="raw")
    cyl((f, r, u - drop - 0.012), (f, r, u - drop + 0.002), radius * 0.8, slot, n=10, kind="raw")


def mess_bench(f0, f1, r, seat="canvas_awning"):
    """A backless bench along f at r: a seat 0.47 m up on two box legs."""
    box((f0, r - 0.26, 0.39), (f1, r + 0.26, 0.47), seat, kind="soft")
    box((f0 + 0.04, r - 0.22, 0.33), (f1 - 0.04, r + 0.22, 0.39), "hab_grey", kind="raw")
    for f in (f0 + 0.35, f1 - 0.35):
        box((f - 0.06, r - 0.2, TOP - 0.02), (f + 0.06, r + 0.2, 0.33), "metal_dark", kind="raw")
    cbox((f0, r - 0.26, 0.0), (f1, r + 0.26, 0.47), tag="furniture")


def ore_heap(centre, radius, height, rng, slot=LAVA, glints=3):
    """A heap of broken rock with a few lumps of raw lumenite showing."""
    mound(centre, radius, height, rng, slot=slot, n=9)
    for _ in range(glints):
        a, d = rng.uniform(0, 2 * math.pi), rng.uniform(0.2, 0.6) * radius
        u = height * (1.0 - d / radius) * 0.85
        ball((centre[0] + d * math.cos(a), centre[1] + d * math.sin(a), u), rng.uniform(0.14, 0.24), "lumenite_ore", n=6, kind="raw", squash=0.7)


# ----------------------------------------------------------------------------------------------
# Out on the ground.
# ----------------------------------------------------------------------------------------------

def survey_marker(p, rng, lamp="light_amber"):
    """A survey mark: a banded staff on a tripod with a prism and a small lamp."""
    f, r = p
    turn = rng.uniform(0, 120)
    head = Vector((f, r, 1.25))
    for k in range(3):
        foot = at((f, r), turn + 120.0 * k, 0.6, 0.0)
        bar(foot, head, 0.04, 0.04, "hab_grey", kind="raw")
    for i in range(4):
        cyl((f, r, 1.2 + i * 0.3), (f, r, 1.5 + i * 0.3), 0.035, "hull_accent" if i % 2 == 0 else "hab_white", n=5, kind="raw")
    box((f - 0.09, r - 0.09, 2.4), (f + 0.09, r + 0.09, 2.56), "glass_tower_pale", kind="raw")
    ball((f, r, 2.66), 0.07, lamp, n=6, kind="raw")


def stake(p, rng, height=1.1):
    """A claim stake with a pennant."""
    f, r = p
    cyl((f, r, -0.1), (f, r, height), 0.03, "hab_grey", n=5, kind="raw")
    a = rng.uniform(0, 2 * math.pi)
    d = Vector((math.cos(a), math.sin(a), 0.0))
    top = Vector((f, r, height))
    prism([top - Z * 0.02, top - Z * 0.3, top + d * 0.42 - Z * 0.16], (d[1] * 0.012, -d[0] * 0.012, 0.0), "hull_accent", kind="raw")


def cable_run(points, radius=0.05, slot="rubber", posts=0.0, post_slot="hab_grey"):
    """A cable (or a pipe) along a line of points; with `posts`, a short post under every point that is that high or higher."""
    pipe([Vector(p) for p in points], radius, slot, n=6, kind="raw")
    if posts:
        for p in points:
            if p[2] >= posts - 1e-6:
                box((p[0] - 0.08, p[1] - 0.08, -0.1), (p[0] + 0.08, p[1] + 0.08, p[2] - radius * 0.5), post_slot, kind="raw")


def lamp_post(p, height=4.2, slot="light_amber", arm=(0.0, 0.0), kind_name=None, lumens=24000, radius=18.0, colour=(1.0, 0.72, 0.35)):
    """A plain lamp on a pole; `arm` (f, r) reaches out over what it lights."""
    f, r = p
    box((f - 0.2, r - 0.2, -0.2), (f + 0.2, r + 0.2, 0.2), PAVING, kind="raw")
    cyl((f, r, 0.2), (f, r, height), 0.06, "hab_grey", n=6, kind="raw")
    head = Vector((f + arm[0], r + arm[1], height))
    if arm != (0.0, 0.0):
        bar((f, r, height - 0.05), head - Z * 0.05, 0.07, 0.07, "hab_grey", kind="raw")
    box((head[0] - 0.22, head[1] - 0.22, height - 0.02), (head[0] + 0.22, head[1] + 0.22, height + 0.1), "metal_dark", kind="raw")
    box((head[0] - 0.17, head[1] - 0.17, height - 0.05), (head[0] + 0.17, head[1] + 0.17, height - 0.02), slot, kind="raw")
    cbox((f - 0.2, r - 0.2, 0.0), (f + 0.2, r + 0.2, height), tag="post")
    if kind_name:
        note_light(kind_name, (head[0], head[1], height - 0.4), colour=colour, lumens=lumens, radius=radius)
