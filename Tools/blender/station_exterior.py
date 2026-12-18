"""Highport from the outside: the core spindle, three arms, the open ring, solar arrays, radiators,
fuel tanks, cargo pods, the shipyard gantry and the antenna masts."""

from station_kit import *
from station_plan import *


def slab_on(P, n, rect, z0, z1, slot, kind="raw"):
    s0, s1, t0, t1 = rect
    base = [P(s0, t0), P(s1, t0), P(s1, t1), P(s0, t1)]
    hexa([p + n * z0 for p in base] + [p + n * z1 for p in base], slot, kind)


def hull_detail(windows=0.25, greebles=0.18, lit=0.55):
    """Fittings scattered over plating: rows of windows, vents, hatches, equipment boxes."""

    def detail(rng, P, n, rect, w, h, rise):
        s0, s1, t0, t1 = rect
        roll = rng.random()
        if roll < windows and w > 2.6 and h > 2.2:
            cols, rows = max(1, int(w / 1.8)), max(1, int(h / 2.8))
            hs, ht = 0.42 / w * (s1 - s0), 0.62 / h * (t1 - t0)
            for i in range(cols):
                for j in range(rows):
                    cs, ct = lerp(s0, s1, (i + 0.5) / cols), lerp(t0, t1, (j + 0.5) / rows)
                    slab_on(P, n, (cs - hs * 1.25, cs + hs * 1.25, ct - ht * 1.2, ct + ht * 1.2), rise - 0.02, rise + 0.05, "hull_secondary")
                    slab_on(P, n, (cs - hs, cs + hs, ct - ht, ct + ht), rise, rise + 0.07, "window_lit" if rng.random() < lit else "decal_dark")
        elif roll < windows + greebles and w > 1.6 and h > 1.6:
            kind = rng.choice(("vent", "vent", "hatch", "box", "box", "band", "foil"))
            ms, mt = 0.5 / w * (s1 - s0), 0.5 / h * (t1 - t0)
            a0, a1, b0, b1 = s0 + ms, s1 - ms, t0 + mt, t1 - mt
            if kind == "vent":
                c0, c1 = lerp(a0, a1, 0.15), lerp(a0, a1, 0.85)
                d0, d1 = lerp(b0, b1, 0.25), lerp(b0, b1, 0.75)
                slab_on(P, n, (c0, c1, d0, d1), rise - 0.02, rise + 0.03, "decal_dark")
                slats = max(3, int((d1 - d0) / (t1 - t0) * h / 0.35))
                for k in range(slats):
                    e0 = lerp(d0, d1, (k + 0.2) / slats)
                    e1 = lerp(d0, d1, (k + 0.7) / slats)
                    slab_on(P, n, (c0, c1, e0, e1), rise, rise + 0.09, "metal_dark")
            elif kind == "hatch":
                c0, c1 = lerp(a0, a1, 0.3), lerp(a0, a1, 0.7)
                d0, d1 = lerp(b0, b1, 0.2), lerp(b0, b1, 0.8)
                slab_on(P, n, (c0, c1, d0, d1), rise - 0.02, rise + 0.10, "hull_secondary")
                slab_on(P, n, (lerp(c0, c1, 0.12), lerp(c0, c1, 0.88), lerp(d0, d1, 0.08), lerp(d0, d1, 0.92)), rise + 0.08, rise + 0.16, "hull_primary")
                slab_on(P, n, (lerp(c0, c1, 0.12), lerp(c0, c1, 0.88), lerp(d0, d1, 0.45), lerp(d0, d1, 0.55)), rise + 0.15, rise + 0.19, "hazard")
            elif kind == "box":
                c = rng.uniform(0.2, 0.6)
                d = rng.uniform(0.2, 0.6)
                slab_on(P, n, (lerp(a0, a1, c), lerp(a0, a1, c + 0.35), lerp(b0, b1, d), lerp(b0, b1, d + 0.35)), rise - 0.02,
                        rise + rng.uniform(0.4, 1.1), rng.choice(("hull_secondary", "metal_dark", "hull_secondary", "foil_gold")), kind="mass")
            elif kind == "band":
                slab_on(P, n, (s0 + ms * 0.3, s1 - ms * 0.3, lerp(b0, b1, 0.42), lerp(b0, b1, 0.58)), rise - 0.02, rise + 0.03, "hull_accent")
            else:
                slab_on(P, n, (lerp(a0, a1, 0.1), lerp(a0, a1, 0.9), lerp(b0, b1, 0.1), lerp(b0, b1, 0.9)), rise - 0.02, rise + 0.25, "foil_gold")

    return detail


def clad_tier(u0, r0, u1, r1, rng, n=16, skip=(), **settings):
    """Plates over one tier of the spindle (a drum or a cone frustum), facet by facet."""
    lower, upper = ngon(r0, u0, n), ngon(r1, u1, n)
    for i in range(n):
        if i in skip:
            continue
        j = (i + 1) % n
        out = (lower[i] + lower[j] + upper[i] + upper[j]) / 4
        out = Vector((out[0], out[1], 0.0)).normalized() + Vector((0, 0, 0.6 if (u1 > u0 and r1 < r0) else (-0.6 if r1 > r0 else 0.0)))
        clad([lower[i], lower[j], upper[j], upper[i]], out, rng, **settings)


