"""Meridian's spaceport: three landing pads on terraces of different heights with their markings,
edge lights, blast deflectors, service gantries, fuel arms and flood masts; the ramps and stairs
down to the promenade; the promenade itself; the service lanes with the fuel store and the
shipworks hangar; the control tower and the transit terminal that stand either side of the concourse."""

import math

from mathutils import Vector

import meridian_kit as kit
import meridian_plan as plan
from meridian_kit import (TOP, balustrade, ball, band, bar, box, cbox, chexa, cloft, cyl, floor_text, hexa, hose, lerp, note_light, note_spot,
                          paint_box, paint_line, paint_ring, pave, pipe, placed, prism, ramp, revolve, ring_frame, section, sign, stairs, text)
from meridian_parts import (Z, bench, bollard, bowser, car, cone, container, flood_mast, kiosk, lamp_standard, planter, sign_pylon, tree, tree_pit, tug, yaw_frame, bin_)
from meridian_towers import circle, entrance, lift, mast, parapet, rect, roof_plant, tower, edge_strip, shrink, comb

FOOTPRINTS = []


def footprint(name, f0, f1, r0, r1):
    FOOTPRINTS.append({"name": name, "polygon": [[round(f0, 2), round(r0, 2)], [round(f1, 2), round(r0, 2)], [round(f1, 2), round(r1, 2)], [round(f0, 2), round(r1, 2)]]})


# ----------------------------------------------------------------------------------------------
# Terraces.
# ----------------------------------------------------------------------------------------------

def terrace(name, spec, rng):
    (f0, f1), (r0, r1), top = spec["f"], spec["r"], spec["top"]
    box((f0, r0, -0.6), (f1, r1, top), "concrete", kind="raw", faces={"+u": "concrete"})
    cbox((f0, r0, -0.6), (f1, r1, top), tag="terrace")
    kit.SLABS.append({"name": name, "f": [f0, f1], "r": [r0, r1], "top": top})
    footprint(name, f0, f1, r0, r1)
    # Joints on the top, a pale coping round the edge, a line of light under the coping.
    f = f0 + 6.0
    while f < f1 - 1.0:
        box((f - 0.02, r0 + 0.5, top - 0.012), (f + 0.02, r1 - 0.5, top + 0.003), "concrete_dark", kind="raw")
        f += 6.0
    r = r0 + 6.0
    while r < r1 - 1.0:
        box((f0 + 0.5, r - 0.02, top - 0.012), (f1 - 0.5, r + 0.02, top + 0.003), "concrete_dark", kind="raw")
        r += 6.0
    ring_frame([(f0 - 0.12, r0 - 0.12, top - 0.3), (f1 + 0.12, r0 - 0.12, top - 0.3), (f1 + 0.12, r1 + 0.12, top - 0.3), (f0 - 0.12, r1 + 0.12, top - 0.3)],
               [(f0 + 0.45, r0 + 0.45, top - 0.3), (f1 - 0.45, r0 + 0.45, top - 0.3), (f1 - 0.45, r1 - 0.45, top - 0.3), (f0 + 0.45, r1 - 0.45, top - 0.3)],
               (0, 0, 0.304), "concrete_light", kind="raw")
    ring_frame([(f0 - 0.03, r0 - 0.03, top - 0.48), (f1 + 0.03, r0 - 0.03, top - 0.48), (f1 + 0.03, r1 + 0.03, top - 0.48), (f0 - 0.03, r1 + 0.03, top - 0.48)],
               [(f0 + 0.1, r0 + 0.1, top - 0.48), (f1 - 0.1, r0 + 0.1, top - 0.48), (f1 - 0.1, r1 - 0.1, top - 0.48), (f0 + 0.1, r1 - 0.1, top - 0.48)],
               (0, 0, 0.12), "strip_cyan", kind="raw")
    # Buttress ribs and a dark footing on the faces.
    ring_frame([(f0 - 0.1, r0 - 0.1, 0.0), (f1 + 0.1, r0 - 0.1, 0.0), (f1 + 0.1, r1 + 0.1, 0.0), (f0 - 0.1, r1 + 0.1, 0.0)],
               [(f0 + 0.1, r0 + 0.1, 0.0), (f1 - 0.1, r0 + 0.1, 0.0), (f1 - 0.1, r1 - 0.1, 0.0), (f0 + 0.1, r1 - 0.1, 0.0)], (0, 0, 0.3), "concrete_dark", kind="raw")
    if top > 1.5:
        for (a, b, n) in (((f0, r0), (f1, r0), (0, -1)), ((f0, r1), (f1, r1), (0, 1)), ((f0, r0), (f0, r1), (-1, 0))):
            length = math.dist(a, b)
            count = int(length / 6.5)
            for i in range(count + 1):
                t = i / count
                q = Vector((lerp(a[0], b[0], t), lerp(a[1], b[1], t), 0.0))
                nn = Vector((n[0], n[1], 0.0))
                along = Vector((b[0] - a[0], b[1] - a[1], 0.0)).normalized() * 0.2
                hexa([q - along, q + along, q + along + nn * 0.55, q - along + nn * 0.55,
                      q - along + Z * (top - 0.55), q + along + Z * (top - 0.55), q + along + nn * 0.14 + Z * (top - 0.55), q - along + nn * 0.14 + Z * (top - 0.55)], "concrete_light", kind="raw")


def edge_light(p, slot="light_blue", size=0.16):
    revolve((p[0], p[1], p[2] - 0.01), Z, [(0.0, size), (0.035, size * 0.8), (0.05, size * 0.45)], ["metal_dark", slot, slot], n=6, kind="raw")


