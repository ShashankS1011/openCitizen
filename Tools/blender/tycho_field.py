"""Tycho Deep's landing field: two pads of sintered regolith (64 m and 36 m), their markings and
edge lights, the blast walls that keep the ships' dust off the base, the flood masts, and the field's
loose equipment (all of it outside the pads' squares). Each pad's slab is laid in three pieces round
the boarding tube that lies on it from the ramp foot to its north edge."""

import math

from mathutils import Vector

import tycho_plan as plan
from tycho_kit import *                                         # noqa: F401,F403
from tycho_kit import TOP, Z, FLOORS

PAINT = "tarmac_paint"
STRIP = plan.TUBE_OUT + 0.1        # half the width of the strip of pad a boarding tube stands on


def edge_light(p, slot="light_blue", size=0.16):
    revolve((p[0], p[1], p[2] - 0.01), Z, [(0.0, size), (0.035, size * 0.8), (0.05, size * 0.45)], ["metal_dark", slot, slot], n=6, kind="raw")


def build_pad(pad, rng):
    cf, cr = pad["centre"]
    size = pad["size"]
    h = size / 2
    k = size / 64.0
    mouth = plan.tube_mouth(pad)[0]
    foot = plan.ramp_foot(pad)[0]
    pitch = 8.0 if size > 40 else 6.0
    with section(pad["name"]):
        # The slab, in three pieces round the tube; the joints run through from piece to piece.
        f0, f1, r0, r1 = cf - h, cf + h, cr - h, cr + h
        pave(pad["name"] + "_south", f0, mouth, r0, r1, chamfer="sew", slot="sintered", joint="regolith_dark", pitch=pitch, record=False, joint_width=0.05)
        pave(pad["name"] + "_north_west", mouth, f1, r0, cr - STRIP, chamfer="nw", slot="sintered", joint="regolith_dark", pitch=pitch, record=False,
             phase=((f0 - mouth) % pitch, 0.0), joint_width=0.05)
        pave(pad["name"] + "_north_east", mouth, f1, cr + STRIP, r1, chamfer="ne", slot="sintered", joint="regolith_dark", pitch=pitch, record=False,
             phase=((f0 - mouth) % pitch, (r0 - cr - STRIP) % pitch), joint_width=0.05)
        box((mouth, cr - STRIP, -0.5), (f1 + 0.3, cr + STRIP, -0.02), "sintered", kind="raw")       # under the tube
        FLOORS.append({"name": pad["name"], "kind": "rect", "f": [f0, f1], "r": [r0, r1], "top": TOP, "outdoors": True})
        t = TOP

        def line(p0, p1, width, slot=PAINT):
            paint_line(p0, p1, width, slot=slot, top=t)

        # Border lines (the north one broken by the tube), corner brackets in safety orange.
        for inset, width in ((0.5, 0.45), (1.6, 0.15)):
            a = h - inset
            line((cf - a, cr - a), (cf + a, cr - a), width)
            line((cf - a, cr + a), (cf + a, cr + a), width)
            line((cf - a, cr - a), (cf - a, cr + a), width)
            line((cf + a, cr - a), (cf + a, cr - STRIP - 0.3), width)
            line((cf + a, cr + STRIP + 0.3), (cf + a, cr + a), width)
        for sf in (-1, 1):
            for sr in (-1, 1):
                c = (cf + sf * (h - 3.2), cr + sr * (h - 3.2))
                line(c, (c[0] - sf * (5.0 * k + 1.0), c[1]), 0.6, "hull_accent")
                line(c, (c[0], c[1] - sr * (5.0 * k + 1.0)), 0.6, "hull_accent")
        # The rings (the big one in the Concord's blue, open where the tube lies), ticks, the cross.
        big, small = 20.0 * k + 2.0, 5.0 * k + 1.5
        gap = math.degrees(math.asin((STRIP + 0.4) / big))
        paint_ring((cf, cr), big, 0.7 * k + 0.35, slot="concord_blue", n=64, top=t, start=gap, end=360.0 - gap)
        paint_ring((cf, cr), big - 1.6, 0.15, slot=PAINT, n=64, top=t, start=gap + 1.0, end=359.0 - gap)
        paint_ring((cf, cr), small, 0.4, slot=PAINT, n=32, top=t)
        for i in range(24):
            a = 2 * math.pi * i / 24
            long = i % 6 == 0
            d = (math.cos(a), math.sin(a))
            r_in = small + 0.8 if long else big - (4.0 * k + 1.0)
            r_out = big - 1.6
            if i == 0:
                continue                                   # (the ramp and the tube are here)
            line((cf + d[0] * r_in, cr + d[1] * r_in), (cf + d[0] * r_out, cr + d[1] * r_out), 0.3 if long else 0.18)
        line((cf - small + 0.6, cr), (cf + small - 0.6, cr), 0.3)
        line((cf, cr - small + 0.6), (cf, cr + small - 0.6), 0.3)
        # Chevrons on the nose side (south); the pad's number either side of the tube, read from the approach.
        for i in range(3):
            f = cf - big - 2.0 - i * 1.8 * (0.6 + 0.4 * k)
            if f < cf - h + 2.4:
                break
            w = (3.5 - i * 0.6) * (0.5 + 0.5 * k)
            line((f, cr), (f + w * 0.6, cr - w), 0.5, "hull_accent")
            line((f, cr), (f + w * 0.6, cr + w), 0.5, "hull_accent")
        pixel = 0.42 * k + 0.2
        for sr in (-1, 1):
            floor_text(pad["label"], (cf + big + (h - big) / 2 - 3.5 * pixel, cr + sr * h * 0.62, t), (1, 0), pixel, PAINT, depth=0.003)
        # Edge lights: blue along the sides, amber at the corners, green down the centre line toward the approach.
        count = int(size / 4.0)
        for i in range(count + 1):
            e = -h + size * i / count
            slot = "light_amber" if i in (0, count) else "light_blue"
            spots = [(cf + e, cr - h - 0.35), (cf + e, cr + h + 0.35), (cf - h - 0.35, cr + e)]
            if abs(e) > STRIP + 0.5:
                spots.append((cf + h + 0.35, cr + e))
            for p in spots:
                edge_light((p[0], p[1], t), slot)
        for i in range(1, int(h / 4.0)):
            edge_light((cf - small - i * 4.0 * (h - small) / h, cr, t), "light_green", size=0.12)
            edge_light((cf, cr - small - i * 4.0 * (h - small) / h, t), "light_white", size=0.1)
            edge_light((cf, cr + small + i * 4.0 * (h - small) / h, t), "light_white", size=0.1)
        # Scorches from the engines, and dust blown into drifts along the edges.
        for _ in range(int(6 * k) + 2):
            a, d = rng.uniform(0.6, 2 * math.pi - 0.6), rng.uniform(2.0, big * 0.8)
            stain((cf + d * math.cos(a), cr + d * math.sin(a)), rng.uniform(0.9, 2.4) * (0.6 + 0.4 * k), rng, slot="decal_dark", top=t + 0.006)


