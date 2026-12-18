"""Meridian's ground between the buildings: the plaza with its pool and the Meridian rings, the
passages either side of the concourse, the streets with their lamps, trees and parked cars, the
transit tube on its pylons and the terminal it ends in, and the ring wall with its berm, its gate
and the tube's portal."""

import math

from mathutils import Vector

import meridian_kit as kit
import meridian_plan as plan
from meridian_kit import (TOP, balustrade, ball, band, bar, box, cbox, chexa, cloft, cyl, hexa, lerp, note_light, note_spot, paint_box,
                          paint_line, paint_ring, pave, pipe, placed, prism, revolve, ring_frame, section, sign, text)
from meridian_parts import (Z, banner, bench, bin_, bollard, car, kiosk, lamp_standard, planter, sign_pylon, tree, tree_pit, yaw_frame, bush)
from meridian_towers import circle, entrance, lift, parapet, rect, roof_plant, tower, edge_strip, mast

FOOTPRINTS = []


def footprint(name, f0, f1, r0, r1):
    FOOTPRINTS.append({"name": name, "polygon": [[round(f0, 2), round(r0, 2)], [round(f1, 2), round(r0, 2)], [round(f1, 2), round(r1, 2)], [round(f0, 2), round(r1, 2)]]})


# ----------------------------------------------------------------------------------------------
# The plaza.
# ----------------------------------------------------------------------------------------------

def build_plaza_ground(rng):
    (f0, f1), (r0, r1) = plan.PLAZA["f"], plan.PLAZA["r"]
    con = plan.CONCOURSE
    pf, pr = plan.POOL["centre"]
    with section("plaza_ground"):
        pave("plaza", f0, f1, r0, r1, slot="paving_light", pitch=(4.0, 4.0), phase=(1.0, 0.0))
        footprint("plaza", f0, f1, r0, r1)
        # The passages either side of the concourse, from the promenade to the plaza.
        pave("west_passage", con["f"][0], con["f"][1], -42.0, con["r"][0] - 0.5, slot="paving_light", pitch=(4.0, 4.0), phase=(2.0, 2.0))
        pave("east_passage", con["f"][0], con["f"][1], con["r"][1] + 0.5, 39.0, slot="paving_light", pitch=(4.0, 4.0), phase=(2.0, 2.0))
        pave("west_link", f0, 4.0, -47.0, r0, slot="paving_light", pitch=(4.0, 4.0), phase=(1.0, 3.0))
        pave("east_link", f0, 4.0, r1, 47.0, slot="paving_light", pitch=(4.0, 4.0), phase=(1.0, 3.0))
        pave("west_link_north", 40.0, f1, -47.0, r0, slot="paving_light", pitch=(4.0, 4.0), phase=(2.0, 3.0))
        pave("east_link_north", 40.0, f1, r1, 47.0, slot="paving_light", pitch=(4.0, 4.0), phase=(2.0, 3.0))
        footprint("west_link_north", 40.0, f1, -47.0, r0)
        footprint("east_link_north", 40.0, f1, r1, 47.0)
        for name, a, b, c, d in (("west_passage", con["f"][0], con["f"][1], -42.0, con["r"][0] - 0.5), ("east_passage", con["f"][0], con["f"][1], con["r"][1] + 0.5, 39.0),
                                 ("west_link", f0, 4.0, -47.0, r0), ("east_link", f0, 4.0, r1, 47.0)):
            footprint(name, a, b, c, d)
        # The plaza's pattern: a dark axis from the concourse to the Combine's door, rings of dark and brass round the pool, bands across.
        band(f0 + 0.5, pf - 15.0, -3.0, 3.0, "paving_dark")
        band(pf + 15.0, f1 - 0.5, -3.0, 3.0, "paving_dark")
        for r in (-3.0, 3.0):
            band(f0 + 0.5, pf - 15.0, r - 0.05, r + 0.05, "brass", thick=0.006)
            band(pf + 15.0, f1 - 0.5, r - 0.05, r + 0.05, "brass", thick=0.006)
        paint_ring((pf, pr), 15.0, 1.6, slot="paving_dark", n=64, top=TOP, thick=0.004)
        paint_ring((pf, pr), 12.2, 0.12, slot="brass", n=64, top=TOP, thick=0.006)
        paint_ring((pf, pr), 19.5, 0.5, slot="paving_dark", n=64, top=TOP, thick=0.004)
        for k in range(16):                                    # rays out from the pool
            a = 2 * math.pi * (k + 0.5) / 16
            d = (math.cos(a), math.sin(a))
            paint_line((pf + d[0] * 15.8, pr + d[1] * 15.8), (pf + d[0] * 19.3, pr + d[1] * 19.3), 0.25, slot="paving_dark", top=TOP, thick=0.004)
        for f in (f0 + 6.0, f1 - 7.0):
            for ra, rb in ((r0 + 2.0, -5.0), (5.0, r1 - 2.0)):
                band(f - 0.4, f + 0.4, ra, rb, "paving_dark")
        for r in (r0 + 1.0, r1 - 1.4):
            band(f0 + 2.0, f1 - 2.0, r, r + 0.4, "paving_dark")


