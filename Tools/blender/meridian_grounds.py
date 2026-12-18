"""What fills Meridian's disc between the port, the towers and the ring wall: the shop blocks along
the avenue, the parks with their groves, paths, lake and pavilion, the solar field, the antenna
farm, the approach lights south of the main pad, and the smaller street furniture (shelters,
signals, hoardings, the Combine's forecourt). Built last, so the groves can keep clear of
everything already paved (kit.SLABS)."""

import math

from mathutils import Vector

import meridian_kit as kit
import meridian_plan as plan
from meridian_kit import (TOP, ball, band, bar, box, cbox, cyl, hexa, lerp, note_light, note_spot, pave, pipe, placed, prism, revolve,
                          ring_frame, section, sign, text)
from meridian_parts import (Z, banner, bench, bin_, bollard, bush, car, kiosk, lamp_standard, planter, screen_board, sign_pylon, tree, tree_pit, yaw_frame)
from meridian_towers import (EAST, NORTH, SOUTH, WEST, entrance, lift, mast, parapet, planter_run, rect, roof_plant, tower)

FOOTPRINTS = []
KEEP_OUT = []        # (f0, f1, r0, r1): where the groves must not go, besides what is paved

SHOPS = ["CAFE", "NOODLES", "OUTFITTER", "MAPS", "TOOLS", "BANK", "PHARMACY", "BAR", "TEA HOUSE", "BOOKS", "TAILOR", "CHARTS", "BAKERY", "CLINIC", "HOSTEL", "PARTS"]


def footprint(name, f0, f1, r0, r1):
    FOOTPRINTS.append({"name": name, "polygon": [[round(f0, 2), round(r0, 2)], [round(f1, 2), round(r0, 2)], [round(f1, 2), round(r1, 2)], [round(f0, 2), round(r1, 2)]]})


# ----------------------------------------------------------------------------------------------
# Shop blocks along the avenue.
# ----------------------------------------------------------------------------------------------

def shopfront(a, b, facing, name, rng, height=4.4):
    """One shop in the foot of a block: a glazed, lit front between piers, a door, an awning or a fascia, its name."""
    a, b = Vector((a[0], a[1], TOP)), Vector((b[0], b[1], TOP))
    width = (b - a).length
    with kit.on_wall((a + b) / 2, facing):
        h = width / 2
        box((-h, -0.2, 0.0), (h, 0.05, height), "facade_dark", kind="raw")
        box((-h + 0.3, 0.05, 0.5), (h - 0.3, 0.09, height - 1.0), rng.choice(("window_lit", "window_lit", "window_cool")), kind="raw")
        box((-h + 0.3, 0.05, 0.0), (h - 0.3, 0.14, 0.5), "facade_grey", kind="trim")
        for x in (-h, h):
            box((x - 0.22, -0.1, 0.0), (x + 0.22, 0.3, height), "facade_white", kind="trim")
        door = rng.choice((-1, 1)) * (h - 1.3)
        box((door - 0.55, 0.09, 0.0), (door + 0.55, 0.13, 2.3), "glass", kind="raw")
        kit.ring_frame([(door - 0.62, 0.07, 0.0), (door - 0.62, 0.07, 2.37), (door + 0.62, 0.07, 2.37), (door + 0.62, 0.07, 0.0)],
                       [(door - 0.55, 0.07, 0.0), (door - 0.55, 0.07, 2.3), (door + 0.55, 0.07, 2.3), (door + 0.55, 0.07, 0.0)], (0, 0.1, 0), "brass", kind="trim", closed=False)
        box((door + 0.38, 0.13, 0.95), (door + 0.42, 0.19, 1.3), "metal_bare", kind="raw")
        count = max(1, int((width - 2.6) / 1.4))
        for i in range(count + 1):                              # mullions, and things in the window
            x = lerp(-h + 0.3, h - 0.3, i / count)
            box((x - 0.03, 0.09, 0.5), (x + 0.03, 0.15, height - 1.0), "metal_dark", kind="raw")
        for i in range(count):
            x = lerp(-h + 0.3, h - 0.3, (i + 0.5) / count)
            if abs(x - door) > 0.9:
                box((x - 0.3, 0.06, 0.55), (x + 0.3, 0.1, 0.55 + rng.uniform(0.4, 1.4)), rng.choice(("fabric_teal", "brass", "produce", "bloom", "facade_white", "wood")), kind="raw")
        box((-h + 0.2, 0.05, height - 1.0), (h - 0.2, 0.22, height - 0.15), "facade_dark", kind="trim")
        pixel = min(0.075, (width - 1.2) / kit.text_width(name, 1.0))
        text(name, (0.0, 0.22, height - 0.85), (1, 0, 0), (0, 0, 1), pixel, rng.choice(("strip_cyan", "sign_glow", "strip_cyan")), depth=0.025, sink=0.02)
        if rng.random() < 0.6:                                  # an awning
            slot = rng.choice(("fabric_teal", "canvas_light", "facade_white"))
            hexa([(-h + 0.3, 0.2, height - 1.05), (h - 0.3, 0.2, height - 1.05), (h - 0.3, 0.2, height - 0.95), (-h + 0.3, 0.2, height - 0.95),
                  (-h + 0.3, 1.7, height - 1.55), (h - 0.3, 1.7, height - 1.55), (h - 0.3, 1.7, height - 1.47), (-h + 0.3, 1.7, height - 1.47)], slot, kind="raw")
            box((-h + 0.3, 1.66, height - 1.75), (h - 0.3, 1.7, height - 1.5), slot, kind="raw")
        else:
            box((-h + 0.2, 0.2, height - 1.12), (h - 0.2, 1.0, height - 1.0), "facade_white", kind="raw")
            box((-h + 0.3, 0.3, height - 1.15), (h - 0.3, 0.9, height - 1.12), "light_white", kind="raw")