def blast_wall(a, b, toward, rng, height=plan.BLAST_H, lamps=True):
    """A blast wall from a to b (f, r): sintered blocks, steep toward the pad (`toward` points at it),
    raked away from it, loose regolith heaped against its back."""
    a3, b3 = Vector((a[0], a[1], 0.0)), Vector((b[0], b[1], 0.0))
    length = (b3 - a3).length
    along = (b3 - a3) / length
    front = Vector((toward[0], toward[1], 0.0)).normalized()
    count = max(1, int(round(length / 6.0)))
    for i in range(count):
        p, q = a3.lerp(b3, i / count) + along * 0.03, a3.lerp(b3, (i + 1) / count) - along * 0.03
        hgt = height * (1.0 if i % 3 else 0.96)
        section_pts = [front * 0.9 - Z * 0.3, front * 0.5 + Z * hgt, -front * 0.35 + Z * hgt, -front * 1.6 - Z * 0.3]
        hexa([p + s for s in section_pts] + [q + s for s in section_pts], "sintered", kind="raw")
        hexa([p + front * 0.53 + Z * (hgt - 0.02), p - front * 0.38 + Z * (hgt - 0.02), p - front * 0.38 + Z * (hgt + 0.08), p + front * 0.53 + Z * (hgt + 0.08),
              q + front * 0.53 + Z * (hgt - 0.02), q - front * 0.38 + Z * (hgt - 0.02), q - front * 0.38 + Z * (hgt + 0.08), q + front * 0.53 + Z * (hgt + 0.08)], "hab_grey", kind="raw")
    for end, way in ((a3, -1), (b3, 1)):
        d = along * way
        pts = [front * 0.93 - Z * 0.3, front * 0.53 + Z * (height + 0.1), -front * 0.38 + Z * (height + 0.1), -front * 1.63 - Z * 0.3]
        hexa([end + s for s in pts] + [end + s + d * 0.35 for s in pts], "hull_accent", kind="raw")
        if lamps:
            ball(end + d * 0.17 + Z * (height + 0.22), 0.12, "light_red", n=6, kind="raw")
    chexa([a3 + front * 0.9, a3 + front * 0.5 + Z * height, a3 - front * 0.35 + Z * height, a3 - front * 1.6,
           b3 + front * 0.9, b3 + front * 0.5 + Z * height, b3 - front * 0.35 + Z * height, b3 - front * 1.6], tag="blast_wall")
    # regolith against the back, on the side away from the pad
    left = Vector((-along[1], along[0], 0.0))
    path = [(a3 + along * 1.0 - front * 1.3)[:2], (b3 - along * 1.0 - front * 1.3)[:2]]
    berm(path if left.dot(-front) > 0 else path[::-1], rng, crest=height * 0.5, reach=2.6, lip=0.3, step=4.0)