def build_pool(rng):
    """The pool in the middle of the plaza, and standing in it the Meridian: three great rings on a needle."""
    pf, pr = plan.POOL["centre"]
    rad = plan.POOL["radius"]
    c = Vector((pf, pr, TOP))
    with section("pool"):
        revolve(c, Z, [(0.0, rad + 0.75), (0.46, rad + 0.75), (0.46, rad), (0.2, rad), (0.2, 0.0)], ["paving_dark", "paving_light", "paving_dark", "water", "water"], n=40, kind="raw")
        revolve(c + Z * 0.03, Z, [(0.0, rad + 0.77), (0.05, rad + 0.77)], "strip_cyan", n=40, kind="raw")
        revolve(c + Z * 0.3, Z, [(0.0, rad + 0.02), (0.035, rad + 0.02), (0.035, rad - 0.08), (0.0, rad - 0.08)], "light_cyan", n=40, kind="raw", loop=True)
        cloft([lift(circle((pf, pr), rad + 0.75, 16), 0.0), lift(circle((pf, pr), rad + 0.75, 16), 0.52)], tag="pool")
        # An inner island of dark stone, stepped, with the needle rising from it.
        revolve(c, Z, [(0.0, 3.4), (0.42, 3.4), (0.42, 2.6), (0.7, 2.6), (0.7, 1.5), (1.1, 1.5), (1.1, 0.0)], "paving_dark", n=24, kind="raw")
        hub = c + Z * 13.0
        revolve(c + Z * 1.1, Z, [(0.0, 0.7), (4.0, 0.3), (hub[2] - 1.1 - TOP + 7.0, 0.05), (hub[2] - 1.1 - TOP + 7.2, 0.0)], "facade_white", n=10, kind="raw")
        for axis, radius, slot in (((0.0, 0.25, 1.0), 6.6, "brass"), ((1.0, 0.15, 0.35), 5.6, "facade_white"), ((0.2, 1.0, 0.3), 4.7, "brass")):
            a = Vector(axis).normalized()
            revolve(hub - a * 0.16, a, [(0.0, radius), (0.32, radius), (0.32, radius - 0.4), (0.0, radius - 0.4)], slot, n=40, kind="raw", loop=True)
            revolve(hub - a * 0.05, a, [(0.0, radius - 0.4), (0.1, radius - 0.4), (0.1, radius - 0.5), (0.0, radius - 0.5)], "strip_cyan", n=40, kind="raw", loop=True)
        ball(hub, 1.25, "glass_tower_pale", n=16, kind="smooth")
        revolve(hub - Z * 0.1, Z, [(0.0, 1.3), (0.2, 1.3)], "brass", n=16, kind="raw")
        ball(c + Z * (hub[2] + 7.4 - TOP), 0.2, "light_cyan", n=8, kind="raw")
        cbox((pf - 0.6, pr - 0.6, 0.0), (pf + 0.6, pr + 0.6, 12.0), tag="post")
        # Jets: a ring of low water columns and their lamps under the surface.
        for k in range(12):
            a = 2 * math.pi * k / 12
            q = c + Vector((math.cos(a), math.sin(a), 0.0)) * 6.2
            cyl(q + Z * 0.2, q + Z * 1.5, 0.07, "water", n=5, kind="raw", radius1=0.02)
            cyl(q + Z * 0.18, q + Z * 0.22, 0.2, "light_cyan", n=8, kind="raw")
        note_light("fountain", (pf - 5.0, pr, 1.2), colour=(0.5, 0.9, 1.0), lumens=22000, radius=16.0)
        note_light("fountain", (pf + 5.0, pr, 1.2), colour=(0.5, 0.9, 1.0), lumens=22000, radius=16.0)
        note_light("sculpture_lamp", (pf, pr - 3.5, 9.0), colour=(1.0, 0.9, 0.7), lumens=30000, radius=18.0)
        # Curved benches round the pool, in four arcs.
        for k in range(4):
            a0 = math.pi / 2 * k + math.radians(18)
            a1 = math.pi / 2 * (k + 1) - math.radians(18)
            steps = 6
            for i in range(steps):
                b0, b1 = lerp(a0, a1, i / steps), lerp(a0, a1, (i + 1) / steps)
                for z0, z1, ri, ro, slot in ((0.0, 0.38, 11.3, 11.9, "paving_light"), (0.38, 0.46, 11.2, 12.0, "wood")):
                    hexa([(pf + ri * math.cos(b0), pr + ri * math.sin(b0), TOP + z0), (pf + ro * math.cos(b0), pr + ro * math.sin(b0), TOP + z0),
                          (pf + ro * math.cos(b0), pr + ro * math.sin(b0), TOP + z1), (pf + ri * math.cos(b0), pr + ri * math.sin(b0), TOP + z1),
                          (pf + ri * math.cos(b1), pr + ri * math.sin(b1), TOP + z0), (pf + ro * math.cos(b1), pr + ro * math.sin(b1), TOP + z0),
                          (pf + ro * math.cos(b1), pr + ro * math.sin(b1), TOP + z1), (pf + ri * math.cos(b1), pr + ri * math.sin(b1), TOP + z1)], slot, kind="trim")
                if i % 3 == 0:
                    b1 = lerp(a0, a1, (i + 3) / steps)
                    kit.chexa([(pf + 11.2 * math.cos(b0), pr + 11.2 * math.sin(b0), 0.0), (pf + 12.0 * math.cos(b0), pr + 12.0 * math.sin(b0), 0.0),
                               (pf + 12.0 * math.cos(b0), pr + 12.0 * math.sin(b0), TOP + 0.46), (pf + 11.2 * math.cos(b0), pr + 11.2 * math.sin(b0), TOP + 0.46),
                               (pf + 11.2 * math.cos(b1), pr + 11.2 * math.sin(b1), 0.0), (pf + 12.0 * math.cos(b1), pr + 12.0 * math.sin(b1), 0.0),
                               (pf + 12.0 * math.cos(b1), pr + 12.0 * math.sin(b1), TOP + 0.46), (pf + 11.2 * math.cos(b1), pr + 11.2 * math.sin(b1), TOP + 0.46)], tag="furniture")
        a = math.radians(45.0 + 14.0)
        note_spot("traveller", (pf + 11.6 * math.cos(a), pr + 11.6 * math.sin(a), TOP), (-math.cos(a), -math.sin(a)), pose="sit",
                  note="on the curved bench on the east side of the pool, facing the Meridian rings (seat top 0.46 above the paving)")
        a = math.radians(225.0 + 14.0)
        note_spot("traveller", (pf + 11.6 * math.cos(a), pr + 11.6 * math.sin(a), TOP), (-math.cos(a), -math.sin(a)), pose="sit",
                  note="on the curved bench on the west side of the pool, facing the Meridian rings (seat top 0.46 above the paving)")