def pad_markings(pad, rng):
    """The pad: a dark landing surface set into the terrace, ringed and numbered, lights round its edge."""
    cf, cr = pad["centre"]
    size = pad["size"]
    h = size / 2
    top = plan.TERRACES[pad["terrace"]]["top"]
    k = size / 64.0
    band(cf - h, cf + h, cr - h, cr + h, "asphalt", top=top, thick=0.005)
    t = top + 0.005
    for inset, width, slot in ((0.5, 0.45, "tarmac_paint"), (1.6, 0.15, "tarmac_paint")):
        a = h - inset
        for p0, p1 in (((cf - a, cr - a), (cf + a, cr - a)), ((cf + a, cr - a), (cf + a, cr + a)), ((cf + a, cr + a), (cf - a, cr + a)), ((cf - a, cr + a), (cf - a, cr - a))):
            paint_line(p0, p1, width, slot=slot, top=t)
    for sf in (-1, 1):                                    # corner brackets
        for sr in (-1, 1):
            c = (cf + sf * (h - 3.2), cr + sr * (h - 3.2))
            paint_line(c, (c[0] - sf * 5.0 * k - sf * 1.0, c[1]), 0.6, slot="tarmac_yellow", top=t)
            paint_line(c, (c[0], c[1] - sr * 5.0 * k - sr * 1.0), 0.6, slot="tarmac_yellow", top=t)
    big, small = 20.0 * k + 2.0, 5.0 * k + 1.5
    paint_ring((cf, cr), big, 0.7 * k + 0.3, slot="tarmac_yellow", n=64, top=t)
    paint_ring((cf, cr), big - 1.6, 0.15, slot="tarmac_paint", n=64, top=t)
    paint_ring((cf, cr), small, 0.4, slot="tarmac_paint", n=32, top=t)
    for i in range(24):                                   # ticks between the rings, long ones on the axes
        a = 2 * math.pi * i / 24
        long = i % 6 == 0
        d = (math.cos(a), math.sin(a))
        r_in = small + 0.8 if long else big - (4.0 * k + 1.0)
        paint_line((cf + d[0] * r_in, cr + d[1] * r_in), (cf + d[0] * (big - 1.6), cr + d[1] * (big - 1.6)), 0.3 if long else 0.18, slot="tarmac_paint", top=t)
    paint_line((cf - small + 0.6, cr), (cf + small - 0.6, cr), 0.3, top=t)
    paint_line((cf, cr - small + 0.6), (cf, cr + small - 0.6), 0.3, top=t)
    # Chevrons on the nose side (south), the pad's number on the north side, read from the approach.
    for i in range(3):
        f = cf - big - 2.0 - i * 1.8 * (0.6 + 0.4 * k)
        if f < cf - h + 2.4:
            break
        w = (3.5 - i * 0.6) * (0.5 + 0.5 * k)
        paint_line((f, cr), (f + w * 0.6, cr - w), 0.5, slot="tarmac_yellow", top=t)
        paint_line((f, cr), (f + w * 0.6, cr + w), 0.5, slot="tarmac_yellow", top=t)
    pixel = 0.42 * k + 0.2
    number_f = cf + big + (h - big - 7 * pixel) / 2 - 0.4
    floor_text(pad["label"], (cf + big + (h - big) / 2 - 3.5 * pixel, cr - h * 0.62, t), (1, 0), pixel, "tarmac_paint", depth=0.003)
    floor_text(pad["label"], (cf + big + (h - big) / 2 - 3.5 * pixel, cr + h * 0.62, t), (1, 0), pixel, "tarmac_paint", depth=0.003)
    # The walk from where a ramp comes down to the pad's north edge.
    foot = cf + plan.SHIP_RAMP_FOOT
    for side in (-1.3, 1.3):
        f = foot + 2.0
        while f < cf + h - 1.0:
            paint_line((f, cr + side), (min(f + 1.6, cf + h - 0.6), cr + side), 0.15, slot="tarmac_paint", top=t)
            f += 2.6
    # Edge lights: blue along the sides, amber at the corners, green down the centre line toward the approach.
    count = int(size / 4.0)
    for i in range(count + 1):
        e = -h + size * i / count
        slot = "light_amber" if i in (0, count) else "light_blue"
        for p in ((cf + e, cr - h - 0.35), (cf + e, cr + h + 0.35), (cf - h - 0.35, cr + e), (cf + h + 0.35, cr + e)):
            edge_light((p[0], p[1], top), slot)
    for i in range(1, int(h / 4.0)):
        edge_light((cf - small - i * 4.0 * (h - small) / h, cr, t), "light_green", size=0.12)
        edge_light((cf, cr - small - i * 4.0 * (h - small) / h, t), "light_white", size=0.1)
        edge_light((cf, cr + small + i * 4.0 * (h - small) / h, t), "light_white", size=0.1)
    for _ in range(int(5 * k) + 2):
        a, d = rng.uniform(0, 2 * math.pi), rng.uniform(0.0, big * 0.8)
        kit.stain((cf + d * math.cos(a), cr + d * math.sin(a)), rng.uniform(0.8, 2.2) * (0.6 + 0.4 * k), rng, slot="decal_dark", top=t + 0.002)


# ----------------------------------------------------------------------------------------------
# Port equipment.
# ----------------------------------------------------------------------------------------------

def deflector(a, b, top, height=4.2, lean=1.5, toward=(1.0, 0.0)):
    """A blast deflector from a to b (f, r) on a terrace: raked plates leaning away from the pad (`toward` points at the pad)."""
    a3, b3 = Vector((a[0], a[1], top)), Vector((b[0], b[1], top))
    length = (b3 - a3).length
    along = (b3 - a3) / length
    back = -Vector((toward[0], toward[1], 0.0)).normalized()
    count = max(1, int(round(length / 4.0)))
    for i in range(count):
        p, q = a3.lerp(b3, i / count) + along * 0.06, a3.lerp(b3, (i + 1) / count) - along * 0.06
        up = back * lean + Z * height
        thick = (Z * lean - back * height).normalized() * 0.14
        hexa([p, q, q + thick, p + thick, p + up, q + up, q + up + thick, p + up + thick], "facade_grey", kind="raw")
        for k in range(1, 4):                              # ribs across the face
            s = k / 4
            hexa([p + up * s - thick * 0.5, q + up * s - thick * 0.5, q + up * s - thick * 0.5 + up * 0.04, p + up * s - thick * 0.5 + up * 0.04,
                  p + up * s, q + up * s, q + up * s + up * 0.04, p + up * s + up * 0.04], "facade_dark", kind="raw")
        mid = (p + q) / 2
        bar(mid + up * 0.92 + thick, mid + back * (lean + 1.7), 0.14, 0.14, "facade_dark", kind="raw")
        bar(mid + up * 0.45 + thick, mid + back * (lean + 1.7) + Z * 0.1, 0.1, 0.1, "facade_dark", kind="raw")
        box(tuple(mid + back * (lean + 1.4) - along * 0.25), tuple(mid + back * (lean + 2.0) + along * 0.25 + Z * 0.2), "concrete_light", kind="raw")
    for end in (a3, b3):
        hexa([end - along * 0.07, end + along * 0.07, end + along * 0.07 + back * (lean + 1.2), end - along * 0.07 + back * (lean + 1.2),
              end - along * 0.07 + back * lean + Z * height, end + along * 0.07 + back * lean + Z * height, end + along * 0.07 + back * (lean + 0.2) + Z * height, end - along * 0.07 + back * (lean + 0.2) + Z * height],
             "hazard", kind="raw")
    chexa([a3, b3, b3 + back * (lean + 0.5), a3 + back * (lean + 0.5), a3 + back * lean + Z * height, b3 + back * lean + Z * height, b3 + back * (lean + 0.5) + Z * height, a3 + back * (lean + 0.5) + Z * height], tag="deflector")