def dish(radius, slot="hull_primary", depth=None, n=20):
    """A dish aerial: local U is the way it looks. Origin at the back of the bowl."""
    depth = depth or radius * 0.32
    steps = 5
    profile = [(depth * (i / steps) ** 2, radius * i / steps) for i in range(steps + 1)]
    back = [(depth * (i / steps) ** 2 - 0.06 * radius - 0.02, radius * i / steps) for i in range(steps, -1, -1)]
    back[-1] = (back[-1][0], 0.0)
    profile[0] = (0.0, 0.0)
    revolve((0, 0, 0), (0, 0, 1), profile + back, [slot] * steps + ["hull_secondary"] * (steps + 2), n=n, kind="raw", loop=True)
    cyl((0, 0, 0), (0, 0, depth * 1.9), radius * 0.035, "metal_dark", n=6, kind="raw")
    ball((0, 0, depth * 1.9), radius * 0.09, "metal_bare", n=8, kind="raw")
    for k in range(3):
        a = 2 * math.pi * k / 3
        cyl((math.cos(a) * radius * 0.8, math.sin(a) * radius * 0.8, depth * 0.64), (0, 0, depth * 1.85), radius * 0.018, "metal_dark", n=5, kind="raw")
    cyl((0, 0, -radius * 0.5), (0, 0, 0), radius * 0.12, "metal_dark", n=8, kind="raw")


def container(length, width, height, slot, ribs=True):
    """A cargo pod lying along local F from F = 0, centred on R, standing on U = 0."""
    box((0, -width / 2, 0), (length, width / 2, height), slot, kind="mass")
    if ribs:
        count = max(2, int(length / 2.2))
        for i in range(count):
            f = (i + 0.5) * length / count
            box((f - 0.35, -width / 2 - 0.07, 0.35), (f + 0.35, width / 2 + 0.07, height - 0.35), slot, kind="raw")
        for f in (0.0, length):
            outer = [V(f - 0.18, -width / 2 - 0.12, -0.12), V(f - 0.18, width / 2 + 0.12, -0.12), V(f - 0.18, width / 2 + 0.12, height + 0.12), V(f - 0.18, -width / 2 - 0.12, height + 0.12)]
            inner = [V(f - 0.18, -width / 2 + 0.3, 0.3), V(f - 0.18, width / 2 - 0.3, 0.3), V(f - 0.18, width / 2 - 0.3, height - 0.3), V(f - 0.18, -width / 2 + 0.3, height - 0.3)]
            ring_frame(outer, inner, (0.36, 0, 0), "metal_dark", kind="raw")
            for r in (-0.12, width * 0.25, -width * 0.25 - 0.12):
                box((f - 0.06, r, 0.4), (f + 0.06, r + 0.12, height - 0.4), "metal_bare", kind="raw")
        box((length * 0.32, -width / 2 - 0.10, height * 0.60), (length * 0.68, width / 2 + 0.10, height * 0.80), "hull_primary", kind="raw")
        box((length * 0.1, -width * 0.2, height - 0.05), (length * 0.9, width * 0.2, height + 0.10), "metal_dark", kind="raw")


CARGO_SLOTS = ("hull_accent", "cargo_teal", "hull_primary", "cargo_rust", "hull_secondary", "cargo_teal", "hull_accent", "hull_primary")


