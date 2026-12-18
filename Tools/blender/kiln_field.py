"""The Kiln's landing field: two pads of fused basalt (44 m and 30 m) with their markings and edge lights,
the blast walls north of them and between them, the walk from each pad's north edge under a mirrored
covered way to the street, the forecourt, the field apron and its loose equipment. Nothing stands on a
pad, and nothing taller than a metre stands within five metres of one: the covered ways begin north of
the blast walls."""

import math

from mathutils import Vector

import kiln_plan as plan
from kiln_kit import *                                          # noqa: F401,F403
from kiln_kit import TOP, Z, DUST, LAVA, PAVING, JOINT, BURNT
from tycho_field import cargo_pod, edge_light, flood_mast, gas_cart, pad_console
from tycho_works import rover

PAINT = "tarmac_paint"
GUILD = "hull_accent"


def build_pad(pad, rng):
    cf, cr = pad["centre"]
    size = pad["size"]
    h = size / 2
    k = size / 64.0
    pitch = 5.5 if size > 40 else 5.0
    foot = plan.ramp_foot(pad)[0]
    with section(pad["name"]):
        f0, f1, r0, r1 = cf - h, cf + h, cr - h, cr + h
        pave(pad["name"], f0, f1, r0, r1, chamfer="nsew", slot=PAVING, joint=JOINT, pitch=pitch, record=False, joint_width=0.05)
        rect_floor(pad["name"], {"f": (f0, f1), "r": (r0, r1)})
        t = TOP

        def line(p0, p1, width, slot=PAINT):
            paint_line(p0, p1, width, slot=slot, top=t)

        # Border lines, corner brackets in the Guild's orange.
        for inset, width in ((0.5, 0.4), (1.5, 0.14)):
            a = h - inset
            line((cf - a, cr - a), (cf + a, cr - a), width)
            line((cf - a, cr + a), (cf + a, cr + a), width)
            line((cf - a, cr - a), (cf - a, cr + a), width)
            line((cf + a, cr - a), (cf + a, cr + a), width)
        for sf in (-1, 1):
            for sr in (-1, 1):
                c = (cf + sf * (h - 2.8), cr + sr * (h - 2.8))
                line(c, (c[0] - sf * (5.0 * k + 1.0), c[1]), 0.55, GUILD)
                line(c, (c[0], c[1] - sr * (5.0 * k + 1.0)), 0.55, GUILD)
        # The rings (the big one in orange), ticks, the cross.
        big, small = 20.0 * k + 2.0, 5.0 * k + 1.5
        paint_ring((cf, cr), big, 0.7 * k + 0.35, slot=GUILD, n=56, top=t)
        paint_ring((cf, cr), big - 1.5, 0.14, slot=PAINT, n=56, top=t)
        paint_ring((cf, cr), small, 0.38, slot=PAINT, n=28, top=t)
        for i in range(24):
            a = 2 * math.pi * i / 24
            long = i % 6 == 0
            d = (math.cos(a), math.sin(a))
            r_in = small + 0.8 if long else big - (4.0 * k + 1.0)
            r_out = big - 1.5
            if i == 0:
                continue                                   # (the ramp comes down here)
            line((cf + d[0] * r_in, cr + d[1] * r_in), (cf + d[0] * r_out, cr + d[1] * r_out), 0.28 if long else 0.16)
        line((cf - small + 0.6, cr), (cf + small - 0.6, cr), 0.28)
        line((cf, cr - small + 0.6), (cf, cr + small - 0.6), 0.28)
        # The way off: a marked lane from the ramp foot to the north edge, where the walk begins (its dashes
        # keep off the rings and the border lines, so no two paints lie one on the other).
        def crossing(radius, half):
            return (cf + math.sqrt(max((radius - half) ** 2 - 1.7, 0.0)) - 0.12, cf + math.sqrt((radius + half) ** 2 - 1.7) + 0.12)

        taken = [crossing(big, (0.7 * k + 0.35) / 2), crossing(big - 1.5, 0.07), (f1 - 0.82, f1 - 0.18), (f1 - 1.69, f1 - 1.31)]
        for side in (-1, 1):
            f = foot + 0.6
            while f < f1 - 2.0:
                end = f + 1.4
                hit = [t for t in taken if f < t[1] and end > t[0]]
                if hit:
                    f = max(t[1] for t in hit)
                    continue
                line((f, cr + side * 1.3), (end, cr + side * 1.3), 0.16, "hazard")
                f += 2.4
        line((foot + 0.3, cr - 1.38), (foot + 0.3, cr + 1.38), 0.2, "hazard")
        # Chevrons on the nose side (south); the pad's number either side of the lane, read from the approach.
        for i in range(3):
            f = cf - big - 1.6 - i * 1.6 * (0.6 + 0.4 * k)
            if f < cf - h + 2.2:
                break
            w = (3.5 - i * 0.6) * (0.5 + 0.5 * k)
            line((f, cr), (f + w * 0.6, cr - w), 0.45, GUILD)
            line((f, cr), (f + w * 0.6, cr + w), 0.45, GUILD)
        pixel = 0.42 * k + 0.2
        for sr in (-1, 1):
            floor_text(pad["label"], (cf + big + (h - big) / 2 - 3.5 * pixel, cr + sr * h * 0.62, t), (1, 0), pixel, PAINT, depth=0.003)
        # Edge lights: amber along the sides (the Guild's colour), red at the corners, green down the centre line.
        count = int(size / 4.0)
        for i in range(count + 1):
            e = -h + size * i / count
            slot = "light_red" if i in (0, count) else "light_amber"
            spots = [(cf + e, cr - h - 0.35), (cf + e, cr + h + 0.35), (cf - h - 0.35, cr + e)]
            if abs(e) > plan.WALK_HALF + 0.6:
                spots.append((cf + h + 0.35, cr + e))
            for p in spots:
                edge_light((p[0], p[1], t), slot)
        for i in range(1, int(h / 4.0)):                 # (the lights on the pad itself are set flush: people walk here)
            flush_light((cf - small - i * 4.0 * (h - small) / h, cr, t), "light_green", size=0.12)
            flush_light((cf, cr - small - i * 4.0 * (h - small) / h, t), "light_white", size=0.1)
            flush_light((cf, cr + small + i * 4.0 * (h - small) / h, t), "light_white", size=0.1)
        # Scorches from the engines.
        for _ in range(int(6 * k) + 3):
            a, d = rng.uniform(0.6, 2 * math.pi - 0.6), rng.uniform(2.0, big * 0.8)
            stain((cf + d * math.cos(a), cr + d * math.sin(a)), rng.uniform(0.9, 2.2) * (0.6 + 0.4 * k), rng, slot="decal_dark", top=t + 0.006)


