"""Tycho Deep's unpressurised works, which are scenery (and somewhere for the player to walk to through
the airlock): the rover garage and two rovers, the comms mast and its dishes, the solar wings, the
tank farm, the ore and ice processing shed with its regolith conveyor, the sintered roads between
them, and the stones and small craters of the plain."""

import math

from mathutils import Vector

import tycho_plan as plan
from tycho_kit import *                                         # noqa: F401,F403
from tycho_kit import TOP, Z, FLOORS
from tycho_field import cargo_pod, flood_mast


def road(name, f0, f1, r0, r1, chamfer="nsew", pitch=6.0):
    pave(name, f0, f1, r0, r1, chamfer=chamfer, slot="sintered", joint="regolith_dark", pitch=pitch, record=False, joint_width=0.05)
    FLOORS.append({"name": name, "kind": "rect", "f": [f0, f1], "r": [r0, r1], "top": TOP, "outdoors": True})


# ----------------------------------------------------------------------------------------------
# Rovers.
# ----------------------------------------------------------------------------------------------

def rover(p, yaw_deg, rng, stripe="hull_accent"):
    """A pressurised six-wheeled rover: a white cabin with dark glazing, a dish, a docking hatch aft."""
    a = math.radians(yaw_deg)
    with placed((p[0], p[1], TOP), forward=(math.cos(a), math.sin(a), 0.0)):
        box((-2.7, -0.9, 0.6), (2.6, 0.9, 0.95), "hab_grey", kind="raw")
        profile = [(-2.6, 0.95), (2.1, 0.95), (2.7, 1.5), (2.2, 2.45), (1.2, 2.75), (-2.3, 2.75), (-2.6, 2.4)]
        prism([(x, -1.15, z) for x, z in profile], (0, 2.3, 0), "hab_white", kind="raw")
        glazing = [(2.72, 1.55), (2.24, 2.42), (1.3, 2.68), (1.3, 1.6)]
        prism([(x, -1.0, z) for x, z in glazing], (0, 2.0, 0), "glass_tower", kind="raw")
        for side in (-1, 1):
            box((0.0, side * 1.15 - 0.02, 1.7), (1.1, side * 1.15 + 0.02, 2.4), "glass_tower", kind="raw")
            box((-2.5, side * 1.15 - 0.015, 1.15), (2.0, side * 1.15 + 0.015, 1.4), stripe, kind="raw")
            box((-2.0, side * 1.15 - 0.03, 1.5), (-0.9, side * 1.15 + 0.03, 2.5), "hab_grey", kind="raw")       # a side hatch
            for x in (-1.9, 0.0, 1.9):
                wheel((x, side * 1.25, 0.55), (0, 1, 0), radius=0.55, width=0.45)
                bar((x, side * 0.9, 0.75), (x, side * 1.2, 0.55), 0.12, 0.12, "metal_dark", kind="raw")
            box((2.68, side * 0.75 - 0.15, 1.05), (2.74, side * 0.75 + 0.15, 1.25), "light_white", kind="raw")
            box((-2.64, side * 0.8 - 0.1, 2.0), (-2.6, side * 0.8 + 0.1, 2.2), "light_red", kind="raw")
        revolve((-2.6, 0.0, 1.75), (-1, 0, 0), [(0.0, 0.62), (0.16, 0.62), (0.16, 0.48), (0.2, 0.48)], "hab_grey", n=12, kind="raw")
        box((-2.0, -0.9, 2.75), (0.4, 0.9, 2.83), "solar_cell", kind="raw")
        cyl((0.9, 0.5, 2.75), (0.9, 0.5, 3.5), 0.04, "hab_grey", n=6, kind="raw")
        dish((0.9, 0.5, 3.6), (0.5, 0.2, 0.6), 0.9)
        cyl((0.8, -0.6, 2.75), (0.8, -0.6, 4.1), 0.015, "metal_dark", n=4, kind="raw")
        cbox((-2.7, -1.5, 0.0), (2.75, 1.5, 2.8), tag="vehicle")


def loader(p, yaw_deg, rng):
    """An open utility rover with a regolith bucket: the processing shed's loader."""
    a = math.radians(yaw_deg)
    with placed((p[0], p[1], 0.0), forward=(math.cos(a), math.sin(a), 0.0)):
        box((-2.0, -0.8, 0.6), (1.6, 0.8, 0.95), "hull_accent", kind="raw")
        box((-1.9, -0.75, 0.95), (-0.4, 0.75, 1.5), "hab_grey", kind="raw")
        box((-0.3, -0.5, 0.95), (0.4, 0.5, 1.3), "seat_fabric", kind="raw")
        for side in (-1, 1):
            for x in (-1.3, 1.0):
                wheel((x, side * 1.05, 0.6), (0, 1, 0), radius=0.6, width=0.45)
            bar((-0.4, side * 0.7, 0.95), (-0.4, side * 0.7, 2.3), 0.07, 0.07, "hab_grey", kind="raw")
            bar((1.5, side * 0.6, 1.0), (3.1, side * 0.6, 0.6), 0.12, 0.16, "hull_accent", kind="raw")
        bar((-0.4, -0.7, 2.3), (-0.4, 0.7, 2.3), 0.07, 0.07, "hab_grey", kind="raw")
        box((-0.5, -0.3, 2.3), (-0.3, 0.3, 2.42), "light_amber", kind="raw")
        bucket = [(3.0, 0.2), (3.9, 0.15), (4.1, 0.9), (3.2, 1.1)]
        prism([(x, -1.1, z) for x, z in bucket], (0, 2.2, 0), "metal_dark", kind="raw")
        box((3.25, -1.0, 0.9), (4.0, 1.0, 1.15), "regolith_dark", kind="raw")
        cbox((-2.0, -1.3, 0.0), (4.1, 1.3, 1.6), tag="vehicle")


# ----------------------------------------------------------------------------------------------
# The rover garage.
# ----------------------------------------------------------------------------------------------