def gantry(p, toward, height=17.0, arm=13.0, rng=None, swing=1, lamp=True):
    """A service gantry: a lattice tower with a lift, a top deck and a service arm parked along the pad's edge.
    `p` is its middle on the terrace; `toward` points at the pad."""
    with placed(p, forward=(toward[0], toward[1], 0.0)):
        w = 1.7
        box((-w - 0.3, -w - 0.3, 0.0), (w + 0.3, w + 0.3, 0.25), "concrete_light", kind="hard")
        for sf in (-1, 1):
            for sr in (-1, 1):
                box((sf * w - 0.14, sr * w - 0.14, 0.25), (sf * w + 0.14, sr * w + 0.14, height), "facade_white", kind="raw")
        levels = int(height / 3.4)
        for k in range(1, levels + 1):
            u = height * k / levels
            for sr in (-1, 1):
                bar((-w, sr * w, u - 0.1), (w, sr * w, u - 0.1), 0.12, 0.2, "facade_white", kind="raw")
                bar((sr * w, -w, u - 0.1), (sr * w, w, u - 0.1), 0.12, 0.2, "facade_white", kind="raw")
                lo = height * (k - 1) / levels + (0.25 if k == 1 else 0.0)
                flip = (k % 2 == 0)
                bar((-w if flip else w, sr * w, lo), (w if flip else -w, sr * w, u - 0.2), 0.08, 0.08, "facade_grey", kind="raw")
                bar((sr * w, -w if flip else w, lo), (sr * w, w if flip else -w, u - 0.2), 0.08, 0.08, "facade_grey", kind="raw")
        box((-0.9, -0.9, 0.25), (0.9, 0.9, height + 1.6), "facade_dark", kind="raw")          # the lift core
        box((0.9, -0.5, 0.3), (0.94, 0.5, 2.4), "glass_tower_pale", kind="raw")
        box((0.9, -0.08, 2.6), (0.96, 0.08, height), "strip_cyan", kind="raw")
        box((-w - 0.6, -w - 0.6, height), (w + 0.9, w + 0.6, height + 0.18), "floor_grate", kind="raw")
        for a, b in (((-w - 0.6, -w - 0.6), (w + 0.9, -w - 0.6)), ((w + 0.9, -w - 0.6), (w + 0.9, w + 0.6)), ((w + 0.9, w + 0.6), (-w - 0.6, w + 0.6)), ((-w - 0.6, w + 0.6), (-w - 0.6, -w - 0.6))):
            balustrade((a[0], a[1], height + 0.18), (b[0], b[1], height + 0.18), glass=False, pitch=1.8, collide=False)
        # The arm: a boxed truss parked along the pad's edge (it swings out over the pad when a ship is in).
        u = height * 0.62
        s = swing
        for dz in (0.0, 1.3):
            for dx in (-0.6, 0.6):
                bar((dx + 1.2, 0.0, u + dz), (dx + 1.2, s * arm, u + dz), 0.12, 0.12, "facade_white", kind="raw")
        bays = int(arm / 1.6)
        for i in range(bays + 1):
            y = s * arm * i / bays
            for dx in (-0.6, 0.6):
                bar((dx + 1.2, y, u), (dx + 1.2, y, u + 1.3), 0.07, 0.07, "facade_grey", kind="raw")
            bar((0.6, y, u), (1.8, y, u), 0.07, 0.07, "facade_grey", kind="raw")
            if i < bays:
                y1 = s * arm * (i + 1) / bays
                bar((0.6, y, u), (0.6, y1, u + 1.3), 0.06, 0.06, "facade_grey", kind="raw")
                bar((1.8, y1, u), (1.8, y, u + 1.3), 0.06, 0.06, "facade_grey", kind="raw")
        box((0.5, s * arm - 0.9 * s, u - 0.9), (1.9, s * arm + 0.5 * s, u + 1.5), "facade_white", kind="hard")
        box((1.9, s * arm - 0.6 * s, u - 0.5), (1.96, s * arm + 0.2 * s, u + 0.9), "hazard", kind="raw")
        box((0.7, s * arm * 0.3, u + 1.36), (1.7, s * arm * 0.8, u + 1.44), "strip_cyan", kind="raw")
        for j, y in enumerate((s * arm * 0.45, s * arm * 0.75)):
            hose([(1.2, y, u), (1.25, y + 0.1, u - 2.5), (1.5, y - 0.2 * s, u - 5.0), (1.35, y, u - 6.2)], 0.07, slot="rubber", n=6)
            cyl((1.35, y, u - 6.5), (1.35, y, u - 6.2), 0.12, "metal_bare", n=6, kind="raw")
        ball((0.0, 0.0, height + 1.85), 0.16, "light_red", n=6, kind="raw")
        box((w + 0.6, -0.5, height - 0.35), (w + 0.9, 0.5, height - 0.05), "light_white", kind="raw")
        cbox((-w - 0.3, -w - 0.3, 0.0), (w + 0.3, w + 0.3, height + 1.2), tag="gantry")
        cbox((0.5, min(0, s * arm), u - 0.2), (1.9, max(0, s * arm), u + 1.5), tag="gantry")
        if lamp:
            note_light("apron_lamp", (w + 1.4, 0.0, height - 0.6), colour=(1.0, 0.96, 0.9), lumens=40000, radius=30.0)


def fuel_arm(p, toward, rng=None):
    """A fuelling arm folded on its pedestal at the pad's edge: two pipes hinged at an elbow, a counterweight, a hose."""
    with placed(p, forward=(toward[0], toward[1], 0.0)):
        box((-0.6, -0.6, 0.0), (0.6, 0.6, 0.2), "hazard", kind="hard")
        cyl((0, 0, 0.2), (0, 0, 2.6), 0.22, "facade_white", n=10, kind="round")
        cyl((0, 0, 2.6), (0, 0, 2.9), 0.3, "facade_dark", n=10, kind="round")
        pipe([(0, 0, 2.75), (-0.4, 0, 4.4), (-1.0, 0, 6.0)], 0.13, "facade_white", n=8, kind="raw")
        pipe([(-1.0, 0, 6.0), (0.6, 0, 4.2), (1.3, 0, 2.0)], 0.11, "facade_white", n=8, kind="raw")
        ball((-1.0, 0, 6.0), 0.22, "facade_dark", n=8, kind="raw")
        bar((0.0, 0, 2.75), (0.9, 0, 2.2), 0.12, 0.12, "facade_dark", kind="raw")
        box((0.8, -0.3, 1.8), (1.3, 0.3, 2.3), "facade_dark", kind="hard")
        cyl((1.3, 0, 1.6), (1.3, 0, 2.05), 0.15, "metal_bare", n=8, kind="raw")
        revolve((0.25, 0.0, 1.3), (0, 1, 0), [(-0.03, 0.2), (0.03, 0.2), (0.03, 0.15), (-0.03, 0.15)], "hull_accent", n=10, kind="raw", loop=True)
        pipe([(0, -0.3, 0.5), (0, -0.9, 0.5), (0, -0.9, 0.12), (-2.2, -0.9, 0.12)], 0.09, "metal_bare", n=6, kind="raw")
        box((-0.2, 0.24, 1.0), (0.2, 0.3, 1.5), "screen", kind="raw")
        cbox((-0.6, -0.6, 0.0), (0.6, 0.6, 2.9), tag="post")


def low_wall(a, b, top, height=1.1, thick=0.35, slot="concrete_light", light=True):
    """A solid parapet along a terrace edge from a to b (f, r)."""
    a3, b3 = Vector((a[0], a[1], top)), Vector((b[0], b[1], top))
    bar(a3 + Z * height / 2, b3 + Z * height / 2, thick, height, slot, kind="raw")
    bar(a3 + Z * (height + 0.04), b3 + Z * (height + 0.04), thick + 0.1, 0.08, "facade_grey", kind="raw")
    side = (b3 - a3).normalized().cross(Z) * thick / 2
    chexa([a3 - side, a3 + side, a3 + side + Z * height, a3 - side + Z * height, b3 - side, b3 + side, b3 + side + Z * height, b3 - side + Z * height], tag="wall")


# ----------------------------------------------------------------------------------------------
# The three terraces with their pads, and the ways down.
# ----------------------------------------------------------------------------------------------

def access_ramp(top, r_start, way, rise, f_mid=-52.0, width=4.0):
    """A ramp along the terrace's north face from r_start, falling toward `way` (+1 east, -1 west). Returns its far end r."""
    length = rise / plan.RAMP_SLOPE
    ramp((f_mid, r_start, top), (0, way), width, rise, length)
    f_out = f_mid + width / 2 - 0.12
    balustrade((f_out, r_start, top), (f_out, r_start + way * length, TOP))
    return r_start + way * length


def access_stairs(top, r_start, way, rise, f_mid=-52.0, width=4.0):
    run = stairs((f_mid, r_start, top), (0, way), width, rise, tread=0.3)
    f_out = f_mid + width / 2 - 0.12
    balustrade((f_out, r_start, top), (f_out, r_start + way * run, TOP), collide=True)
    return r_start + way * run


def landing(top, r0, r1, f0=-54.0, f1=-50.0):
    box((f0, r0, -0.3), (f1, r1, top), "concrete", kind="raw", faces={"+u": "concrete_light"})
    cbox((f0, r0, -0.3), (f1, r1, top), tag="terrace")
    balustrade((f1 - 0.12, r0, top), (f1 - 0.12, r1, top))