def flush_light(p, slot="light_white", size=0.12):
    """A lamp set into the paving, 5 mm proud."""
    revolve((p[0], p[1], p[2] - 0.01), Z, [(0.0, size + 0.03), (0.013, size + 0.03), (0.013, size), (0.015, size)], ["metal_dark", "metal_dark", slot], n=8, kind="raw")


def blast_wall(a, b, toward, rng, height=plan.BLAST_H, lamps=True, heap=True):
    """A blast wall from a to b (f, r): fused blocks, steep toward the pad (`toward` points at it), raked
    away from it, with a burnt ceramic cap and Cinder's dust heaped against its back."""
    a3, b3 = Vector((a[0], a[1], 0.0)), Vector((b[0], b[1], 0.0))
    length = (b3 - a3).length
    along = (b3 - a3) / length
    front = Vector((toward[0], toward[1], 0.0)).normalized()
    count = max(1, int(round(length / 6.0)))
    for i in range(count):
        p, q = a3.lerp(b3, i / count) + along * 0.03, a3.lerp(b3, (i + 1) / count) - along * 0.03
        hgt = height * (1.0 if i % 3 else 0.96)
        pts = [front * 0.9 - Z * 0.3, front * 0.5 + Z * hgt, -front * 0.35 + Z * hgt, -front * 1.6 - Z * 0.3]
        hexa([p + s for s in pts] + [q + s for s in pts], PAVING, kind="raw")
        cap = [front * 0.53 + Z * (hgt - 0.02), -front * 0.38 + Z * (hgt - 0.02), -front * 0.38 + Z * (hgt + 0.09), front * 0.53 + Z * (hgt + 0.09)]
        hexa([p + s for s in cap] + [q + s for s in cap], BURNT, kind="raw")
        # a row of heat tiles on the face the engines blow at
        tile = [front * 0.80 + Z * 0.15, front * 0.50 + Z * (hgt - 0.25), front * 0.59 + Z * (hgt - 0.25), front * 0.89 + Z * 0.15]
        hexa([p + along * 0.15 + s for s in tile] + [q - along * 0.15 + s for s in tile], "ceramic_white" if i % 4 != 2 else BURNT, kind="raw")
    for end, way in ((a3, -1), (b3, 1)):
        d = along * way
        pts = [front * 0.93 - Z * 0.3, front * 0.53 + Z * (height + 0.1), -front * 0.38 + Z * (height + 0.1), -front * 1.63 - Z * 0.3]
        hexa([end + s for s in pts] + [end + s + d * 0.35 for s in pts], "hull_accent", kind="raw")
        if lamps:
            ball(end + d * 0.17 + Z * (height + 0.22), 0.12, "light_red", n=6, kind="raw")
    chexa([a3 + front * 0.9, a3 + front * 0.5 + Z * height, a3 - front * 0.35 + Z * height, a3 - front * 1.6,
           b3 + front * 0.9, b3 + front * 0.5 + Z * height, b3 - front * 0.35 + Z * height, b3 - front * 1.6], tag="blast_wall")
    if heap:
        left = Vector((-along[1], along[0], 0.0))
        path = [(a3 + along * 1.0 - front * 1.3)[:2], (b3 - along * 1.0 - front * 1.3)[:2]]
        berm(path if left.dot(-front) > 0 else path[::-1], rng, crest=height * 0.5, reach=2.6, lip=0.3, step=4.0, slot=DUST)