def build_garage(rng):
    (f0, f1), (r0, r1) = plan.GARAGE["f"], plan.GARAGE["r"]
    crown = plan.GARAGE["h"]
    half = (f1 - f0) / 2
    length = r1 - r0
    wall_h = 2.2
    with section("garage"):
        road("garage_floor", f0, f1, r0, r1, chamfer="ns", pitch=5.4)
        road("garage_apron", f0 + 2.0, f1 - 2.0, plan.WEST_ROAD["r"][1], r0, chamfer="ns", pitch=5.0)
        inner, outer = arch(half, wall_h, crown, steps=8), arch(half, wall_h, crown, steps=8, grow=0.22)
        with placed(((f0 + f1) / 2, r1, 0.0), forward=(0, -1, 0)):          # x runs west from the east end, y is north
            shell_run([(0.0, y, z) for y, z in outer], [(0.0, y, z) for y, z in inner], [(length, y, z) for y, z in outer], [(length, y, z) for y, z in inner],
                      "hab_white", "hab_grey", kind="raw")
            hoop_in, hoop_out = arch(half, wall_h, crown, steps=8, grow=-0.3), arch(half, wall_h, crown, steps=8, grow=0.34)
            count = 6
            for k in range(count + 1):
                x = lerp(0.0, length, k / count)             # (the end hoops stand half proud of the shell's ends)
                slot = "hull_accent" if k in (0, count) else "hab_grey"
                shell_run([(x - 0.12, y, z) for y, z in hoop_out], [(x - 0.12, y, z) for y, z in hoop_in], [(x + 0.12, y, z) for y, z in hoop_out], [(x + 0.12, y, z) for y, z in hoop_in], slot, kind="raw")
            # the west end: a header over the vehicle door, and the bay's number
            arch_wall(length - 0.75, 0.3, inner, openings=[(-6.0, 6.0, 0.0, 5.0)], slot="hab_white")
            box((length - 0.8, -6.3, 4.9), (length - 0.4, 6.3, 5.2), "hull_accent", kind="raw")
            for side in (-1, 1):
                cbox((0.0, side * half, 0.0), (length, side * (half + 0.4), 3.4), tag="exterior")
                cbox((length - 0.75, side * 6.0, 0.0), (length - 0.45, side * half, 5.0), tag="exterior")
                # lamps under the roof, a strip either side
                box((1.5, side * 5.0 - 0.15, crown - 1.62), (length - 1.5, side * 5.0 + 0.15, crown - 1.55), "light_white", kind="raw")
                box((1.5, side * 5.0 - 0.2, crown - 1.55), (length - 1.5, side * 5.0 + 0.2, crown - 1.45), "hab_grey", kind="raw")
                for k in range(4):
                    x = lerp(2.0, length - 2.0, k / 3)
                    bar((x, side * 5.0, crown - 1.45), (x, side * 5.0, arch_height(half, wall_h, crown, 5.0) - 0.05), 0.04, 0.04, "metal_dark", kind="raw")
            # along the north side: a work bench, tool cabinets, a rack of wheels
            box((2.0, half - 1.2, TOP), (7.0, half - 0.35, 0.95), "hab_grey", kind="raw")
            box((1.9, half - 1.25, 0.95), (7.1, half - 0.3, 1.02), "metal_bare", kind="raw")
            cbox((1.9, half - 1.25, 0.0), (7.1, half - 0.3, 1.02), tag="prop")
            for k in range(3):
                x = 8.2 + k * 1.3
                box((x, half - 1.1, TOP), (x + 1.2, half - 0.4, 1.9), ("hull_accent", "hab_white", "concord_blue")[k], kind="raw")
            cbox((8.2, half - 1.1, 0.0), (12.1, half - 0.4, 1.9), tag="prop")
            for k in range(4):
                wheel((14.0 + k * 0.5, half - 0.9, 0.6 + TOP), (1, 0, 0), radius=0.55, width=0.42)
            cbox((13.6, half - 1.5, 0.0), (16.0, half - 0.3, 1.25), tag="prop")
            # along the south side: a charging pylon with its cable, gas bottles, crates
            box((4.0, -half + 0.4, TOP), (4.8, -half + 1.0, 2.2), "hab_grey", kind="raw")
            box((4.1, -half + 1.0, 1.2), (4.7, -half + 1.02, 1.8), "screen", kind="raw")
            hose([(4.4, -half + 1.0, 1.0), (4.6, -half + 1.8, 0.4), (5.5, -half + 3.2, 0.12), (7.0, -half + 5.2, 0.12), (8.0, -half + 6.9, 0.9)], 0.04, slot="hull_accent")
            for k in range(4):
                cyl((10.0 + k * 0.5, -half + 0.8, TOP), (10.0 + k * 0.5, -half + 0.8, 1.5), 0.2, ("concord_blue", "hull_accent")[k % 2], n=8, kind="raw")
            cbox((3.9, -half + 0.3, 0.0), (12.0, -half + 1.1, 2.2), tag="prop")
            crate((14.0, -half + 0.6, TOP), (15.4, -half + 1.8, 1.1), kind="raw")
            crate((15.6, -half + 0.6, TOP), (16.6, -half + 1.6, 0.8), slot="hab_white", band="hull_accent", kind="raw")
        rover(((f0 + f1) / 2 - 1.5, r1 - 9.0), 270.0, rng)
        note_light("garage", ((f0 + f1) / 2, (r0 + r1) / 2, crown - 2.2), colour=(1.0, 0.96, 0.9), lumens=60000, radius=24.0)
    sign("ROVER BAY", ((f0 + f1) / 2, r0 + 0.45, 5.5), (0, -1, 0), 0.11, "concord_blue", depth=0.03, sink=0.01)
    rover((f0 + 6.0, r0 - 5.5), 200.0, rng, stripe="concord_blue")
    berm([(f1 + 0.3, r1 - 1.0), (f1 + 0.3, r0 + 1.5)], rng, crest=2.4, reach=3.6)
    berm([(f0 - 0.3, r0 + 1.5), (f0 - 0.3, r1 - 1.0)], rng, crest=2.4, reach=3.6)


