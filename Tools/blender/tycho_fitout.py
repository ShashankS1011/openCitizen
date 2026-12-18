"""What stands in Tycho Deep's rooms, and where its people are: the hall's four stalls (Concord Stores,
the Dust Bowl bar, Pad Control, the Shipyard), its planter under the grow lamp, benches and a
vendor's cart; the mess, the hydroponics bay, the rover bay overlook, the observation gallery, and the
odds and ends of the tubes and nodes.

Fit-out against a wall is built in the wall's own frame (kit.on_wall): x along the wall (to the right
of someone looking at it), y out of it into the room, z up from the floor."""

import math

from mathutils import Vector

import tycho_plan as plan
from tycho_kit import *                                         # noqa: F401,F403
from tycho_kit import TOP, Z
from tycho_base import C, HA, module_frame

STALL_BACK = 13.2          # the stalls' back panels stand this far from the hall's middle
COUNTER = (-3.85, 0.8, 1.9, 2.7, 1.06)     # x0, x1, y0, y1, height: the gap staff walk out through is from x1 to the right-hand post
STAFF = (0.6, 1.2)         # where each stall's keeper stands (x, y), by the till at the open end of the counter


def hall_wall(az, dist=HA):
    p = at(C, az, dist)
    return on_wall((p[0], p[1], TOP), tuple(-out_dir(az)))


def terminal(x, y, face=1):
    """A desk screen on a stalk, tilted, looking toward -y (the clerk) for face = 1."""
    box((x - 0.06, y - 0.06, 1.06), (x + 0.06, y + 0.06, 1.1), "metal_dark", kind="raw")
    box((x - 0.02, y - 0.02, 1.1), (x + 0.02, y + 0.02, 1.26), "metal_dark", kind="raw")
    hexa([(x - 0.24, y - 0.02 * face, 1.2), (x + 0.24, y - 0.02 * face, 1.2), (x + 0.24, y + 0.02 * face, 1.2), (x - 0.24, y + 0.02 * face, 1.2),
          (x - 0.24, y + 0.06 * face, 1.5), (x + 0.24, y + 0.06 * face, 1.5), (x + 0.24, y + 0.1 * face, 1.5), (x - 0.24, y + 0.1 * face, 1.5)], "hab_grey", kind="trim")
    hexa([(x - 0.22, y - 0.025 * face, 1.22), (x + 0.22, y - 0.025 * face, 1.22), (x + 0.22, y - 0.02 * face, 1.22), (x - 0.22, y - 0.02 * face, 1.22),
          (x - 0.22, y + 0.055 * face, 1.48), (x + 0.22, y + 0.055 * face, 1.48), (x + 0.22, y + 0.06 * face, 1.48), (x - 0.22, y + 0.06 * face, 1.48)], "screen", kind="raw")


def board(x0, x1, z0, z1, rng, y=0.0, rows=5, slot="screen", depth=0.07):
    """A display board on the wall being built on: a dark frame with rows of glowing bars like text."""
    box((x0, y, z0), (x1, y + depth, z1), "decal_dark", kind="trim")
    step = (z1 - z0 - 0.16) / rows
    for i in range(rows):
        z = z1 - 0.08 - (i + 0.5) * step
        x = x0 + 0.1
        while x < x1 - 0.3:
            w = rng.uniform(0.15, 0.55)
            if x + w > x1 - 0.1:
                break
            box((x, y + depth, z - step * 0.28), (x + w, y + depth + 0.006, z + step * 0.28), slot if rng.random() < 0.8 else "sign_glow", kind="raw")
            x += w + rng.uniform(0.06, 0.25)


def stall_shell(name, accent="concord_blue", lamp="light_white"):
    """What every stall has: a back panel across the drum wall, a side wing, a canopy with its name on
    the fascia, the counter with a gap at its right-hand end. Built in hall_wall(az, STALL_BACK)."""
    x0, x1, y0, y1, h = COUNTER
    box((-4.0, -0.25, 0.0), (4.0, 0.0, 3.0), "hab_grey", kind="raw", faces={"+r": "interior_dark"})
    cbox((-4.0, -0.25, 0.0), (4.0, 0.0, 3.0), tag="wall")
    box((-4.0, 0.0, 0.0), (-3.85, 2.95, 3.0), "hab_white", kind="hard")
    cbox((-4.0, 0.0, 0.0), (-3.85, 2.95, 3.0), tag="wall")
    box((3.85, 0.0, 0.0), (4.0, 0.9, 3.0), "hab_white", kind="hard")
    cbox((3.85, 0.0, 0.0), (4.0, 0.9, 3.0), tag="wall")
    box((3.86, 2.8, 0.0), (3.98, 2.92, 2.9), "hab_grey", kind="trim")
    cbox((3.84, 2.78, 0.0), (4.0, 2.94, 2.9), tag="post")
    # the canopy and its fascia
    box((-4.05, -0.8, 2.9), (4.05, 3.0, 3.02), "hab_white", kind="raw")
    box((-4.05, 2.9, 3.02), (4.05, 3.0, 3.6), "decal_dark", kind="raw")
    box((-4.05, 2.88, 2.84), (4.05, 3.02, 2.9), accent, kind="raw")
    text(name, (0.0, 3.0, 3.1), (1, 0, 0), (0, 0, 1), min(0.058, 6.8 / text_width(name, 1.0)), "strip_blue" if accent == "concord_blue" else "sign_glow", depth=0.02, sink=0.005)
    for x in (-2.6, -0.6, 1.4):
        box((x - 0.5, 1.6, 2.86), (x + 0.5, 1.9, 2.9), lamp, kind="raw")
    # the counter
    box((x0, y0, 0.0), (x1, y1 - 0.06, h - 0.05), "hab_white", kind="hard")
    box((x0, y0 - 0.06, h - 0.05), (x1 + 0.05, y1, h), "hab_grey", kind="hard")
    box((x0 + 0.05, y1 - 0.06, 0.1), (x1 - 0.05, y1 - 0.045, h - 0.12), "interior_dark", kind="raw")
    box((x0 + 0.05, y1 - 0.05, 0.74), (x1 - 0.05, y1 - 0.03, 0.8), accent, kind="raw")
    box((x0 + 0.05, y1 - 0.05, 0.03), (x1 - 0.05, y1 - 0.035, 0.09), "strip_blue", kind="raw")
    cbox((x0, y0 - 0.06, 0.0), (x1 + 0.05, y1, h), tag="counter")
    terminal(STAFF[0] - 0.35, y0 + 0.3)