def covered_way(pad, rng, index):
    """A mirrored roof on posts over the walk from a pad, from north of the blast wall to the street."""
    c = plan.walk_mid(pad)
    f0, f1 = plan.WAY
    length = f1 - f0
    tilt = math.radians(8.0)
    side = -1 if index == 0 else 1                 # each roof rises toward the outside of the field
    low_r = c - side * 3.3
    up = Vector((0.0, -side * math.sin(tilt), math.cos(tilt)))
    low_u = 3.3
    with section("covered_way"):
        with placed((f0, low_r, low_u), forward=(1, 0, 0), up=up):
            # local x north along the walk, local y across it (rising), local z the roof's normal; y runs toward +r for side = 1
            w = 6.6
            ys = (0.0, w) if side > 0 else (-w, 0.0)
            bays = 3
            for i in range(bays):
                for j in range(2):
                    x0, x1 = length * i / bays, length * (i + 1) / bays
                    y0, y1 = lerp(ys[0], ys[1], j / 2), lerp(ys[0], ys[1], (j + 1) / 2)
                    box((x0 + 0.05, y0 + 0.05, 0.0), (x1 - 0.05, y1 - 0.05, 0.06), "foil_gold", kind="raw", faces={"+u": "shade_mirror"})
            for i in range(bays + 1):
                x = length * i / bays
                box((x - 0.06, ys[0], -0.2), (x + 0.06, ys[1], 0.0), "hab_grey", kind="raw")
            for y in (ys[0] + 0.3, (ys[0] + ys[1]) / 2, ys[1] - 0.3):
                box((0.0, y - 0.06, -0.34), (length, y + 0.06, -0.2), "hab_grey", kind="raw")
            for x0, x1, y0, y1 in ((-0.1, 0.0, ys[0] - 0.1, ys[1] + 0.1), (length, length + 0.1, ys[0] - 0.1, ys[1] + 0.1), (0.0, length, ys[0] - 0.1, ys[0]), (0.0, length, ys[1], ys[1] + 0.1)):
                box((x0, y0, -0.22), (x1, y1, 0.11), BURNT, kind="raw")
            box((0.4, (ys[0] + ys[1]) / 2 - 0.09, -0.37), (length - 0.4, (ys[0] + ys[1]) / 2 + 0.09, -0.34), "light_warm", kind="raw")
        # posts either side of the walk, off the paving
        for i in range(bays + 1):
            f = f0 + length * i / bays
            for s in (-1, 1):
                r = c + s * 3.0
                top = low_u + abs(r - low_r) * math.tan(tilt) - 0.3
                box((f - 0.22, r - 0.22, -0.2), (f + 0.22, r + 0.22, 0.22), PAVING, kind="raw")
                cyl((f, r, 0.22), (f, r, top), 0.075, "hab_grey", n=6, kind="raw")
                cyl((f, r, 0.9), (f, r, 1.0), 0.09, "hull_accent", n=6, kind="raw")
                cbox((f - 0.22, r - 0.22, 0.0), (f + 0.22, r + 0.22, top), tag="post")
        note_light(f"covered_way_{index + 1}", ((f0 + f1) / 2, c, 2.8), colour=(1.0, 0.8, 0.5), lumens=22000, radius=14.0)
        # a pad console and a sign at the south end, facing whoever comes off the pad
        pad_console((f0 + 1.4, c + side * 3.9), 180.0 if side > 0 else 0.0)
        box((f0 - 0.2, c - 1.15, low_u + 0.2), (f0 - 0.08, c + 1.15, low_u + 0.82), "decal_dark", kind="raw")
        sign("PAD " + pad["label"], (f0 - 0.2, c, low_u + 0.32), (-1, 0, 0), 0.055, "sign_glow", depth=0.02, sink=0.0)