def build_core(rng):
    with section("core"):
        tiers = [   # (u0, r0, u1, r1, mass slot)
            (-58.0, 6.5, -40.0, 6.5, "hull_secondary"), (-40.0, 16.0, -24.0, 16.0, "armor_dark"), (-24.0, 16.0, -14.0, CORE_R, "armor_dark"),
            (-14.0, CORE_R, 30.0, CORE_R, "armor_dark"), (30.0, CORE_R, 36.0, 15.0, "armor_dark"), (36.0, 15.0, 58.0, 15.0, "armor_dark"),
            (58.0, 15.0, 60.2, 20.0, "hull_secondary"), (60.2, 17.5, 64.2, 18.5, "interior_dark"), (64.2, 21.6, 66.5, 13.0, "hull_secondary"),
            (66.5, 5.0, 79.0, 4.0, "hull_secondary"),
        ]
        for u0, r0, u1, r1, slot in tiers:
            loft_solid([ngon(r0, u0), ngon(r1, u1)], slot, kind="mass")
            cloft([ngon(r0 + 0.2, u0, 8), ngon(r1 + 0.2, u1, 8)], "exterior")
        detail = hull_detail(0.30, 0.20)
        clad_tier(-58.0, 6.5, -40.0, 6.5, rng, max_size=6, min_size=2.5, height=0.10, detail=hull_detail(0.0, 0.3))
        clad_tier(-40.0, 16.0, -24.0, 16.0, rng, max_size=6.5, min_size=2.5, height=0.12, detail=hull_detail(0.08, 0.35),
                  alt=(("hull_secondary", 0.25),))
        clad_tier(-24.0, 16.0, -14.0, CORE_R, rng, max_size=9, min_size=3, height=0.12, alt=(("hull_secondary", 0.3),))
        clad_tier(-14.0, CORE_R, 26.0, CORE_R, rng, max_size=7, min_size=2.4, height=0.12, detail=detail)
        clad_tier(26.2, CORE_R, 29.8, CORE_R, rng, slot="hull_accent", alt=(), grid=(1, 1), height=0.16, gap=0.12)
        clad_tier(30.0, CORE_R, 36.0, 15.0, rng, max_size=9, min_size=3, height=0.12, alt=(("hull_secondary", 0.2),))
        clad_tier(36.0, 15.0, 58.0, 15.0, rng, max_size=6, min_size=2.2, height=0.10, detail=hull_detail(0.45, 0.12))
        clad_tier(58.0, 15.0, 60.2, 20.0, rng, slot="hull_secondary", alt=(("hull_primary", 0.3),), grid=(1, 1), height=0.10)
        clad_tier(64.2, 21.6, 66.5, 13.0, rng, grid=(1, 1), height=0.10, alt=(("hull_secondary", 0.25),))
        clad_tier(66.5, 5.0, 79.0, 4.0, rng, grid=(1, 2), height=0.08, alt=(("hull_secondary", 0.3),))
        # Flat caps where the tiers step: lower drum top and bottom.
        for u, r_in, r_out, up in ((-40.0, 6.5, 16.0, -1.0), (-58.0, 0.0, 6.5, -1.0)):
            inner, outer = ngon(max(r_in, 0.4), u), ngon(r_out, u)
            for i in range(16):
                j = (i + 1) % 16
                clad([inner[i], inner[j], outer[j], outer[i]], (0, 0, up), rng, grid=(1, 1), height=0.10, alt=(("hull_secondary", 0.3),))

        # The traffic-control crown: a ring of leaning glass between two brows.
        lower, upper = ngon(20.0, 60.2), ngon(21.6, 64.2)
        for i in range(16):
            j = (i + 1) % 16
            n = Vector(((lower[i] + lower[j]) / 2)[:2] + (0.0,)).normalized()
            inset = [lower[i].lerp(lower[j], 0.04), lower[j].lerp(lower[i], 0.04), upper[j].lerp(upper[i], 0.04), upper[i].lerp(upper[j], 0.04)]
            hexa([p - n * 0.12 for p in inset] + [p - n * 0.06 for p in inset], "glass", kind="raw")
            bar(lower[i] - n * 0.05, upper[i] - n * 0.05, 0.5, 0.4, "hull_secondary", kind="raw", up=n)
            inside = [p - n * 2.6 for p in inset]
            slab = [inside[0].lerp(inside[3], 0.15), inside[1].lerp(inside[2], 0.15), inside[1].lerp(inside[2], 0.4), inside[0].lerp(inside[3], 0.4)]
            hexa([p for p in slab] + [p + n * 0.3 for p in slab], "screen" if i % 3 == 0 else "window_lit", kind="raw")
        clad_tier(64.25, 21.9, 64.6, 21.9, rng, slot="hull_accent", alt=(), grid=(1, 1), height=0.12)

        # The station's registry in big letters on the drum, either side of the hall.
        reach = CORE_R * math.cos(math.pi / 16)
        for azimuth in (45.0, 315.0, 180.0):
            away = polar(azimuth, 1.0)
            sign("HP-7", polar(azimuth, reach + 0.14, 15.0 if azimuth != 180.0 else 20.0), (away[0], away[1], 0.0), 0.3, "pad_paint", depth=0.12, sink=0.1)
            sign("HIGHPORT", polar(azimuth, reach + 0.14, 13.6 if azimuth != 180.0 else 18.6), (away[0], away[1], 0.0), 0.12, "pad_paint", depth=0.12, sink=0.1)
        # Conduit trunks up the main drum, and docking collars with pods on them.
        for azimuth in (56.25, 123.75, 236.25, 303.75):
            with placed((0, 0, 0), forward=polar(azimuth, 1.0)):
                reach = CORE_R * math.cos(math.pi / 16)
                box((reach - 0.5, -1.5, -13.0), (reach + 1.3, 1.5, 34.0), "hull_secondary", kind="mass")
                for r in (-1.0, 0.0, 1.0):
                    pipe([V(reach + 1.3, r, -24.0), V(reach + 1.6, r, -13.0), V(reach + 1.6, r, 34.5), V(reach - 4.5, r, 38.0)], 0.28,
                         "foil_gold" if r == 0.0 else "metal_bare", n=6, kind="raw")
                for u in range(-10, 34, 6):
                    box((reach + 1.2, -1.7, u), (reach + 2.0, 1.7, u + 0.5), "metal_dark", kind="raw")
        for k, azimuth in enumerate((135.0, 225.0)):
            with placed((0, 0, 0.0), forward=polar(azimuth, 1.0)):
                reach = CORE_R - 0.6
                revolve((reach, 0, 0), (1, 0, 0), [(0.0, 5.2), (2.4, 5.2), (3.0, 4.4), (4.2, 4.4), (4.2, 3.4), (0.0, 3.4)], "hull_secondary", n=16, kind="mass", loop=True)
                revolve((reach + 3.0, 0, 0), (1, 0, 0), [(0.0, 4.55), (0.5, 4.55), (0.5, 4.3), (0.0, 4.3)], "hazard", n=16, kind="raw", loop=True)
                cyl((reach + 1.0, 0, 0), (reach + 4.0, 0, 0), 3.4, "metal_dark", n=16, kind="raw")
                with placed((reach + 4.3, 0, -3.0)):
                    container(16.0, 6.0, 6.0, CARGO_SLOTS[k * 3])
                    box((16.0, -2.0, 1.0), (16.6, 2.0, 5.0), "metal_dark", kind="raw")
                    cbox((0, -3, 0), (16.6, 3, 6), "exterior")
        # Small radiator fins round the lower drum.
        for i in range(16):
            if i % 2 == 0:
                with placed((0, 0, 0), forward=polar(i * 22.5, 1.0)):
                    box((16.0, -0.15, -38.5), (24.5, 0.15, -25.5), "radiator", kind="raw")
                    for u in (-37.0, -32.0, -27.0):
                        box((16.0, -0.22, u - 0.15), (24.6, 0.22, u + 0.15), "metal_dark", kind="raw")
                    box((24.3, -0.3, -38.7), (24.7, 0.3, -25.3), "hull_secondary", kind="raw")

    with section("masts"):
        # The top mast: a tube with stays, yards, dishes, whips and a beacon.
        cyl((0, 0, 79.0), (0, 0, 118.0), 1.3, "hull_secondary", n=10, kind="raw", radius1=0.8)
        cyl((0, 0, 118.0), (0, 0, 150.0), 0.55, "metal_dark", n=8, kind="raw", radius1=0.18)
        cprism([V(-1.2, -1.2, 66.0), V(1.2, -1.2, 66.0), V(1.2, 1.2, 66.0), V(-1.2, 1.2, 66.0)], (0, 0, 84.0), "exterior")
        for k in range(3):
            a = 30.0 + 120.0 * k
            cyl(polar(a, 11.5, 66.6), V(0, 0, 112.0), 0.22, "metal_dark", n=5, kind="raw")
            cyl(polar(a + 60.0, 4.0, 79.0), V(0, 0, 100.0), 0.18, "metal_dark", n=5, kind="raw")
        for u, radius in ((88.0, 5.0), (101.0, 3.8), (112.0, 2.6)):
            revolve((0, 0, u), (0, 0, 1), [(0.0, radius), (0.35, radius), (0.35, 0.9), (0.0, 0.9)], "hull_secondary", n=12, kind="raw", loop=True)
            revolve((0, 0, u + 0.35), (0, 0, 1), [(0.0, radius), (1.0, radius), (1.0, radius - 0.12), (0.0, radius - 0.12)], "metal_bare", n=12, kind="raw", loop=True)
        for azimuth, u, radius, tilt in ((20.0, 89.0, 4.2, 0.55), (150.0, 89.5, 3.0, 0.2), (265.0, 102.0, 3.4, 0.8), (95.0, 102.5, 2.2, 0.1)):
            away = polar(azimuth, 1.0)
            with placed(polar(azimuth, 5.6 if u < 100 else 4.4, u + 1.5), forward=Vector((-away[1], away[0], 0.0)), up=away * math.cos(tilt) + Vector((0, 0, math.sin(tilt)))):
                dish(radius)
        for azimuth, u, length in ((70.0, 112.0, 16.0), (190.0, 112.0, 11.0), (310.0, 112.0, 20.0), (0.0, 101.0, 9.0), (215.0, 88.0, 12.0)):
            p = polar(azimuth, 2.5 if u > 110 else 3.6, u + 0.3)
            cyl(p, p + Vector((0, 0, length)), 0.09, "metal_dark", n=4, kind="raw", radius1=0.03)
        ball((0, 0, 150.4), 0.7, "light_red", n=10, kind="raw")
        note_light("beacon_mast", (0, 0, 150.4), (1.0, 0.1, 0.05), 60000, 150.0)
        # The nadir boom under the core: sensor deck, the big planet-facing dish and a spike.
        revolve((0, 0, -61.0), (0, 0, 1), [(0.0, 9.0), (0.6, 11.0), (2.4, 11.0), (3.0, 6.5)], "hull_secondary", n=16, kind="mass")
        revolve((0, 0, -58.6), (0, 0, 1), [(0.0, 11.1), (0.5, 11.1), (0.5, 10.8), (0.0, 10.8)], "hull_accent", n=16, kind="raw", loop=True)
        with placed((0, 0, -62.5), forward=(1, 0, 0), up=(0, 0, -1)):
            dish(8.5, depth=2.6, n=24)
        cyl((0, 0, -61.0), (0, 0, -64.0), 1.6, "metal_dark", n=8, kind="raw")
        cyl((0, 0, -70.0), (0, 0, -94.0), 0.25, "metal_dark", n=5, kind="raw", radius1=0.06)
        for azimuth in (45.0, 165.0, 285.0):
            p = polar(azimuth, 9.6, -61.0)
            cyl(p, p - Vector((0, 0, 9.0 + azimuth / 40)), 0.12, "metal_dark", n=4, kind="raw", radius1=0.04)
            with placed(polar(azimuth + 60.0, 9.2, -61.2), forward=polar(azimuth + 150.0, 1.0), up=(0, 0, -1)):
                dish(1.8)
        ball((0, 0, -94.2), 0.45, "light_red", n=8, kind="raw")
        cprism([V(-8, -8, -66.0), V(8, -8, -66.0), V(8, 8, -66.0), V(-8, 8, -66.0)], (0, 0, 8.0), "exterior")