def shop_block(name, f0, f1, r0, r1, storeys, rng, front, names, lit="warm", lamp=False):
    """A low block on the avenue: shops in its foot facing the street (`front` is "n" or "s"), flats or offices above,
    a roof garden behind its parapet."""
    with section("shop_blocks"):
        pave(name + "_apron", f0 - 4.0, f1 + 4.0, r0 - 3.0, r1 + 3.0, slot="paving_light", pitch=3.0)
        footprint(name, f0 - 4.0, f1 + 4.0, r0 - 3.0, r1 + 3.0)
        ring = rect(f0, f1, r0, r1, cut=0.8)
        top = 4.6 + storeys * 3.6
        street_face = NORTH if front == "n" else SOUTH
        back_face = SOUTH if front == "n" else NORTH

        def style(segment, face):
            if segment == 0:
                return "dark"
            return {street_face: "balcony", back_face: "grid", EAST: "white", WEST: "white"}.get(face, "white")

        tower([(TOP, ring), (4.6, ring), (top, ring)], style, rng, base_u=4.6, storey=3.6, lit=lit)
        box((f0 - 0.25, r0 - 0.25, 4.3), (f1 + 0.25, r1 + 0.25, 4.75), "facade_white", kind="raw")
        box((f0 - 0.3, r0 - 0.3, 4.42), (f1 + 0.3, r1 + 0.3, 4.52), "strip_cyan", kind="raw")
        parapet(lift(ring, top), height=1.0, thick=0.3)
        roof_plant(f0 + 2.0, f1 - 5.0, r0 + 2.0, r0 + (r1 - r0) * 0.4, top, rng, count=3)
        planter_run((f0 + 1.6, r0 + (r1 - r0) * 0.5, top), (f0 + 1.6, r1 - 2.0, top), rng, width=1.4, height=0.6)
        planter_run((f1 - 1.6, r0 + (r1 - r0) * 0.5, top), (f1 - 1.6, r1 - 2.0, top), rng, width=1.4, height=0.6, trees=False)
        # A stair and lift head on the roof, with a mast.
        box((f1 - 5.5, r0 + 1.5, top), (f1 - 1.5, r0 + 5.5, top + 3.0), "facade_white", kind="raw")
        box((f1 - 5.7, r0 + 1.3, top + 3.0), (f1 - 1.3, r0 + 5.7, top + 3.25), "facade_grey", kind="raw")
        mast((f1 - 3.5, r0 + 3.5, top + 3.25), 5.0, rng, dishes=1, beacon=False)
        # Shops along the street front, a plainer pair on each end.
        f_front = f1 if front == "n" else f0
        facing = (1, 0, 0) if front == "n" else (-1, 0, 0)
        count = max(2, int((r1 - r0 - 1.6) / 7.5))
        for i in range(count):
            ra, rb = lerp(r0 + 0.8, r1 - 0.8, i / count), lerp(r0 + 0.8, r1 - 0.8, (i + 1) / count)
            shopfront((f_front, ra + 0.25), (f_front, rb - 0.25), facing, names[i % len(names)], rng)
        for r, facing2 in ((r0, (0, -1, 0)), (r1, (0, 1, 0))):
            shopfront((f0 + 1.5, r), (f1 - 1.5, r), facing2, names[(count + (1 if r == r1 else 0)) % len(names)], rng)
        f_back = f0 if front == "n" else f1
        entrance((f_back, (r0 + r1) / 2, TOP), (-facing[0], 0, 0), width=4.6, name=None, rng=rng, lamp=False)
        out = 1 if front == "n" else -1
        if lamp:
            note_light("street_lamp", (f_front + out * 2.0, (r0 + r1) / 2, 3.6), colour=(1.0, 0.86, 0.62), lumens=26000, radius=22.0)


def cafe_table(p, rng, chairs=2):
    f, r, u = p
    cyl((f, r, u), (f, r, u + 0.02), 0.22, "metal_dark", n=8, kind="raw")
    cyl((f, r, u + 0.02), (f, r, u + 0.72), 0.03, "metal_dark", n=5, kind="raw")
    cyl((f, r, u + 0.72), (f, r, u + 0.75), 0.38, "facade_white", n=12, kind="raw")
    for k in range(chairs):
        a = math.pi * k + math.pi / 2
        d = Vector((math.cos(a), math.sin(a), 0.0))
        c = Vector((f, r, u)) + d * 0.72
        with placed(c, forward=-d):
            box((-0.2, -0.2, 0.42), (0.2, 0.2, 0.46), "fabric_teal", kind="raw")
            box((-0.22, -0.2, 0.46), (-0.18, 0.2, 0.86), "facade_white", kind="raw")
            for x in (-0.18, 0.18):
                for y in (-0.18, 0.18):
                    box((x - 0.015, y - 0.015, 0.0), (x + 0.015, y + 0.015, 0.42), "metal_bare", kind="raw")


def build_blocks(rng):
    names = list(SHOPS)
    av0, av1 = [s for s in plan.STREETS if s["name"] == "avenue"][0]["f"]
    shop_block("block_nw", av1 + 4.5, av1 + 22.5, -168.0, -113.0, 5, rng, "s", names[0:5], lamp=True)
    shop_block("block_sw", av0 - 23.5, av0 - 4.5, -164.0, -116.0, 4, rng, "n", names[5:9], lit="cool")
    shop_block("block_ne", av1 + 4.5, av1 + 22.5, 112.0, 164.0, 4, rng, "s", names[8:13], lit="cool", lamp=True)
    shop_block("block_se", av0 - 23.5, av0 - 4.5, 114.0, 168.0, 6, rng, "n", names[11:16])
    with section("shop_blocks"):
        for f, r0 in ((av1 + 3.2, -150.0), (av1 + 3.2, 126.0)):
            for k in range(4):
                cafe_table((f, r0 + k * 2.4, TOP), rng)
        note_spot("traveller", (av1 + 3.2, -147.6 + 0.72, TOP), (0, -1), pose="sit", note="at a cafe table outside the shops on the avenue (seat top 0.46 above the paving)")
        note_spot("trader", (av1 + 3.6, -138.0, TOP), (-1, 0), note="a shopkeeper in a doorway on the avenue")


# ----------------------------------------------------------------------------------------------
# Parks, fields and the approach.
# ----------------------------------------------------------------------------------------------