def build_walks(rng):
    p1, p2 = plan.PADS
    (sf0, sf1), (sr0, sr1) = plan.STREET["f"], plan.STREET["r"]
    with section("field_paving"):
        road("street", plan.STREET, pitch=5.5)
        for pad in (p1, p2):
            c = plan.walk_mid(pad)
            road(pad["name"] + "_walk", {"f": (plan.PAD_NORTH, sf0), "r": (c - plan.WALK_HALF, c + plan.WALK_HALF)}, chamfer="ew", pitch=3.8)
            # hazard edges through the gap in the blast wall
            for s in (-1, 1):
                with placed((plan.BLAST_F - 2.0, c + s * (plan.WALK_HALF - 0.42) - 0.15, TOP), forward=(1, 0, 0)):
                    stripes(4.0, 0.3, thick=0.0055, pitch=0.5)
        road("forecourt", plan.FORECOURT, chamfer="ew", pitch=3.4)
        road("west_road", plan.WEST_ROAD, chamfer="ew", pitch=5.2)
        road("field_apron", plan.FIELD_APRON, chamfer="sew", pitch=4.6)
        # a guide line from each walk to the forecourt, and the forecourt's threshold stripes
        mid = (sf0 + sf1) / 2
        paint_line((mid, plan.walk_mid(p1)), (mid, plan.walk_mid(p2)), 0.14, slot=GUILD)
        paint_line((mid, 0.0), (plan.FORECOURT["f"][1] - 1.0, 0.0), 0.14, slot=GUILD)
        with placed((plan.FORECOURT["f"][1] - 0.75, -2.5, TOP), forward=(0, 1, 0)):
            stripes(5.0, 0.55, thick=0.0055, pitch=0.5)
    for index, pad in enumerate((p1, p2)):
        covered_way(pad, rng, index)


def build_blast_walls(rng):
    bf = plan.BLAST_F
    gap = plan.WALK_HALF + 1.0
    with section("blast_walls"):
        for pad in plan.PADS:
            cf, cr = pad["centre"]
            h = pad["size"] / 2
            c = plan.walk_mid(pad)
            blast_wall((bf, cr - h - 1.0), (bf, c - gap), (-1, 0), rng)
            blast_wall((bf, c + gap), (bf, cr + h + 1.0), (-1, 0), rng)
        blast_wall((-61.0, plan.MID_WALL_R), (bf - 2.6, plan.MID_WALL_R), (0, -1), rng)