def arm_section(half_w=4.0, half_h=3.5, chamfer=1.2, grow=0.0):
    w, h, c = half_w + grow, half_h + grow, chamfer + grow * 0.4
    return [(-w, -h + c), (-w + c, -h), (w - c, -h), (w, -h + c), (w, h - c), (w - c, h), (-w + c, h), (-w, h - c)]


def arm_ring(f, section_points, u=ARM_U):
    return [V(f, r, u + du) for r, du in section_points]


def build_arm(rng, start=20.5, end=156.0, cargo=True, tanks=False, radiators=False):
    """One arm in its own frame: local F runs outward from the station's axis."""
    section_points = arm_section()
    loft_solid([arm_ring(start, section_points), arm_ring(end, section_points)], "armor_dark", kind="mass")
    cbox((start, -4.0, ARM_U - 3.5), (end, 4.0, ARM_U + 3.5), "exterior")
    bays = 10
    step = (end - start) / bays
    detail = hull_detail(0.22, 0.25)
    for bay in range(bays):
        f0, f1 = start + bay * step, start + (bay + 1) * step
        a, b = arm_ring(f0 + 0.5, section_points), arm_ring(f1 - 0.5, section_points)
        for i in range(8):
            j = (i + 1) % 8
            mid = (Vector(section_points[i]) + Vector(section_points[j])) / 2
            flat = i in (1, 3, 5, 7)
            clad([a[i], b[i], b[j], a[j]], (0, mid[0], mid[1]), rng, max_size=6.0, min_size=2.2, height=0.10,
                 alt=(("hull_secondary", 0.16), ("hull_accent", 0.02)), detail=detail if flat else None)
        ribs = arm_section(grow=0.35)
        loft_solid([arm_ring(f1 - 0.45, ribs), arm_ring(f1 + 0.45, ribs)], "hull_secondary", kind="raw")
    # Pipes and a cable tray along the top, a walkway rail along one side.
    for r, slot in ((-2.1, "metal_bare"), (2.1, "foil_gold")):
        pipe([V(start - 2.0, r, ARM_U + 2.0), V(start + 1.5, r, ARM_U + 4.1), V(end - 1.0, r, ARM_U + 4.1)], 0.32, slot, n=6, kind="raw")
    box((start, -0.7, ARM_U + 3.5), (end, 0.7, ARM_U + 3.95), "metal_dark", kind="raw")
    # Stays: tubes from the core's upper and lower drums out to the arm.
    for u_core, r_core, f_arm, du in ((44.0, 14.5, 96.0, 3.4), (-30.0, 15.5, 70.0, -3.4)):
        for r in (-2.4, 2.4):
            cyl(V(r_core, r, u_core), V(f_arm, r, ARM_U + du), 0.38, "metal_dark", n=6, kind="raw")
        box((f_arm - 1.5, -3.2, ARM_U + du - 0.5), (f_arm + 1.5, 3.2, ARM_U + du + 0.5), "hull_secondary", kind="mass")
    if cargo:
        # Racks of cargo pods hung under the arm and stood on top of it.
        index = rng.randrange(8)
        for f0 in (48.0, 66.0, 102.0, 120.0):
            for r in (-3.2, 3.2):
                for level in range(2):
                    if rng.random() < 0.82:
                        with placed((f0, r, ARM_U - 3.5 - 0.9 - 5.4 * (level + 1) + 0.2)):
                            container(14.0, 5.6, 5.2, CARGO_SLOTS[index % 8])
                        index += 1
            for f in (f0 + 1.5, f0 + 12.5):
                box((f - 0.3, -6.4, ARM_U - 15.4), (f + 0.3, -6.0, ARM_U - 3.0), "metal_dark", kind="raw")
                box((f - 0.3, 6.0, ARM_U - 15.4), (f + 0.3, 6.4, ARM_U - 3.0), "metal_dark", kind="raw")
                box((f - 0.3, -6.4, ARM_U - 4.4), (f + 0.3, 6.4, ARM_U - 3.6), "metal_dark", kind="raw")
                box((f - 0.25, -0.25, ARM_U - 15.4), (f + 0.25, 0.25, ARM_U - 3.0), "metal_dark", kind="raw")
            cbox((f0, -6.4, ARM_U - 15.4), (f0 + 14.0, 6.4, ARM_U - 3.5), "exterior")
        for f0, slot in ((84.0, "hull_primary"), (134.0, "cargo_teal")):
            with placed((f0, 0.0, ARM_U + 3.95)):
                container(12.0, 5.0, 4.6, slot)
                cbox((0, -2.5, 0), (12, 2.5, 4.6), "exterior")
    if tanks:
        for r in (-8.6, 8.6):
            for f0 in (30.0, 56.0):
                revolve((f0, r, ARM_U), (1, 0, 0), [(0.0, 0.0), (1.2, 3.2), (3.2, 4.6), (19.8, 4.6), (21.8, 3.2), (23.0, 0.0)], "hull_primary", n=16, kind="mass")
                for f in (f0 + 5.0, f0 + 11.5, f0 + 18.0):
                    revolve((f, r, ARM_U), (1, 0, 0), [(0.0, 4.75), (0.9, 4.75), (0.9, 4.5), (0.0, 4.5)],
                            "foil_gold" if f == f0 + 11.5 else "hull_secondary", n=16, kind="raw", loop=True)
                    box((f - 0.4, min(r, sgn_zero(r) * 3.6), ARM_U - 0.6), (f + 0.4, max(r, sgn_zero(r) * 3.6), ARM_U + 0.6), "metal_dark", kind="raw")
                pipe([V(f0 + 2.0, r, ARM_U + 4.5), V(f0 + 2.0, r, ARM_U + 5.6), V(f0 + 2.0, sgn_zero(r) * 2.1, ARM_U + 5.6), V(f0 + 2.0, sgn_zero(r) * 2.1, ARM_U + 4.1)],
                     0.3, "metal_bare", n=6, kind="raw")
                cbox((f0, r - 4.6, ARM_U - 4.6), (f0 + 23.0, r + 4.6, ARM_U + 4.6), "exterior")
    if radiators:
        for f0 in (86.0, 110.0, 134.0):
            for sign in (-1.0, 1.0):
                base = ARM_U + sign * 3.5
                tip = ARM_U + sign * 40.0
                box((f0, -0.25, base), (f0 + 18.0, 0.25, tip), "radiator", kind="mass")
                for k in range(7):
                    u = lerp(base, tip, (k + 0.5) / 7)
                    box((f0 - 0.1, -0.33, u - 0.2), (f0 + 18.1, 0.33, u + 0.2), "metal_dark", kind="raw")
                for f in (f0 + 0.6, f0 + 9.0, f0 + 17.4):
                    pipe([V(f, 0.5, base), V(f, 0.5, tip - sign * 0.5)], 0.22, "metal_bare", n=5, kind="raw")
                box((f0 - 0.4, -0.5, tip - sign * 0.6), (f0 + 18.4, 0.5, tip + sign * 0.2), "hull_secondary", kind="raw")
                box((f0 + 1.0, -1.6, base - sign * 0.2), (f0 + 17.0, 1.6, base + sign * 1.4), "hull_secondary", kind="mass")
                cbox((f0, -0.4, min(base, tip)), (f0 + 18.0, 0.4, max(base, tip)), "exterior")