def build_plaza_furniture(rng):
    (f0, f1), (r0, r1) = plan.PLAZA["f"], plan.PLAZA["r"]
    pf, pr = plan.POOL["centre"]
    with section("plaza_furniture"):
        # Two rows of trees down each side in long planters with seats, lamps between them.
        for side in (-1, 1):
            for row, r in enumerate((side * 30.5, side * 22.5)):
                for k in range(4):
                    fa = f0 + 5.0 + k * 12.0
                    if row == 1 and abs(fa + 4.0 - pf) < 22.0:
                        continue
                    planter(fa, fa + 8.0, r - 1.1, r + 1.1, rng, planting="trees", height=0.5, seat=True, tree_kind="cloud" if row == 0 else "ball", tree_height=6.5 if row == 0 else 5.0)
            for k in range(6):
                f = f0 + 6.0 + k * 11.0
                lamp_standard((f, side * 26.5, TOP), arm=(0, -side), height=7.5, double=True, kind_name="plaza_lamp", lumens=18000, radius=24.0, record=k in (0, 2, 3, 5))
            # Beds of flowers and hedges toward the middle, benches facing the axis.
            for fa, fb in ((f0 + 4.0, f0 + 10.0), (f1 - 13.0, f1 - 7.0)):
                planter(fa, fb, side * 9.0 - 0.9, side * 9.0 + 0.9, rng, planting="bloom", height=0.45)
                bench(((fa + fb) / 2, side * 7.0, TOP), 0.0 if side < 0 else 180.0, length=3.0)
                planter(fa, fb, side * 14.5 - 0.9, side * 14.5 + 0.9, rng, planting="hedge", height=0.45)
            for k in range(4):
                banner((f1 - 2.0, side * (6.0 + k * 3.4), TOP), 90.0 if side > 0 else -90.0, height=9.0)
            sign_pylon((f0 + 5.0, side * 5.2, TOP), 90.0, ["CONCOURSE", "PADS 01-03"], height=4.2)
            sign_pylon((f1 - 4.0, side * 34.0, TOP), 0.0, ["COMBINE AVE", "EXCHANGE" if side < 0 else "SPINDLE"], height=4.2)
            kiosk((pf - 17.5, side * 6.5, TOP), 90.0)
            for k in range(7):
                bollard((f1 - 0.6, side * (4.5 + k * 4.8), TOP))
            bin_((f0 + 12.5, side * 20.5, TOP))
            bin_((f1 - 14.0, side * 20.5, TOP))
        # People.
        note_spot("guard", (f1 - 3.0, -4.6, TOP), (-1, 0.2), note="Combine watch at the head of the plaza, by the avenue crossing")
        note_spot("traveller", (f0 + 7.0, -7.0, TOP), (0, 1), pose="sit", note="on a bench by the flower beds, at the concourse end of the plaza (seat top 0.46 above the paving)")
        note_spot("traveller", (pf - 17.5, 5.4, TOP), (0, 1), note="reading the information kiosk in the plaza")
        note_spot("trader", (5.0, 15.6, TOP), (0, -1), note="at a vendor's cart in the plaza")
        # The vendor's cart (a little commerce under the towers).
        with yaw_frame((5.0, 14.5, TOP), 0.0):
            box((-1.1, -0.5, 0.35), (1.1, 0.5, 1.0), "facade_white", kind="hard")
            box((-1.15, -0.55, 1.0), (1.15, 0.55, 1.05), "brass", kind="hard")
            box((-1.3, -0.9, 2.2), (1.3, 0.9, 2.28), "fabric_teal", kind="hard")
            for x in (-1.05, 1.05):
                for y in (-0.45, 0.45):
                    box((x - 0.025, y - 0.025, 1.05), (x + 0.025, y + 0.025, 2.2), "metal_bare", kind="raw")
            for x in (-0.7, 0.7):
                revolve((x, 0.0, 0.3), (0, 1, 0), [(-0.56, 0.3), (-0.5, 0.3), (-0.5, 0.0)], "rubber", n=10, kind="raw")
                revolve((x, 0.0, 0.3), (0, 1, 0), [(0.5, 0.0), (0.5, 0.3), (0.56, 0.3)], "rubber", n=10, kind="raw")
            for k in range(5):
                box((-0.9 + k * 0.4, -0.3, 1.05), (-0.65 + k * 0.4, 0.2, 1.2 + 0.05 * (k % 2)), ("produce", "bloom", "brass", "plant_green", "fabric_teal")[k], kind="raw")
            box((-1.1, -0.52, 0.5), (1.1, -0.5, 0.56), "strip_cyan", kind="raw")
            cbox((-1.15, -0.55, 0.0), (1.15, 0.55, 1.05), tag="furniture")
        note_light("plaza_lamp", (5.0, 14.5, 2.0), colour=(1.0, 0.85, 0.6), lumens=6000, radius=8.0)
    with section("passages"):
        con = plan.CONCOURSE
        for side, ra, rb in ((-1, -42.0, con["r"][0] - 0.5), (1, con["r"][1] + 0.5, 39.0)):
            mid = (ra + rb) / 2
            for f in (-33.0, -25.5, -18.0):
                tree_pit((f, mid + side * 2.0, TOP), rng, kind="column", height=7.0)
            planter(con["f"][0] + 3.0, con["f"][1] - 3.0, (con["r"][0] - 2.6) if side < 0 else (con["r"][1] + 1.4), (con["r"][0] - 1.4) if side < 0 else (con["r"][1] + 2.6), rng, planting="hedge", height=0.45)
            lamp_standard((-25.5, mid - side * 4.0, TOP), arm=(0, side), height=6.5, kind_name="lane_lamp", record=True)
            bench((-29.5, mid - side * 5.5, TOP), 0.0 if side > 0 else 180.0, length=2.6)
            bench((-21.5, mid - side * 5.5, TOP), 0.0 if side > 0 else 180.0, length=2.6)


# ----------------------------------------------------------------------------------------------
# Streets.
# ----------------------------------------------------------------------------------------------

def street(spec, rng):
    (f0, f1), (r0, r1) = spec["f"], spec["r"]
    along_f = (f1 - f0) > (r1 - r0)
    pave(spec["name"], f0, f1, r0, r1, slot="asphalt", joint="concrete_dark", pitch=0.0)
    footprint(spec["name"], f0, f1, r0, r1)
    length = (f1 - f0) if along_f else (r1 - r0)
    width = (r1 - r0) if along_f else (f1 - f0)
    lo, mid = (r0, (r0 + r1) / 2) if along_f else (f0, (f0 + f1) / 2)
    start = f0 if along_f else r0

    def at(s, t, u=TOP):
        return (start + s, t, u) if along_f else (t, start + s, u)

    def strip(s0, s1, t0, t1, slot):
        a, b = at(s0, t0), at(s1, t1)
        band(min(a[0], b[0]), max(a[0], b[0]), min(a[1], b[1]), max(a[1], b[1]), slot)

    # Kerbs of pale stone, a dashed centre line, edge lines.
    for t0, t1 in ((lo, lo + 0.3), (lo + width - 0.3, lo + width)):
        a, b = at(0.0, t0), at(length, t1)
        box((min(a[0], b[0]), min(a[1], b[1]), TOP - 0.05), (max(a[0], b[0]), max(a[1], b[1]), TOP + 0.012), "concrete_light", kind="raw")
    s = 2.0
    while s < length - 4.0:
        strip(s, s + 2.5, mid - 0.07, mid + 0.07, "tarmac_paint")
        s += 6.0
    return at, length, width, lo