# ----------------------------------------------------------------------------------------------
# The mast.
# ----------------------------------------------------------------------------------------------

def build_mast(rng):
    f, r = plan.MAST
    height = 40.0
    with section("mast"):
        box((f - 1.6, r - 1.6, -0.3), (f + 1.6, r + 1.6, 0.4), "sintered", kind="raw")
        base, top = 1.1, 0.35
        bays = 10
        for sf in (-1, 1):
            for sr in (-1, 1):
                bar((f + sf * base, r + sr * base, 0.4), (f + sf * top, r + sr * top, height), 0.12, 0.12, "hab_grey", kind="raw")
        for i in range(bays):
            u0, u1 = lerp(0.4, height, i / bays), lerp(0.4, height, (i + 1) / bays)
            s0, s1 = lerp(base, top, i / bays), lerp(base, top, (i + 1) / bays)
            for a, b in (((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1))):
                first, second = (a, b) if i % 2 == 0 else (b, a)
                bar((f + first[0] * s0, r + first[1] * s0, u0), (f + second[0] * s1, r + second[1] * s1, u1), 0.06, 0.06, "hab_grey", kind="raw")
                bar((f + a[0] * s1, r + a[1] * s1, u1), (f + b[0] * s1, r + b[1] * s1, u1), 0.06, 0.06, "hull_accent" if i % 3 == 2 else "hab_grey", kind="raw")
        # dishes on brackets, a drum antenna, whips and the beacon
        for u, aim, size, az in ((31.0, (-0.8, -0.3, 0.5), 4.2, 200.0), (25.0, (0.3, 0.8, 0.45), 3.0, 70.0), (19.0, (0.6, -0.7, 0.3), 2.4, 310.0), (35.5, (-0.2, 0.9, 0.2), 1.8, 100.0)):
            d = out_dir(az)
            hub = Vector((f, r, u)) + d * 1.5
            bar((f, r, u), hub, 0.14, 0.14, "hab_grey", kind="raw")
            bar((f, r, u - 1.4), hub, 0.08, 0.08, "hab_grey", kind="raw")
            a = Vector(aim).normalized()
            dish(hub + a * (size * 0.2), a, size)
            ball(hub, 0.3, "hab_grey", n=8, kind="raw")
        cyl((f, r, 12.0), (f + 0.8, r - 0.6, 12.0), 0.07, "hab_grey", n=6, kind="raw")
        cyl((f + 0.8, r - 0.6, 11.2), (f + 0.8, r - 0.6, 13.4), 0.3, "hab_white", n=10, kind="raw")
        box((f - 0.6, r - 0.6, height), (f + 0.6, r + 0.6, height + 0.15), "hab_grey", kind="raw")
        for dx, dy, h in ((0.4, 0.4, 5.0), (-0.4, 0.3, 3.4), (0.0, -0.45, 4.2)):
            cyl((f + dx, r + dy, height + 0.15), (f + dx, r + dy, height + h), 0.03, "metal_dark", n=5, kind="raw")
        ball((f, r, height + 0.5), 0.22, "light_red", n=8, kind="raw")
        note_light("mast_beacon", (f, r, height + 0.9), colour=(1.0, 0.12, 0.08), lumens=30000, radius=60.0)
        # guys to three anchor blocks, and the equipment cabin at the foot
        for az in (0.0, 120.0, 240.0):
            anchor = at((f, r), az, 14.0, 0.3)
            box((anchor[0] - 0.5, anchor[1] - 0.5, -0.3), (anchor[0] + 0.5, anchor[1] + 0.5, 0.35), "sintered", kind="raw")
            d = out_dir(az)
            bar(anchor, Vector((f, r, 27.0)) + d * 0.5, 0.035, 0.035, "metal_dark", kind="raw")
            bar(anchor, Vector((f, r, 15.0)) + d * 0.7, 0.035, 0.035, "metal_dark", kind="raw")
        box((f + 2.0, r - 1.5, 0.0), (f + 5.0, r + 1.5, 2.6), "hab_white", kind="raw")
        box((f + 1.9, r - 1.6, 2.6), (f + 5.1, r + 1.6, 2.75), "hab_grey", kind="raw")
        box((f + 2.4, r - 1.52, 0.1), (f + 3.4, r - 1.5, 2.1), "hab_grey", kind="raw")
        box((f + 2.0, r - 1.51, 1.1), (f + 5.0, r + 1.51, 1.3), "concord_blue", kind="raw")
        box((f + 3.8, r + 1.5, 0.6), (f + 4.8, r + 1.9, 1.9), "hab_grey", kind="raw")
        cbox((f + 2.0, r - 1.5, 0.0), (f + 5.0, r + 1.5, 2.75), tag="exterior")
        cbox((f - 1.2, r - 1.2, 0.0), (f + 1.2, r + 1.2, 12.0), tag="exterior")
        hose([(f + 2.0, r, 0.4), (f + 1.4, r + 0.3, 0.2), (f + 1.0, r + 0.6, 0.5), (f + 0.9, r + 0.9, 3.0)], 0.05, slot="rubber")


# ----------------------------------------------------------------------------------------------
# The solar wings.
# ----------------------------------------------------------------------------------------------