def sgn_zero(x):
    return -1.0 if x < 0.0 else 1.0


def blanket(length, span, rng):
    """A solar blanket: local F along the boom from 0 to length, local R outward from 0 to span,
    cells on the +U face."""
    box((0.0, 0.0, -0.14), (length, span, 0.0), "hull_secondary", kind="raw")
    cols, rows = 3, 8
    for i in range(cols):
        for j in range(rows):
            f0, f1 = lerp(0.35, length - 0.35, i / cols) + 0.12, lerp(0.35, length - 0.35, (i + 1) / cols) - 0.12
            r0, r1 = lerp(0.5, span - 0.35, j / rows) + 0.12, lerp(0.5, span - 0.35, (j + 1) / rows) - 0.12
            box((f0, r0, -0.02), (f1, r1, 0.06), "solar_cell", kind="raw")
    for f in (0.0, length):
        box((f - 0.18, -0.2, -0.3), (f + 0.18, span + 0.2, 0.12), "metal_bare", kind="raw")
    box((length / 2 - 0.3, -3.0, -0.75), (length / 2 + 0.3, span, -0.14), "metal_dark", kind="raw")
    for r in (span * 0.33, span * 0.66, span):
        box((-0.1, r - 0.15, -0.4), (length + 0.1, r + 0.15, -0.14), "metal_dark", kind="raw")