def build_streets(rng):
    with section("streets"):
        specs = {s["name"]: s for s in plan.STREETS}
        for name in ("west_street", "east_street"):
            spec = specs[name]
            at, length, width, lo = street(spec, rng)
            side = -1 if name == "west_street" else 1
            inner = spec["r"][0] if side > 0 else spec["r"][1]        # the kerb toward the plaza
            outer = spec["r"][1] if side > 0 else spec["r"][0]
            # A walk along the outer kerb, lamps and trees on it.
            pave(name + "_walk", spec["f"][0], spec["f"][1], min(outer, outer + side * 4.0), max(outer, outer + side * 4.0), slot="paving_light", pitch=(4.0, 0.0), phase=(0.0, 0.0))
            footprint(name + "_walk", spec["f"][0], spec["f"][1], min(outer, outer + side * 4.0), max(outer, outer + side * 4.0))
            k = 0
            f = spec["f"][0] + 8.0
            while f < spec["f"][1] - 4.0:
                if not (48.0 < f < 62.0):
                    if k % 2 == 0:
                        lamp_standard((f, outer + side * 1.0, TOP), arm=(0, -side), height=8.0, reach=2.2, kind_name="street_lamp", lumens=16000, radius=24.0, record=(k % 4 == 0))
                    else:
                        tree_pit((f, outer + side * 1.6, TOP), rng, kind="column" if side < 0 else "ball", height=6.5)
                k += 1
                f += 9.0
            # Crossings at the plaza links and at the avenue.
            for f in (-6.5, 40.5, 62.5, 126.0):
                for j in range(7):
                    r = spec["r"][0] + 0.9 + j * 1.2
                    band(f, f + 3.0, r, r + 0.6, "tarmac_paint")
            # Parked cars along the inner kerb.
            for f, slot in ((10.0, "facade_white"), (29.0, "facade_dark"), (35.5, "fabric_teal"), (80.0, "facade_white"), (100.0, "facade_grey"), (106.5, "facade_white")):
                car((f, inner + side * 2.2, TOP), 0.0 if side < 0 else 180.0, slot=slot)
        spec = specs["avenue"]
        at, length, width, lo = street(spec, rng)
        for side in (-1, 1):                                   # walks either side of the avenue, outside the central blocks
            edge = spec["f"][0] if side < 0 else spec["f"][1]
            for ra, rb in ((-196.0, -57.0), (57.0, 196.0)):
                pave(f"avenue_walk_{'s' if side < 0 else 'n'}_{'w' if ra < 0 else 'e'}", min(edge, edge + side * 3.5), max(edge, edge + side * 3.5), ra, rb, slot="paving_light", pitch=(0.0, 4.0))
                footprint(f"avenue_walk_{'s' if side < 0 else 'n'}_{'w' if ra < 0 else 'e'}", min(edge, edge + side * 3.5), max(edge, edge + side * 3.5), ra, rb)
                k = 0
                r = ra + 6.0
                while r < rb - 3.0:
                    if k % 2 == 0:
                        lamp_standard((edge + side * 0.9, r, TOP), arm=(-side, 0), height=8.0, reach=2.2, kind_name="street_lamp", lumens=16000, radius=24.0, record=(k % 6 == 0 and side > 0))
                    else:
                        tree_pit((edge + side * 1.7, r, TOP), rng, kind="column" if (ra < 0) == (side < 0) else "ball", height=6.0)
                    k += 1
                    r += 8.5
        for r in (-40.0, 40.0, -12.0, 12.0):                   # crossings at the head of the plaza and at the side streets
            for j in range(7):
                f = spec["f"][0] + 0.9 + j * 1.2
                band(f, f + 0.6, r - 1.5, r + 1.5, "tarmac_paint")
        for r, slot, yaw in ((-120.0, "facade_white", 90.0), (-134.0, "fabric_teal", 90.0), (110.0, "facade_grey", -90.0), (150.0, "facade_white", -90.0), (24.0, "facade_dark", -90.0)):
            car((spec["f"][0] + 1.4 if yaw > 0 else spec["f"][1] - 1.4, r, TOP), yaw, slot=slot)
        spec = specs["north_street"]
        at, length, width, lo = street(spec, rng)
        pave("north_walk", spec["f"][1], spec["f"][1] + 4.0, -57.0, 57.0, slot="paving_light", pitch=(0.0, 4.0))
        footprint("north_walk", spec["f"][1], spec["f"][1] + 4.0, -57.0, 57.0)
        for k, r in enumerate(range(-36, 40, 12)):
            if k % 2 == 0:
                lamp_standard((spec["f"][1] + 1.0, r, TOP), arm=(-1, 0), height=8.0, reach=2.2, kind_name="street_lamp", lumens=16000, radius=24.0, record=(k % 4 == 0))
            else:
                tree_pit((spec["f"][1] + 1.6, r, TOP), rng, kind="ball", height=6.0)
        car((spec["f"][0] + 1.4, -20.0, TOP), 90.0, slot="facade_white")
        car((spec["f"][1] - 1.4, 8.0, TOP), -90.0, slot="fabric_teal")
        note_spot("traveller", (46.0, -58.6, TOP), (0, 1), note="waiting to cross the west street at the plaza")
        note_spot("guard", (62.85, 38.0, TOP), (-1, 0.3), note="Combine watch on the avenue at the east corner of the forecourt")
        note_spot("worker", (88.0, -57.6, TOP), (0, 1), note="a driver waiting by the kerb across from a parked car on the west street")


# ----------------------------------------------------------------------------------------------
# The transit tube and its terminal.
# ----------------------------------------------------------------------------------------------

def tube_car(f, r, u, length=13.0, lit=True):
    """One car of the tube train, seen through the tube's glass."""
    with placed((f, r, u), forward=(1, 0, 0)):
        h = length / 2
        ring = [(-0.95, -1.05), (0.95, -1.05), (1.25, -0.4), (1.25, 0.5), (0.8, 1.15), (-0.8, 1.15), (-1.25, 0.5), (-1.25, -0.4)]
        stations = [(-h, 0.55), (-h + 1.2, 1.0), (h - 1.2, 1.0), (h, 0.55)]
        rings = [[Vector((x, y * k, z * k)) for y, z in ring] for x, k in stations]
        kit.loft_solid(rings, "facade_white", kind="raw")
        for side in (-1, 1):
            box((-h + 1.5, side * 1.255 - 0.004, -0.05), (h - 1.5, side * 1.255 + 0.004, 0.5), "glass_tower", kind="raw")
            box((-h + 1.3, side * 1.26 - 0.004, -0.4), (h - 1.3, side * 1.26 + 0.004, -0.28), "strip_cyan", kind="raw")
            if lit:
                for k in range(5):
                    x = lerp(-h + 2.2, h - 2.2, k / 4)
                    box((x - 0.5, side * 1.262 - 0.004, 0.02), (x + 0.5, side * 1.262 + 0.004, 0.43), "window_lit", kind="raw")
        box((-h + 0.6, -0.5, -1.25), (h - 0.6, 0.5, -1.05), "facade_dark", kind="raw")