def shelves(x0, x1, rng, goods="boxes", levels=(0.5, 1.1, 1.7, 2.3), depth=0.45):
    for x in (x0, (x0 + x1) / 2, x1):
        box((x - 0.03, 0.0, 0.0), (x + 0.03, depth, 2.85), "metal_dark", kind="raw")
    for u in levels:
        box((x0, 0.0, u - 0.04), (x1, depth, u), "hab_grey", kind="raw")
        box((x0 + 0.05, depth - 0.03, u - 0.06), (x1 - 0.05, depth, u - 0.04), "strip_blue", kind="raw")
        x = x0 + 0.1
        while x < x1 - 0.3:
            if goods == "bottles":
                if rng.random() < 0.85:
                    hgt = rng.uniform(0.2, 0.34)
                    slot = rng.choice(("glass_tower_pale", "hull_accent", "concord_blue", "hab_white", "plant_dark", "produce", "foil_gold"))
                    cyl((x + 0.045, depth * 0.55, u), (x + 0.045, depth * 0.55, u + hgt), 0.04, slot, n=6, kind="raw")
                x += 0.09 + rng.uniform(0.03, 0.09)
            elif goods == "parts":
                w = rng.uniform(0.3, 0.7)
                if x + w > x1 - 0.08:
                    break
                roll = rng.random()
                if roll < 0.4:
                    cyl((x + w / 2, depth * 0.5, u), (x + w / 2, depth * 0.5, u + rng.uniform(0.2, 0.4)), w * 0.36, rng.choice(("metal_bare", "metal_dark", "hab_grey")), n=8, kind="raw", radius1=w * rng.uniform(0.2, 0.36))
                elif roll < 0.85:
                    box((x, 0.08, u), (x + w, depth - 0.06, u + rng.uniform(0.15, 0.38)), rng.choice(("hab_grey", "hab_white", "hull_accent", "hazard", "metal_dark")), kind="raw")
                x += w + rng.uniform(0.08, 0.3)
            else:
                w = rng.uniform(0.3, 0.7)
                if x + w > x1 - 0.08:
                    break
                if rng.random() < 0.88:
                    hgt = rng.uniform(0.2, 0.45)
                    slot = rng.choice(("hab_white", "concord_blue", "cargo_teal", "hab_grey", "canvas_light", "hull_accent", "plant_green", "produce"))
                    box((x, 0.08, u), (x + w, depth - 0.06, u + hgt), slot, kind="raw")
                x += w + rng.uniform(0.04, 0.2)


def build_stalls(rng):
    with section("hall_market"), hall_wall(315.0, STALL_BACK):
        stall_shell("CONCORD STORES")
        shelves(-3.8, 3.8, rng)
        for x0, x1 in ((-3.2, -1.9), (-1.4, -0.3)):
            box((x0, 2.1, 1.06), (x1, 2.55, 1.1), "hab_grey", kind="raw")
            box((x0 + 0.03, 2.12, 1.1), (x1 - 0.03, 2.53, 1.4), "glass", kind="raw")
            for k in range(3):
                x = lerp(x0 + 0.2, x1 - 0.2, k / 2)
                box((x - 0.1, 2.22, 1.1), (x + 0.1, 2.42, 1.17 + 0.05 * k), rng.choice(("foil_gold", "concord_blue", "produce", "metal_bare")), kind="raw")
        for i, (x, y, z) in enumerate(((-3.3, 3.45, 0.0), (-2.35, 3.45, 0.0), (-3.1, 3.45, 0.6))):
            crate((x - 0.42, y - 0.4, z), (x + 0.42, y + 0.4, z + 0.6 - 0.2 * (i == 2)), slot=("hab_grey", "hab_white", "cargo_teal")[i], collide=False)
        cbox((-3.75, 3.0, 0.0), (-1.9, 3.88, 1.0), tag="furniture")
        spot("trader", (STAFF[0], STAFF[1], 0.0), (0, 1), note="the storekeeper behind the Concord Stores counter, by the till at its open end")
        spot("traveller", (-1.0, 3.5, 0.0), (0, -1), note="a customer at the Concord Stores counter")
        note_light("stall_stores", (0.0, 2.0, 2.5), colour=(1.0, 0.95, 0.88), lumens=20000, radius=9.0)
    with section("hall_bar"), hall_wall(45.0, STALL_BACK):
        stall_shell("THE DUST BOWL", accent="hull_accent", lamp="light_warm")
        box((-3.8, 0.0, 0.0), (3.8, 0.55, 0.95), "hab_grey", kind="hard")
        box((-3.82, 0.0, 0.95), (3.82, 0.6, 1.0), "metal_bare", kind="hard")
        cbox((-3.8, 0.0, 0.0), (3.8, 0.6, 1.0), tag="counter")
        shelves(-3.8, 3.8, rng, goods="bottles", levels=(1.35, 1.75, 2.15, 2.55), depth=0.32)
        for x in (-2.9, -1.2):
            for k in range(3):                               # taps
                box((x + k * 0.16 - 0.02, 2.1, 1.06), (x + k * 0.16 + 0.02, 2.14, 1.34), "metal_bare", kind="raw")
                box((x + k * 0.16 - 0.02, 2.1, 1.3), (x + k * 0.16 + 0.02, 2.26, 1.34), "metal_bare", kind="raw")
        for x in (-2.0, -0.4, -3.4):
            cyl((x, 2.45, 1.06), (x, 2.45, 1.2), 0.035, "glass_tower_pale", n=6, kind="raw")
        for k in range(5):
            stool((-3.3 + k * 0.9, 3.2, 0.0))
        box((-3.8, 2.72, 0.18), (0.8, 2.78, 0.22), "metal_bare", kind="raw")
        for x in (-3.7, -1.5, 0.7):
            box((x - 0.02, 2.7, 0.0), (x + 0.02, 2.78, 0.22), "metal_bare", kind="raw")
        spot("bartender", (STAFF[0], STAFF[1], 0.0), (0, 1), note="behind the Dust Bowl's bar, bottles at their back, by the open end of the counter")
        spot("traveller", (-2.4, 3.2, 0.0), (0, -1), pose="sit", note="on a bar stool (seat top 0.74 above the floor), facing the bar")
        spot("traveller", (-0.6, 3.2, 0.0), (0, -1), pose="sit", note="on a bar stool (seat top 0.74 above the floor), facing the bar")
        note_light("stall_bar", (0.0, 2.0, 2.5), colour=(1.0, 0.8, 0.55), lumens=18000, radius=9.0)
    with section("hall_pad_control"), hall_wall(135.0, STALL_BACK):
        stall_shell("PAD CONTROL")
        board(-3.6, 1.2, 1.2, 2.75, rng, rows=7)
        box((1.5, 0.0, 1.0), (3.6, 0.07, 2.75), "decal_dark", kind="trim")            # a plan of the field: two pads and the tubes
        box((1.7, 0.07, 1.25), (2.5, 0.076, 2.05), "screen", kind="raw")
        box((2.75, 0.07, 1.45), (3.2, 0.076, 1.9), "screen", kind="raw")
        box((2.05, 0.07, 2.05), (2.13, 0.076, 2.5), "strip_blue", kind="raw")
        box((2.05, 0.07, 2.5), (3.0, 0.076, 2.56), "strip_blue", kind="raw")
        box((2.94, 0.07, 1.9), (3.0, 0.076, 2.5), "strip_blue", kind="raw")
        box((-3.7, 0.0, 0.0), (3.7, 0.5, 0.9), "hab_grey", kind="hard")
        cbox((-3.7, 0.0, 0.0), (3.7, 0.5, 0.9), tag="counter")
        for x in (-2.6, -1.0):
            terminal(x, 2.2)
        for x in (-3.0, -1.6):
            box((x, 2.1, 1.06), (x + 0.5, 2.5, 1.09), "hab_white", kind="raw")
        spot("dock_master", (STAFF[0], STAFF[1], 0.0), (0, 1), note="the dock master behind the Pad Control desk, the pad board at their back")
        spot("traveller", (-1.2, 3.6, 0.0), (0, -1), note="a pilot waiting at the Pad Control desk")
        note_light("stall_pad_control", (0.0, 2.0, 2.5), colour=(0.85, 0.93, 1.0), lumens=20000, radius=9.0)
    with section("hall_shipyard"), hall_wall(225.0, STALL_BACK):
        stall_shell("SHIPYARD", accent="hull_accent")
        shelves(-3.8, 0.8, rng, goods="parts")
        board(1.2, 3.6, 1.3, 2.6, rng, rows=5)
        revolve((-2.6, 2.3, 1.06), (0, 0, 1), [(0.0, 0.3), (0.12, 0.3), (0.5, 0.16), (0.56, 0.2), (0.56, 0.0)], "metal_dark", n=10, kind="raw")       # an engine bell on the counter
        box((-1.6, 2.1, 1.06), (-0.9, 2.5, 1.2), "hull_accent", kind="raw")
        # a landing leg on a stand and a parts crate out in front
        box((-3.7, 3.0, 0.0), (-2.7, 3.8, 0.25), "hab_grey", kind="hard")
        bar((-3.2, 3.4, 0.25), (-3.2, 3.4, 1.7), 0.16, 0.16, "metal_bare", kind="trim")
        bar((-3.2, 3.4, 1.0), (-2.95, 3.2, 0.3), 0.07, 0.07, "metal_dark", kind="raw")
        box((-3.5, 3.1, 0.25), (-2.9, 3.7, 0.33), "metal_dark", kind="raw")
        crate((-2.5, 3.0, 0.0), (-1.7, 3.65, 0.7), slot="hull_accent", band="hab_grey", collide=False)
        cbox((-3.7, 3.0, 0.0), (-1.7, 3.8, 1.0), tag="furniture")
        spot("mechanic", (STAFF[0], STAFF[1], 0.0), (0, 1), note="the yard foreman behind the Shipyard desk, parts shelves at their back")
        note_light("stall_shipyard", (0.0, 2.0, 2.5), colour=(1.0, 0.92, 0.8), lumens=20000, radius=9.0)