def solar_wing(p, rng, tilt_deg=38.0, span=9.0, depth=5.2, height=6.2):
    """A pedestal carrying two wings of cells either side of it, tilted to the low sun in the south."""
    f, r = p
    box((f - 1.0, r - 1.0, -0.3), (f + 1.0, r + 1.0, 0.3), "sintered", kind="raw")
    cyl((f, r, 0.3), (f, r, height - 0.3), 0.28, "hab_white", n=10, kind="raw", radius1=0.2)
    cyl((f, r, 1.2), (f, r, 1.4), 0.3, "concord_blue", n=10, kind="raw")
    box((f - 0.3, r - 0.4, 0.3), (f + 0.3, r + 0.4, 1.0), "hab_grey", kind="raw")
    cpost(f, r, 0.0, height, radius=0.3)
    t = math.radians(tilt_deg)
    up = Vector((-math.sin(t), 0.0, math.cos(t)))               # the panel's normal: up and to the south
    across = Vector((math.cos(t), 0.0, math.sin(t)))            # up the panel's slope (north and up)
    hub = Vector((f, r, height))
    cyl(hub - Vector((0, span + 0.4, 0)), hub + Vector((0, span + 0.4, 0)), 0.14, "hab_grey", n=8, kind="raw")
    ball(hub, 0.34, "hab_grey", n=8, kind="raw")
    for side in (-1, 1):
        with placed(hub + Vector((0, side * (0.5 + span / 2), 0)) + up * 0.16, forward=across, up=up):
            # local F up the slope, local R = up x across (east-west), local U the panel's normal
            box((-depth / 2, -span / 2, -0.05), (depth / 2, span / 2, 0.0), "hab_grey", kind="raw")
            cols, rows = 4, 2
            for i in range(rows):
                for j in range(cols):
                    a0, a1 = lerp(-depth / 2, depth / 2, i / rows) + 0.06, lerp(-depth / 2, depth / 2, (i + 1) / rows) - 0.06
                    b0, b1 = lerp(-span / 2, span / 2, j / cols) + 0.06, lerp(-span / 2, span / 2, (j + 1) / cols) - 0.06
                    box((a0, b0, -0.02), (a1, b1, 0.03), "solar_cell", kind="raw")
            for b in (-span / 4, span / 4):
                box((-depth / 2 + 0.2, b - 0.06, -0.16), (depth / 2 - 0.2, b + 0.06, -0.05), "hab_grey", kind="raw")


def build_solar(rng):
    with section("solar"):
        for p in plan.SOLAR:
            solar_wing(p, rng)
        # the power house the wings feed, its radiators, the cable trays between
        pf, pr = 70.0, -53.0
        box((pf - 2.5, pr - 2.0, 0.0), (pf + 2.5, pr + 2.0, 3.0), "hab_white", kind="raw")
        box((pf - 2.7, pr - 2.2, 3.0), (pf + 2.7, pr + 2.2, 3.2), "hab_grey", kind="raw")
        box((pf - 2.52, pr - 2.02, 1.2), (pf + 2.52, pr + 2.02, 1.45), "hull_accent", kind="raw")
        box((pf - 2.52, pr - 0.6, 0.1), (pf - 2.5, pr + 0.6, 2.2), "hab_grey", kind="raw")
        cbox((pf - 2.5, pr - 2.0, 0.0), (pf + 2.5, pr + 2.0, 3.2), tag="exterior")
        for k in range(5):
            box((pf - 2.0 + k * 1.0 - 0.04, pr + 2.0, 0.4), (pf - 2.0 + k * 1.0 + 0.04, pr + 4.2, 4.2), "hab_white", kind="raw")
        box((pf - 2.3, pr + 2.0, 0.2), (pf + 2.3, pr + 4.3, 0.4), "hab_grey", kind="raw")
        cbox((pf - 2.3, pr + 2.0, 0.0), (pf + 2.3, pr + 4.3, 4.2), tag="exterior")
        for a, b in (((58.0, -44.0), (58.0, -70.0)), ((82.0, -34.0), (82.0, -86.0)), ((106.0, -48.0), (106.0, -74.0)), ((58.0, -53.0), (106.0, -53.0))):
            lo, hi = (min(a[0], b[0]) - 0.15, min(a[1], b[1]) - 0.15), (max(a[0], b[0]) + 0.15, max(a[1], b[1]) + 0.15)
            box((lo[0], lo[1], -0.05), (hi[0], hi[1], 0.14), "hab_grey", kind="raw")
        # the feeder to the base: a tray on low posts to the ring's north-west
        path = [(pf - 2.5, pr + 1.0, 0.5), (56.0, -40.0, 0.5), (47.0, -30.0, 0.5), (41.0, -20.0, 0.5)]
        pipe(path, 0.09, "hull_accent", n=6, kind="raw")
        for q in path[1:-1]:
            cyl((q[0], q[1], -0.1), (q[0], q[1], 0.5), 0.07, "hab_grey", n=6, kind="raw")


# ----------------------------------------------------------------------------------------------
# The tank farm.
# ----------------------------------------------------------------------------------------------

def sphere_tank(c, radius, rng, band="concord_blue"):
    c = Vector(c)
    ball(c, radius, "hab_white", n=18, kind="raw")
    revolve(c - Z * (radius * 0.08), Z, [(0.0, radius * 1.01), (radius * 0.16, radius * 1.01), (radius * 0.16, radius * 0.96), (0.0, radius * 0.96)], band, n=18, kind="raw", loop=True)
    revolve(c - Z * (radius * 0.98), Z, [(0.0, radius * 0.2), (radius * 0.55, radius * 0.86), (radius * 0.62, radius * 0.82), (0.02, radius * 0.1)], "foil_gold", n=18, kind="raw", loop=True)
    cyl(c + Z * radius * 0.97, c + Z * (radius * 1.15), radius * 0.16, "hab_grey", n=8, kind="raw")
    for k in range(6):
        a = 2 * math.pi * (k + 0.5) / 6
        out = Vector((math.cos(a), math.sin(a), 0.0))
        top = c + out * radius * 0.93 - Z * radius * 0.3
        cyl(top, Vector((c[0] + out[0] * radius, c[1] + out[1] * radius, 0.0)), radius * 0.055, "hab_grey", n=6, kind="raw")
    cbox((c[0] - radius * 0.8, c[1] - radius * 0.8, 0.0), (c[0] + radius * 0.8, c[1] + radius * 0.8, c[2] + radius), tag="exterior")