def build_terraces(rng):
    with section("terraces"):
        for name, spec in plan.TERRACES.items():
            terrace(name, spec, rng)
    with section("pads"):
        for pad in plan.PADS:
            pad_markings(pad, rng)


def build_access(rng):
    """Stairs, ramps and landings in the strip along the terraces' north faces, and the edges of the terraces."""
    t1, t2, t3 = (plan.TERRACES[k] for k in ("t1", "t2", "t3"))
    f_edge = -54.0
    with section("access"):
        # t1: wide stairs in the middle, a landing and a ramp at each end of them.
        top = t1["top"]
        s0, s1 = plan.ACCESS["t1"]["stairs"]
        stairs((f_edge, (s0 + s1) / 2, top), (1, 0), s1 - s0, top - TOP, tread=0.4)
        for r in (-4.0, 4.0):                                          # handrails dividing the flight
            balustrade((f_edge + 0.1, r, top), (f_edge + 2.8, r, TOP), glass=False, pitch=1.4, collide=False)
        for r in (s0 - 0.1, s1 + 0.1):
            balustrade((f_edge + 0.1, r, top), (-50.12, r, top))
        for (l0, l1), (r_start, way) in zip(plan.ACCESS["t1"]["landings"], plan.ACCESS["t1"]["ramps"]):
            landing(top, l0, l1)
            access_ramp(top, r_start, way, top - TOP)
        for a, b in (((f_edge + 0.15, t1["r"][0] + 0.2), (f_edge + 0.15, -16.0)), ((f_edge + 0.15, 16.0), (f_edge + 0.15, t1["r"][1] - 0.2))):
            balustrade((a[0], a[1], top), (b[0], b[1], top))
        # t2 and t3: a landing, the ramp toward the concourse, stairs the other way.
        for name, t in (("t2", t2), ("t3", t3)):
            top = t["top"]
            acc = plan.ACCESS[name]
            l0, l1 = acc["landing"]
            landing(top, l0, l1)
            access_ramp(top, acc["ramp"][0], acc["ramp"][1], top - TOP)
            access_stairs(top, acc["stairs"][0], acc["stairs"][1], top - TOP)
            balustrade((f_edge + 0.15, t["r"][0] + 0.2, top), (f_edge + 0.15, l0, top))
            balustrade((f_edge + 0.15, l1, top), (f_edge + 0.15, t["r"][1] - 0.2, top))
        # The other edges: solid parapets.
        for name, t in plan.TERRACES.items():
            (f0, f1), (r0, r1), top = t["f"], t["r"], t["top"]
            low_wall((f0 + 0.2, r0 + 0.2), (f0 + 0.2, r1 - 0.2), top)
            low_wall((f0 + 0.2, r0 + 0.2), (f1 - 0.2, r0 + 0.2), top)
            low_wall((f0 + 0.2, r1 - 0.2), (f1 - 0.2, r1 - 0.2), top)


def build_equipment(rng):
    t1, t2, t3 = (plan.TERRACES[k] for k in ("t1", "t2", "t3"))
    p1, p2, p3 = plan.PADS
    with section("deflectors"):
        deflector((t1["f"][0] + 4.4, -30.0), (t1["f"][0] + 4.4, 30.0), t1["top"], toward=(1, 0))
        deflector((-128.0, t1["r"][0] + 4.2), (-100.0, t1["r"][0] + 4.2), t1["top"], toward=(0, 1), height=3.6)
        deflector((-128.0, t1["r"][1] - 4.2), (-100.0, t1["r"][1] - 4.2), t1["top"], toward=(0, -1), height=3.6)
        deflector((t2["f"][0] + 4.2, -94.0), (t2["f"][0] + 4.2, -58.0), t2["top"], toward=(1, 0), height=3.6)
        deflector((-100.0, t2["r"][0] + 4.2), (-80.0, t2["r"][0] + 4.2), t2["top"], toward=(0, 1), height=3.6)
        deflector((t3["f"][0] + 4.2, 58.0), (t3["f"][0] + 4.2, 94.0), t3["top"], toward=(1, 0), height=3.6)
        deflector((-100.0, t3["r"][1] - 4.2), (-80.0, t3["r"][1] - 4.2), t3["top"], toward=(0, -1), height=3.6)
    with section("gantries"):
        gantry((-82.0, t1["r"][0] + 3.6, t1["top"]), (0, 1), height=19.0, arm=14.0, rng=rng, swing=1)
        gantry((-84.0, t1["r"][1] - 3.6, t1["top"]), (0, -1), height=19.0, arm=14.0, rng=rng, swing=1)
        gantry((-72.0, t2["r"][0] + 3.6, t2["top"]), (0, 1), height=13.0, arm=8.0, rng=rng, swing=1)
        gantry((-72.0, t3["r"][1] - 3.6, t3["top"]), (0, -1), height=13.0, arm=8.0, rng=rng, swing=-1)
        fuel_arm((-70.0, t1["r"][0] + 4.2, t1["top"]), (0, 1))
        fuel_arm((-96.0, t1["r"][1] - 4.2, t1["top"]), (0, -1))
        fuel_arm((-92.0, t2["r"][1] - 3.6, t2["top"]), (0, -1))
        fuel_arm((-92.0, t3["r"][0] + 3.6, t3["top"]), (0, 1))
        # Fuel mains along the terrace faces, lifting to each arm.
        for t, r, sign_ in ((t1, t1["r"][0], -1), (t1, t1["r"][1], 1)):
            pipe([(-136.0, r + sign_ * 0.5, 0.5), (-60.0, r + sign_ * 0.5, 0.5)], 0.16, "facade_white", n=6, kind="raw")
            pipe([(-136.0, r + sign_ * 0.9, 0.35), (-60.0, r + sign_ * 0.9, 0.35)], 0.1, "hull_accent", n=6, kind="raw")
            for f in range(-130, -60, 10):
                box((f - 0.15, r + sign_ * 0.2 if sign_ > 0 else r - 1.2, 0.0), (f + 0.15, r + 1.2 if sign_ > 0 else r - 0.2, 0.3), "concrete_light", kind="raw")
    with section("pad_lights"):
        for t, pad, heads, lum in ((t1, p1, 3, 110000), (t2, p2, 2, 80000), (t3, p3, 2, 80000)):
            (f0, f1), (r0, r1), top = t["f"], t["r"], t["top"]
            corners = [(f0 + 1.6, r0 + 1.6), (f0 + 1.6, r1 - 1.6), (f1 - 5.5, r0 + 1.6), (f1 - 5.5, r1 - 1.6)]
            for i, c in enumerate(corners):
                flood_mast((c[0], c[1], top), pad["centre"], height=18.0 if pad is p1 else 13.0, heads=heads, lumens=lum, radius=60.0 if pad is p1 else 42.0,
                           record=(pad is p1) or i in (0, 3))
    with section("terrace_gear"):
        # Things standing on the terraces' margins (never on the pads).
        tug((-62.0, 31.0, t1["top"]), 90.0, carts=3, rng=rng)
        container((-59.5, -33.0, t1["top"]), 0.0, slot="facade_white")
        container((-59.5, -26.2, t1["top"]), 0.0, slot="fabric_teal")
        container((-59.5, -29.6, t1["top"]), 0.0, slot="facade_grey", u0=2.6, collide=False)
        for c in ((-62.5, -22.0), (-62.5, -20.6), (-63.6, 33.0), (-60.4, 33.0)):
            cone((c[0], c[1], t1["top"]))
        tug((-60.5, -70.0, t2["top"]), 0.0, carts=1, rng=rng)
        container((-59.0, 92.0, t3["top"]), 90.0, slot="facade_white")
        note_spot("worker", (-60.2, 26.0, t1["top"]), (-1, -0.2), note="ground crew by the baggage tug on the main terrace")
        note_spot("worker", (-72.0, -88.5, t2["top"]), (0.2, 1), note="ground crew at the foot of pad 2's gantry")
        note_spot("mechanic", (-74.0, 68.0, t3["top"]), (-1, 0.4), note="a shipyard fitter looking over pad 3")
        for pad, t in ((p1, t1), (p2, t2), (p3, t3)):      # a status pylon where the walk leaves each pad
            cf, cr = pad["centre"]
            sign_pylon((cf + pad["size"] / 2 + 3.0, cr + 4.0, t["top"]), 90.0, ["PAD " + pad["label"], "MERIDIAN"], height=3.2, width=1.1)