def build_hall_floor(rng):
    with section("hall_centre"):
        # The planter under the grow lamp.
        cf, cr = C
        revolve((cf, cr, TOP), Z, [(0.0, 2.6), (0.55, 2.6), (0.55, 2.35), (0.42, 2.35)], "hab_white", n=24, kind="trim")
        revolve((cf, cr, TOP + 0.04), Z, [(0.0, 2.62), (0.05, 2.62)], "strip_blue", n=24, kind="raw")
        revolve((cf, cr, TOP), Z, [(0.0, 2.36), (0.46, 2.36)], "soil", n=24, kind="raw")
        cprism([at(C, 45.0 * i + 22.5, 2.8, TOP) for i in range(8)], (0, 0, 0.6), tag="planter")
        base = TOP + 0.46
        cyl((cf, cr, base), (cf, cr, base + 1.7), 0.09, "wood_dark", n=6, kind="raw")
        for k in range(4):
            a = rng.uniform(0, 6.28)
            ball((cf + 0.5 * math.cos(a), cr + 0.5 * math.sin(a), base + 1.9 + 0.35 * k), rng.uniform(0.7, 0.95), rng.choice(("plant_green", "plant_dark")), n=10, kind="smooth", squash=0.8)
        for k in range(9):
            a = 2 * math.pi * k / 9 + rng.uniform(-0.2, 0.2)
            d = rng.uniform(1.2, 1.95)
            size = rng.uniform(0.6, 1.0)
            ball((cf + d * math.cos(a), cr + d * math.sin(a), base + size * 0.4), size * 0.55, rng.choice(("plant_green", "plant_dark", "plant_green")), n=8, kind="smooth", squash=0.8)
            if k % 3 == 0:
                ball((cf + d * math.cos(a) + 0.2, cr + d * math.sin(a), base + size * 0.75), 0.12, "produce", n=6, kind="smooth")
        # the lamp: a ring of magenta hung on four rods from the dome's crown
        crown = plan.DRUM_H + plan.DOME_RISE
        ring_u = 5.0
        revolve((cf, cr, ring_u), Z, [(0.0, 2.3), (0.16, 2.3), (0.16, 1.9), (0.0, 1.9)], "hab_grey", n=24, kind="raw", loop=True)
        revolve((cf, cr, ring_u - 0.03), Z, [(0.0, 2.24), (0.03, 2.24), (0.03, 1.96), (0.0, 1.96)], "grow_light", n=24, kind="raw", loop=True)
        for k in range(4):
            p = at(C, 45.0 + 90.0 * k, 2.1, ring_u + 0.16)
            cyl(p, (cf + (p[0] - cf) * 0.35, cr + (p[1] - cr) * 0.35, crown - 0.42), 0.018, "metal_dark", n=4, kind="raw")
        note_light("hall_grow_lamp", (cf, cr, ring_u - 0.5), colour=(1.0, 0.55, 0.9), lumens=30000, radius=14.0)
        note_light("hall_dome", (cf, cr, 8.5), colour=(0.9, 0.95, 1.0), lumens=90000, radius=30.0)
        # Benches round the planter, their backs to it.
        for k in range(4):
            az = 45.0 + 90.0 * k
            p = at(C, az, 4.35, TOP)
            bench(p, az - 90.0, length=2.6)
            if k in (1, 3):
                d = out_dir(az)
                note_spot("traveller", (p[0], p[1], TOP), (d[0], d[1]), pose="sit", note="on a bench by the hall's planter, back to the plants (seat top 0.47 above the floor)")
        # The vendor's cart: greens from the hydroponics bay, under a blue canopy.
        az = 292.5
        p = at(C, az, 6.7, TOP)
        with placed(p, forward=(-out_dir(az)[1], out_dir(az)[0], 0.0)):                # x along the cart, y toward the hall's middle
            box((-0.95, -0.45, 0.35), (0.95, 0.45, 0.95), "hab_white", kind="hard")
            box((-0.95, -0.46, 0.6), (0.95, -0.44, 0.75), "concord_blue", kind="raw")
            for sx in (-0.7, 0.7):
                wheel((sx, -0.47, 0.22), (0, 1, 0), radius=0.22, width=0.08, n=8)
                wheel((sx, 0.47, 0.22), (0, 1, 0), radius=0.22, width=0.08, n=8)
            for sx in (-0.9, 0.9):
                for sy in (-0.4, 0.4):
                    cyl((sx, sy, 0.95), (sx, sy, 2.25), 0.02, "metal_bare", n=4, kind="raw")
            box((-1.1, -0.6, 2.25), (1.1, 0.6, 2.3), "fabric_blue", kind="raw")
            box((-1.1, -0.62, 2.1), (1.1, -0.6, 2.3), "fabric_blue", kind="raw")
            for k in range(4):
                x = -0.7 + k * 0.47
                box((x - 0.2, -0.3, 0.95), (x + 0.2, 0.3, 1.08), "wood", kind="raw")
                for j in range(3):
                    ball((x + rng.uniform(-0.1, 0.1), -0.18 + j * 0.18, 1.13), 0.085, ("plant_green", "produce", "plant_dark", "produce")[k], n=6, kind="smooth")
            cbox((-0.95, -0.5, 0.0), (0.95, 0.5, 1.1), tag="furniture")
            spot("trader", (0.0, 1.05, 0.0), (0, -1), note="the greens vendor behind the cart (greens from the hydroponics bay), facing the walk")
        # Round the wall between the stalls and the doors: planters under grow bars, benches, a map, a guard's post.
        for az in (15.0, 105.0, 255.0, 345.0):
            with hall_wall(az):
                box((-1.3, 0.05, 0.0), (1.3, 0.75, 0.55), "hab_white", kind="trim")
                box((-1.2, 0.13, 0.5), (1.2, 0.67, 0.57), "soil", kind="raw")
                for k in range(4):
                    x = -0.9 + k * 0.6
                    size = rng.uniform(0.5, 0.8)
                    ball((x, 0.4, 0.57 + size * 0.42), size * 0.5, rng.choice(("plant_green", "plant_dark")), n=8, kind="smooth", squash=0.85)
                box((-1.2, 0.0, 2.25), (1.2, 0.5, 2.33), "hab_grey", kind="raw")
                box((-1.1, 0.12, 2.22), (1.1, 0.42, 2.25), "grow_light", kind="raw")
                cbox((-1.3, 0.0, 0.0), (1.3, 0.75, 1.2), tag="planter")
        for az in (75.0, 285.0):
            p = at(C, az, HA - 0.42, TOP)
            bench(p, az + 90.0, length=2.4)
        with hall_wall(165.0):
            box((-1.3, 0.0, 0.9), (1.3, 0.08, 2.5), "decal_dark", kind="trim")       # the base's plan: the ring, its spokes, the pads
            revolve((-0.3, 0.08, 1.8), (0, 1, 0), [(0.0, 0.42), (0.008, 0.42), (0.008, 0.36), (0.0, 0.36)], "strip_blue", n=16, kind="raw", loop=True)
            revolve((-0.3, 0.08, 1.8), (0, 1, 0), [(0.0, 0.2), (0.008, 0.2)], "screen", n=12, kind="raw")
            for dx, dz in ((0.55, 0.0), (-0.55, 0.0), (0.0, 0.55), (0.0, -0.55)):
                box((-0.3 + dx * 0.75 - 0.04 - abs(dx) * 0.2, 0.08, 1.8 + dz * 0.75 - 0.04 - abs(dz) * 0.2), (-0.3 + dx * 0.75 + 0.04 + abs(dx) * 0.2, 0.086, 1.8 + dz * 0.75 + 0.04 + abs(dz) * 0.2), "strip_blue", kind="raw")
            box((0.6, 0.08, 1.2), (1.1, 0.086, 1.7), "screen", kind="raw")
            box((0.75, 0.08, 1.9), (1.0, 0.086, 2.15), "screen", kind="raw")
        p = at(C, 194.0, 12.5, TOP)
        d = -out_dir(194.0)
        note_spot("guard", (p[0], p[1], TOP), (d[0], d[1]), note="base watch inside the hall's south door, facing the hall")
        with hall_wall(195.0):
            box((-0.5, 0.0, 1.1), (0.5, 0.06, 1.9), "decal_dark", kind="trim")
            box((-0.42, 0.06, 1.18), (0.42, 0.066, 1.82), "screen", kind="raw")
        # The arrivals board hung over the south door, facing the hall.
        with hall_wall(180.0):
            rng2 = rng
            box((-1.9, 0.5, 3.0), (1.9, 0.62, 4.2), "decal_dark", kind="raw")
            board(-1.8, 1.8, 3.08, 4.12, rng2, y=0.62, rows=5, depth=0.01)
            for x in (-1.7, 1.7):
                box((x - 0.03, 0.0, 3.5), (x + 0.03, 0.5, 3.56), "metal_dark", kind="raw")
        bin_at = at(C, 172.0, 13.3, TOP)
        cyl(bin_at, bin_at + Z * 0.8, 0.22, "hab_grey", n=10, kind="raw")
        bin_at = at(C, 97.0, 13.3, TOP)
        cyl(bin_at, bin_at + Z * 0.8, 0.22, "hab_grey", n=10, kind="raw")