def flood_mast(p, aim, height=15.0, heads=3, kind_name="pad_flood", lumens=110000, radius=55.0, record=True):
    """A flood mast: a square lattice pole on a block, a bar of lamps turned toward `aim` (f, r), a red lamp on top."""
    f, r = p
    to = Vector((aim[0] - f, aim[1] - r, 0.0))
    reach = to.length
    to.normalize()
    side = Vector((-to[1], to[0], 0.0))
    box((f - 0.7, r - 0.7, -0.3), (f + 0.7, r + 0.7, 0.5), "sintered", kind="raw")
    half = 0.32
    for sf in (-1, 1):
        for sr in (-1, 1):
            bar((f + sf * half, r + sr * half, 0.5), (f + sf * half * 0.5, r + sr * half * 0.5, height), 0.07, 0.07, "hab_grey", kind="raw")
    bays = 7
    for i in range(bays):
        u0, u1 = lerp(0.5, height, i / bays), lerp(0.5, height, (i + 1) / bays)
        s0, s1 = half * lerp(1.0, 0.5, i / bays), half * lerp(1.0, 0.5, (i + 1) / bays)
        for a, b in (((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1))):
            first, second = (a, b) if i % 2 == 0 else (b, a)
            bar((f + first[0] * s0, r + first[1] * s0, u0), (f + second[0] * s1, r + second[1] * s1, u1), 0.04, 0.04, "hab_grey", kind="raw")
    top = Vector((f, r, height))
    bar(top - side * (0.5 * heads), top + side * (0.5 * heads), 0.16, 0.16, "hab_grey", kind="raw")
    down = (to * reach - Z * height).normalized()
    for i in range(heads):
        centre = top + side * ((i - (heads - 1) / 2) * 0.9) + to * 0.2
        with placed(centre, forward=down, up=Z):
            box((-0.18, -0.36, -0.26), (0.1, 0.36, 0.26), "metal_dark", kind="raw")
            box((0.1, -0.31, -0.21), (0.12, 0.31, 0.21), "light_white", kind="raw")
    ball(top + Z * 0.3, 0.14, "light_red", n=6, kind="raw")
    cpost(f, r, 0.0, height, radius=0.4)
    if record:
        note_light(kind_name, top + to * 0.8 - Z * 0.5, colour=(1.0, 0.97, 0.9), lumens=lumens, radius=radius)