def build_solar(rng, start=165.0, end=222.0):
    """The array at the end of a side arm, in the arm's frame."""
    box((start - 1.0, -0.9, ARM_U - 0.9), (end, 0.9, ARM_U + 0.9), "metal_dark", kind="mass")
    cbox((start - 1.0, -0.9, ARM_U - 0.9), (end, 0.9, ARM_U + 0.9), "exterior")
    revolve((start - 0.5, 0, ARM_U), (1, 0, 0), [(0.0, 2.6), (2.0, 2.6), (2.8, 1.6), (2.8, 0.0)], "hull_secondary", n=12, kind="mass")
    revolve((end - 0.4, 0, ARM_U), (1, 0, 0), [(0.0, 1.5), (1.0, 1.5), (1.4, 0.0)], "hull_accent", n=10, kind="raw")
    tilt = math.radians(18.0)
    count = 3
    length = (end - start - 5.0) / count - 1.5
    for i in range(count):
        f0 = start + 4.0 + i * (length + 1.5)
        with placed((f0, 2.8, ARM_U + 0.9), forward=(1, 0, 0), up=(0, -math.sin(tilt), math.cos(tilt))):
            blanket(length, 50.0, rng)
        with placed((f0 + length, -2.8, ARM_U - 0.9), forward=(-1, 0, 0), up=(0, -math.sin(tilt), math.cos(tilt))):
            blanket(length, 50.0, rng)
    reach = 2.8 + 50.0 * math.cos(tilt)
    rise = 50.0 * math.sin(tilt)
    chexa([V(start + 4, 2.8, ARM_U + 0.5), V(end - 1, 2.8, ARM_U + 0.5), V(end - 1, 2.8, ARM_U + 1.3), V(start + 4, 2.8, ARM_U + 1.3),
           V(start + 4, reach, ARM_U + rise + 0.5), V(end - 1, reach, ARM_U + rise + 0.5), V(end - 1, reach, ARM_U + rise + 1.3), V(start + 4, reach, ARM_U + rise + 1.3)], "exterior")
    chexa([V(start + 4, -2.8, ARM_U - 1.3), V(end - 1, -2.8, ARM_U - 1.3), V(end - 1, -2.8, ARM_U - 0.5), V(start + 4, -2.8, ARM_U - 0.5),
           V(start + 4, -reach, ARM_U - rise - 1.3), V(end - 1, -reach, ARM_U - rise - 1.3), V(end - 1, -reach, ARM_U - rise - 0.5), V(start + 4, -reach, ARM_U - rise - 0.5)], "exterior")


def ring_points(azimuth, section_points):
    return [polar(azimuth, RING_R + x, ARM_U + du) for x, du in section_points]