def power_cart(p, yaw_deg):
    """A ground power cart: a white box on four small wheels with a cable drum and a lit panel."""
    with yaw_frame(p, yaw_deg):
        box((-0.9, -0.55, 0.25), (0.9, 0.55, 1.15), "facade_white", kind="hard")
        box((-0.92, -0.57, 0.6), (0.92, 0.57, 0.72), "hazard", kind="raw")
        box((0.3, 0.55, 0.75), (0.75, 0.56, 1.05), "screen", kind="raw")
        box((-0.7, 0.55, 0.8), (0.1, 0.565, 1.0), "decal_dark", kind="raw")
        revolve((-0.5, 0.0, 1.45), (0, 1, 0), [(-0.3, 0.3), (-0.26, 0.3), (-0.26, 0.12), (0.26, 0.12), (0.26, 0.3), (0.3, 0.3)], "metal_dark", n=10, kind="raw")
        revolve((-0.5, 0.0, 1.45), (0, 1, 0), [(-0.24, 0.24), (0.24, 0.24)], "hull_accent", n=10, kind="raw")
        bar((0.9, 0.0, 0.45), (1.6, 0.0, 0.45), 0.05, 0.05, "metal_dark", kind="raw")
        for x in (-0.6, 0.6):
            for y in (-0.5, 0.5):
                cyl((x, y - 0.06, 0.16), (x, y + 0.06, 0.16), 0.16, "rubber", n=8, kind="raw")
        cbox((-0.9, -0.55, 0.0), (0.9, 0.55, 1.4), tag="vehicle")


def pad_console(p, yaw_deg):
    """The marshal's console at a pad's edge: a pedestal with a hooded screen and a beacon."""
    with yaw_frame(p, yaw_deg):
        box((-0.35, -0.3, 0.0), (0.35, 0.3, 0.1), "hazard", kind="hard")
        box((-0.25, -0.18, 0.1), (0.25, 0.18, 1.0), "facade_dark", kind="hard")
        hexa([(-0.36, -0.22, 1.0), (0.36, -0.22, 1.0), (0.36, 0.22, 1.0), (-0.36, 0.22, 1.0), (-0.36, -0.05, 1.42), (0.36, -0.05, 1.42), (0.36, 0.22, 1.3), (-0.36, 0.22, 1.3)], "facade_white", kind="hard")
        hexa([(-0.3, -0.225, 1.04), (0.3, -0.225, 1.04), (0.3, -0.215, 1.04), (-0.3, -0.215, 1.04), (-0.3, -0.07, 1.38), (0.3, -0.07, 1.38), (0.3, -0.06, 1.38), (-0.3, -0.06, 1.38)], "screen", kind="raw")
        cyl((0.28, 0.15, 1.3), (0.28, 0.15, 1.75), 0.02, "metal_bare", n=4, kind="raw")
        ball((0.28, 0.15, 1.8), 0.07, "light_amber", n=6, kind="raw")
        cbox((-0.36, -0.3, 0.0), (0.36, 0.3, 1.4), tag="furniture")


def build_port_dressing(rng):
    """Smaller things about the port: the pads' numbers on the terraces' south faces, consoles and carts on the margins."""
    t1, t2, t3 = (plan.TERRACES[k] for k in ("t1", "t2", "t3"))
    with section("port_dressing"):
        for t, pad, pixel in ((t1, plan.PADS[0], 0.1), (t2, plan.PADS[1], 0.3), (t3, plan.PADS[2], 0.2)):
            for r in (pad["centre"][1] - (t["r"][1] - t["r"][0]) * 0.3, pad["centre"][1] + (t["r"][1] - t["r"][0]) * 0.3):
                sign(pad["label"], (t["f"][0] - 0.02, r, t["top"] * 0.5 - pixel * 3.5), (-1, 0, 0), pixel, "strip_cyan", depth=0.04, sink=0.02)
        for pad, t in zip(plan.PADS, (t1, t2, t3)):
            cf, cr = pad["centre"]
            h = pad["size"] / 2
            pad_console((cf + h + 2.2, cr - 5.0, t["top"]), 180.0)
            power_cart((cf + h + 3.4, cr - h * 0.55, t["top"]), 90.0)
            for k in range(3):                               # chocks and a hose laid out by the cart
                box((cf + h + 1.6, cr - h * 0.55 + 2.0 + k * 0.5, t["top"]), (cf + h + 1.9, cr - h * 0.55 + 2.3 + k * 0.5, t["top"] + 0.18), "hazard", kind="raw")
            hose([(cf + h + 3.4, cr - h * 0.55 - 1.0, t["top"] + 0.04), (cf + h + 2.4, cr - h * 0.55 - 2.6, t["top"] + 0.04), (cf + h + 3.0, cr - h * 0.55 - 4.2, t["top"] + 0.04),
                  (cf + h + 2.0, cr - h * 0.55 - 5.4, t["top"] + 0.04)], 0.035, slot="rubber", n=5)
        # Cargo waiting on the smaller terraces.
        container((-59.4, -64.0, t2["top"]), 0.0, slot="fabric_teal")
        container((-59.4, -57.4, t2["top"]), 0.0, slot="facade_white")
        container((-59.3, 64.0, t3["top"]), 0.0, slot="facade_grey")
        for (f, r, top, slot) in ((-61.6, -86.6, t2["top"], "facade_white"), (-60.4, -85.2, t2["top"], "cargo_teal"), (-61.4, 80.6, t3["top"], "fabric_teal"), (-60.6, 79.0, t3["top"], "facade_white"),
                                  (-133.0, 20.0, t1["top"], "facade_grey"), (-133.0, 22.0, t1["top"], "facade_white"), (-132.8, -24.0, t1["top"], "cargo_teal")):
            box((f - 0.6, r - 0.6, top), (f + 0.6, r + 0.6, top + 1.1), slot, kind="hard")
            box((f - 0.62, r - 0.62, top + 0.5), (f + 0.62, r + 0.62, top + 0.6), "facade_dark", kind="raw")
            cbox((f - 0.6, r - 0.6, top), (f + 0.6, r + 0.6, top + 1.1), tag="cargo")
        # A windsock mast on the main terrace's south-east corner, and marker posts along the lanes.
        q = Vector((t1["f"][0] + 1.4, t1["r"][1] - 6.0, t1["top"]))
        cyl(q, q + Z * 7.0, 0.07, "facade_white", n=6, kind="raw")
        revolve(q + Z * 6.8, (0.2, 1, 0), [(0.0, 0.35), (2.2, 0.16)], "hull_accent", n=8, kind="raw")
        ball(q + Z * 7.1, 0.1, "light_red", n=6, kind="raw")
        for lane in plan.LANES:
            for f in range(-132, -56, 12):
                for r in (lane["r"][0] + 0.25, lane["r"][1] - 0.25):
                    box((f - 0.06, r - 0.06, TOP), (f + 0.06, r + 0.06, TOP + 0.5), "facade_dark", kind="raw")
                    box((f - 0.065, r - 0.065, TOP + 0.5), (f + 0.065, r + 0.065, TOP + 0.62), "light_amber", kind="raw")
        car((-106.0, -47.4, TOP), 180.0, slot="facade_white")
        power_cart((-92.0, 46.8, TOP), 0.0)