def bullet_tank(p0, p1, radius, slot="foil_gold", band="hull_accent"):
    p0, p1 = Vector(p0), Vector(p1)
    length = (p1 - p0).length
    axis = (p1 - p0).normalized()
    dome_ = [(0.0, 0.0), (radius * 0.10, radius * 0.50), (radius * 0.30, radius * 0.82), (radius * 0.62, radius)]
    revolve(p0, axis, dome_ + [(length - d, r) for d, r in reversed(dome_)], slot, n=14, kind="raw")
    for t in (0.2, 0.5, 0.8):
        q = p0 + axis * (length * t)
        revolve(q - axis * 0.1, axis, [(0.0, radius + 0.05), (0.2, radius + 0.05), (0.2, radius - 0.02), (0.0, radius - 0.02)], band if t == 0.5 else "hab_grey", n=14, kind="raw", loop=True)
    side = axis.cross(Z)
    for t in (0.22, 0.78):
        q = p0 + axis * (length * t)
        hexa([Vector((q[0], q[1], 0.0)) - side * radius * 0.9 - axis * 0.2, Vector((q[0], q[1], 0.0)) + side * radius * 0.9 - axis * 0.2,
              Vector((q[0], q[1], q[2] - radius * 0.5)) + side * radius * 0.8 - axis * 0.2, Vector((q[0], q[1], q[2] - radius * 0.5)) - side * radius * 0.8 - axis * 0.2,
              Vector((q[0], q[1], 0.0)) - side * radius * 0.9 + axis * 0.2, Vector((q[0], q[1], 0.0)) + side * radius * 0.9 + axis * 0.2,
              Vector((q[0], q[1], q[2] - radius * 0.5)) + side * radius * 0.8 + axis * 0.2, Vector((q[0], q[1], q[2] - radius * 0.5)) - side * radius * 0.8 + axis * 0.2], "sintered", kind="raw")
    lo = [min(p0[i], p1[i]) - (radius if i != 2 else 0.0) for i in range(3)]
    hi = [max(p0[i], p1[i]) + radius for i in range(3)]
    cbox((lo[0], lo[1], 0.0), tuple(hi), tag="exterior")


def build_tanks(rng):
    (f0, f1), (r0, r1) = plan.TANKS["f"], plan.TANKS["r"]
    with section("tank_farm"):
        road("tank_farm", f0, f1, r0, r1, pitch=6.5)
        # a kerb round the farm, open toward the road
        for a, b in (((f0 + 0.4, r0 + 0.4), (f0 + 0.4, r1 - 0.4)), ((f1 - 0.4, r0 + 0.4), (f1 - 0.4, r1 - 0.4)), ((f0 + 0.4, r1 - 0.4), (f1 - 0.4, r1 - 0.4))):
            box((min(a[0], b[0]) - 0.2, min(a[1], b[1]) - 0.2, TOP), (max(a[0], b[0]) + 0.2, max(a[1], b[1]) + 0.2, 0.5), "sintered", kind="raw", faces={"+u": "hull_accent"})
            cbox((min(a[0], b[0]) - 0.2, min(a[1], b[1]) - 0.2, 0.0), (max(a[0], b[0]) + 0.2, max(a[1], b[1]) + 0.2, 0.5), tag="kerb")
        for k, r in enumerate((76.0, 86.5, 97.0)):
            sphere_tank((9.0, r, 5.0), 3.8, rng, band=("concord_blue", "hull_accent", "concord_blue")[k])
        for k, r in enumerate((73.5, 79.5, 85.5, 91.5)):
            bullet_tank((-7.0, r, 2.1), (1.0, r, 2.1), 1.5, slot="foil_gold" if k % 2 == 0 else "hab_white")
        # the pipe rack: along the tanks, then north to the shed
        rack_f = 3.2
        for r in (72.0, 80.0, 88.0, 96.0, 100.5):
            for f in (rack_f - 0.7, rack_f + 0.7):
                cyl((f, r, TOP), (f, r, 3.4), 0.07, "hab_grey", n=6, kind="raw")
            bar((rack_f - 0.9, r, 3.4), (rack_f + 0.9, r, 3.4), 0.1, 0.1, "hab_grey", kind="raw")
            bar((rack_f - 0.9, r, 2.6), (rack_f + 0.9, r, 2.6), 0.08, 0.08, "hab_grey", kind="raw")
        for dy, u, radius, slot in ((-0.5, 3.6, 0.14, "hull_accent"), (0.0, 3.62, 0.16, "hab_white"), (0.5, 3.58, 0.12, "concord_blue"), (-0.3, 2.78, 0.12, "foil_gold"), (0.35, 2.76, 0.1, "metal_bare")):
            pipe([(rack_f + dy, 71.0, u), (rack_f + dy, 101.0 + dy, u), (20.0, 101.0 + dy, u), (27.0 + dy, 94.0, u), (27.0 + dy, 94.0, u + 2.0), (28.1, 94.0 - dy, u + 2.0)], radius, slot, n=6, kind="raw")
        for f in (10.0, 17.0, 23.5):
            cyl((f, 101.0, 0.0), (f, 101.0, 3.5), 0.08, "hab_grey", n=6, kind="raw")
        for r in (76.0, 86.5, 97.0):
            pipe([(9.0, r, 1.1), (5.5, r, 1.1), (rack_f + 0.5, r - 0.6, 1.1), (rack_f + 0.5, r - 0.6, 3.5)], 0.11, "concord_blue", n=6, kind="raw")
        for r in (73.5, 79.5, 85.5, 91.5):
            pipe([(1.0, r, 2.1), (2.3, r, 2.1), (2.3, r + 0.5, 2.7)], 0.09, "hull_accent", n=6, kind="raw")
        # a pump skid, a fill point by the road with a hose
        box((12.0, 69.0, TOP), (15.0, 71.5, 0.4), "hab_grey", kind="raw")
        for k in range(2):
            cyl((12.8 + k * 1.4, 70.2, 0.4), (12.8 + k * 1.4, 70.2, 1.5), 0.45, "concord_blue", n=10, kind="raw")
            cyl((12.8 + k * 1.4, 70.2, 1.5), (12.8 + k * 1.4, 70.2, 1.9), 0.2, "metal_bare", n=8, kind="raw")
        cbox((12.0, 69.0, 0.0), (15.0, 71.5, 1.9), tag="prop")
        box((-9.0, 67.7, TOP), (-8.0, 68.5, 1.6), "hull_accent", kind="raw")
        hose([(-8.5, 67.7, 1.2), (-8.3, 67.2, 0.5), (-7.6, 66.6, 0.14), (-6.0, 66.2, 0.14), (-5.0, 67.0, 0.14)], 0.05, slot="rubber")
        flood_mast((f1 + 1.5, r0 + 2.0), ((f0 + f1) / 2, (r0 + r1) / 2), height=10.0, heads=2, kind_name="tank_farm", lumens=70000, radius=40.0)
    berm([(f0 - 0.6, r1 + 0.3), (f1 - 3.0, r1 + 0.3)], rng, crest=1.6, reach=3.0, side=-1.0)
    berm([(f0 - 0.4, r0 + 4.0), (f0 - 0.4, r1 - 1.0)], rng, crest=1.5, reach=3.0)