def build_ring(rng):
    with section("ring"):
        section_points = arm_section(5.0, 3.5, 1.3)
        ribs = arm_section(5.0, 3.5, 1.3, grow=0.4)
        step = 4.0
        count = int(round((360.0 - 2 * RING_GAP) / step))
        loft_solid([ring_points(RING_GAP + i * step, section_points) for i in range(count + 1)], "armor_dark", kind="mass")
        coarse = [(-5.0, -3.5), (5.0, -3.5), (5.0, 3.5), (-5.0, 3.5)]
        for i in range(0, count, 2):
            cloft([ring_points(RING_GAP + i * step, coarse), ring_points(RING_GAP + (i + 2) * step, coarse)], "exterior")
        windows = hull_detail(0.55, 0.12, lit=0.6)
        fittings = hull_detail(0.0, 0.3)
        for i in range(count):
            a0, a1 = RING_GAP + i * step + 0.16, RING_GAP + (i + 1) * step - 0.16
            a, b = ring_points(a0, section_points), ring_points(a1, section_points)
            mid = polar((a0 + a1) / 2, 1.0)
            for k in range(8):
                j = (k + 1) % 8
                m = (Vector(section_points[k]) + Vector(section_points[j])) / 2
                out = mid * m[0] + Vector((0, 0, m[1]))
                detail = windows if k in (3, 7) else (fittings if k in (1, 5) else None)
                clad([a[k], b[k], b[j], a[j]], out, rng, max_size=6.5, min_size=2.4, height=0.10,
                     alt=(("hull_secondary", 0.14), ("hull_accent", 0.02)), detail=detail)
            if i % 2 == 0:
                az = RING_GAP + i * step
                loft_solid([ring_points(az - 0.14, ribs), ring_points(az + 0.14, ribs)], "hull_secondary", kind="raw")
        # Pipe runs and a handrail along the top of the ring, a cable tray along its inner shoulder.
        for x, du, radius, slot in ((-2.4, 3.95, 0.3, "metal_bare"), (2.4, 3.95, 0.3, "foil_gold"), (0.0, 4.6, 0.07, "metal_bare")):
            pipe([polar(RING_GAP + 2.5 + i * step, RING_R + x, ARM_U + du) for i in range(count)], radius, slot, n=6, kind="raw")
        for i in range(count):
            azimuth = RING_GAP + 2.5 + i * step
            for x in (-2.4, 2.4):
                p = polar(azimuth, RING_R + x, ARM_U + 3.5)
                box((p[0] - 0.25, p[1] - 0.25, p[2]), (p[0] + 0.25, p[1] + 0.25, p[2] + 0.5), "metal_dark", kind="raw")
            p = polar(azimuth, RING_R, ARM_U + 3.5)
            cyl(p, p + Vector((0, 0, 1.1)), 0.05, "metal_dark", n=4, kind="raw")
        # The two open ends: a painted end block each, red to port and green to starboard.
        for azimuth, lamp_slot, colour, sign in ((RING_GAP, "light_green", (0.1, 1.0, 0.25), 1.0), (360.0 - RING_GAP, "light_red", (1.0, 0.1, 0.05), -1.0)):
            cap = arm_section(5.0, 3.5, 1.3, grow=0.5)
            nose = arm_section(3.4, 2.2, 0.9)
            loft_solid([ring_points(azimuth + sign * 3.0, cap), ring_points(azimuth - sign * 0.6, cap), ring_points(azimuth - sign * 1.8, nose)], "hull_accent", kind="mass")
            loft_solid([ring_points(azimuth + sign * 3.0, arm_section(5.0, 3.5, 1.3, grow=0.62)), ring_points(azimuth + sign * 2.0, arm_section(5.0, 3.5, 1.3, grow=0.62))],
                       "decal_dark", kind="raw")
            tip = polar(azimuth - sign * 2.0, RING_R, ARM_U)
            with placed(tip, forward=polar(azimuth - sign * 90.0, 1.0)):
                box((-0.3, -2.4, -1.2), (0.5, 2.4, 1.2), "metal_dark", kind="raw")
                box((0.4, -2.0, -0.8), (0.8, 2.0, 0.8), lamp_slot, kind="raw")
                for r in (-3.2, 3.2):
                    cyl((0, r, 0), (9.0, r, 0), 0.14, "metal_dark", n=4, kind="raw", radius1=0.05)
            LIGHTS.append({"kind": "nav_green_starboard" if sign > 0 else "nav_red_port", "point": [round(v, 2) for v in tip],
                           "colour": list(colour), "lumens_suggested": 90000, "radius_m": 160.0})
        # Cargo pods docked along the outside of the ring, tanks and dishes on top.
        index = 0
        for a_start, pods in ((58.0, 3), (104.0, 4), (150.0, 2), (196.0, 3), (242.0, 5), (288.0, 2)):
            for k in range(pods):
                azimuth = a_start + k * 3.1
                for level in (-1, 0):
                    if rng.random() < 0.85:
                        with placed(polar(azimuth, RING_R + 5.5 + 3.2, ARM_U + 0.3 + level * 5.6), forward=polar(azimuth + 90.0, 1.0)):
                            with placed((-3.9, 0, 0)):
                                container(7.8, 5.6, 5.2, CARGO_SLOTS[index % 8])
                        index += 1
                with placed(polar(azimuth, RING_R + 5.0, ARM_U), forward=polar(azimuth, 1.0)):
                    box((0.0, -0.4, -5.6), (0.7, 0.4, 5.6), "metal_dark", kind="raw")
            with placed(polar(a_start + (pods - 1) * 1.55, RING_R + 8.7, ARM_U), forward=polar(a_start + (pods - 1) * 1.55, 1.0)):
                half = pods * 4.4
                cbox((-3.3, -half, -5.4), (3.3, half, 5.6), "exterior")
        for azimuth, radius in ((75.0, 3.2), (128.0, 2.4), (212.0, 3.6), (270.0, 2.2), (305.0, 3.0)):
            away = polar(azimuth, 1.0)
            with placed(polar(azimuth, RING_R, ARM_U + 3.5 + radius * 0.6 + 0.8), forward=Vector((-away[1], away[0], 0.0)), up=Vector((0, 0, 0.92)) + away * 0.38):
                dish(radius)
        for azimuth in (88.0, 92.0, 176.0, 184.0, 268.0, 272.0):
            p = polar(azimuth, RING_R, ARM_U + 3.5)
            ball(p + Vector((0, 0, 2.3)), 2.6, "hull_primary", n=12, kind="raw")
            revolve(p, (0, 0, 1), [(0.0, 2.9), (0.8, 2.9), (0.8, 1.5), (0.0, 1.5)], "hull_secondary", n=12, kind="raw", loop=True)
            revolve(p + Vector((0, 0, 2.1)), (0, 0, 1), [(0.0, 2.66), (0.5, 2.66), (0.5, 2.4), (0.0, 2.4)], "foil_gold", n=12, kind="raw", loop=True)