def blocked(f, r, margin=3.0):
    if math.hypot(f, r) > plan.WALL_RADIUS - 9.0:
        return True
    for s in kit.SLABS:
        if s["f"][0] - margin < f < s["f"][1] + margin and s["r"][0] - margin < r < s["r"][1] + margin:
            return True
    for f0, f1, r0, r1 in KEEP_OUT:
        if f0 < f < f1 and r0 < r < r1:
            return True
    return False


def build_solar(rng):
    """The solar field, south-east: rows of panels on posts, an inverter house, a service path to the promenade."""
    f0, f1, r0, r1 = -96.0, -36.0, 122.0, 172.0
    KEEP_OUT.append((f0 - 4.0, f1 + 4.0, r0 - 16.0, r1 + 4.0))
    with section("solar_field"):
        pave("solar_path", -48.0, -44.0, 104.0, r0 - 2.0, slot="concrete", joint="concrete_dark", pitch=(0.0, 4.0))
        pave("solar_spine", f0, f1, r0 - 6.0, r0 - 2.0, slot="concrete", joint="concrete_dark", pitch=(4.0, 0.0))
        footprint("solar_path", -48.0, -44.0, 104.0, r0 - 2.0)
        footprint("solar_spine", f0, f1, r0 - 6.0, r0 - 2.0)
        rows = int((f1 - f0) / 5.0)
        for i in range(rows):
            f = f0 + 2.5 + i * 5.0
            length = r1 - r0 - (6.0 if i in (0, rows - 1) else 0.0) - 10.0 * max(0.0, (abs(f + 66.0) - 20.0) / 30.0)
            count = int(length / 4.8)
            for j in range(count):
                r = r0 + 2.6 + j * 4.8
                hexa([(f - 1.5, r - 2.25, 0.9), (f + 1.5, r - 2.25, 2.5), (f + 1.5, r + 2.25, 2.5), (f - 1.5, r + 2.25, 0.9),
                      (f - 1.53, r - 2.25, 0.98), (f + 1.47, r - 2.25, 2.58), (f + 1.47, r + 2.25, 2.58), (f - 1.53, r + 2.25, 0.98)], "solar_cell", kind="raw")
                hexa([(f - 1.56, r - 2.3, 0.86), (f + 1.56, r - 2.3, 2.52), (f + 1.56, r + 2.3, 2.52), (f - 1.56, r + 2.3, 0.86),
                      (f - 1.57, r - 2.3, 0.9), (f + 1.55, r - 2.3, 2.56), (f + 1.55, r + 2.3, 2.56), (f - 1.57, r + 2.3, 0.9)], "metal_bare", kind="raw")
                box((f + 0.5, r - 0.08, 0.0), (f + 0.66, r + 0.08, 2.0), "facade_grey", kind="raw")
                bar((f + 0.58, r, 1.2), (f - 0.9, r, 1.2), 0.06, 0.06, "facade_grey", kind="raw")
            if count:
                cbox((f - 1.5, r0 + 0.3, 0.0), (f + 1.5, r0 + 0.3 + count * 4.8, 2.5), tag="field")
                pipe([(f + 0.58, r0 + 0.3, 0.25), (f + 0.58, r0 - 2.0, 0.25)], 0.05, "rubber", n=4, kind="raw")
        box((f1 - 8.0, r0 - 13.0, 0.0), (f1 - 2.0, r0 - 8.0, 3.4), "facade_white", kind="hard")
        box((f1 - 8.2, r0 - 13.2, 3.4), (f1 - 1.8, r0 - 7.8, 3.7), "facade_grey", kind="hard")
        box((f1 - 5.6, r0 - 8.02, 0.0), (f1 - 4.4, r0 - 7.96, 2.2), "facade_dark", kind="raw")
        box((f1 - 7.6, r0 - 8.04, 2.5), (f1 - 2.4, r0 - 7.98, 2.7), "strip_cyan", kind="raw")
        sign("SOLAR 01", (f1 - 5.0, r0 - 7.96, 2.85), (0, 1, 0), 0.05, "strip_cyan", depth=0.02)
        for k in range(3):
            box((f1 - 18.0 - k * 2.6, r0 - 12.0, 0.0), (f1 - 16.0 - k * 2.6, r0 - 9.0, 2.2), "facade_grey", kind="hard")
            box((f1 - 17.9 - k * 2.6, r0 - 9.02, 0.3), (f1 - 16.1 - k * 2.6, r0 - 8.96, 1.9), "facade_dark", kind="raw")
            for j in range(5):
                box((f1 - 17.8 - k * 2.6, r0 - 8.97, 0.45 + j * 0.28), (f1 - 16.2 - k * 2.6, r0 - 8.93, 0.55 + j * 0.28), "facade_grey", kind="raw")
        cbox((f1 - 23.4, r0 - 12.0, 0.0), (f1 - 16.0, r0 - 9.0, 2.2), tag="building")
        cbox((f1 - 8.0, r0 - 13.0, 0.0), (f1 - 2.0, r0 - 8.0, 3.4), tag="building")
        lamp_standard((f1 + 1.0, r0 - 7.0, 0.0), arm=(-1, 0), height=7.0, kind_name="yard_lamp", lumens=18000, radius=24.0)
        note_spot("worker", (f1 - 5.0, r0 - 5.0, TOP), (-1, 0.2), note="a technician outside the solar field's inverter house")