def build_promenade(rng):
    (f0, f1), (r0, r1) = plan.PROMENADE["f"], plan.PROMENADE["r"]
    con = plan.CONCOURSE
    with section("promenade"):
        pave("promenade", f0, f1, r0, r1, slot="paving_light", pitch=(4.0, 4.0), phase=(2.0, 0.0))
        footprint("promenade", f0, f1, r0, r1)
        # (its north edge is chamfered only where no building or paving carries on: done by the neighbours' own slabs)
        band(-49.0, -48.6, r0 + 1.0, r1 - 1.0, "paving_dark")
        band(-40.0, -39.6, r0 + 1.0, con["r"][0] - 1.0, "paving_dark")
        band(-40.0, -39.6, con["r"][1] + 1.0, r1 - 1.0, "paving_dark")
        # The axis from the main stairs to the concourse doors: darker stone with brass lines.
        for d0, d1 in plan.SOUTH_DOORS:
            band(-50.6, f1, d0 - 0.5, d1 + 0.5, "paving_dark")
            for r in (d0 - 0.5, d1 + 0.5):
                band(-50.6, f1, r - 0.04, r + 0.04, "brass", thick=0.005)
        # Two clear walks run the length of it (f = -47.4 and f = -41.0) with the furniture between them.
        for r in (-30.0, -18.0, 18.0, 30.0, -62.0, -74.0, 62.0, 74.0, -86.0, 86.0, -98.0, 98.0):
            lamp_standard((-49.4, r, TOP), arm=(1, 0), height=6.5, kind_name="street_lamp", record=abs(r) in (18.0, 62.0, 86.0))
        for r in (-34.0, -22.0, 22.0, 34.0, -68.0, -80.0, 68.0, 80.0, -92.0, 92.0):
            planter(-45.0, -43.8, r - 2.2, r + 2.2, rng, planting="bloom" if abs(r) in (22.0, 80.0) else "hedge", seat=False)
            bench((-45.75, r, TOP), -90.0, length=2.6)
        for r in (-80.0, -68.0, 68.0, 80.0, 92.0, -92.0):
            planter(-39.8, -38.4, r - 2.5, r + 2.5, rng, planting="trees", tree_kind="ball", tree_height=4.5)
        sign_pylon((-48.6, -13.5, TOP), 90.0, ["PAD 01", "ARRIVALS"], height=4.0)
        sign_pylon((-48.6, 13.5, TOP), 90.0, ["PAD 01", "CONCOURSE"], height=4.0)
        sign_pylon((-48.6, -56.5, TOP), 90.0, ["PAD 02", "< TRANSIT"], height=4.0)
        sign_pylon((-48.6, 55.5, TOP), 90.0, ["PAD 03", "CONTROL >"], height=4.0)
        kiosk((-44.4, -12.0, TOP), 90.0)
        kiosk((-44.4, 12.0, TOP), 90.0)
        for r in (-11.0, 11.0, -3.0, 3.0):
            bin_((-39.2, r * 1.0, TOP)) if abs(r) > 10 else None
        # Bollards across the mouths of the service lanes, and a bay to leave a bike in.
        for lane in plan.LANES:
            for k in range(6):
                bollard((-53.0, lerp(lane["r"][0] + 0.8, lane["r"][1] - 0.8, k / 5), TOP))
        for k in range(3):
            paint_box(-45.4, -43.0, 37.0 + k * 1.5, 37.1 + k * 1.5, slot="tarmac_paint")
        paint_box(-45.45, -45.35, 37.0, 40.1, slot="tarmac_paint")
        note_spot("guard", (-50.0, -9.0, TOP), (-1, 0), note="port watch at the foot of the main stairs, looking up at pad 1")
        note_spot("guard", (-40.3, 2.5, TOP), (-1, 0.2), pose="stand", note="by the concourse doors, watching the promenade")
        note_spot("traveller", (-45.75, 22.0, TOP), (-1, 0), pose="sit", note="on a promenade bench facing the pads (seat top 0.46 above the paving)")
        note_spot("traveller", (-45.75, -68.0, TOP), (-1, 0), pose="sit", note="on a bench west along the promenade, facing pad 2 (seat top 0.46 above the paving)")
        note_spot("worker", (-44.0, 45.0, TOP), (0, 1), note="port hand on the promenade by the east service lane")


def tank_sphere(c, radius, slot="facade_white"):
    f, r = c
    u = radius + 1.6
    ball((f, r, u), radius, slot, n=16, kind="smooth")
    revolve((f, r, u - 0.25), Z, [(0.0, radius + 0.03), (0.5, radius + 0.03)], "fabric_teal", n=16, kind="raw")
    for k in range(6):
        a = 2 * math.pi * (k + 0.5) / 6
        d = Vector((math.cos(a), math.sin(a), 0.0))
        bar(Vector((f, r, 0.0)) + d * radius * 0.95, Vector((f, r, u - radius * 0.2)) + d * radius * 0.93, 0.22, 0.22, "facade_grey", kind="raw")
    cyl((f, r, u + radius - 0.1), (f, r, u + radius + 0.5), 0.35, "facade_grey", n=8, kind="raw")
    balustrade((f - 1.0, r - 1.0, u + radius - 0.05), (f + 1.0, r - 1.0, u + radius - 0.05), glass=False, collide=False, height=0.9)
    pipe([(f, r, u + radius + 0.4), (f + radius + 0.6, r, u + radius + 0.4), (f + radius + 0.6, r, 0.4)], 0.12, "metal_bare", n=6, kind="raw")
    cbox((f - radius * 0.8, r - radius * 0.8, 0.0), (f + radius * 0.8, r + radius * 0.8, u + radius), tag="tank")