def build_yard(rng):
    """The shipyard: a gantry cage out beyond the ring astern, with a hull on the slip inside it.
    Built in a frame whose local F runs astern from the station's axis."""
    with section("yard"):
        f0, f1, half, tall = 166.0, 238.0, 20.0, 15.0
        for r in (-half, half):
            for du in (-tall, tall):
                box((f0, r - 0.8, ARM_U + du - 0.8), (f1, r + 0.8, ARM_U + du + 0.8), "hull_secondary", kind="mass")
                cbox((f0, r - 0.8, ARM_U + du - 0.8), (f1, r + 0.8, ARM_U + du + 0.8), "exterior")
        frames = [f0 + 1.0 + k * (f1 - f0 - 2.0) / 5 for k in range(6)]
        for k, f in enumerate(frames):
            outer = [V(f, -half - 0.6, ARM_U - tall - 0.6), V(f, half + 0.6, ARM_U - tall - 0.6), V(f, half + 0.6, ARM_U + tall + 0.6), V(f, -half - 0.6, ARM_U + tall + 0.6)]
            inner = [V(f, -half + 0.9, ARM_U - tall + 0.9), V(f, half - 0.9, ARM_U - tall + 0.9), V(f, half - 0.9, ARM_U + tall - 0.9), V(f, -half + 0.9, ARM_U + tall - 0.9)]
            ring_frame(outer, inner, (0.9, 0, 0), "hull_primary" if k % 2 else "hull_accent", kind="mass")
            for r in (-half + 1.2, half - 1.2):
                for du in (-9.0, 0.0, 9.0):
                    box((f + 0.9, r - 0.5, ARM_U + du - 0.8), (f + 1.2, r + 0.5, ARM_U + du + 0.8), "light_white", kind="raw")
            if k < 5:
                g = frames[k + 1]
                for r in (-half, half):
                    a, b = (ARM_U - tall, ARM_U + tall) if k % 2 == 0 else (ARM_U + tall, ARM_U - tall)
                    bar(V(f + 0.5, r, a), V(g + 0.5, r, b), 0.5, 0.5, "metal_dark", kind="raw")
                a, b = (-half, half) if k % 2 == 0 else (half, -half)
                bar(V(f + 0.5, a, ARM_U + tall), V(g + 0.5, b, ARM_U + tall), 0.5, 0.5, "metal_dark", kind="raw")
        # Collar joining the gantry to the ring, with the yard office.
        box((158.0, -7.0, ARM_U - 5.0), (f0 + 1.0, 7.0, ARM_U + 5.0), "hull_secondary", kind="mass")
        clad([V(159.0, -7.0, ARM_U + 5.0), V(f0, -7.0, ARM_U + 5.0), V(f0, 7.0, ARM_U + 5.0), V(159.0, 7.0, ARM_U + 5.0)], (0, 0, 1), rng, max_size=5, height=0.1)
        for r, out in ((-7.0, -1.0), (7.0, 1.0)):
            clad([V(165.2, r, ARM_U - 5.0), V(f0 + 1, r, ARM_U - 5.0), V(f0 + 1, r, ARM_U + 5.0), V(165.2, r, ARM_U + 5.0)], (0, out, 0), rng, grid=(1, 2), height=0.1,
                 detail=hull_detail(0.9, 0.0))
        cbox((158.0, -7.0, ARM_U - 5.0), (f0 + 1.0, 7.0, ARM_U + 5.0), "exterior")
        # A travelling crane on the top rails.
        box((196.0, -half - 1.2, ARM_U + tall + 0.8), (201.0, half + 1.2, ARM_U + tall + 2.4), "hazard", kind="mass")
        box((197.5, 3.0, ARM_U + tall - 5.0), (199.5, 5.0, ARM_U + tall + 0.8), "metal_dark", kind="raw")
        cyl((198.5, 4.0, ARM_U + tall - 5.0), (198.5, 4.0, ARM_U + 7.5), 0.12, "metal_dark", n=4, kind="raw")
        # The hull on the slip: keel, ribs, part of the plating, engine bells.
        h0, h1 = 176.0, 230.0

        def hull_ring(f, scale=1.0):
            t = (f - h0) / (h1 - h0)
            w = lerp(3.0, 9.0, min(1.0, t * 2.2)) * scale
            hgt = lerp(2.2, 6.0, min(1.0, t * 2.0)) * scale
            c = min(w, hgt) * 0.45
            return [V(f, r, ARM_U - 1.0 + du) for r, du in [(-w, -hgt + c), (-w + c, -hgt), (w - c, -hgt), (w, -hgt + c), (w, hgt - c), (w - c, hgt), (-w + c, hgt), (-w, hgt - c)]]

        box((h0, -0.7, ARM_U - 8.2), (h1, 0.7, ARM_U - 6.8), "metal_dark", kind="mass")
        stations = [h0 + k * (h1 - h0) / 12 for k in range(13)]
        for f in stations:
            ring_frame(hull_ring(f), hull_ring(f, 0.9), (0.5, 0, 0), "metal_bare", kind="raw")
        for index in (1, 2, 4, 5, 6):
            cyl(hull_ring(h0)[index], hull_ring(h0 + 12.0)[index], 0.2, "metal_bare", n=4, kind="raw")
        for index in range(8):
            pts0, pts1 = hull_ring(h0 + 12.0), hull_ring(h1)
            cyl(pts0[index], pts1[index], 0.22, "metal_bare", n=4, kind="raw")
        for k in range(5, 12):
            a, b = hull_ring(stations[k] + 0.3, 1.02), hull_ring(stations[k + 1] + 0.2, 1.02)
            for i in range(8):
                j = (i + 1) % 8
                if rng.random() < (0.9 if k > 7 else 0.5) and i not in (1,):
                    mid = (a[i] + a[j]) / 2 - V(a[i][0], 0, ARM_U - 1.0)
                    clad([a[i], b[i], b[j], a[j]], mid, rng, grid=(1, 1), height=0.12, slot="hull_primary", alt=(("hull_secondary", 0.3), ("hull_accent", 0.1)))
        for r in (-4.5, 4.5):
            revolve((h1 - 1.0, r, ARM_U - 1.0), (1, 0, 0), [(0.0, 2.2), (3.0, 2.4), (6.0, 3.6), (6.0, 3.3), (1.0, 1.6), (0.0, 1.6)], "metal_dark", n=14, kind="raw", loop=True)
        cbox((h0, -9.0, ARM_U - 8.0), (h1 + 5.0, 9.0, ARM_U + 6.0), "exterior")
        for f in (184.0, 206.0, 226.0):
            for r in (-half, half):
                bar(V(f, r, ARM_U - tall), V(f, sgn_zero(r) * 6.0, ARM_U - 7.4), 0.4, 0.4, "hazard", kind="raw")


def build_exterior(rng):
    build_core(rng)
    with section("arms"):
        with mirrored(True):
            with placed((0, 0, 0), forward=(0, 1, 0)):
                build_arm(random.Random(11), cargo=True)
        with placed((0, 0, 0), forward=(-1, 0, 0)):
            build_arm(random.Random(12), cargo=False, tanks=True, radiators=True)
    with section("solar"):
        with mirrored(True):
            with placed((0, 0, 0), forward=(0, 1, 0)):
                build_solar(rng)
    build_ring(rng)
    with placed((0, 0, 0), forward=(-1, 0, 0)):
        build_yard(rng)