# ----------------------------------------------------------------------------------------------
# The wings.
# ----------------------------------------------------------------------------------------------

def mess_table(x, y0, y1):
    """A table across the room from y0 to y1 with a bench either side of it (benches 0.45 m high)."""
    box((x - 0.4, y0, 0.7), (x + 0.4, y1, 0.75), "hab_white", kind="hard")
    for y in (y0 + 0.2, y1 - 0.2):
        box((x - 0.05, y - 0.05, 0.0), (x + 0.05, y + 0.05, 0.7), "metal_bare", kind="raw")
    cbox((x - 0.4, y0, 0.0), (x + 0.4, y1, 0.75), tag="furniture")
    for side in (-1, 1):
        bx = x + side * 0.82
        box((bx - 0.2, y0 + 0.05, 0.0), (bx + 0.2, y1 - 0.05, 0.36), "hab_grey", kind="trim")
        box((bx - 0.22, y0, 0.36), (bx + 0.22, y1, 0.47), "fabric_blue", kind="soft")
        cbox((bx - 0.22, y0, 0.0), (bx + 0.22, y1, 0.47), tag="furniture")
    for k in range(2):                                         # trays and cups
        y = lerp(y0, y1, (k + 0.5) / 2)
        box((x - 0.2, y - 0.15, 0.75), (x + 0.2, y + 0.15, 0.77), "hab_grey", kind="raw")
        cyl((x + 0.26, y + 0.2, 0.75), (x + 0.26, y + 0.2, 0.85), 0.035, "hull_accent" if k else "concord_blue", n=6, kind="raw")