def cargo_pod(p, yaw_deg, rng, slot="hab_white", band="concord_blue", length=4.0, level=0, collide=True):
    """A cargo pod of the Concord's kind: a ribbed box with chamfered ends and a coloured band."""
    a = math.radians(yaw_deg)
    with placed((p[0], p[1], level * 2.3), forward=(math.cos(a), math.sin(a), 0.0)):
        h = length / 2
        box((-h, -1.1, 0.12), (h, 1.1, 2.3), slot, kind="raw")
        for x in (-h, h):
            box((x - 0.07, -1.15, 0.0), (x + 0.07, 1.15, 2.36), "hab_grey", kind="raw")
        for side in (-1, 1):
            box((-h + 0.2, side * 1.1 - 0.012, 1.5), (h - 0.2, side * 1.1 + 0.012, 1.85), band, kind="raw")
            for i in range(1, int(length)):
                x = -h + i * length / int(length)
                box((x - 0.03, side * 1.1 - 0.025, 0.2), (x + 0.03, side * 1.1 + 0.025, 1.4), "hab_grey", kind="raw")
        for x in (-h + 0.3, h - 0.3):
            box((x - 0.12, -1.0, 0.0), (x + 0.12, 1.0, 0.12), "metal_dark", kind="raw")
        if collide and level == 0:
            cbox((-h, -1.15, 0.0), (h, 1.15, 2.36), tag="cargo")


def gas_cart(p, yaw_deg):
    """A hand cart with two gas bottles and a coiled hose: stands by a pad's edge."""
    a = math.radians(yaw_deg)
    with placed((p[0], p[1], 0.0), forward=(math.cos(a), math.sin(a), 0.0)):
        box((-0.8, -0.5, 0.25), (0.8, 0.5, 0.35), "hab_grey", kind="raw")
        for x in (-0.55, 0.55):
            for side in (-1, 1):
                wheel((x, side * 0.5, 0.2), (0, 1, 0), radius=0.2, width=0.12, n=8)
        for side, slot in ((-0.22, "hull_accent"), (0.22, "concord_blue")):
            cyl((-0.2, side, 0.35), (-0.2, side, 1.45), 0.19, slot, n=10, kind="raw")
            cyl((-0.2, side, 1.45), (-0.2, side, 1.6), 0.06, "metal_bare", n=6, kind="raw")
        revolve((0.45, 0.0, 0.5), (0, 0, 1), [(0.0, 0.3), (0.3, 0.3), (0.3, 0.18), (0.0, 0.18)], "rubber", n=10, kind="raw", loop=True)
        bar((-0.8, 0.0, 1.0), (-1.0, 0.0, 1.0), 0.6, 0.04, "metal_bare", kind="raw")
        cbox((-0.9, -0.55, 0.0), (0.85, 0.55, 1.5), tag="vehicle")


def pad_console(p, yaw_deg):
    """A pedestal with a hooded screen at a pad's edge; faces +R of its frame."""
    a = math.radians(yaw_deg)
    with placed((p[0], p[1], 0.0), forward=(math.cos(a), math.sin(a), 0.0)):
        box((-0.45, -0.3, 0.0), (0.45, 0.3, 0.1), "sintered", kind="raw")
        box((-0.3, -0.2, 0.1), (0.3, 0.2, 1.0), "hab_grey", kind="raw")
        hexa([(-0.4, -0.25, 1.0), (0.4, -0.25, 1.0), (0.4, 0.28, 1.0), (-0.4, 0.28, 1.0), (-0.4, -0.25, 1.4), (0.4, -0.25, 1.4), (0.4, 0.05, 1.5), (-0.4, 0.05, 1.5)], "hab_white", kind="raw")
        hexa([(-0.33, 0.27, 1.06), (0.33, 0.27, 1.06), (0.33, 0.29, 1.06), (-0.33, 0.29, 1.06), (-0.33, 0.06, 1.46), (0.33, 0.06, 1.46), (0.33, 0.08, 1.46), (-0.33, 0.08, 1.46)], "screen", kind="raw")
        box((-0.31, -0.21, 0.5), (0.31, -0.2, 0.62), "hull_accent", kind="raw")
        cbox((-0.4, -0.25, 0.0), (0.4, 0.28, 1.5), tag="prop")