def build_service(rng):
    """The service lanes between the terraces, the fuel store (east) and the shipworks hangar (west)."""
    with section("lanes"):
        for lane in plan.LANES:
            (f0, f1), (r0, r1) = lane["f"], lane["r"]
            pave(lane["name"], f0, f1, r0, r1, slot="asphalt", joint="concrete_dark", pitch=0.0)
            footprint(lane["name"], f0, f1, r0, r1)
            mid = (r0 + r1) / 2
            f = f0 + 3.0
            while f < f1 - 4.0:
                paint_box(f, f + 3.0, mid - 0.08, mid + 0.08, slot="tarmac_paint")
                f += 7.0
            for r in (r0 + 0.5, r1 - 0.5):
                paint_box(f0 + 1.0, f1 - 0.5, r - 0.06, r + 0.06, slot="tarmac_yellow")
        bowser((-78.0, -47.3, TOP), 0.0)
        tug((-98.0, 43.2, TOP), 90.0, carts=2, rng=rng)
        car((-66.0, 47.2, TOP), -90.0, slot="facade_grey")
        container((-112.0, 47.4, TOP), 90.0, slot="fabric_teal")
        container((-119.0, 47.4, TOP), 90.0, slot="facade_white")
        for c in ((-73.6, -45.6), (-82.6, -45.6), (-73.6, -49.0)):
            cone((c[0], c[1], TOP))
        note_spot("worker", (-73.4, -47.0, TOP), (-1, 0.0), note="fuel hand by the bowser in the west service lane")
    with section("fuel_store"):
        (f0, f1), (r0, r1) = plan.TANKS["f"], plan.TANKS["r"]
        pave("fuel_store", f0 - 4.0, f1 + 4.0, r0 - 8.0, r1 + 4.0, slot="concrete", joint="concrete_dark", pitch=5.0)
        footprint("fuel_store", f0 - 4.0, f1 + 4.0, r0 - 8.0, r1 + 4.0)
        for i in range(3):
            tank_sphere((f0 + 10.0, r0 + 6.0 + i * 13.5), 5.2)
        ring = [(f0 - 1.0, r0 - 2.0), (f1 + 1.0, r0 - 2.0), (f1 + 1.0, r1 + 1.0), (f0 - 1.0, r1 + 1.0)]
        for i in range(4):
            a, b = ring[i], ring[(i + 1) % 4]
            if i == 0:
                low_wall(a, (a[0] + 8.0, a[1]), TOP, height=1.0, thick=0.3)
                low_wall((a[0] + 13.0, a[1]), b, TOP, height=1.0, thick=0.3)
            else:
                low_wall(a, b, TOP, height=1.0, thick=0.3)
        pipe([(f0 + 17.4, r0 + 2.0, 0.4), (f0 + 17.4, r1 - 2.0, 0.4)], 0.2, "facade_white", n=8, kind="raw")
        pipe([(f0 + 17.4, r0 + 2.0, 0.4), (f0 + 17.4, r0 - 3.0, 0.4), (f0 + 17.4, r0 - 3.0, 1.9), (f1 + 18.0, r0 - 3.0, 1.9)], 0.16, "facade_white", n=8, kind="raw")
        for f in range(int(f0) + 22, int(f1) + 18, 6):
            box((f - 0.12, r0 - 3.12, 0.0), (f + 0.12, r0 - 2.88, 1.75), "facade_grey", kind="raw")
        # A pump house with the store's sign.
        box((f1 - 5.0, r0 + 1.0, TOP), (f1, r0 + 9.0, 3.6), "facade_white", kind="hard")
        box((f1 - 5.2, r0 + 0.8, 3.6), (f1 + 0.2, r0 + 9.2, 3.9), "facade_grey", kind="hard")
        box((f1 - 5.04, r0 + 4.0, TOP), (f1 - 4.98, r0 + 5.2, 2.3), "facade_dark", kind="raw")
        box((f1 - 5.04, r0 + 6.0, 1.2), (f1 - 4.98, r0 + 8.2, 2.4), "window_cool", kind="raw")
        sign("FUEL STORE", (f1 - 5.05, r0 + 5.0, 2.8), (-1, 0, 0), 0.07, "sign_glow", depth=0.03)
        cbox((f1 - 5.0, r0 + 1.0, 0.0), (f1, r0 + 9.0, 3.9), tag="building")
        for i in range(2):
            revolve((f0 + 22.0 + i * 4.2, r1 - 14.0, 1.9), (0, 1, 0), [(0.0, 0.0), (0.4, 1.3), (1.2, 1.6), (9.8, 1.6), (10.6, 1.3), (11.0, 0.0)], "facade_white", n=14, kind="raw")
            for y in (2.0, 9.0):
                box((f0 + 22.0 + i * 4.2 - 1.2, r1 - 14.0 + y - 0.2, 0.0), (f0 + 22.0 + i * 4.2 + 1.2, r1 - 14.0 + y + 0.2, 1.2), "concrete_light", kind="raw")
            cbox((f0 + 20.4 + i * 4.2, r1 - 14.0, 0.0), (f0 + 23.6 + i * 4.2, r1 - 3.0, 3.5), tag="tank")
        lamp_standard((f1 + 2.0, r0 - 5.0, TOP), arm=(-1, 0), height=7.0, kind_name="fuel_farm_lamp", lumens=20000, radius=26.0)
    with section("hangar"):
        hg = plan.HANGAR
        (f0, f1), (r0, r1), h = hg["f"], hg["r"], hg["h"]
        pave("hangar_apron", f0 - 3.0, f1 + 3.0, r0 - 3.0, -50.0, slot="concrete", joint="concrete_dark", pitch=6.0)
        footprint("hangar_apron", f0 - 3.0, f1 + 3.0, r0 - 3.0, -50.0)
        # A vaulted shed: ribs over a white skin, its door (east, on the lane) half open on a dark bay.
        n = 12
        def arch(t, grow=0.0):
            a = math.pi * t
            return ((f0 + f1) / 2 - ((f1 - f0) / 2 + grow) * math.cos(a), TOP + (h + grow) * math.sin(a) ** 0.85)
        outline = [arch(i / n) for i in range(n + 1)]
        prism([(f, r0, u) for f, u in outline], (0, r1 - r0, 0), "facade_white", kind="raw", cap_slot="facade_grey")
        for k in range(8):
            r = lerp(r0, r1, k / 7)
            for i in range(n):
                a, b = arch(i / n, 0.35), arch((i + 1) / n, 0.35)
                bar((a[0], r, a[1]), (b[0], r, b[1]), 0.5, 0.5, "facade_grey", kind="raw", up=(0, 1, 0))
        for i in range(3, 10):                               # skylights along the crown
            a, b = arch(i / n, 0.05), arch((i + 1) / n, 0.05)
            for k in range(7):
                ra, rb = lerp(r0, r1, k / 7) + 1.2, lerp(r0, r1, (k + 1) / 7) - 1.2
                if i in (5, 6):
                    hexa([(a[0], ra, a[1]), (b[0], ra, b[1]), (b[0], rb, b[1]), (a[0], rb, a[1]), (a[0], ra, a[1] + 0.12), (b[0], ra, b[1] + 0.12), (b[0], rb, b[1] + 0.12), (a[0], rb, a[1] + 0.12)],
                         "glass_tower_pale", kind="raw")
        door = [(f0 + 3.0, TOP), (f1 - 3.0, TOP), (f1 - 3.0, h * 0.62), ((f0 + f1) / 2, h * 0.78), (f0 + 3.0, h * 0.62)]
        prism([(f, r1 - 0.1, u) for f, u in door], (0, 0.3, 0), "facade_dark", kind="raw")
        prism([(f, r1 + 0.2, u) for f, u in [(f0 + 3.0, TOP), (f0 + 12.0, TOP), (f0 + 12.0, h * 0.62 + (h * 0.16) * 9.0 / 10.0), (f0 + 3.0, h * 0.62)]], (0, 0.25, 0), "facade_grey", kind="raw")
        for k in range(1, 6):
            box((f0 + 3.0 + k * 1.5 - 0.05, r1 + 0.45, TOP), (f0 + 3.0 + k * 1.5 + 0.05, r1 + 0.5, h * 0.6), "facade_white", kind="raw")
        box((f0 + 12.0, r1 + 0.1, TOP + 0.02), (f1 - 3.0, r1 + 0.22, 5.5), "window_lit", kind="raw")
        box((f0 + 12.0, r1 + 0.2, 5.5), (f1 - 3.0, r1 + 0.26, h * 0.6), "armor_dark", kind="raw")
        sign("SHIPWORKS", ((f0 + f1) / 2, r1 + 0.32, h * 0.82), (0, 1, 0), 0.22, "strip_cyan", depth=0.12, sink=0.1)
        box((f0 + 3.0, r1 + 0.0, TOP), (f0 + 3.3, r1 + 0.6, h * 0.62), "hazard", kind="raw")
        box((f1 - 3.3, r1 + 0.0, TOP), (f1 - 3.0, r1 + 0.6, h * 0.62), "hazard", kind="raw")
        cbox((f0, r0, 0.0), (f1, r1 + 0.3, h * 0.75), tag="building")
        cbox((f0 + 5.0, r0, h * 0.75), (f1 - 5.0, r1, h), tag="building")
        note_light("workshop_door_lamp", ((f0 + f1) / 2 + 4.0, r1 + 2.0, 5.0), colour=(1.0, 0.9, 0.7), lumens=40000, radius=22.0)
        note_spot("mechanic", (f0 + 16.0, r1 + 2.6, TOP), (0, 1), note="shipworks fitter at the hangar door on the west service lane")