def build_mess(rng):
    spec = plan.MESS
    x0, x1 = plan.MOD_START, plan.MOD_START + spec["length"]
    with section("mess_fitout"), module_frame(spec["az"]):
        for x in (x0 + 2.4, x0 + 5.8, x0 + 9.2):
            mess_table(x, -3.2, -1.4)
        for x in (x0 + 2.4, x0 + 5.8):
            mess_table(x, 1.4, 3.2)
        # a drinks station on the right-hand side, then the galley across the far end
        box((x0 + 8.4, 2.6, 0.0), (x0 + 10.4, 3.3, 0.95), "hab_grey", kind="hard")
        box((x0 + 8.5, 2.75, 0.95), (x0 + 9.2, 3.25, 1.55), "hab_white", kind="trim")
        box((x0 + 9.5, 2.8, 0.95), (x0 + 10.2, 3.2, 1.35), "metal_bare", kind="trim")
        box((x0 + 8.55, 2.74, 1.25), (x0 + 9.15, 2.75, 1.45), "screen", kind="raw")
        cbox((x0 + 8.4, 2.6, 0.0), (x0 + 10.4, 3.4, 1.55), tag="furniture")
        gx0, gx1 = x1 - 3.4, x1 - 2.6
        box((gx0, -3.3, 0.0), (gx1, 1.0, 1.0), "hab_white", kind="hard")
        box((gx0 - 0.05, -3.3, 1.0), (gx1 + 0.05, 1.05, 1.05), "metal_bare", kind="hard")
        box((gx0 - 0.012, -3.2, 0.5), (gx0, 0.9, 0.64), "hull_accent", kind="raw")
        cbox((gx0 - 0.05, -3.5, 0.0), (gx1 + 0.05, 1.05, 1.05), tag="counter")
        for k in range(3):
            box((gx0 + 0.15, -2.9 + k * 1.2, 1.05), (gx1 - 0.15, -2.1 + k * 1.2, 1.17), "metal_bare", kind="raw")
            box((gx0 + 0.2, -2.85 + k * 1.2, 1.17), (gx1 - 0.2, -2.15 + k * 1.2, 1.2), ("produce", "plant_green", "canvas_light")[k], kind="raw")
        box((gx0 - 0.02, -3.3, 1.35), (gx0 + 0.02, 1.0, 1.75), "glass", kind="raw")                # a sneeze guard
        for y in (-3.3, 1.0):
            box((gx0 - 0.03, y - 0.03, 1.05), (gx0 + 0.03, y + 0.03, 1.75), "metal_bare", kind="raw")
        box((x1 - 0.75, -3.0, 0.0), (x1, 3.0, 0.92), "hab_grey", kind="hard")                        # the range under the window
        box((x1 - 0.8, -3.0, 0.92), (x1, 3.0, 0.97), "metal_bare", kind="hard")
        cbox((x1 - 0.8, -3.5, 0.0), (x1, 3.5, 0.97), tag="counter")
        for k in range(4):
            cyl((x1 - 0.4, -2.2 + k * 0.5, 0.97), (x1 - 0.4, -2.2 + k * 0.5, 0.99), 0.16, "decal_dark", n=10, kind="raw")
        cyl((x1 - 0.4, -1.7, 0.99), (x1 - 0.4, -1.7, 1.2), 0.15, "metal_bare", n=10, kind="raw")
        box((x1 - 0.7, 0.6, 0.97), (x1 - 0.15, 1.6, 1.0), "metal_dark", kind="raw")
        box((x1 - 0.7, 2.0, 0.0), (x1, 3.3, 1.9), "hab_white", kind="hard")                          # a cold store
        box((x1 - 0.71, 2.1, 0.1), (x1 - 0.7, 3.2, 1.8), "hab_grey", kind="raw")
        cbox((x1 - 0.7, 2.0, 0.0), (x1, 3.3, 1.9), tag="furniture")
        # lamps down the crown
        for k in range(4):
            x = lerp(x0 + 2.0, x1 - 2.0, k / 3)
            box((x - 0.8, -0.14, spec["crown"] - 0.1), (x + 0.8, 0.14, spec["crown"] - 0.02), "hab_grey", kind="raw")
            box((x - 0.7, -0.1, spec["crown"] - 0.125), (x + 0.7, 0.1, spec["crown"] - 0.1), "light_warm", kind="raw")
        box((x0 + 0.5, -0.05, TOP - 0.012), (gx0 - 0.5, 0.05, TOP + 0.003), "concord_blue", kind="raw")
        spot("worker", (x1 - 1.8, 2.2, TOP), (-1, 0), note="the cook at the open end of the mess's galley counter")
        spot("traveller", (x0 + 2.4 + 0.82, -2.6, TOP), (-1, 0), pose="sit", note="on a mess bench at a table (seat top 0.47 above the floor)")
        spot("worker", (x0 + 5.8 + 0.82, 2.4, TOP), (-1, 0), pose="sit", note="off shift on a mess bench, eating (seat top 0.47 above the floor)")
        note_light("mess", (x0 + 8.0, 0.0, 2.8), colour=(1.0, 0.86, 0.66), lumens=36000, radius=15.0)