def build_tube(rng):
    tb = plan.TUBE
    r, u, rad = tb["r"], tb["u"], tb["radius"]
    f0, f1 = tb["f"]
    with section("tube"):
        # The tube: glass, ribbed every 6 m, on a spine beam, carried by raking twin-leg pylons every 24 m.
        revolve((f0, r, u), (1, 0, 0), [(0.0, rad), (f1 - f0, rad)], "glass", n=14, kind="raw", start=math.pi / 14)
        f = f0
        while f <= f1 + 0.1:
            revolve((f - 0.2, r, u), (1, 0, 0), [(0.0, rad + 0.02), (0.4, rad + 0.02), (0.4, rad + 0.28), (0.0, rad + 0.28)], "facade_white", n=14, kind="raw", loop=True, start=math.pi / 14)
            f += 6.0
        box((f0, r - 0.9, u - rad - 0.7), (f1, r + 0.9, u - rad + 0.1), "facade_white", kind="raw")
        box((f0, r - 0.5, u - rad - 0.78), (f1, r + 0.5, u - rad - 0.7), "strip_cyan", kind="raw")
        box((f0, r - 1.6, u - 1.45), (f1, r + 1.6, u - 1.3), "facade_grey", kind="raw")            # the track deck inside
        box((f0, r - 0.25, u - 1.3), (f1, r + 0.25, u - 1.15), "metal_dark", kind="raw")
        for side in (-1, 1):
            bar((f0, r + side * rad * 0.99, u + 0.3), (f1, r + side * rad * 0.99, u + 0.3), 0.2, 0.12, "facade_white", kind="raw")
        f = f0 + 12.0
        while f < f1 - 6.0:
            if not (48.0 < f < 62.0):
                for side in (-1, 1):
                    hexa([(f - 0.45, r + side * 4.1, 0.0), (f + 0.45, r + side * 4.1, 0.0), (f + 0.45, r + side * 3.4, 0.0), (f - 0.45, r + side * 3.4, 0.0),
                          (f - 0.3, r + side * 0.9, u - rad - 0.7), (f + 0.3, r + side * 0.9, u - rad - 0.7), (f + 0.3, r + side * 0.3, u - rad - 0.7), (f - 0.3, r + side * 0.3, u - rad - 0.7)], "facade_white", kind="raw")
                box((f - 0.32, r - 0.9, u - rad - 1.0), (f + 0.32, r + 0.9, u - rad - 0.7), "facade_grey", kind="raw")
                for side in (-1, 1):                               # a footing under each leg; the road runs between them
                    box((f - 0.7, r + side * 3.75 - 0.75, 0.0), (f + 0.7, r + side * 3.75 + 0.75, 0.5), "concrete_light", kind="raw")
                    box((f - 0.72, r + side * 3.75 - 0.77, 0.2), (f + 0.72, r + side * 3.75 + 0.77, 0.32), "hazard", kind="raw")
                    kit.chexa([(f - 0.6, r + side * 4.4, 0.0), (f + 0.6, r + side * 4.4, 0.0), (f + 0.6, r + side * 3.1, 0.0), (f - 0.6, r + side * 3.1, 0.0),
                               (f - 0.3, r + side * 0.9, u - rad - 0.7), (f + 0.3, r + side * 0.9, u - rad - 0.7), (f + 0.3, r + side * 0.3, u - rad - 0.7), (f - 0.3, r + side * 0.3, u - rad - 0.7)], tag="post")
            f += 24.0
        cbox((f0, r - rad, u - rad - 0.7), (f1, r + rad, u + rad), tag="tube")
        # A train standing at the Exchange halt, another just leaving the terminal.
        for k in range(3):
            tube_car(8.0 + k * 13.6, r, u - 0.1)
        tube_car(120.0, r, u - 0.1)
        tube_car(133.6, r, u - 0.1)
        # The Exchange halt: a platform bracketed off the tube with a stair tower down to the street walk.
        hf0, hf1 = 4.0, 36.0
        box((hf0, r - 7.5, u - 1.6), (hf1, r - rad + 0.2, u - 1.3), "facade_white", kind="raw")
        box((hf0, r - 7.5, u + 2.8), (hf1, r - rad + 0.6, u + 3.1), "facade_white", kind="raw")
        box((hf0 + 0.5, r - 7.3, u + 2.7), (hf1 - 0.5, r - rad, u + 2.8), "light_white", kind="raw")
        box((hf0, r - 7.5, u - 1.3), (hf1, r - 7.42, u + 2.8), "glass", kind="raw")
        for k in range(9):
            f = lerp(hf0, hf1, k / 8)
            box((f - 0.1, r - 7.6, u - 1.6), (f + 0.1, r - 7.35, u + 3.1), "facade_white", kind="raw")
            if k % 4 == 0:
                bar((f, r - 7.4, u - 1.6), (f, r - 9.6, 0.0), 0.3, 0.3, "facade_white", kind="raw")
        sign("EXCHANGE HALT", ((hf0 + hf1) / 2, r - 7.62, u + 1.8), (0, -1, 0), 0.09, "strip_cyan", depth=0.04)
        # Its stair and lift tower stands west of the street walk, north of the Exchange's door, joined by a short deck.
        box((hf0 + 23.0, r - 16.0, 0.0), (hf0 + 31.0, r - 10.5, u + 3.4), "facade_white", kind="raw")
        box((hf0 + 23.5, r - 16.06, 0.3), (hf0 + 30.5, r - 16.0, u + 2.6), "glass_tower_pale", kind="raw")
        box((hf0 + 31.0, r - 15.5, 0.3), (hf0 + 31.06, r - 11.0, u + 2.6), "glass_tower_pale", kind="raw")
        box((hf0 + 25.5, r - 10.5, TOP), (hf0 + 28.5, r - 10.4, 2.6), "window_lit", kind="raw")
        box((hf0 + 22.9, r - 16.1, u + 3.4), (hf0 + 31.1, r - 10.4, u + 3.7), "facade_grey", kind="raw")
        box((hf0 + 24.0, r - 10.5, u - 1.6), (hf0 + 30.0, r - 7.5, u - 1.3), "facade_white", kind="raw")
        box((hf0 + 24.0, r - 10.5, u + 2.8), (hf0 + 30.0, r - 7.5, u + 3.1), "facade_white", kind="raw")
        for f in (hf0 + 24.0, hf0 + 30.0):
            box((f - 0.03, r - 10.5, u - 1.3), (f + 0.03, r - 7.5, u + 2.8), "glass", kind="raw")
        cbox((hf0 + 23.0, r - 16.0, 0.0), (hf0 + 31.0, r - 10.5, u + 3.7), tag="building")
        cbox((hf0, r - 7.5, u - 1.6), (hf1, r - rad, u + 3.1), tag="tube")
    with section("station"):
        st = plan.STATION
        (sf0, sf1), (sr0, sr1), h = st["f"], st["r"], st["h"]
        pave("station_apron", sf0 - 2.0, sf1 + 0.0, sr0 - 4.0, sr1, slot="paving_light", pitch=4.0)
        footprint("station_apron", sf0 - 2.0, sf1, sr0 - 4.0, sr1)
        ring = rect(sf0, sf1, sr0, sr1, cut=1.5)

        def style(segment, face):
            return "lobby" if segment == 0 else ("grid" if face in (0, 4) else "white")

        tower([(TOP, ring), (6.0, ring), (h, ring)], style, rng, base_u=6.0, storey=3.5)
        box((sf0 - 0.2, sr0 - 0.2, 5.6), (sf1 + 0.2, sr1 + 0.2, 6.2), "facade_white", kind="raw")
        # A vaulted roof along the tube's line.
        n = 8
        outline = [((sr0 + sr1) / 2 - (sr1 - sr0) / 2 * math.cos(math.pi * i / n), h + 5.0 * math.sin(math.pi * i / n)) for i in range(n + 1)]
        prism([(sf0, rr, uu) for rr, uu in outline], (sf1 - sf0, 0, 0), "facade_white", kind="raw", cap_slot="glass_tower_pale")
        for k in range(6):
            f = lerp(sf0, sf1, k / 5)
            for i in range(n):
                a, b = outline[i], outline[i + 1]
                bar((f, a[0], a[1] + 0.2), (f, b[0], b[1] + 0.2), 0.4, 0.4, "facade_grey", kind="raw", up=(1, 0, 0))
        cbox((sf0, sr0 + 3.0, h), (sf1, sr1 - 3.0, h + 4.5), tag="tower")
        # The tube's mouth in the north front.
        tb_r, tb_u = plan.TUBE["r"], plan.TUBE["u"]
        revolve((sf1 - 0.3, tb_r, tb_u), (1, 0, 0), [(0.0, 3.6), (1.0, 3.6), (1.0, 2.9), (0.0, 2.9)], "facade_white", n=14, kind="raw", loop=True, start=math.pi / 14)
        revolve((sf1 + 0.72, tb_r, tb_u), (1, 0, 0), [(0.0, 3.5), (0.08, 3.5), (0.08, 3.2), (0.0, 3.2)], "strip_cyan", n=14, kind="raw", loop=True, start=math.pi / 14)
        sign("MERIDIAN TRANSIT", ((sf0 + sf1) / 2, sr1 + 0.3, 6.5), (0, 1, 0), 0.13, "strip_cyan", depth=0.1, sink=0.05)
        entrance(((sf0 + sf1) / 2, sr1, TOP), (0, 1, 0), width=8.0, height=4.0, depth=4.5, name="TRANSIT", rng=rng)
        entrance((sf0, (sr0 + sr1) / 2 + 3.0, TOP), (-1, 0, 0), width=5.0, name="TRANSIT", rng=rng, lamp=False)
        note_spot("traveller", ((sf0 + sf1) / 2 + 2.6, sr1 + 5.2, TOP), (0.3, -1), note="waiting outside the transit terminal")