def dish(p, aim_deg, tilt_deg, diameter, rng):
    """A tracking dish on a pedestal."""
    f, r, u = p
    a, t = math.radians(aim_deg), math.radians(tilt_deg)
    aim = Vector((math.cos(a) * math.cos(t), math.sin(a) * math.cos(t), math.sin(t)))
    rad = diameter / 2
    box((f - 1.6, r - 1.6, u), (f + 1.6, r + 1.6, u + 0.5), "concrete_light", kind="hard")
    cyl((f, r, u + 0.5), (f, r, u + rad * 0.9), rad * 0.16, "facade_white", n=10, kind="raw", radius1=rad * 0.11)
    hub = Vector((f, r, u + rad * 0.9 + 0.4))
    ball(hub, rad * 0.2, "facade_grey", n=8, kind="raw")
    revolve(hub + aim * 0.3, aim, [(0.0, rad * 0.12), (rad * 0.05, rad * 0.45), (rad * 0.16, rad * 0.78), (rad * 0.32, rad), (rad * 0.36, rad), (rad * 0.2, rad * 0.76), (rad * 0.09, rad * 0.44), (rad * 0.04, 0.0)],
            ["facade_grey", "facade_grey", "facade_grey", "facade_white", "facade_white", "facade_white", "facade_white"], n=20, kind="raw")
    e1, e2 = kit.perpendiculars(aim)
    feed = hub + aim * (0.3 + rad * 0.95)
    for k in range(3):
        d = e1 * math.cos(2.094 * k) + e2 * math.sin(2.094 * k)
        bar(hub + aim * (0.3 + rad * 0.3) + d * rad * 0.9, feed, 0.07, 0.07, "metal_bare", kind="raw")
    ball(feed, 0.3, "facade_dark", n=6, kind="raw")
    back = hub - aim * 0.2
    for k in range(4):
        d = e1 * math.cos(1.571 * k + 0.6) + e2 * math.sin(1.571 * k + 0.6)
        bar(back, hub + aim * (0.3 + rad * 0.2) + d * rad * 0.7, 0.1, 0.1, "facade_grey", kind="raw")
    cbox((f - 1.6, r - 1.6, u), (f + 1.6, r + 1.6, u + rad * 1.2), tag="field")