def build_hydro(rng):
    spec = plan.HYDRO
    x0, x1 = plan.MOD_START, plan.MOD_START + spec["length"]
    with section("hydro_fitout"), module_frame(spec["az"]):
        # racks of trays down both walls, three tiers, a bar of magenta under each tier
        for side in (-1, 1):
            ya, yb = side * 3.38, side * 2.3
            lo, hi = min(ya, yb), max(ya, yb)
            for k in range(4):
                x = lerp(x0 + 0.8, x1 - 3.4, k / 3)
                box((x - 0.04, lo, 0.0), (x + 0.04, hi, 1.9), "metal_dark", kind="raw")
            for tier, u in enumerate((0.45, 1.05, 1.62)):
                reach = (hi - lo) if tier < 2 else (hi - lo) * 0.62
                a, b = (lo, lo + reach) if side < 0 else (hi - reach, hi)
                box((x0 + 0.8, a, u - 0.12), (x1 - 3.4, b, u), "hab_white", kind="trim")
                box((x0 + 0.85, a + 0.06, u - 0.01), (x1 - 3.45, b - 0.06, u + 0.02), "soil", kind="raw")
                if tier > 0:
                    box((x0 + 1.0, (a + b) / 2 - 0.1, u - 0.15), (x1 - 3.6, (a + b) / 2 + 0.1, u - 0.12), "grow_light", kind="raw")
                count = 16
                for i in range(count):
                    x = lerp(x0 + 1.1, x1 - 3.7, i / (count - 1))
                    for j in range(2 if tier < 2 else 1):
                        y = lerp(a + 0.25, b - 0.25, (j + 0.5) / (2 if tier < 2 else 1))
                        size = rng.uniform(0.2, 0.36)
                        ball((x, y, u + size * 0.5), size * 0.6, rng.choice(("plant_green", "plant_green", "plant_dark")), n=6, kind="smooth", squash=0.8)
            cbox((x0 + 0.8, lo, 0.0), (x1 - 3.4, hi, 1.9), tag="furniture")
        # the island bed down the middle: tall plants on canes, a lamp bar hung over it
        ix0, ix1 = x0 + 3.0, x0 + 11.0
        box((ix0, -0.6, 0.0), (ix1, 0.6, 0.6), "hab_white", kind="trim")
        box((ix0 + 0.08, -0.52, 0.55), (ix1 - 0.08, 0.52, 0.62), "soil", kind="raw")
        box((ix0 - 0.012, -0.612, 0.25), (ix1 + 0.012, 0.612, 0.33), "plant_green", kind="raw")
        cbox((ix0, -0.6, 0.0), (ix1, 0.6, 1.4), tag="planter")
        for i in range(11):
            x = lerp(ix0 + 0.4, ix1 - 0.4, i / 10)
            y = 0.2 * (-1 if i % 2 else 1)
            h = rng.uniform(1.0, 1.5)
            cyl((x, y, 0.62), (x, y, 0.62 + h), 0.015, "wood", n=4, kind="raw")
            for k in range(3):
                ball((x + rng.uniform(-0.1, 0.1), y + rng.uniform(-0.1, 0.1), 0.8 + h * (k + 0.6) / 3.4), rng.uniform(0.14, 0.24), "plant_green" if k % 2 else "plant_dark", n=6, kind="smooth")
            if i % 2 == 0:
                ball((x + 0.1, y - 0.08, 0.75 + h * 0.5), 0.07, "produce", n=6, kind="smooth")
        box((ix0, -0.2, spec["crown"] - 0.6), (ix1, 0.2, spec["crown"] - 0.52), "hab_grey", kind="raw")
        box((ix0 + 0.1, -0.14, spec["crown"] - 0.63), (ix1 - 0.1, 0.14, spec["crown"] - 0.6), "grow_light", kind="raw")
        for x in (ix0 + 0.5, (ix0 + ix1) / 2, ix1 - 0.5):
            cyl((x, 0.0, spec["crown"] - 0.52), (x, 0.0, spec["crown"]), 0.015, "metal_dark", n=4, kind="raw")
        # the far end: two water tanks, a nutrient console, pipes along the wall
        for y, slot in ((-1.9, "concord_blue"), (1.9, "hab_white")):
            cyl((x1 - 1.3, y, 0.0), (x1 - 1.3, y, 1.9), 0.95, slot, n=14, kind="round")
            cyl((x1 - 1.3, y, 1.9), (x1 - 1.3, y, 2.05), 0.4, "metal_bare", n=10, kind="raw")
            cbox((x1 - 2.25, y - 0.95, 0.0), (x1 - 0.35, y + 0.95, 2.05), tag="furniture")
        box((x1 - 0.5, -0.6, 0.0), (x1, 0.6, 1.3), "hab_grey", kind="hard")
        box((x1 - 0.51, -0.5, 0.75), (x1 - 0.5, 0.5, 1.2), "screen", kind="raw")
        cbox((x1 - 0.5, -0.6, 0.0), (x1, 0.6, 1.3), tag="furniture")
        pipe([(x1 - 1.3, -1.9, 2.05), (x1 - 1.3, -1.9, 2.5), (x1 - 1.3, 1.9, 2.5), (x1 - 1.3, 1.9, 2.05)], 0.05, "concord_blue", n=6, kind="raw")
        spot("worker", (x0 + 7.4, 1.85, TOP), (0, 1), note="the grower in the hydroponics bay, tending the right-hand racks")
        note_light("hydroponics", (x0 + 7.5, 0.0, 2.5), colour=(1.0, 0.5, 0.9), lumens=36000, radius=13.0)