def build_blast_walls(rng):
    p1, p2 = plan.PADS
    bf = plan.BLAST_F
    gap = plan.TUBE_OUT + 0.75
    with section("blast_walls"):
        # north of each pad, broken where its tube passes
        for pad in (p1, p2):
            cf, cr = pad["centre"]
            h = pad["size"] / 2
            blast_wall((bf, cr - h - 1.0), (bf, cr - gap), (-1, 0), rng)
            blast_wall((bf, cr + gap), (bf, cr + h + 1.0), (-1, 0), rng)
        # between the pads, and east of the small one (the tank farm is beyond it)
        blast_wall((p2["centre"][0] - 18.0, 7.0), (plan.PAD_NORTH + 1.0, 7.0), (0, 1), rng)
        blast_wall((p1["centre"][0] + 4.0, 3.0), (plan.PAD_NORTH + 1.0, 3.0), (0, -1), rng, height=2.0)
        blast_wall((p2["centre"][0] - 18.0, 58.5), (plan.PAD_NORTH - 2.0, 58.5), (0, -1), rng)


def build_field_dressing(rng):
    p1, p2 = plan.PADS
    with section("field"):
        # Flood masts off the pads' corners (outside the squares), turned on to the pads.
        c1, c2 = p1["centre"], p2["centre"]
        flood_mast((c1[0] + 30.0, c1[1] - 36.0), c1, kind_name="pad_1_flood")
        flood_mast((c1[0] - 30.0, c1[1] + 36.5), c1, kind_name="pad_1_flood")
        flood_mast((c1[0] - 34.0, c1[1] - 36.0), c1, record=False)
        flood_mast((c2[0] - 21.0, c2[1] - 21.5), c2, height=12.0, heads=2, kind_name="pad_2_flood", lumens=80000, radius=40.0)
        flood_mast((c2[0] + 19.5, c2[1] - 20.8), c2, height=12.0, heads=2, record=False)
        # The service apron between the pads: cargo pods, carts, a console for each pad.
        pave("field_apron", -72.0, -40.0, -4.1, 1.2, slot="sintered", joint="regolith_dark", pitch=4.0, record=False)
        FLOORS.append({"name": "field_apron", "kind": "rect", "f": [-72.0, -40.0], "r": [-4.1, 1.2], "top": TOP, "outdoors": True})
        cargo_pod((-46.0, -1.4), 90.0, rng)
        cargo_pod((-50.5, -1.4), 90.0, rng, slot="hab_grey", band="hull_accent")
        cargo_pod((-50.5, -1.4), 90.0, rng, level=1)
        cargo_pod((-56.5, -1.6), 0.0, rng, band="hull_accent")
        gas_cart((-62.0, -2.6), 20.0)
        gas_cart((-65.0, -0.4), 95.0)
        for i in range(3):
            crate((-68.5 + i * 1.3, -3.4, TOP), (-67.5 + i * 1.3, -2.4, TOP + 0.8 + 0.3 * (i % 2)), slot=("hab_grey", "hab_white", "hull_accent")[i], kind="raw")
        pad_console((c1[0] + 26.0, c1[1] + 33.2), 0.0)
        pad_console((c2[0] + 12.0, c2[1] - 19.4), 180.0)
        # Wind-row drifts of dust that the engines have blown off the pads.
        for pad in (p1, p2):
            cf, cr = pad["centre"]
            h = pad["size"] / 2
            for _ in range(7):
                side = rng.choice((-1, 1))
                f = cf + rng.uniform(-h, h * 0.4)
                r = cr + side * (h + rng.uniform(2.0, 4.5))
                if abs(r - 7.0) < 3.5 or abs(r - 58.5) < 3.5 or abs(r - 3.0) < 3.0 or -5.0 < r < 2.0:
                    continue
                mound((f, r), rng.uniform(1.2, 2.6), rng.uniform(0.25, 0.6), rng)
            for _ in range(4):
                mound((cf - h - rng.uniform(2.5, 6.0), cr + rng.uniform(-h + 4.0, h - 4.0)), rng.uniform(1.5, 3.2), rng.uniform(0.3, 0.7), rng)


def build_field(rng_of):
    for index, pad in enumerate(plan.PADS):
        build_pad(pad, rng_of(31 + index))
    build_blast_walls(rng_of(35))
    build_field_dressing(rng_of(36))