# ----------------------------------------------------------------------------------------------
# The ring wall, the gate and the open country beyond.
# ----------------------------------------------------------------------------------------------

def build_perimeter(rng):
    radius = plan.WALL_RADIUS
    gate_a = math.atan2(plan.GATE["r"], plan.GATE["f"])        # the gate's bearing (angle from north toward east)
    west_a = math.atan2(-plan.GATE["r"], plan.GATE["f"])
    tube_a = math.atan2(plan.TUBE["r"], 198.0)
    n = 72
    open_before = False
    ends = []                                                  # where the wall breaks off: (point, which gap)

    def wall_piece(p0, p1):
        """A straight length of the wall, for closing it on to a gate or the portal."""
        out = (p1 - p0).normalized().cross(Z)
        hexa([p0 - out * 0.5, p1 - out * 0.5, p1 + out * 0.5, p0 + out * 0.5, p0 - out * 0.28 + Z * 3.0, p1 - out * 0.28 + Z * 3.0, p1 + out * 0.28 + Z * 3.0, p0 + out * 0.28 + Z * 3.0], "facade_white", kind="raw")
        hexa([p0 - out * 0.56 - Z * 0.4, p1 - out * 0.56 - Z * 0.4, p1 + out * 0.56 - Z * 0.4, p0 + out * 0.56 - Z * 0.4, p0 - out * 0.56 + Z * 0.5, p1 - out * 0.56 + Z * 0.5, p1 + out * 0.56 + Z * 0.5, p0 + out * 0.56 + Z * 0.5], "concrete_dark", kind="raw")
        bar(p0 + Z * 3.08, p1 + Z * 3.08, 0.8, 0.16, "facade_grey", kind="raw")
        kit.chexa([p0 - out * 0.5, p1 - out * 0.5, p1 + out * 0.5, p0 + out * 0.5, p0 - out * 0.5 + Z * 3.1, p1 - out * 0.5 + Z * 3.1, p1 + out * 0.5 + Z * 3.1, p0 + out * 0.5 + Z * 3.1], tag="ring_wall")

    with section("ring_wall"):
        for i in range(n):
            a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
            mid = (a0 + a1) / 2

            def near(angle, width):
                d = (mid - angle + math.pi) % (2 * math.pi) - math.pi
                return abs(d) < width

            if near(gate_a, 0.06) or near(west_a, 0.045) or near(tube_a, 0.05):
                which = "gate" if near(gate_a, 0.06) else ("west" if near(west_a, 0.045) else "tube")
                for a in (a0, a1):
                    ends.append((Vector((radius * math.cos(a), radius * math.sin(a), 0.0)), which))
                open_before = False
                continue
            p0 = Vector((radius * math.cos(a0), radius * math.sin(a0), 0.0))
            p1 = Vector((radius * math.cos(a1), radius * math.sin(a1), 0.0))
            out = Vector((math.cos(mid), math.sin(mid), 0.0))
            # A battered wall of white stone on a dark footing, a coping, a line of light inside, a pier at each joint.
            hexa([p0 - out * 0.5, p1 - out * 0.5, p1 + out * 0.5, p0 + out * 0.5, p0 - out * 0.28 + Z * 3.0, p1 - out * 0.28 + Z * 3.0, p1 + out * 0.28 + Z * 3.0, p0 + out * 0.28 + Z * 3.0], "facade_white", kind="raw")
            hexa([p0 - out * 0.56 - Z * 0.4, p1 - out * 0.56 - Z * 0.4, p1 + out * 0.56 - Z * 0.4, p0 + out * 0.56 - Z * 0.4, p0 - out * 0.56 + Z * 0.5, p1 - out * 0.56 + Z * 0.5, p1 + out * 0.56 + Z * 0.5, p0 + out * 0.56 + Z * 0.5], "concrete_dark", kind="raw")
            bar(p0 + Z * 3.08, p1 + Z * 3.08, 0.8, 0.16, "facade_grey", kind="raw")
            bar(p0 - out * 0.36 + Z * 2.6, p1 - out * 0.36 + Z * 2.6, 0.06, 0.12, "strip_cyan", kind="raw")
            hexa([p0 - out * 0.75 - Z * 0.4, p0 - out * 0.75 + Z * 3.5, p0 + out * 0.75 + Z * 3.5, p0 + out * 0.75 - Z * 0.4,
                  p0 - out * 0.75 - Z * 0.4 + (p1 - p0).normalized() * 0.9, p0 - out * 0.75 + Z * 3.5 + (p1 - p0).normalized() * 0.9, p0 + out * 0.75 + Z * 3.5 + (p1 - p0).normalized() * 0.9, p0 + out * 0.75 - Z * 0.4 + (p1 - p0).normalized() * 0.9],
                 "facade_white", kind="raw")
            if i % 3 == 0:
                q = p0 + (p1 - p0).normalized() * 0.45 + Z * 3.5
                box(tuple(q - Vector((0.2, 0.2, 0.0))), tuple(q + Vector((0.2, 0.2, 0.3))), "light_cyan" if i % 6 else "light_red", kind="raw")
            if i % 2 == 0 or not open_before:                # one collider for each pair of segments
                a2 = 2 * math.pi * (i + (2 if i % 2 == 0 else 1)) / n
                skip_next = False
                if i % 2 == 0:
                    mid2 = (a1 + a2) / 2
                    skip_next = any(abs((mid2 - angle + math.pi) % (2 * math.pi) - math.pi) < width for angle, width in ((gate_a, 0.06), (west_a, 0.045), (tube_a, 0.05)))
                    if skip_next:
                        a2 = a1
                p2 = Vector((radius * math.cos(a2), radius * math.sin(a2), 0.0))
                o2 = (p0 + p2).normalized()
                kit.chexa([p0 - o2 * 0.6, p2 - o2 * 0.6, p2 + o2 * 0.6, p0 + o2 * 0.6, p0 - o2 * 0.6 + Z * 3.1, p2 - o2 * 0.6 + Z * 3.1, p2 + o2 * 0.6 + Z * 3.1, p0 + o2 * 0.6 + Z * 3.1], tag="ring_wall")
            open_before = True
            # Outside: a planted berm falling to the open country.
            b0, b1 = p0 + out * 0.5, p1 + out * 0.5
            scale = (radius + 7.5) / (radius + 0.5)
            c0, c1 = Vector((b0[0] * scale, b0[1] * scale, 0.0)), Vector((b1[0] * scale, b1[1] * scale, 0.0))
            hexa([b0 - Z * 0.3, b1 - Z * 0.3, c1 - Z * 0.3, c0 - Z * 0.3, b0 + Z * 1.7, b1 + Z * 1.7, c1 - Z * 0.05, c0 - Z * 0.05], "plant_green", kind="raw")
            if i % 2 == 0:
                for t in (0.3, 0.75):
                    q = (b0.lerp(b1, t)) * ((radius + rng.uniform(2.0, 5.0)) / (radius + 0.5))
                    bush((q[0], q[1], 0.6), rng.uniform(1.4, 2.4), rng)
    with section("ring_wall"):
        gf, gr = plan.GATE["f"], plan.GATE["r"]
        tb = plan.TUBE
        targets = {"gate": [Vector((gf - 12.0, gr + 5.5, 0.0)), Vector((gf + 12.0, gr + 5.5, 0.0))],
                   "west": [Vector((gf - 7.1, -gr - 5.8, 0.0)), Vector((gf + 7.1, -gr - 5.8, 0.0))],
                   "tube": [Vector((tb["f"][1] + 12.0, tb["r"] - 8.0, 0.0)), Vector((tb["f"][1] + 12.0, tb["r"] + 8.0, 0.0))]}
        for which, goals in targets.items():
            points = [p for p, w in ends if w == which]
            for goal in goals:                                 # the wall's broken end nearest each side of the gate
                # the true end is the point that only one skipped segment touches; of those, the nearer to this goal
                singles = [p for p in points if sum(1 for q in points if (p - q).length < 0.5) == 1]
                p = min(singles, key=lambda q: (q - goal).length)
                wall_piece(p, goal)
    with section("gate"):
        gf, gr = plan.GATE["f"], plan.GATE["r"]
        # The east gate: two towers, a roof across the road, raised barriers, a guard post, the city's name.
        pave("gate_apron", gf - 7.5, gf + 7.5, gr - 2.0, gr + 9.6, slot="asphalt", pitch=0.0)
        footprint("gate_apron", gf - 7.5, gf + 7.5, gr - 2.0, gr + 9.6)
        pave("gate_walk", gf - 8.5, gf - 5.0, 190.0, gr + 2.0, slot="paving_light", pitch=0.0, record=False)
        for side in (-1, 1):
            f = gf + side * 9.5
            ring = rect(f - 2.5, f + 2.5, gr + 2.0, gr + 9.0, cut=0.8)
            tower([(TOP, ring), (9.0, ring)], {"*": "white", 0: "sheer", 4: "sheer"}, rng, storey=3.0)
            box((f - 2.8, gr + 1.7, 9.0), (f + 2.8, gr + 9.3, 9.5), "facade_white", kind="raw")
            edge_strip(lift(rect(f - 2.8, f + 2.8, gr + 1.7, gr + 9.3), 9.25), size=0.2, out=0.05)
            box((f - side * 2.5 - 0.04, gr + 4.0, 1.0), (f - side * 2.5 + 0.04, gr + 7.0, 2.4), "window_cool", kind="raw")
            mast((f, gr + 5.5, 9.5), 6.0, rng, dishes=1)
            # Barrier arm, raised.
            q = Vector((gf + side * 6.6, gr + 5.5, TOP))
            box(tuple(q - Vector((0.3, 0.3, 0.0))), tuple(q + Vector((0.3, 0.3, 1.1))), "hazard", kind="hard")
            bar(q + Z * 1.0, q + Z * 1.0 + Vector((-side * 2.2, 0.0, 4.6)), 0.12, 0.12, "facade_white", kind="raw")
            bar(q + Z * 1.0 + Vector((-side * 0.9, 0.0, 1.9)), q + Z * 1.0 + Vector((-side * 1.3, 0.0, 2.7)), 0.13, 0.13, "light_red", kind="raw")
            cbox(tuple(q - Vector((0.3, 0.3, 0.0))), tuple(q + Vector((0.3, 0.3, 1.1))), tag="post")
            bollard((gf + side * 5.0, gr + 0.5, TOP))
            note_light("gate_lamp", (gf + side * 6.0, gr + 5.5, 7.4), colour=(1.0, 0.9, 0.7), lumens=30000, radius=20.0)
        box((gf - 12.5, gr + 2.5, 9.5), (gf + 12.5, gr + 8.5, 10.4), "facade_white", kind="hard")
        box((gf - 12.0, gr + 3.0, 9.38), (gf + 12.0, gr + 8.0, 9.5), "interior_panel", kind="raw")
        for f in (-4.0, 4.0):
            box((gf + f - 1.5, gr + 5.2, 9.3), (gf + f + 1.5, gr + 5.8, 9.38), "light_white", kind="raw")
        box((gf - 12.6, gr + 8.45, 9.6), (gf + 12.6, gr + 8.52, 9.85), "strip_cyan", kind="raw")
        sign("MERIDIAN", (gf, gr + 8.55, 10.8), (0, 1, 0), 0.3, "strip_cyan", depth=0.25, sink=0.05)
        box((gf - 7.0, gr + 8.3, 10.4), (gf + 7.0, gr + 8.6, 13.4), "facade_dark", kind="raw")
        sign("COMBINE AVE", (gf, gr + 2.45, 9.75), (0, -1, 0), 0.07, "strip_cyan", depth=0.04, sink=0.02)
        cbox((gf - 12.5, gr + 2.5, 9.5), (gf + 12.5, gr + 8.5, 10.4), tag="roof")
        # A booth on the island in the middle of the road.
        box((gf - 1.0, gr + 3.6, TOP), (gf + 1.0, gr + 7.4, 0.3), "concrete_light", kind="hard")
        box((gf - 0.8, gr + 4.4, 0.3), (gf + 0.8, gr + 6.6, 1.1), "facade_white", kind="hard")
        box((gf - 0.78, gr + 4.42, 1.1), (gf + 0.78, gr + 6.58, 2.3), "glass", kind="raw")
        box((gf - 0.9, gr + 4.3, 2.3), (gf + 0.9, gr + 6.7, 2.5), "facade_white", kind="hard")
        for sf in (-0.8, 0.8):
            for sr in (4.4, 6.6):
                box((gf + sf - 0.04, gr + sr - 0.04, 1.1), (gf + sf + 0.04, gr + sr + 0.04, 2.3), "facade_dark", kind="raw")
        cbox((gf - 1.0, gr + 3.6, 0.0), (gf + 1.0, gr + 7.4, 2.5), tag="building")
        paint_box(gf - 8.0, gf - 1.2, gr + 1.0, gr + 1.4, slot="tarmac_paint")
        paint_box(gf + 1.2, gf + 8.0, gr + 1.0, gr + 1.4, slot="tarmac_paint")
        note_spot("guard", (gf - 3.2, gr + 1.6, TOP), (0, 1), note="at the east gate, watching the road in from the open country")
        note_spot("guard", (gf - 1.7, gr + 5.5, TOP), (-1, -0.3), note="standing by the gate booth")
        # The road beyond the gate runs out onto the open country a little way.
        # The west end of the avenue: a shut service gate in the wall.
        wr = -plan.GATE["r"]
        for side in (-1, 1):
            box((gf + side * 6.5 - 0.6, wr - 6.4, 0.0), (gf + side * 6.5 + 0.6, wr - 5.2, 4.2), "facade_white", kind="hard")
            box((gf + side * 6.5 - 0.2, wr - 5.2, 3.2), (gf + side * 6.5 + 0.2, wr - 5.1, 3.6), "light_amber", kind="raw")
            cbox((gf + side * 6.5 - 0.6, wr - 6.4, 0.0), (gf + side * 6.5 + 0.6, wr - 5.2, 4.2), tag="post")
        box((gf - 5.9, wr - 6.0, 0.15), (gf + 5.9, wr - 5.7, 3.4), "facade_dark", kind="hard")
        for k in range(12):
            box((gf - 5.6 + k * 1.0, wr - 5.68, 0.3), (gf - 5.5 + k * 1.0, wr - 5.62, 3.3), "facade_grey", kind="raw")
        box((gf - 5.9, wr - 5.69, 1.4), (gf + 5.9, wr - 5.64, 1.7), "hazard", kind="raw")
        cbox((gf - 5.9, wr - 6.0, 0.0), (gf + 5.9, wr - 5.7, 3.4), tag="ring_wall")
    with section("tube_portal"):
        tb = plan.TUBE
        f, r, u = tb["f"][1], tb["r"], tb["u"]
        # Where the tube leaves: a portal building astride the wall.
        ring = rect(f - 1.0, f + 16.0, r - 8.0, r + 8.0, cut=2.0)
        tower([(TOP, ring), (u + 6.5, ring)], {"*": "white", 0: "dark"}, rng, storey=4.0)
        parapet(lift(ring, u + 6.5), height=0.9)
        revolve((f - 1.3, r, u), (1, 0, 0), [(0.0, 3.6), (1.0, 3.6), (1.0, 2.9), (0.0, 2.9)], "facade_white", n=14, kind="raw", loop=True, start=math.pi / 14)
        revolve((f - 1.36, r, u), (1, 0, 0), [(0.0, 3.5), (0.08, 3.5), (0.08, 3.2), (0.0, 3.2)], "strip_cyan", n=14, kind="raw", loop=True, start=math.pi / 14)
        sign("TRANSIT", (f - 1.05, r, u + 4.3), (-1, 0, 0), 0.14, "strip_cyan", depth=0.06, sink=0.02)
        mast((f + 8.0, r, u + 6.5), 8.0, rng, dishes=2)


def build_plaza(rng_of):
    build_plaza_ground(rng_of(51))
    build_pool(rng_of(52))
    build_plaza_furniture(rng_of(53))
    build_streets(rng_of(54))
    build_tube(rng_of(55))
    build_perimeter(rng_of(56))