def build_overlook(rng):
    spec = plan.WEST
    x0, x1 = plan.MOD_START, plan.MOD_START + spec["length"]
    with section("overlook_fitout"), module_frame(spec["az"]):
        # the console desk under the window (a rail to lean on), screens along it
        box((x1 - 0.75, -2.9, 0.0), (x1, 2.9, 0.86), "hab_grey", kind="hard")
        box((x1 - 0.82, -2.95, 0.86), (x1, 2.95, 0.92), "hab_white", kind="hard")
        box((x1 - 0.762, -2.8, 0.3), (x1 - 0.75, 2.8, 0.42), "hull_accent", kind="raw")
        cbox((x1 - 0.82, -3.5, 0.0), (x1, 3.5, 0.95), tag="counter")
        for y in (0.6, 1.4, 2.2):
            hexa([(x1 - 0.55, y - 0.3, 0.92), (x1 - 0.2, y - 0.3, 0.92), (x1 - 0.2, y + 0.3, 0.92), (x1 - 0.55, y + 0.3, 0.92),
                  (x1 - 0.3, y - 0.3, 1.02), (x1 - 0.2, y - 0.3, 1.02), (x1 - 0.2, y + 0.3, 1.02), (x1 - 0.3, y + 0.3, 1.02)], "decal_dark", kind="raw")
            hexa([(x1 - 0.53, y - 0.26, 0.93), (x1 - 0.31, y - 0.26, 1.018), (x1 - 0.31, y + 0.26, 1.018), (x1 - 0.53, y + 0.26, 0.93),
                  (x1 - 0.535, y - 0.26, 0.938), (x1 - 0.315, y - 0.26, 1.026), (x1 - 0.315, y + 0.26, 1.026), (x1 - 0.535, y + 0.26, 0.938)], "screen", kind="raw")
        # lockers down the left-hand wall, a bench with tools on the right, benches to sit on along both
        for k in range(5):
            x = x0 + 0.6 + k * 0.72
            box((x, -3.42, 0.0), (x + 0.68, -2.95, 1.7), "hab_grey", kind="trim")
            box((x + 0.08, -2.95, 1.3), (x + 0.6, -2.944, 1.45), ("hull_accent", "concord_blue")[k % 2], kind="raw")
        cbox((x0 + 0.6, -3.5, 0.0), (x0 + 4.25, -2.95, 1.7), tag="furniture")
        box((x0 + 0.8, 2.7, 0.0), (x0 + 4.6, 3.4, 0.9), "hab_grey", kind="hard")
        box((x0 + 0.75, 2.65, 0.9), (x0 + 4.65, 3.42, 0.95), "metal_bare", kind="hard")
        cbox((x0 + 0.75, 2.65, 0.0), (x0 + 4.65, 3.5, 0.95), tag="furniture")
        wheel((x0 + 1.6, 3.0, 1.25), (0, 1, 0), radius=0.3, width=0.25, n=10)
        box((x0 + 2.4, 2.8, 0.95), (x0 + 3.0, 3.2, 1.15), "hull_accent", kind="raw")
        cyl((x0 + 3.6, 3.0, 0.95), (x0 + 3.6, 3.0, 1.3), 0.12, "metal_dark", n=8, kind="raw")
        with placed((x0 + 7.4, -3.05, TOP), forward=(1, 0, 0)):
            bench((0, 0, 0), 0.0, length=2.4)
        with placed((x0 + 8.4, 3.05, TOP), forward=(1, 0, 0)):
            bench((0, 0, 0), 180.0, length=2.4)
        # the plan table in the middle of the room: the field and the rover tracks on a lit top
        box((x0 + 4.7, -0.42, 0.0), (x0 + 6.1, 0.42, 0.8), "hab_grey", kind="hard")
        box((x0 + 4.6, -0.5, 0.8), (x0 + 6.2, 0.5, 0.86), "hab_white", kind="hard")
        box((x0 + 4.7, -0.4, 0.86), (x0 + 6.1, 0.4, 0.868), "screen", kind="raw")
        box((x0 + 5.0, -0.2, 0.868), (x0 + 5.5, 0.15, 0.874), "decal_dark", kind="raw")
        box((x0 + 5.65, -0.3, 0.868), (x0 + 5.7, 0.3, 0.874), "sign_glow", kind="raw")
        cbox((x0 + 4.6, -0.5, 0.0), (x0 + 6.2, 0.5, 0.87), tag="furniture")
        crate((x0 + 10.6, -3.3, 0.0), (x0 + 11.6, -2.5, 0.75), slot="hull_accent", band="hab_grey")
        crate((x0 + 11.7, -3.3, 0.0), (x0 + 12.5, -2.6, 0.55), slot="hab_white")
        for k in range(3):
            x = lerp(x0 + 2.5, x1 - 2.5, k / 2)
            box((x - 0.8, -0.14, spec["crown"] - 0.1), (x + 0.8, 0.14, spec["crown"] - 0.02), "hab_grey", kind="raw")
            box((x - 0.7, -0.1, spec["crown"] - 0.125), (x + 0.7, 0.1, spec["crown"] - 0.1), "light_white", kind="raw")
        spot("mechanic", (x1 - 1.27, 1.4, TOP), (1, 0), note="the rover fitter at the overlook's console, the garage beyond the window")
        spot("worker", (x1 - 1.15, -1.5, TOP), (1, 0), pose="lean", note="leaning on the console desk under the overlook's window, watching the rover bay")
        note_light("overlook", (x0 + 8.0, 0.0, 2.8), colour=(1.0, 0.95, 0.88), lumens=26000, radius=12.0)