def lattice_mast(p, height, rng):
    f, r, u = p
    w0, w1 = 3.0, 0.7
    box((f - w0 - 0.4, r - w0 - 0.4, u), (f + w0 + 0.4, r + w0 + 0.4, u + 0.4), "concrete_light", kind="hard")
    levels = int(height / 5.0)

    def corner(k, level):
        w = lerp(w0, w1, level / levels)
        return Vector((f + w * (1 if k in (1, 2) else -1), r + w * (1 if k in (2, 3) else -1), u + 0.4 + (height - 0.4) * level / levels))

    for level in range(levels):
        for k in range(4):
            bar(corner(k, level), corner(k, level + 1), 0.16, 0.16, "facade_white" if level % 2 else "hull_accent", kind="raw")
            bar(corner(k, level + 1), corner((k + 1) % 4, level + 1), 0.09, 0.09, "facade_grey", kind="raw")
            bar(corner(k, level), corner((k + 1) % 4, level + 1), 0.07, 0.07, "facade_grey", kind="raw")
    top = Vector((f, r, u + height))
    cyl(top, top + Z * 8.0, 0.12, "metal_bare", n=5, kind="raw", radius1=0.04)
    ball(top + Z * 8.1, 0.25, "light_red", n=8, kind="raw")
    for level, count in ((levels - 1, 3), (levels - 3, 2), (levels - 5, 2)):
        for i in range(count):
            a = rng.uniform(0, 2 * math.pi)
            d = Vector((math.cos(a), math.sin(a), 0.0))
            q = Vector((f, r, u + height * level / levels)) + d * (lerp(w0, w1, level / levels) + 0.3)
            revolve(q, d + Z * 0.1, [(0.0, 0.15), (0.2, 0.9), (0.28, 0.9), (0.06, 0.0)], "facade_white", n=10, kind="raw")
        ball(Vector((f, r, u + height * level / levels)) + Vector((lerp(w0, w1, level / levels), 0, 0)), 0.16, "light_red", n=6, kind="raw")
    kit.cloft([[Vector((f + w0 * a, r + w0 * b, u)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [Vector((f + w1 * a, r + w1 * b, u + height)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]], tag="field")
    note_light("mast_beacon", (f, r, u + height + 8.0), colour=(1.0, 0.05, 0.03), lumens=20000, radius=60.0)


def build_antenna_farm(rng):
    """The antenna farm, south-west: tracking dishes, a lattice mast, an equipment house."""
    f0, f1, r0, r1 = -98.0, -40.0, -176.0, -124.0
    KEEP_OUT.append((f0 - 4.0, f1 + 4.0, r0 - 4.0, r1 + 18.0))
    with section("antenna_farm"):
        pave("antenna_path", -48.0, -44.0, r1 + 2.0, -104.0, slot="concrete", joint="concrete_dark", pitch=(0.0, 4.0))
        pave("antenna_yard", -58.0, -40.0, r1 - 14.0, r1 + 2.0, slot="concrete", joint="concrete_dark", pitch=4.0)
        footprint("antenna_path", -48.0, -44.0, r1 + 2.0, -104.0)
        footprint("antenna_yard", -58.0, -40.0, r1 - 14.0, r1 + 2.0)
        for (f, r, aim, tilt, d) in ((-88.0, -136.0, 200.0, 38.0, 11.0), (-72.0, -150.0, 150.0, 52.0, 9.0), (-88.0, -164.0, 230.0, 30.0, 9.0), (-70.0, -132.0, 120.0, 60.0, 7.0), (-56.0, -160.0, 250.0, 44.0, 7.0)):
            dish((f, r, 0.0), aim, tilt, d, rng)
        lattice_mast((-52.0, -146.0, 0.0), 62.0, rng)
        box((-56.0, r1 - 12.0, 0.0), (-46.0, r1 - 6.0, 3.6), "facade_white", kind="hard")
        box((-56.2, r1 - 12.2, 3.6), (-45.8, r1 - 5.8, 3.9), "facade_grey", kind="hard")
        box((-52.0, r1 - 6.04, 0.0), (-50.8, r1 - 5.98, 2.2), "facade_dark", kind="raw")
        box((-55.0, r1 - 6.04, 1.2), (-53.0, r1 - 5.98, 2.3), "window_cool", kind="raw")
        sign("SIGNALS", (-51.0, r1 - 5.97, 2.8), (0, 1, 0), 0.07, "strip_cyan", depth=0.02)
        cbox((-56.0, r1 - 12.0, 0.0), (-46.0, r1 - 6.0, 3.9), tag="building")
        for k in range(3):
            revolve((-44.5 + 0.0, r1 - 11.0 + k * 1.6, 0.0), Z, [(0.0, 0.6), (1.6, 0.6), (1.9, 0.3)], "facade_grey", n=10, kind="raw")
        lamp_standard((-44.5, r1 - 2.0, TOP), arm=(-1, 0), height=7.0, kind_name="yard_lamp", lumens=18000, radius=24.0)
        note_spot("worker", (-50.2, r1 - 4.6, TOP), (1, 0.4), note="a signals technician outside the antenna farm's equipment house")


def build_approach(rng):
    """The approach lights: bars of lamps on posts stepping out south of the main pad toward the wall."""
    KEEP_OUT.append((-200.0, -138.0, -34.0, 34.0))
    with section("approach_lights"):
        for i, f in enumerate(range(-146, -194, -8)):
            half = 3 + (1 if i % 3 == 0 else 0) * 4
            height = 1.2 + i * 0.35
            bar((f, -half * 1.5 - 0.5, height), (f, half * 1.5 + 0.5, height), 0.12, 0.1, "facade_grey", kind="raw")
            for r in (-half * 1.5, 0.0, half * 1.5):
                box((f - 0.08, r - 0.08, 0.0), (f + 0.08, r + 0.08, height), "facade_grey", kind="raw")
                box((f - 0.3, r - 0.3, 0.0), (f + 0.3, r + 0.3, 0.15), "concrete_light", kind="raw")
            for k in range(-half, half + 1):
                slot = "light_red" if (i >= 4 and abs(k) > 1) else ("light_green" if i == 0 else "light_white")
                box((f - 0.14, k * 1.5 - 0.14, height + 0.05), (f + 0.14, k * 1.5 + 0.14, height + 0.25), slot, kind="raw")
        for f in range(-142, -196, -4):                            # a strobe line on the ground down the middle
            box((f - 0.2, -0.2, 0.0), (f + 0.2, 0.2, 0.3), "light_white" if f % 8 else "light_amber", kind="raw")
        for side in (-1, 1):                                    # slope indicators either side
            for k in range(4):
                box((-150.0 - 0.4, side * (40.0 + k * 1.4) - 0.4, 0.0), (-150.0 + 0.4, side * (40.0 + k * 1.4) + 0.4, 0.5), "facade_grey", kind="raw")
                box((-150.42, side * (40.0 + k * 1.4) - 0.3, 0.12), (-150.4, side * (40.0 + k * 1.4) + 0.3, 0.42), "light_red" if k < 2 else "light_white", kind="raw")


def path(name, points, width=3.0, slot="paving_light"):
    """A park path through points (f, r): straight paved runs, axis-aligned."""
    for i, (a, b) in enumerate(zip(points, points[1:])):
        f0, f1 = min(a[0], b[0]), max(a[0], b[0])
        r0, r1 = min(a[1], b[1]), max(a[1], b[1])
        if f1 - f0 < r1 - r0:
            pave(f"{name}_{i}", (f0 + f1) / 2 - width / 2, (f0 + f1) / 2 + width / 2, r0 - width / 2, r1 + width / 2, slot=slot, pitch=(0.0, 3.0))
            footprint(f"{name}_{i}", (f0 + f1) / 2 - width / 2, (f0 + f1) / 2 + width / 2, r0 - width / 2, r1 + width / 2)
        else:
            pave(f"{name}_{i}", f0 - width / 2, f1 + width / 2, (r0 + r1) / 2 - width / 2, (r0 + r1) / 2 + width / 2, slot=slot, pitch=(3.0, 0.0))
            footprint(f"{name}_{i}", f0 - width / 2, f1 + width / 2, (r0 + r1) / 2 - width / 2, (r0 + r1) / 2 + width / 2)


def build_parks(rng):
    """Two parks north of the avenue, either side of the towers: paths, a lake with a pavilion (east), a ring of standing
    stones of light (west), and groves of trees scattered wherever the disc is still open."""
    with section("parks"):
        # East park: a lake and a pavilion.
        lf, lr, la, lb = 118.0, 129.0, 16.0, 11.0
        KEEP_OUT.append((lf - la - 4.0, lf + la + 4.0, lr - lb - 4.0, lr + lb + 4.0))
        outline = [(lf + la * math.cos(2 * math.pi * k / 28) * (1.0 + 0.12 * math.sin(3 * 2 * math.pi * k / 28)), lr + lb * math.sin(2 * math.pi * k / 28) * (1.0 + 0.1 * math.cos(2 * 2 * math.pi * k / 28))) for k in range(28)]
        prism([(f, r, -0.3) for f, r in outline], (0, 0, 0.36), "water", kind="raw", cap_slot="water")
        kit.cprism([(f, r, -0.3) for f, r in outline[::4]], (0, 0, 0.32), tag="pool")
        for k in range(28):
            a, b = outline[k], outline[(k + 1) % 28]
            bar((a[0], a[1], 0.1), (b[0], b[1], 0.1), 0.5, 0.26, "paving_light", kind="raw")
        path("east_park", [(128.0, 59.5), (128.0, 108.0)], width=3.0)
        # The pavilion on the lake's west shore: a ring roof on slim columns.
        pc = Vector((128.0, 112.0, 0.0))
        pave("pavilion_floor", 123.5, 132.5, 108.0, 116.0, slot="paving_light", joint="paving_dark", pitch=2.0)
        for k in range(8):
            a = 2 * math.pi * (k + 0.5) / 8
            q = pc + Vector((3.6 * math.cos(a), 3.2 * math.sin(a), 0.0))
            cyl(q + Z * TOP, q + Z * 3.6, 0.09, "facade_white", n=6, kind="raw")
            if k % 2 == 0:
                kit.cpost(q[0], q[1], 0.0, 3.6, radius=0.14)
        revolve(pc + Z * 3.6, Z, [(0.0, 4.6), (0.25, 4.7), (0.25, 2.2), (0.0, 2.3)], "facade_white", n=24, kind="raw", loop=True)
        revolve(pc + Z * 3.55, Z, [(0.0, 4.55), (0.05, 4.55), (0.05, 4.3), (0.0, 4.3)], "strip_cyan", n=24, kind="raw", loop=True)
        bench((128.0, 113.6, TOP), 180.0, length=2.4)
        note_light("park_pavilion", (128.0, 112.0, 3.0), colour=(0.7, 0.95, 1.0), lumens=12000, radius=14.0)
        note_spot("traveller", (128.0, 113.6, TOP), (0, 1), pose="sit", note="on the bench in the park pavilion, looking over the lake (seat top 0.46 above the paving)")
        for k in range(14):                                     # trees round the lake, and along the path to it
            a = 2 * math.pi * (k + 0.5) / 14
            if 3.9 < a < 5.5:
                continue                                       # open toward the pavilion
            q = (lf + (la + 5.0 + 2.0 * (k % 2)) * math.cos(a), lr + (lb + 5.0 + 2.0 * (k % 2)) * math.sin(a), 0.0)
            tree(q, rng, kind="cloud" if k % 3 else "ball", height=rng.uniform(6.5, 9.0))
            kit.cpost(q[0], q[1], 0.0, 4.0, radius=0.25)
        for k in range(5):
            for side in (-1, 1):
                q = (128.0 + side * 3.2, 66.0 + k * 9.0, 0.0)
                tree(q, rng, kind="column", height=7.5)
                kit.cpost(q[0], q[1], 0.0, 4.0, radius=0.25)
        lamp_standard((125.4, 104.0, 0.0), arm=(1, 0), height=5.5, kind_name="plaza_lamp", record=False)
        for a in (0.4, 2.2, 3.6, 5.1):                             # reeds and rocks at the water's edge
            q = (lf + (la + 1.5) * math.cos(a), lr + (lb + 1.5) * math.sin(a), 0.0)
            for k in range(5):
                cyl((q[0] + rng.uniform(-1, 1), q[1] + rng.uniform(-1, 1), 0.0), (q[0] + rng.uniform(-1, 1), q[1] + rng.uniform(-1, 1), rng.uniform(0.9, 1.6)), 0.04, "plant_dark", n=3, kind="raw")
            ball((q[0] + 1.2, q[1] - 0.8, 0.15), 0.6, "concrete", n=6, kind="smooth", squash=0.6)
        # West park: a ring of standing lights round a paved circle, on a path from the west walk.
        wc = Vector((122.0, -128.0, 0.0))
        KEEP_OUT.append((wc[0] - 13.0, wc[0] + 13.0, wc[1] - 13.0, wc[1] + 13.0))
        revolve(wc - Z * 0.3, Z, [(0.0, 9.0), (0.36, 9.0)], ["paving_light", "paving_light"], n=32, kind="raw")
        kit.cprism([(wc[0] + 9.0 * math.cos(2 * math.pi * k / 8), wc[1] + 9.0 * math.sin(2 * math.pi * k / 8), -0.3) for k in range(8)], (0, 0, 0.36), tag="slab")
        kit.paint_ring((wc[0], wc[1]), 5.0, 0.4, slot="paving_dark", n=32, top=TOP, thick=0.004)
        kit.paint_ring((wc[0], wc[1]), 7.6, 0.1, slot="brass", n=40, top=TOP, thick=0.005)
        for k in range(12):
            a = 2 * math.pi * k / 12
            q = wc + Vector((7.6 * math.cos(a), 7.6 * math.sin(a), TOP))
            d = Vector((math.cos(a), math.sin(a), 0.0))
            hgt = 2.4 + 1.4 * (k % 3)
            hexa([q - d * 0.18 - Z.cross(d) * 0.35, q + d * 0.18 - Z.cross(d) * 0.35, q + d * 0.18 + Z.cross(d) * 0.35, q - d * 0.18 + Z.cross(d) * 0.35,
                  q - d * 0.1 - Z.cross(d) * 0.22 + Z * hgt, q + d * 0.1 - Z.cross(d) * 0.22 + Z * hgt, q + d * 0.1 + Z.cross(d) * 0.22 + Z * hgt, q - d * 0.1 + Z.cross(d) * 0.22 + Z * hgt], "facade_white", kind="raw")
            bar(q - d * 0.19 + Z * 0.3, q - d * 0.11 + Z * (hgt - 0.2), 0.12, 0.04, "strip_cyan", kind="raw", up=-d)
            if k % 3 == 0:
                kit.cpost(q[0], q[1], 0.0, hgt, radius=0.3)
        revolve(wc + Z * TOP, Z, [(0.0, 1.4), (0.5, 1.2), (0.55, 0.0)], "paving_dark", n=16, kind="raw")
        ball(wc + Z * 1.5, 0.8, "glass_tower_pale", n=14, kind="smooth")
        path("west_park", [(122.0, -119.5), (122.0, -103.0)], width=3.0)
        for k in range(10):
            a = 2 * math.pi * (k + 0.5) / 10
            if abs(a - math.pi / 2) < 0.5:
                continue
            q = (wc[0] + 13.5 * math.cos(a), wc[1] + 13.5 * math.sin(a), 0.0)
            tree(q, rng, kind="ball", height=rng.uniform(6.0, 8.0))
            kit.cpost(q[0], q[1], 0.0, 4.0, radius=0.25)
        for a in (0.9, 2.3, 4.0, 5.4):
            bench((wc[0] + 6.2 * math.cos(a), wc[1] + 6.2 * math.sin(a), TOP), math.degrees(a) - 90.0, length=2.2)
        note_light("park_ring", (wc[0], wc[1], 3.0), colour=(0.6, 0.95, 1.0), lumens=16000, radius=16.0)
        note_spot("traveller", (wc[0] - 3.0, wc[1] + 1.0, TOP), (1, -0.3), note="standing in the ring of lights in the west park")
    with section("groves"):
        # Groves: clusters of trees on the open ground, kept clear of everything paved, the tube, the fields and the approach.
        tb = plan.TUBE
        KEEP_OUT.append((tb["f"][0] - 2.0, tb["f"][1] + 20.0, tb["r"] - 5.0, tb["r"] + 5.0))
        KEEP_OUT.append((-150.0, -36.0, -112.0, 112.0))            # round the port: nothing tall near the pads
        planted = 0
        tries = 0
        while planted < 38 and tries < 4000:
            tries += 1
            a, d = rng.uniform(0, 2 * math.pi), math.sqrt(rng.uniform(0.02, 1.0)) * (plan.WALL_RADIUS - 10.0)
            cf, cr = d * math.cos(a), d * math.sin(a)
            if blocked(cf, cr, margin=5.0):
                continue
            kind = rng.choice(("ball", "cloud", "cloud", "column"))
            count = rng.randint(3, 6)
            made = 0
            for _ in range(count * 3):
                if made >= count:
                    break
                f, r = cf + rng.uniform(-9, 9), cr + rng.uniform(-9, 9)
                if blocked(f, r, margin=3.5):
                    continue
                height = rng.uniform(5.5, 9.5) if kind != "column" else rng.uniform(7.0, 11.0)
                tree((f, r, 0.0), rng, kind=kind, height=height, spread=rng.uniform(0.9, 1.25))
                kit.cpost(f, r, 0.0, height * 0.55, radius=0.25)
                made += 1
            for _ in range(rng.randint(1, 4)):
                f, r = cf + rng.uniform(-10, 10), cr + rng.uniform(-10, 10)
                if not blocked(f, r, margin=2.0):
                    bush((f, r, 0.0), rng.uniform(1.2, 2.6), rng)
            planted += 1


def bus_shelter(p, yaw_deg, name):
    """A transit shelter on a street walk: a glass back, a floating roof, a bench, a lit board. Opens toward +R of its frame."""
    with yaw_frame(p, yaw_deg):
        box((-2.4, -0.75, 2.5), (2.4, 0.9, 2.62), "facade_white", kind="trim")
        box((-2.3, -0.7, 2.46), (2.3, 0.85, 2.5), "light_white", kind="raw")
        box((-2.3, -0.7, 0.1), (2.3, -0.66, 2.5), "glass", kind="raw")
        for x in (-2.3, 0.0, 2.3):
            box((x - 0.04, -0.74, 0.0), (x + 0.04, -0.62, 2.5), "facade_dark", kind="raw")
        box((-1.7, -0.6, 0.4), (0.9, -0.2, 0.46), "wood", kind="trim")
        for x in (-1.5, 0.7):
            box((x - 0.04, -0.5, 0.0), (x + 0.04, -0.3, 0.4), "metal_dark", kind="raw")
        box((1.3, -0.66, 0.5), (2.2, -0.6, 2.1), "facade_dark", kind="raw")
        box((1.36, -0.6, 0.9), (2.14, -0.59, 2.0), "screen", kind="raw")
        pixel = min(0.035, 4.2 / kit.text_width(name, 1.0))
        text(name, (0.0, 0.9, 2.53), (1, 0, 0), (0, 0, 1), pixel, "strip_cyan", depth=0.01, sink=0.01)
        cbox((-2.4, -0.75, 0.0), (2.4, -0.6, 2.6), tag="furniture")


def signal(p, arm):
    """A traffic signal: a post with a head of three lamps over the road."""
    f, r, u = p
    a = Vector((arm[0], arm[1], 0.0)).normalized()
    cyl((f, r, u), (f, r, u + 5.4), 0.08, "facade_dark", n=6, kind="raw")
    top = Vector((f, r, u + 5.3))
    bar(top, top + a * 3.2, 0.08, 0.08, "facade_dark", kind="raw")
    for d in (1.6, 3.0):
        q = top + a * d - Z * 0.55
        side = Z.cross(a)
        hexa([q - a * 0.16 - side * 0.14 - Z * 0.5, q + a * 0.16 - side * 0.14 - Z * 0.5, q + a * 0.16 + side * 0.14 - Z * 0.5, q - a * 0.16 + side * 0.14 - Z * 0.5,
              q - a * 0.16 - side * 0.14 + Z * 0.5, q + a * 0.16 - side * 0.14 + Z * 0.5, q + a * 0.16 + side * 0.14 + Z * 0.5, q - a * 0.16 + side * 0.14 + Z * 0.5], "facade_dark", kind="raw")
        for k, slot in enumerate(("light_green", "light_amber", "light_red")):
            for way in (-1, 1):
                c = q + Z * (-0.32 + 0.32 * k) + side * way * 0.145
                hexa([c - a * 0.09 - Z * 0.09, c + a * 0.09 - Z * 0.09, c + a * 0.09 + Z * 0.09, c - a * 0.09 + Z * 0.09,
                      c - a * 0.09 - Z * 0.09 + side * way * 0.02, c + a * 0.09 - Z * 0.09 + side * way * 0.02, c + a * 0.09 + Z * 0.09 + side * way * 0.02, c - a * 0.09 + Z * 0.09 + side * way * 0.02],
                     slot if (k == 0 and way > 0) or (k == 2 and way < 0) else "decal_dark", kind="raw")
    kit.cpost(f, r, u, u + 5.4, radius=0.14)


def hoarding(centre, facing, width, height, rng, title):
    """A big lit hoarding on a tower's foot: a screen with the Combine's ring, a title and moving figures."""
    with kit.on_wall(centre, facing):
        h = width / 2
        box((-h - 0.2, 0.0, -0.2), (h + 0.2, 0.3, height + 0.2), "facade_dark", kind="raw")
        box((-h, 0.3, 0.0), (h, 0.33, height), "decal_dark", kind="raw")
        revolve((-h + height * 0.55, 0.33, height * 0.52), (0, 1, 0), [(0.0, height * 0.34), (0.03, height * 0.34), (0.03, height * 0.27), (0.0, height * 0.27)], "screen", n=24, kind="raw", loop=True)
        box((-h + height * 0.55 - 0.08, 0.33, height * 0.08), (-h + height * 0.55 + 0.08, 0.36, height * 0.94), "screen", kind="raw")
        pixel = min(height * 0.045, (width - height * 1.25) / kit.text_width(title, 1.0))
        text(title, (-h + height * 1.05, 0.33, height * 0.62), (1, 0, 0), (0, 0, 1), pixel, "strip_cyan", depth=0.03, sink=0.0, centred=False)
        for row in range(4):
            x = -h + height * 1.05
            u = height * (0.46 - 0.1 * row)
            while x < h - 0.6:
                w = rng.uniform(0.3, 1.6)
                box((x, 0.33, u - height * 0.02), (min(x + w, h - 0.4), 0.35, u + height * 0.02), "screen" if rng.random() < 0.75 else "sign_glow", kind="raw")
                x += w + rng.uniform(0.15, 0.5)


def build_street_life(rng):
    """Shelters, signals, hoardings and the Combine's forecourt."""
    with section("street_life"):
        av0, av1 = [s for s in plan.STREETS if s["name"] == "avenue"][0]["f"]
        bus_shelter((70.0, -62.4, TOP), 0.0, "COMBINE WEST")
        bus_shelter((30.0, 62.4, TOP), 180.0, "SPINDLE")
        bus_shelter((av0 - 4.4, 96.0, TOP), -90.0, "AVENUE EAST")
        bus_shelter((av1 + 4.4, -96.0, TOP), 90.0, "AVENUE WEST")
        for (f, r, arm) in ((av0 - 0.6, -57.8, (0, 1)), (av1 + 0.6, -46.2, (0, -1)), (av0 - 0.6, 46.2, (0, 1)), (av1 + 0.6, 57.8, (0, -1)),
                            (av0 - 0.6, -37.0, (1, 0)), (av1 + 0.6, 37.0, (-1, 0))):
            signal((f, r, TOP), arm)
        ex, sp, sl, tw = (plan.TOWERS[k]["centre"] for k in ("exchange", "spindle", "slab", "twins"))
        hoarding((ex[0] + 15.0, ex[1] - 1.0, 10.0), (1, 0, 0), 16.0, 6.0, rng, "EXCHANGE")
        hoarding((sl[0] - 22.0, sl[1], 10.0), (-1, 0, 0), 13.0, 6.0, rng, "COMBINE")
        hoarding((tw[0] - 20.0, tw[1] - 6.0, 8.0), (-1, 0, 0), 7.0, 5.0, rng, "LIVE")
        # The Combine's forecourt on the avenue: bollards along the kerb, planters, banners, lamps.
        hq = plan.HQ
        f = av1 + 0.7
        for k in range(-10, 11):
            if abs(k) > 1:
                bollard((f, k * 3.2, TOP))
        for side in (-1, 1):
            for r in (22.0, 31.0):
                planter(av1 + 6.4, av1 + 7.8, side * r - 3.0, side * r + 3.0, rng, planting="trees" if r == 31.0 else "bloom", height=0.5, tree_kind="column", tree_height=6.0)
            lamp_standard((av1 + 1.4, side * 26.5, TOP), arm=(1, 0), height=8.0, reach=2.0, kind_name="plaza_lamp", lumens=18000, radius=24.0, record=False)
            banner((av1 + 1.6, side * 18.6, TOP), 0.0, height=9.0)
            sign_pylon((av1 + 4.6, side * 36.5, TOP), 0.0, ["THE COMBINE", "VISITORS"], height=4.2)
        note_spot("guard", (hq["podium_f"][0] - 9.0, -9.0, TOP), (-1, 0), note="Combine watch at the tower's doors")
        note_spot("traveller", (70.6, -60.7, TOP), (0, 1), note="waiting at the transit shelter on the west street")


def build_car_park(rng):
    """The port's car park, west of the transit terminal."""
    f0, f1, r0, r1 = -38.0, -14.0, -98.0, -68.0
    with section("car_park"):
        pave("car_park", f0, f1, r0, r1, slot="asphalt", joint="concrete_dark", pitch=0.0)
        footprint("car_park", f0, f1, r0, r1)
        slots = ("facade_white", "facade_grey", "fabric_teal", "facade_dark", "facade_white", "cargo_teal", "facade_grey", "facade_white", "hull_secondary", "facade_white")
        k = 0
        for row_f, yaw in ((f0 + 3.2, 0.0), (f1 - 3.2, 180.0)):
            for j in range(9):
                r = r0 + 3.0 + j * 3.0
                band(row_f - 2.8, row_f + 2.8, r - 1.56, r - 1.44, "tarmac_paint")
                if j < 8 and (j * 7 + int(row_f)) % 5 != 0:
                    car((row_f, r, TOP), yaw, slot=slots[k % len(slots)])
                    k += 1
        for j in range(4):                                     # arrows down the aisle
            r = r0 + 5.0 + j * 6.5
            kit.paint_line(((f0 + f1) / 2, r), ((f0 + f1) / 2, r + 2.2), 0.18, slot="tarmac_paint")
            kit.paint_line(((f0 + f1) / 2, r + 2.2), ((f0 + f1) / 2 - 0.6, r + 1.5), 0.18, slot="tarmac_paint")
            kit.paint_line(((f0 + f1) / 2, r + 2.2), ((f0 + f1) / 2 + 0.6, r + 1.5), 0.18, slot="tarmac_paint")
        planter(f0 + 1.0, f1 - 1.0, r0 - 1.6, r0 - 0.4, rng, planting="hedge", height=0.45)
        planter(f1 + 0.4, f1 + 1.6, r0 + 1.0, r1 - 1.0, rng, planting="trees", height=0.45, tree_kind="column", tree_height=6.0)
        lamp_standard(((f0 + f1) / 2, r0 + 9.0, TOP), arm=(0, 1), height=8.0, double=True, kind_name="yard_lamp", record=False)
        lamp_standard(((f0 + f1) / 2, r1 - 9.0, TOP), arm=(0, 1), height=8.0, double=True, kind_name="yard_lamp", record=False)
        sign_pylon((f0 + 1.2, r1 - 1.6, TOP), 0.0, ["PORT PARKING", "TRANSIT >"], height=3.6)


def build_grounds(rng_of):
    build_car_park(rng_of(60))
    build_blocks(rng_of(61))
    build_solar(rng_of(62))
    build_antenna_farm(rng_of(63))
    build_approach(rng_of(64))
    build_street_life(rng_of(65))
    build_parks(rng_of(66))