def build_control_tower(rng):
    """The port's control tower: a low base, a slim white shaft, a flared glass cab, antennas."""
    cf, cr = plan.CONTROL["centre"]
    b = plan.CONTROL["base"]
    cab = plan.CONTROL["cab_u"]
    with section("control_tower"):
        pave("control_apron", cf - b - 4.0, cf + b + 4.0, cr - b - 4.0, cr + b + 4.0, slot="paving_light", pitch=3.0)
        footprint("control_apron", cf - b - 4.0, cf + b + 4.0, cr - b - 4.0, cr + b + 4.0)
        ring = rect(cf - b, cf + b, cr - b, cr + b, cut=2.0)
        tower([(TOP, ring), (8.0, ring)], {"*": "pier", 1: "white", 3: "white", 5: "white", 7: "white"}, rng, storey=4.0)
        parapet(lift(ring, 8.0), height=1.0)
        roof_plant(cf - b + 1.5, cf - 3.0, cr - b + 1.5, cr + b - 1.5, 8.0, rng, count=3)
        n = 8
        shaft = [(8.0, circle((cf, cr), 4.2, n)), (cab - 6.0, circle((cf, cr), 3.0, n))]
        tower(shaft, {"*": "white", 0: "sheer", 4: "sheer"}, rng, corner=None)
        for k in range(n):                                   # fins up the shaft
            a = 2 * math.pi * k / n
            d = Vector((math.cos(a), math.sin(a), 0.0))
            bar(Vector((cf, cr, 8.0)) + d * 4.5, Vector((cf, cr, cab - 6.0)) + d * 3.3, 0.25, 0.9, "facade_white", kind="raw", up=d)
        bar((cf - 4.25, cr, 9.0), (cf - 3.2, cr, cab - 7.0), 0.5, 0.2, "strip_cyan", kind="raw", up=(-1, 0, 0))
        bar((cf + 4.25, cr, 9.0), (cf + 3.2, cr, cab - 7.0), 0.5, 0.2, "strip_cyan", kind="raw", up=(1, 0, 0))
        # The cab: an underside flaring out, a balcony, raked glass, a roof with a brim.
        c = (cf, cr, 0.0)
        revolve((cf, cr, cab - 6.0), Z, [(0.0, 3.0), (3.0, 6.2), (3.6, 7.6), (3.9, 7.6)], ["facade_white", "facade_white", "facade_grey"], n=16, kind="raw")
        revolve((cf, cr, cab - 2.1), Z, [(0.0, 7.7), (0.25, 7.7), (0.25, 7.5), (0.0, 7.5)], "strip_cyan", n=16, kind="raw", loop=True)
        for k in range(16):
            a0, a1 = 2 * math.pi * (k + 0.5) / 16, 2 * math.pi * (k + 1.5) / 16
            p0 = Vector((cf + 7.45 * math.cos(a0), cr + 7.45 * math.sin(a0), cab - 2.1))
            p1 = Vector((cf + 7.45 * math.cos(a1), cr + 7.45 * math.sin(a1), cab - 2.1))
            balustrade(p0, p1, glass=True, pitch=3.0, collide=False, ends=False)
        revolve((cf, cr, cab - 2.1), Z, [(0.0, 5.4), (1.0, 5.6)], "facade_white", n=16, kind="raw")
        revolve((cf, cr, cab - 1.1), Z, [(0.0, 5.6), (3.2, 6.9)], "glass_tower_pale", n=16, kind="raw")
        for k in range(16):
            a = 2 * math.pi * (k + 0.5) / 16
            d = Vector((math.cos(a), math.sin(a), 0.0))
            bar(Vector((cf, cr, cab - 1.1)) + d * 5.68, Vector((cf, cr, cab + 2.1)) + d * 6.98, 0.14, 0.2, "facade_white", kind="raw", up=d)
            if k % 2 == 0:
                side = Z.cross(d)
                bar(Vector((cf, cr, cab - 0.6)) + d * 5.82 + side * 1.1, Vector((cf, cr, cab + 0.9)) + d * 6.44 + side * 1.1, 1.2, 0.05, "window_cool" if k % 4 else "screen", kind="raw", up=d)
        revolve((cf, cr, cab + 2.1), Z, [(0.0, 7.6), (0.4, 7.8), (0.7, 7.4), (1.6, 3.5), (1.9, 0.0)], "facade_white", n=16, kind="raw")
        revolve((cf, cr, cab + 2.0), Z, [(0.0, 7.75), (0.12, 7.75), (0.12, 7.2), (0.0, 7.2)], "strip_cyan", n=16, kind="raw", loop=True)
        mast((cf, cr, cab + 3.9), 9.0, rng, dishes=0)
        # A radar: a slab on a turning post.
        cyl((cf + 3.2, cr - 2.4, cab + 3.2), (cf + 3.2, cr - 2.4, cab + 5.2), 0.14, "facade_grey", n=6, kind="raw")
        with placed((cf + 3.2, cr - 2.4, cab + 5.6), forward=(0.6, 0.8, 0.0)):
            hexa([(-0.1, -1.8, -0.45), (0.1, -1.8, -0.45), (0.1, 1.8, -0.45), (-0.1, 1.8, -0.45), (-0.25, -1.8, 0.45), (-0.05, -1.8, 0.45), (-0.05, 1.8, 0.45), (-0.25, 1.8, 0.45)], "facade_white", kind="raw")
        revolve((cf - 2.6, cr + 3.0, cab + 3.3), Z, [(0.0, 0.3), (0.2, 0.9), (0.6, 1.2), (1.1, 1.0), (1.5, 0.0)], "facade_white", n=10, kind="raw")
        cloft([lift(circle((cf, cr), 3.0, 8), cab - 6.0), lift(circle((cf, cr), 7.7, 8), cab - 2.2), lift(circle((cf, cr), 7.7, 8), cab + 2.6), lift(circle((cf, cr), 2.0, 8), cab + 4.0)], tag="tower")
        entrance((cf - b, cr - 3.0, TOP), (-1, 0, 0), width=4.6, name="PORT CONTROL", rng=rng)
        note_light("tower_cab", (cf, cr, cab + 1.0), colour=(0.8, 0.9, 1.0), lumens=12000, radius=14.0)
        note_light("mast_beacon", (cf, cr, cab + 13.2), colour=(1.0, 0.05, 0.03), lumens=20000, radius=60.0)
        note_spot("guard", (cf - b - 1.2, cr + 1.6, TOP), (-1, 0), pose="lean", note="leaning on the control tower's wall by its door")


def build_port(rng_of):
    build_terraces(rng_of(11))
    build_access(rng_of(12))
    build_equipment(rng_of(13))
    build_promenade(rng_of(14))
    build_service(rng_of(15))
    build_control_tower(rng_of(16))
    build_port_dressing(rng_of(17))