def build_gallery_fitout(rng):
    (f0, f1), (r0, r1) = plan.GAL["f"], plan.GAL["r"]
    gu = plan.GAL_U
    with section("gallery_fitout"):
        for r in (-49.0, -56.0):
            bench((-25.0, r, gu), 90.0, length=2.4)
        note_spot("traveller", (-25.0, -56.0, gu), (-1, 0), pose="sit", note="on a gallery bench facing the window over pad 1 (seat top 0.47 above the deck)")
        note_spot("traveller", (f0 + 0.62, -47.0, gu), (-1, 0), pose="lean", note="leaning on the gallery's window ledge, watching pad 1")
        note_spot("traveller", (f0 + 0.62, -58.4, gu), (-1, 0), pose="lean", note="leaning on the gallery's window ledge, watching the field")
        # a viewer on a post at the ledge, planters at the deck's west end, a model of the base on a plinth
        cyl((f0 + 0.5, -52.6, gu), (f0 + 0.5, -52.6, gu + 1.25), 0.05, "metal_bare", n=6, kind="raw")
        with placed((f0 + 0.5, -52.6, gu + 1.35), forward=(-1, 0, -0.12)):
            box((-0.25, -0.16, -0.08), (0.25, -0.02, 0.08), "hab_grey", kind="trim")
            box((-0.25, 0.02, -0.08), (0.25, 0.16, 0.08), "hab_grey", kind="trim")
        cbox((f0 + 0.3, -52.85, gu), (f0 + 0.75, -52.35, gu + 1.45), tag="post")
        for f in (f0 + 1.6, plan.GAL_DECK_F - 1.6):
            box((f - 0.7, r0 + 0.1, gu), (f + 0.7, r0 + 0.8, gu + 0.55), "hab_white", kind="trim")
            box((f - 0.62, r0 + 0.18, gu + 0.5), (f + 0.62, r0 + 0.72, gu + 0.57), "soil", kind="raw")
            for k in range(3):
                ball((f - 0.4 + k * 0.4, r0 + 0.45, gu + 0.85), rng.uniform(0.25, 0.36), rng.choice(("plant_green", "plant_dark")), n=8, kind="smooth", squash=0.9)
            cbox((f - 0.7, r0 + 0.1, gu), (f + 0.7, r0 + 0.8, gu + 1.2), tag="planter")
        with on_wall(((f0 + plan.GAL_DECK_F) / 2, r0, gu), (0, 1)):
            board(-1.6, 1.6, 1.1, 2.4, rng, rows=5)
        px, pr = -25.0, -52.5
        box((px - 0.7, pr - 0.9, gu), (px + 0.7, pr + 0.9, gu + 0.8), "hab_grey", kind="hard")
        cbox((px - 0.7, pr - 0.9, gu), (px + 0.7, pr + 0.9, gu + 1.1), tag="furniture")
        revolve((px + 0.15, pr, gu + 0.8), Z, [(0.0, 0.36), (0.03, 0.36), (0.03, 0.3), (0.0, 0.3)], "hab_white", n=16, kind="raw", loop=True)
        ball((px + 0.15, pr, gu + 0.8), 0.2, "glass_tower_pale", n=10, kind="raw", squash=0.6)
        for az in range(0, 360, 45):
            a = math.radians(az)
            bar((px + 0.15 + 0.36 * math.cos(a), pr + 0.36 * math.sin(a), gu + 0.82), (px + 0.15 + 0.58 * math.cos(a), pr + 0.58 * math.sin(a), gu + 0.82), 0.07, 0.04, "hab_white", kind="raw")
        box((px - 0.5, pr - 0.05, gu + 0.8), (px - 0.2, pr + 0.05, gu + 0.84), "strip_blue", kind="raw")
        # on the entry landing: a bench against the east wall, a planter by the window
        bench((-27.0, r1 - 0.42, TOP), 180.0, length=2.2)
        box((f0 + 0.1, r1 - 1.5, TOP), (f0 + 0.8, r1 - 0.1, TOP + 0.55), "hab_white", kind="trim")
        for k in range(3):
            ball((f0 + 0.45, r1 - 1.25 + k * 0.45, TOP + 0.85), rng.uniform(0.25, 0.34), rng.choice(("plant_green", "plant_dark")), n=8, kind="smooth", squash=0.9)
        cbox((f0 + 0.1, r1 - 1.5, 0.0), (f0 + 0.8, r1 - 0.1, TOP + 1.2), tag="planter")


def build_tunnel_fitout(rng):
    nw, nm, ne = plan.NODES["west"], plan.NODES["mid"], plan.NODES["east"]
    with section("tunnel_fitout"):
        note_spot("guard", (nm[0] - 2.5, nm[1] + 0.9, TOP), (1, 0), note="base watch in the middle arrivals node, back to the window, facing the way to the hall")
        p = at(ne, 45.0, 2.5, TOP)
        note_spot("guard", (p[0], p[1], TOP), (-0.6, -0.8), note="base watch by the surface airlock in the east arrivals node")
        p = at(nw, 225.0, 3.12, TOP)
        note_spot("worker", (p[0], p[1], TOP), tuple(out_dir(225.0)[:2]), pose="lean", note="the pad marshal at the west node's window ledge, watching pad 1")
        note_spot("traveller", (-10.0, 1.05, TOP), (0, 1), pose="lean", note="leaning on the spine tube's sill, looking out at the base")
        p = at(C, 112.5, plan.RING_IN + 0.62, TOP)
        d = -out_dir(112.5)
        note_spot("worker", (p[0], p[1], TOP), (d[0], d[1]), note="a technician at a notice screen in the ring corridor")
        # benches along the arrivals corridor, backs to the north wall, facing the pads; luggage; a trolley
        for r in (-24.0, -12.0, 12.0, 24.0):
            bench((plan.ARRIVALS_F + 1.12, r, TOP), 90.0, length=2.0)
        for r, slot in ((-18.5, "hull_accent"), (-18.0, "concord_blue"), (17.4, "hab_grey")):
            box((plan.ARRIVALS_F + 0.95, r - 0.18, TOP), (plan.ARRIVALS_F + 1.4, r + 0.18, TOP + 0.62), slot, kind="hard")
        # a baggage trolley by the east node, a suit locker bank by the airlock
        with placed((plan.ARRIVALS_F + 1.05, 30.5, TOP), forward=(0, 1, 0)):
            box((-0.7, -0.35, 0.2), (0.7, 0.35, 0.28), "metal_bare", kind="trim")
            for sx in (-0.5, 0.5):
                wheel((sx, 0.3, 0.1), (0, 1, 0), radius=0.1, width=0.05, n=6)
                wheel((sx, -0.3, 0.1), (0, 1, 0), radius=0.1, width=0.05, n=6)
            bar((-0.7, 0.0, 0.28), (-0.8, 0.0, 1.0), 0.5, 0.03, "metal_bare", kind="raw")
            box((-0.5, -0.28, 0.28), (0.1, 0.28, 0.7), "hab_white", kind="hard")
            box((0.15, -0.25, 0.28), (0.6, 0.25, 0.55), "hull_accent", kind="hard")
            cbox((-0.8, -0.35, 0.0), (0.7, 0.35, 1.0), tag="furniture")
        # in the airlock: racks of surface gear along the south wall (boots, bottles), a warning board
        (lf0, lf1), (lr0, lr1) = plan.LOCK["f"], plan.LOCK["r"]
        for k in range(3):
            r = lr0 + 1.9 + k * 1.0
            box((lf0, r, 0.0), (lf0 + 0.3, r + 0.8, 1.9), "hab_grey", kind="trim")
            box((lf0 + 0.3, r + 0.1, 1.3), (lf0 + 0.306, r + 0.7, 1.5), "hazard", kind="raw")
        cbox((lf0, lr0 + 1.9, 0.0), (lf0 + 0.3, lr0 + 4.7, 1.9), tag="furniture")


def build_fitout(rng_of):
    build_stalls(rng_of(21))
    build_hall_floor(rng_of(22))
    build_mess(rng_of(23))
    build_hydro(rng_of(24))
    build_overlook(rng_of(25))
    build_gallery_fitout(rng_of(26))
    build_tunnel_fitout(rng_of(27))