def build_field_dressing(rng):
    p1, p2 = plan.PADS
    with section("field"):
        c1, c2 = p1["centre"], p2["centre"]
        h1, h2 = p1["size"] / 2, p2["size"] / 2
        # Flood masts off the pads' corners, well outside the squares, turned on to the pads.
        off = 6.5
        flood_mast((c1[0] + h1 + off, c1[1] - h1 - off), c1, kind_name="pad_1_flood", lumens=100000, radius=50.0)
        flood_mast((c1[0] - h1 - off, c1[1] + h1 + off), c1, kind_name="pad_1_flood", lumens=100000, radius=50.0)
        flood_mast((c1[0] - h1 - off, c1[1] - h1 - off), c1, record=False)
        flood_mast((c2[0] + h2 + off, c2[1] + h2 + off), c2, height=12.0, heads=2, kind_name="pad_2_flood", lumens=80000, radius=40.0)
        flood_mast((c2[0] - h2 - off, c2[1] - h2 - off), c2, height=12.0, heads=2, record=False)
        # The field apron: cargo pods, a rover, carts.
        (af0, af1), (ar0, ar1) = plan.FIELD_APRON["f"], plan.FIELD_APRON["r"]
        cargo_pod((af0 + 2.6, ar0 + 3.0), 0.0, rng, slot="ceramic_white", band="hull_accent")
        cargo_pod((af0 + 2.6, ar0 + 7.6), 0.0, rng, slot="hab_grey", band="hazard")
        cargo_pod((af0 + 2.6, ar0 + 7.6), 0.0, rng, slot="ceramic_white", band="hull_accent", level=1)
        rover((af0 + 3.4, ar1 - 2.2), 0.0, rng, stripe="hull_accent")
        gas_cart((af1 - 1.5, ar1 - 5.4), 100.0)
        for i in range(3):
            crate((af0 + 3.8 + i * 1.25, ar0 + 0.5, TOP), (af0 + 4.8 + i * 1.25, ar0 + 1.5, TOP + 0.75 + 0.3 * (i % 2)), slot=("hab_grey", "ceramic_white", "cargo_rust")[i], band="hull_accent", kind="raw")
        spot("worker", (af1 - 2.0, ar0 + 5.3, TOP), (-1, 0.0), note="a loader on the field apron, checking the cargo pods")
        # Lamps along the street.
        (sf0, sf1), (sr0, sr1) = plan.STREET["f"], plan.STREET["r"]
        lamp_post((sf1 + 0.9, -17.0), arm=(-1.4, 0.0), kind_name="street", lumens=30000, radius=22.0)
        lamp_post((sf1 + 0.9, 16.0), arm=(-1.4, 0.0), kind_name="street", lumens=30000, radius=22.0)
        lamp_post((sf0 - 0.9, -14.0), arm=(1.4, 0.0))
        # Guards on the walks, under the covered ways.
        spot("guard", (plan.WAY[1] - 1.6, plan.walk_mid(p1) - 2.0, TOP), (-1, 0.2), note="a Guild guard under pad 1's covered way, watching who comes off the field")
        # Drifts of dust the engines have blown off the pads (all lower than a metre).
        for pad in (p1, p2):
            cf, cr = pad["centre"]
            h = pad["size"] / 2
            for _ in range(7):
                side = rng.choice((-1, 1))
                f = cf + rng.uniform(-h, h * 0.5)
                r = cr + side * (h + rng.uniform(2.2, 4.6))
                if abs(r - plan.MID_WALL_R) < 4.0:
                    continue
                mound((f, r), rng.uniform(1.2, 2.4), rng.uniform(0.25, 0.6), rng, slot=DUST)
            for _ in range(4):
                mound((cf - h - rng.uniform(2.5, 6.0), cr + rng.uniform(-h + 4.0, h - 4.0)), rng.uniform(1.5, 3.0), rng.uniform(0.3, 0.7), rng, slot=DUST)


def build_field(rng_of):
    for index, pad in enumerate(plan.PADS):
        build_pad(pad, rng_of(31 + index))
    build_blast_walls(rng_of(35))
    build_walks(rng_of(36))
    build_field_dressing(rng_of(37))