# ----------------------------------------------------------------------------------------------
# The processing shed, its conveyor and its heaps.
# ----------------------------------------------------------------------------------------------

def build_shed(rng):
    (f0, f1), (r0, r1) = plan.SHED["f"], plan.SHED["r"]
    h = plan.SHED["h"]
    hop = plan.HOPPER
    with section("shed"):
        box((f0, r0, -0.3), (f1, r1, h), "hab_grey", kind="raw")
        cbox((f0, r0, 0.0), (f1, r1, h), tag="exterior")
        walls = [([(f0, r0), (f0, r1)], (-1, 0, 0)), ([(f1, r1), (f1, r0)], (1, 0, 0)), ([(f0, r0), (f1, r0)], (0, -1, 0)), ([(f1, r1), (f0, r1)], (0, 1, 0))]
        for (a, b), out in walls:
            clad([V(a[0], a[1], 1.2), V(b[0], b[1], 1.2), V(b[0], b[1], h - 1.4), V(a[0], a[1], h - 1.4)], out, rng, slot="hab_white", alt=(("hab_grey", 0.12),), max_size=6.5, min_size=3.0, height=0.07, gap=0.08)
            clad([V(a[0], a[1], h - 1.3), V(b[0], b[1], h - 1.3), V(b[0], b[1], h - 0.1), V(a[0], a[1], h - 0.1)], out, rng, slot="concord_blue", alt=(), grid=(6, 1), height=0.08, gap=0.06)
            clad([V(a[0], a[1], 0.0), V(b[0], b[1], 0.0), V(b[0], b[1], 1.1), V(a[0], a[1], 1.1)], out, rng, slot="sintered", alt=(), grid=(8, 1), height=0.14, gap=0.05)
        # the roof: a raised monitor with lit louvres, a stack, vents, radiator fins along the east side
        box((f0 - 0.3, r0 - 0.3, h), (f1 + 0.3, r1 + 0.3, h + 0.35), "hab_grey", kind="raw")
        box((f0 + 4.0, r0 + 7.0, h + 0.35), (f1 - 4.0, r1 - 7.0, h + 2.6), "hab_white", kind="raw")
        box((f0 + 3.6, r0 + 6.6, h + 2.6), (f1 - 3.6, r1 - 6.6, h + 2.85), "hab_grey", kind="raw")
        for r in (r0 + 6.98, r1 - 7.0):
            box((f0 + 4.6, r - 0.02, h + 1.0), (f1 - 4.6, r + 0.04, h + 2.0), "window_lit", kind="raw")
        cyl((f0 + 6.0, r1 - 4.0, h + 0.35), (f0 + 6.0, r1 - 4.0, h + 9.0), 0.9, "hab_grey", n=12, kind="raw", radius1=0.7)
        cyl((f0 + 6.0, r1 - 4.0, h + 8.2), (f0 + 6.0, r1 - 4.0, h + 8.6), 0.78, "hull_accent", n=12, kind="raw")
        for k in range(3):
            cyl((f1 - 5.0 - k * 2.6, r0 + 3.5, h + 0.35), (f1 - 5.0 - k * 2.6, r0 + 3.5, h + 1.5), 0.7, "hab_grey", n=10, kind="raw")
        for k in range(9):
            f = lerp(f0 + 3.0, f1 - 3.0, k / 8)
            box((f - 0.05, r1 + 0.1, 2.5), (f + 0.05, r1 + 2.6, 9.5), "hab_white", kind="raw")
        box((f0 + 2.6, r1, 2.2), (f1 - 2.6, r1 + 2.7, 2.5), "hab_grey", kind="raw")
        box((f0 + 2.6, r1, 9.5), (f1 - 2.6, r1 + 2.7, 9.7), "hab_grey", kind="raw")
        for f in (f0 + 2.8, f1 - 2.8):
            cyl((f, r1 + 2.4, 0.0), (f, r1 + 2.4, 2.3), 0.12, "hab_grey", n=6, kind="raw")
        cbox((f0 + 2.6, r1, 2.2), (f1 - 2.6, r1 + 2.7, 9.7), tag="exterior")
        # the west face (toward the road): the loading door (shut), the dock with cut ice on pallets, the name
        box((f0 + 8.0, r0 - 0.16, 0.0), (f0 + 16.0, r0, 6.2), "hab_grey", kind="raw")
        for k in range(8):
            box((f0 + 8.2, r0 - 0.2, 0.2 + k * 0.75), (f0 + 15.8, r0 - 0.14, 0.82 + k * 0.75), "hab_white", kind="raw")
        box((f0 + 7.6, r0 - 0.22, 6.2), (f0 + 16.4, r0, 6.7), "hull_accent", kind="raw")
        box((f0 + 18.5, r0 - 0.12, 0.0), (f0 + 19.8, r0, 2.3), "hab_grey", kind="raw")
        box((f0 + 19.9, r0 - 0.1, 1.2), (f0 + 20.1, r0, 1.5), "light_green", kind="raw")
        road("shed_dock", f0 + 2.0, f1 - 2.0, plan.EAST_ROAD["r"][1], r0, chamfer="ns", pitch=5.0)
        for k, (f, r, n) in enumerate(((f0 + 5.0, r0 - 2.6, 3), (f0 + 5.0, r0 - 4.2, 2), (f0 + 20.5, r0 - 2.2, 3), (f0 + 22.2, r0 - 2.2, 1))):
            box((f - 0.75, r - 0.75, TOP), (f + 0.75, r + 0.75, TOP + 0.14), "hab_grey", kind="raw")
            for i in range(n):
                box((f - 0.62, r - 0.62, TOP + 0.14 + i * 0.66), (f + 0.62, r + 0.62, TOP + 0.78 + i * 0.66), "ice", kind="raw")
            cbox((f - 0.75, r - 0.75, 0.0), (f + 0.75, r + 0.75, TOP + 0.14 + n * 0.66), tag="cargo")
        cargo_pod((f0 + 11.0, r0 - 3.2), 0.0, rng, band="hull_accent")
        flood_mast((f0 - 1.5, r0 - 1.2), (f0 + 12.0, r0 - 6.0), height=9.0, heads=2, kind_name="shed_dock", lumens=70000, radius=36.0)
        # the conveyor: from the hopper in the north up to a head house on the north wall
        head = Vector((f1 + 1.2, hop[1], 8.6))
        foot = Vector((hop[0] - 4.0, hop[1], 1.6))
        box((f1, hop[1] - 2.0, 6.6), (f1 + 3.0, hop[1] + 2.0, 10.2), "hab_white", kind="raw")
        box((f1, hop[1] - 2.04, 9.0), (f1 + 3.04, hop[1] + 2.04, 9.4), "hull_accent", kind="raw")
        along = (foot - head).normalized()
        length = (foot - head).length
        side = Vector((0, 1, 0))
        upv = along.cross(side)
        if upv.z < 0:
            upv = -upv
        for s in (-1, 1):
            for lift in (0.0, 1.5):
                bar(head + side * s * 1.0 + upv * lift, foot + side * s * 1.0 + upv * lift, 0.14, 0.14, "hull_accent", kind="raw", up=upv)
        bays = 12
        for i in range(bays + 1):
            q = head.lerp(foot, i / bays)
            for s in (-1, 1):
                bar(q + side * s * 1.0, q + side * s * 1.0 + upv * 1.5, 0.08, 0.08, "hab_grey", kind="raw", up=along)
                if i < bays:
                    nxt = head.lerp(foot, (i + 1) / bays)
                    bar(q + side * s * 1.0 + upv * (1.5 if i % 2 else 0.0), nxt + side * s * 1.0 + upv * (0.0 if i % 2 else 1.5), 0.06, 0.06, "hab_grey", kind="raw", up=upv)
            bar(q - side * 1.0, q + side * 1.0, 0.08, 0.08, "hab_grey", kind="raw", up=upv)
        bar(head + upv * 0.25, foot + upv * 0.25, 1.5, 0.08, "rubber", kind="raw", up=upv)
        for i in range(14):
            q = head.lerp(foot, (i + rng.uniform(0.2, 0.8)) / 14) + upv * 0.3
            ball(q + side * rng.uniform(-0.3, 0.3), rng.uniform(0.22, 0.4), "regolith_dark", n=6, kind="raw", squash=0.6, axis=upv)
        for t in (0.33, 0.68):
            q = head.lerp(foot, t)
            for s in (-1, 1):
                bar(Vector((q[0], q[1] + s * 2.0, 0.0)), q + side * s * 1.0, 0.16, 0.16, "hab_grey", kind="raw")
            bar(Vector((q[0], q[1] - 2.0, q[2] * 0.5)), Vector((q[0], q[1] + 2.0, q[2] * 0.5)), 0.1, 0.1, "hab_grey", kind="raw")
            box((q[0] - 0.5, q[1] - 2.5, -0.3), (q[0] + 0.5, q[1] + 2.5, 0.25), "sintered", kind="raw")
            cbox((q[0] - 0.5, q[1] - 2.5, 0.0), (q[0] + 0.5, q[1] + 2.5, q[2]), tag="exterior")
        # the hopper the loader tips into, on four legs, with a regolith ramp up to its lip
        hf, hr = hop
        rings = [[(hf + sf * s, hr + sr * s, u) for sf, sr in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for s, u in ((0.8, 1.9), (2.6, 4.2), (2.6, 4.6))]
        loft_solid(rings, "hull_accent", kind="raw")
        box((hf - 2.4, hr - 2.4, 4.3), (hf + 2.4, hr + 2.4, 4.75), "regolith_dark", kind="raw")
        for sf in (-1, 1):
            for sr in (-1, 1):
                bar((hf + sf * 2.4, hr + sr * 2.4, 0.0), (hf + sf * 2.4, hr + sr * 2.4, 4.3), 0.2, 0.2, "hab_grey", kind="raw")
            bar((hf + sf * 2.4, hr - 2.4, 0.3), (hf + sf * 2.4, hr + 2.4, 3.6), 0.08, 0.08, "hab_grey", kind="raw")
        cbox((hf - 2.6, hr - 2.6, 0.0), (hf + 2.6, hr + 2.6, 4.75), tag="exterior")
        ramp_pts = [(hf + 2.6, hr - 2.8, -0.2), (hf + 2.6, hr + 2.8, -0.2), (hf + 2.6, hr + 2.8, 4.2), (hf + 2.6, hr - 2.8, 4.2),
                    (hf + 16.0, hr - 4.2, -0.2), (hf + 16.0, hr + 4.2, -0.2), (hf + 16.0, hr + 4.2, 0.0), (hf + 16.0, hr - 4.2, 0.0)]
        hexa(ramp_pts, "regolith", kind="smooth")
        chexa(ramp_pts, tag="berm")
        for side_ in (-1, 1):
            berm([(hf + 3.0, hr + side_ * 2.6), (hf + 15.0, hr + side_ * 3.9)] if side_ < 0 else [(hf + 15.0, hr + side_ * 3.9), (hf + 3.0, hr + side_ * 2.6)], rng, crest=2.6, reach=3.0, lip=0.3, taper=(side_ > 0, side_ < 0))
        loader((hf + 20.0, hr + 1.0), 185.0, rng)
        # heaps: raw regolith by the hopper, dark tailings east of the shed, slag by the stack
        for c, radius, height, slot in (((hf + 6.0, hr - 14.0), 6.5, 3.6, "regolith"), ((hf - 3.0, hr - 11.0), 4.5, 2.4, "regolith"), ((hf + 10.0, hr + 12.0), 5.5, 3.0, "regolith"),
                                         (((f0 + f1) / 2 + 6.0, r1 + 9.5), 6.0, 3.4, "regolith_dark"), (((f0 + f1) / 2 - 6.0, r1 + 8.0), 4.0, 2.2, "regolith_dark")):
            mound(c, radius, height, rng, slot=slot, n=12)
            cprism([at(c, 45.0 * i, radius * 0.6, 0.0) for i in range(8)], (0, 0, height * 0.7), tag="berm")
        # a chute from the east wall on to the tailings
        bar(Vector(((f0 + f1) / 2 + 6.0, r1 + 2.6, 5.4)), Vector(((f0 + f1) / 2 + 6.0, r1 + 8.6, 3.3)), 1.0, 0.12, "hab_grey", kind="raw")
    sign("TYCHO ICE AND ORE", ((f0 + f1) / 2, r0 - 0.12, 7.2), (0, -1, 0), 0.16, "concord_blue", depth=0.04, sink=0.02)


# ----------------------------------------------------------------------------------------------
# Roads, stones, craters.
# ----------------------------------------------------------------------------------------------

def crater(c, radius, rng, depth_rim=0.35):
    """A small old crater: only its raised rim stands above the levelled ground."""
    rings = []
    n = 20
    for i in range(n):
        az = 360.0 * i / n
        k = rng.uniform(0.85, 1.15)
        rings.append([at(c, az, radius * 0.72, -0.15), at(c, az, radius * 0.9, depth_rim * k * 0.7), at(c, az, radius, depth_rim * k), at(c, az, radius * 1.25, depth_rim * k * 0.45), at(c, az, radius * 1.8, -0.1), at(c, az, radius * 1.8, -0.25)])
    ring_loft(rings, "regolith", kind="smooth")


def clear_of_everything(f, r, margin=0.0):
    """Is (f, r) out on the open plain, off every slab, building and berm?"""
    if plan.indoors(f, r):
        return False
    hf, hr = plan.HALL
    if math.hypot(f - hf, r - hr) < 46.0 + margin:
        return False
    boxes = [(-104.0, -34.0, -72.0, 62.0), (-32.0, -14.0, -66.0, 58.0), (-84.0, 58.0, 58.0, 70.0), (-64.0, 36.0, -84.0, -74.0), (10.0, 34.0, -78.0, -42.0),
             (-14.0, 20.0, 64.0, 110.0), (24.0, 60.0, 64.0, 112.0), (50.0, 112.0, -98.0, -28.0), (40.0, 80.0, 6.0, 40.0), (54.0, 116.0, 66.0, 112.0)]
    return not any(a - margin < f < b + margin and c - margin < r < d + margin for a, b, c, d in boxes)


def build_ground(rng):
    with section("roads"):
        (wf0, wf1), (wr0, wr1) = plan.WEST_ROAD["f"], plan.WEST_ROAD["r"]
        road("west_road", wf0, wf1, wr0, wr1)
        p1 = plan.PADS[0]
        road("pad_1_spur", -62.0, -56.0, wr1, p1["centre"][1] - p1["size"] / 2 - 0.45, chamfer="ns", pitch=3.0)
        (ef0, ef1), (er0, er1) = plan.EAST_ROAD["f"], plan.EAST_ROAD["r"]
        road("east_road", ef0, ef1, er0, er1)
        road("airlock_link", -24.0, -18.0, plan.APRON["r"][1], er0, chamfer="ns", pitch=3.0)
        p2 = plan.PADS[1]
        road("pad_2_spur", ef0, p2["centre"][0] - p2["size"] / 2 - 0.45, p2["centre"][1] - 3.0, er0, chamfer="sw", pitch=3.0)
        # marker posts with blue lamps along the roads
        for f in range(-56, 34, 18):
            for r in (wr0 - 0.6, wr1 + 0.6):
                cyl((f, r, 0.0), (f, r, 0.9), 0.05, "hab_grey", n=6, kind="raw")
                cyl((f, r, 0.9), (f, r, 1.0), 0.07, "light_blue", n=6, kind="raw")
        for f in range(-70, 56, 18):
            cyl((f, er1 + 0.6, 0.0), (f, er1 + 0.6, 0.9), 0.05, "hab_grey", n=6, kind="raw")
            cyl((f, er1 + 0.6, 0.9), (f, er1 + 0.6, 1.0), 0.07, "light_blue", n=6, kind="raw")
    with section("plain"):
        placed_count = 0
        tries = 0
        while placed_count < 60 and tries < 2000:
            tries += 1
            az, d = rng.uniform(0, 360), rng.uniform(40.0, plan.SITE_RADIUS - 4.0)
            f, r = d * math.cos(math.radians(az)), d * math.sin(math.radians(az))
            if not clear_of_everything(f, r, 2.0):
                continue
            boulder((f, r), rng.uniform(0.25, 1.1) if rng.random() < 0.85 else rng.uniform(1.2, 2.0), rng)
            placed_count += 1
        for c, radius in (((-10.0, -110.0), 5.0), ((118.0, 30.0), 6.5), ((-112.0, 78.0), 4.0), ((40.0, 128.0), 3.5), ((-124.0, -8.0), 3.0)):
            crater(c, radius, rng)


def build_works(rng_of):
    build_garage(rng_of(51))
    build_mast(rng_of(52))
    build_solar(rng_of(53))
    build_tanks(rng_of(54))
    build_shed(rng_of(55))
    build_ground(rng_of(56))
