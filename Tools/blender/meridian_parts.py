"""Meridian's street furniture and props: lamp standards, flood masts, benches, planters and trees,
bollards, sign pylons, banners, kiosks, ground cars and the port's service vehicles. Things a
person walks beside are bevelled ("trim", "hard"); the rest is "raw"."""

import math

from mathutils import Vector

import meridian_kit as kit
from meridian_kit import (TOP, ball, bar, box, cbox, chexa, cyl, hexa, hose, lerp, note_light, pipe, placed, prism, revolve, text)

Z = Vector((0.0, 0.0, 1.0))


def yaw_frame(origin, yaw_deg=0.0):
    a = math.radians(yaw_deg)
    return placed(origin, forward=(math.cos(a), math.sin(a), 0.0))


def lamp_standard(p, arm=(1.0, 0.0), height=7.0, reach=1.6, kind_name="street_lamp", lumens=14000, radius=20.0, record=True, double=False, collide=True):
    """A lamp standard: a tapering white pole, a blade arm with the lamp under it, a ring of cyan at head height."""
    f, r, u = p
    a = Vector((arm[0], arm[1], 0.0)).normalized()
    cyl((f, r, u), (f, r, u + 0.5), 0.16, "facade_dark", n=8, kind="round")
    cyl((f, r, u + 0.5), (f, r, u + height), 0.10, "facade_white", n=8, kind="raw", radius1=0.06)
    cyl((f, r, u + 2.3), (f, r, u + 2.42), 0.115, "strip_cyan", n=8, kind="raw")
    top = Vector((f, r, u + height))
    heads = []
    for way in ((1, -1) if double else (1,)):
        tip = top + a * way * reach + Z * 0.25
        side = Vector((-a[1], a[0], 0.0))
        hexa([top - side * 0.09 - Z * 0.25, top + side * 0.09 - Z * 0.25, top + side * 0.09 + Z * 0.05, top - side * 0.09 + Z * 0.05,
              tip - side * 0.16 - Z * 0.02, tip + side * 0.16 - Z * 0.02, tip + side * 0.16 + Z * 0.07, tip - side * 0.16 + Z * 0.07], "facade_white", kind="raw")
        mid = top.lerp(tip, 0.72)
        hexa([mid - a * way * 0.45 - side * 0.11 - Z * 0.07, mid - a * way * 0.45 + side * 0.11 - Z * 0.07, mid - a * way * 0.45 + side * 0.11 - Z * 0.03, mid - a * way * 0.45 - side * 0.11 - Z * 0.03,
              mid + a * way * 0.42 - side * 0.13 - Z * 0.03, mid + a * way * 0.42 + side * 0.13 - Z * 0.03, mid + a * way * 0.42 + side * 0.13 + Z * 0.01, mid + a * way * 0.42 - side * 0.13 + Z * 0.01],
             "light_white", kind="raw")
        heads.append(mid)
    if collide:
        kit.cpost(f, r, u, u + height, radius=0.16)
    if record:
        q = heads[0] if not double else top
        note_light(kind_name, (q[0], q[1], q[2] - 0.3), colour=(1.0, 0.94, 0.84), lumens=lumens, radius=radius)
    return heads[0]


def flood_mast(p, aim, height=16.0, heads=3, kind_name="pad_flood", lumens=90000, radius=48.0, record=True):
    """A pad flood mast: a slim white blade with a bar of lamps turned toward `aim` (f, r) and a red light on top."""
    f, r, u = p
    to = Vector((aim[0] - f, aim[1] - r, 0.0))
    reach = to.length
    to.normalize()
    side = Vector((-to[1], to[0], 0.0))
    box((f - 0.45, r - 0.45, u), (f + 0.45, r + 0.45, u + 0.5), "concrete_light", kind="hard")
    base, top = Vector((f, r, u + 0.5)), Vector((f, r, u + height))
    hexa([base - to * 0.3 - side * 0.14, base + to * 0.3 - side * 0.14, base + to * 0.3 + side * 0.14, base - to * 0.3 + side * 0.14,
          top - to * 0.14 - side * 0.09, top + to * 0.14 - side * 0.09, top + to * 0.14 + side * 0.09, top - to * 0.14 + side * 0.09], "facade_white", kind="raw")
    box((f - 0.16, r - 0.16, u + 1.6), (f + 0.16, r + 0.16, u + 1.75), "strip_cyan", kind="raw")
    bar(top - side * (0.5 * heads), top + side * (0.5 * heads), 0.16, 0.16, "facade_dark", kind="raw")
    down = (to * reach - Z * height).normalized()
    for i in range(heads):
        centre = top + side * ((i - (heads - 1) / 2) * 0.9) + to * 0.2
        with placed(centre, forward=down, up=Z):
            box((-0.18, -0.36, -0.26), (0.1, 0.36, 0.26), "facade_dark", kind="raw")
            box((0.1, -0.31, -0.21), (0.12, 0.31, 0.21), "light_white", kind="raw")
    ball(top + Z * 0.3, 0.14, "light_red", n=6, kind="raw")
    kit.cpost(f, r, u, u + height, radius=0.4)
    if record:
        note_light(kind_name, top + to * 0.8 - Z * 0.5, colour=(1.0, 0.97, 0.9), lumens=lumens, radius=radius)


def bollard(p, lit=True):
    f, r, u = p
    cyl((f, r, u), (f, r, u + 0.82), 0.1, "facade_dark", n=8, kind="raw")
    cyl((f, r, u + 0.82), (f, r, u + 0.9), 0.105, "strip_cyan" if lit else "metal_bare", n=8, kind="raw")
    cyl((f, r, u + 0.9), (f, r, u + 0.94), 0.1, "metal_bare", n=8, kind="raw")


def bench(p, yaw_deg=0.0, length=2.4, back=False, collide=True, slot="paving_light"):
    """A plinth bench: a stone block with a timber seat, a strip of light under its edge."""
    with yaw_frame(p, yaw_deg):
        h = length / 2
        box((-h + 0.12, -0.24, 0.0), (h - 0.12, 0.24, 0.36), slot, kind="trim")
        box((-h, -0.3, 0.36), (h, 0.3, 0.46), "wood", kind="trim")
        for k in range(1, 4):
            box((-h + 0.02, -0.3 + k * 0.15 - 0.006, 0.455), (h - 0.02, -0.3 + k * 0.15 + 0.006, 0.462), "wood_dark", kind="raw")
        box((-h + 0.14, -0.26, 0.05), (h - 0.14, -0.24, 0.09), "strip_cyan", kind="raw")
        if back:
            box((-h, 0.24, 0.46), (h, 0.3, 0.9), "wood", kind="trim")
            for x in (-h + 0.2, h - 0.2):
                box((x - 0.03, 0.2, 0.0), (x + 0.03, 0.26, 0.5), "metal_dark", kind="raw")
        if collide:
            cbox((-h, -0.3, 0.0), (h, 0.3, 0.46 if not back else 0.9), tag="furniture")


def tree(p, rng, kind="ball", height=5.0, spread=1.0):
    """A stylised tree: `ball` is a clipped round crown, `column` a tall clipped cone, `cloud` a few rounds together."""
    p = Vector(p)
    if kind == "column":
        cyl(p, p + Z * 0.8, 0.09, "wood_dark", n=5, kind="raw")
        revolve(p + Z * 0.7, Z, [(0.0, 0.0), (0.35, 0.6 * spread), (height * 0.2, 0.9 * spread), (height * 0.5, 0.8 * spread), (height * 0.75, 0.45 * spread), (height - 0.7, 0.0)],
                rng.choice(("plant_dark", "plant_dark", "plant_green")), n=10, kind="smooth")
        return
    trunk = height * 0.48
    cyl(p, p + Z * trunk, 0.11, "wood_dark", n=6, kind="raw", radius1=0.07)
    if kind == "ball":
        ball(p + Z * (trunk + height * 0.26), height * 0.3 * spread, rng.choice(("plant_green", "plant_green", "plant_dark")), n=14, kind="smooth", squash=0.9)
    else:
        for k in range(4):
            a = rng.uniform(0, 2 * math.pi)
            d = Vector((math.cos(a), math.sin(a), 0.0)) * rng.uniform(0.3, 0.8) * spread
            ball(p + Z * (trunk + height * rng.uniform(0.12, 0.36)) + d, height * rng.uniform(0.2, 0.28) * spread, rng.choice(("plant_green", "plant_green", "plant_dark")), n=12, kind="smooth", squash=0.8)


def bush(p, size, rng, slot=None):
    ball((p[0], p[1], p[2] + size * 0.45), size * 0.55, slot or rng.choice(("plant_green", "plant_dark")), n=10, kind="smooth", squash=0.8)


def planter(f0, f1, r0, r1, rng, height=0.5, planting="hedge", top=TOP, collide=True, slot="paving_light", seat=False, tree_kind="ball", tree_height=5.0):
    """A raised planter. planting: hedge, bushes, bloom, trees, lawn."""
    box((f0, r0, top), (f1, r1, top + height), slot, kind="trim")
    box((f0 + 0.12, r0 + 0.12, top + height - 0.05), (f1 - 0.12, r1 - 0.12, top + height + 0.02), "soil", kind="raw")
    box((f0 + 0.02, r0 - 0.012, top + 0.04), (f1 - 0.02, r1 + 0.012, top + 0.08), "strip_cyan", kind="raw")
    if seat:
        box((f0 - 0.28, r0 - 0.28, top + 0.36), (f1 + 0.28, r1 + 0.28, top + 0.45), "wood", kind="trim")
    u = top + height
    long_f = (f1 - f0) >= (r1 - r0)
    length = max(f1 - f0, r1 - r0)
    if planting in ("hedge", "trees"):
        box((f0 + 0.25, r0 + 0.25, u), (f1 - 0.25, r1 - 0.25, u + (0.55 if planting == "hedge" else 0.25)), "plant_dark" if planting == "hedge" else "plant_green", kind="raw")
    if planting == "lawn":
        box((f0 + 0.14, r0 + 0.14, u), (f1 - 0.14, r1 - 0.14, u + 0.06), "plant_green", kind="raw")
    if planting == "bloom":
        box((f0 + 0.2, r0 + 0.2, u), (f1 - 0.2, r1 - 0.2, u + 0.22), "plant_green", kind="raw")
        count = max(2, int(length / 0.7))
        for i in range(count):
            t = (i + 0.5) / count
            q = (lerp(f0 + 0.4, f1 - 0.4, t), (r0 + r1) / 2 + rng.uniform(-0.2, 0.2), u + 0.1) if long_f else ((f0 + f1) / 2 + rng.uniform(-0.2, 0.2), lerp(r0 + 0.4, r1 - 0.4, t), u + 0.1)
            ball((q[0], q[1], q[2] + 0.18), 0.3, "bloom" if i % 3 else "plant_dark", n=6, kind="smooth", squash=0.7)
    if planting == "bushes":
        count = max(1, int(length / 1.1))
        for i in range(count):
            t = (i + 0.5) / count
            q = (lerp(f0 + 0.5, f1 - 0.5, t), (r0 + r1) / 2, u) if long_f else ((f0 + f1) / 2, lerp(r0 + 0.5, r1 - 0.5, t), u)
            bush(q, rng.uniform(0.8, 1.2), rng)
    if planting == "trees":
        count = max(1, int(length / 5.0))
        for i in range(count):
            t = (i + 0.5) / count
            q = (lerp(f0, f1, t), (r0 + r1) / 2, u) if long_f else ((f0 + f1) / 2, lerp(r0, r1, t), u)
            tree(q, rng, kind=tree_kind, height=tree_height * rng.uniform(0.9, 1.1))
    if collide:
        g = 0.28 if seat else 0.0
        cbox((f0 - g, r0 - g, top), (f1 + g, r1 + g, top + height + (0.5 if planting in ("hedge",) else 0.0)), tag="planter")


def tree_pit(p, rng, kind="ball", height=5.5, size=1.6, grate=True):
    """A tree standing in a square grating set flush in the paving."""
    f, r, u = p
    h = size / 2
    box((f - h, r - h, u - 0.02), (f + h, r + h, u + 0.006), "floor_grate", kind="raw")
    box((f - h * 0.35, r - h * 0.35, u - 0.02), (f + h * 0.35, r + h * 0.35, u + 0.012), "soil", kind="raw")
    tree((f, r, u), rng, kind=kind, height=height)
    kit.cpost(f, r, u, u + height * 0.6, radius=0.2)


def sign_pylon(p, yaw_deg, lines, height=4.2, width=1.3, screen=True, slot="strip_cyan"):
    """A wayfinding pylon: a dark slab with lettering on both faces, a screen, a brass cap. It faces +R of its frame."""
    with yaw_frame(p, yaw_deg):
        h = width / 2
        box((-h, -0.11, 0.0), (h, 0.11, height), "facade_dark", kind="trim")
        box((-h - 0.02, -0.13, height), (h + 0.02, 0.13, height + 0.07), "brass", kind="trim")
        box((-h - 0.01, -0.12, 0.0), (h + 0.01, 0.12, 0.12), "metal_bare", kind="raw")
        for way in (1, -1):
            u = height - 0.42
            for line in lines:
                pixel = min(0.045, (width - 0.2) / kit.text_width(line, 1.0))
                text(line, (0.0, way * 0.11, u), (way, 0, 0), (0, 0, 1), pixel, slot, depth=0.012, sink=0.01)
                u -= pixel * 7 + 0.12
            if screen:
                box((-h + 0.14, way * 0.11, 1.15), (h - 0.14, way * 0.118, 1.95), "screen", kind="raw")
        cbox((-h, -0.11, 0.0), (h, 0.11, height), tag="furniture")


def banner(p, yaw_deg, height=8.0, slot="fabric_teal"):
    """A banner on a slim mast, the Combine's ring on it."""
    with yaw_frame(p, yaw_deg):
        cyl((0, 0, 0), (0, 0, height), 0.06, "facade_white", n=6, kind="raw")
        for u in (height - 0.15, height - 4.0):
            bar((0, 0, u), (0, 1.25, u), 0.03, 0.03, "metal_bare", kind="raw")
        box((-0.012, 0.1, height - 3.95), (0.012, 1.2, height - 0.2), slot, kind="raw")
        for way in (-1, 1):
            revolve((way * 0.014, 0.65, height - 1.2), (way, 0, 0), [(0.0, 0.36), (0.004, 0.36), (0.004, 0.27), (0.0, 0.27)], "facade_white", n=14, kind="raw", loop=True)
            box((way * 0.014 - 0.002, 0.63, height - 1.7), (way * 0.014 + 0.002, 0.67, height - 0.7), "facade_white", kind="raw")
        kit.cpost(0.0, 0.0, 0.0, height, radius=0.12)


def kiosk(p, yaw_deg):
    """An information terminal: a leaning slab with a screen. Faces +R of its frame."""
    with yaw_frame(p, yaw_deg):
        hexa([(-0.4, -0.16, 0.0), (0.4, -0.16, 0.0), (0.4, 0.16, 0.0), (-0.4, 0.16, 0.0),
              (-0.4, -0.22, 1.45), (0.4, -0.22, 1.45), (0.4, -0.06, 1.5), (-0.4, -0.06, 1.5)], "facade_white", kind="trim")
        hexa([(-0.33, 0.14, 0.75), (0.33, 0.14, 0.75), (0.33, 0.155, 0.75), (-0.33, 0.155, 0.75),
              (-0.33, -0.065, 1.42), (0.33, -0.065, 1.42), (0.33, -0.05, 1.42), (-0.33, -0.05, 1.42)], "screen", kind="raw")
        box((-0.4, -0.18, 0.0), (0.4, 0.18, 0.06), "metal_dark", kind="raw")
        cbox((-0.4, -0.2, 0.0), (0.4, 0.16, 1.5), tag="furniture")


def bin_(p):
    f, r, u = p
    cyl((f, r, u), (f, r, u + 0.85), 0.24, "facade_dark", n=10, kind="round")
    cyl((f, r, u + 0.85), (f, r, u + 0.9), 0.25, "metal_bare", n=10, kind="raw")


def wheel(centre, axis, radius=0.32, width=0.22):
    c, a = Vector(centre), Vector(axis).normalized()
    revolve(c - a * width / 2, a, [(0.0, radius * 0.86), (width * 0.12, radius), (width * 0.88, radius), (width, radius * 0.86)], "rubber", n=10, kind="raw")
    revolve(c - a * (width / 2 + 0.01), a, [(0.0, radius * 0.55), (width + 0.02, radius * 0.55)], "metal_bare", n=8, kind="raw")


def car(p, yaw_deg, slot="facade_white", collide=True):
    """A ground car: a low wedge with a dark canopy, lamps front and back."""
    with yaw_frame(p, yaw_deg):
        w = 0.92
        profile = [(-2.25, 0.3), (2.2, 0.3), (2.3, 0.62), (1.75, 0.86), (0.75, 0.94), (-1.9, 0.98), (-2.3, 0.8)]
        prism([(x, -w, z) for x, z in profile], (0, 2 * w, 0), slot, kind="hard")
        canopy = [(1.1, 0.9), (0.35, 1.42), (-1.3, 1.44), (-1.95, 0.95)]
        prism([(x, -w + 0.12, z) for x, z in canopy], (0, 2 * w - 0.24, 0), "glass_tower", kind="hard")
        box((-1.25, -w + 0.1, 1.44), (0.3, w - 0.1, 1.47), slot, kind="raw")
        for x in (1.45, -1.5):
            for side in (-1, 1):
                wheel((x, side * (w - 0.08), 0.33), (0, 1, 0))
        box((2.26, -w + 0.08, 0.58), (2.32, -w + 0.5, 0.66), "light_white", kind="raw")
        box((2.26, w - 0.5, 0.58), (2.32, w - 0.08, 0.66), "light_white", kind="raw")
        box((-2.32, -w + 0.06, 0.74), (-2.27, w - 0.06, 0.8), "light_red", kind="raw")
        for side in (-1, 1):
            box((-1.6, side * (w + 0.004) - 0.004, 0.52), (1.7, side * (w + 0.004) + 0.004, 0.56), "strip_cyan", kind="raw")
        if collide:
            cbox((-2.3, -w, 0.0), (2.3, w, 1.45), tag="vehicle")


def tug(p, yaw_deg, carts=2, rng=None):
    """A port tug with baggage carts behind it."""
    with yaw_frame(p, yaw_deg):
        box((-1.1, -0.7, 0.28), (1.2, 0.7, 0.8), "tarmac_yellow", kind="hard")
        box((-1.0, -0.6, 0.8), (-0.1, 0.6, 1.5), "facade_dark", kind="hard")
        box((-0.95, -0.55, 1.0), (-0.12, 0.55, 1.42), "glass_tower", kind="raw")
        box((1.18, -0.5, 0.5), (1.22, 0.5, 0.62), "light_white", kind="raw")
        for x in (0.75, -0.7):
            for side in (-1, 1):
                wheel((x, side * 0.66, 0.3), (0, 1, 0), radius=0.3)
        cbox((-1.1, -0.7, 0.0), (1.2, 0.7, 1.5), tag="vehicle")
        x = -1.5
        for i in range(carts):
            bar((x + 0.4, 0, 0.4), (x, 0, 0.4), 0.06, 0.06, "metal_dark", kind="raw")
            box((x - 2.2, -0.75, 0.42), (x, 0.75, 0.52), "metal_bare", kind="hard")
            for cx in (x - 0.35, x - 1.85):
                for side in (-1, 1):
                    wheel((cx, side * 0.7, 0.2), (0, 1, 0), radius=0.2, width=0.14)
            for k in range(2):
                slot = (rng.choice(("facade_white", "fabric_teal", "facade_grey", "cargo_teal")) if rng else "facade_white")
                box((x - 2.1 + k * 1.05, -0.62, 0.52), (x - 1.15 + k * 1.05, 0.62, 1.25 + 0.2 * k), slot, kind="hard")
                box((x - 2.1 + k * 1.05 + 0.1, -0.63, 0.8), (x - 1.15 + k * 1.05 - 0.1, 0.63, 0.86), "strip_cyan" if k else "brass", kind="raw")
            cbox((x - 2.2, -0.75, 0.0), (x, 0.75, 1.45), tag="vehicle")
            x -= 2.6


def bowser(p, yaw_deg):
    """A fuel bowser: a white tank on six wheels with a cab and a hose reel."""
    with yaw_frame(p, yaw_deg):
        box((-3.0, -1.1, 0.5), (3.2, 1.1, 0.75), "facade_dark", kind="hard")
        revolve((-2.9, 0, 1.75), (1, 0, 0), [(0.0, 0.0), (0.25, 0.75), (0.6, 1.0), (3.7, 1.0), (4.05, 0.75), (4.3, 0.0)], "facade_white", n=14, kind="raw")
        revolve((-1.2, 0, 1.75), (1, 0, 0), [(0.0, 1.03), (0.4, 1.03)], "hazard", n=14, kind="raw")
        box((1.75, -1.05, 0.75), (3.2, 1.05, 2.3), "facade_white", kind="hard")
        box((2.5, -1.07, 1.45), (3.22, 1.07, 2.15), "glass_tower", kind="raw")
        box((3.2, -0.9, 0.9), (3.24, 0.9, 1.05), "light_white", kind="raw")
        for x in (2.4, -1.0, -2.2):
            for side in (-1, 1):
                wheel((x, side * 1.0, 0.45), (0, 1, 0), radius=0.45, width=0.3)
        revolve((-3.25, -0.4, 1.2), (0, 1, 0), [(0.0, 0.5), (0.1, 0.5), (0.1, 0.25), (0.7, 0.25), (0.7, 0.5), (0.8, 0.5)], "metal_dark", n=10, kind="raw")
        cbox((-3.3, -1.1, 0.0), (3.2, 1.1, 2.75), tag="vehicle")


def container(p, yaw_deg, slot="facade_white", length=6.0, stripe="strip_cyan", collide=True, u0=0.0):
    """A cargo container of the Combine's kind: smooth, ribbed at the ends, a band of colour."""
    with yaw_frame((p[0], p[1], p[2] + u0), yaw_deg):
        h = length / 2
        box((-h, -1.2, 0.0), (h, 1.2, 2.6), slot, kind="hard")
        for x in (-h, h):
            box((x - 0.08, -1.25, 0.0), (x + 0.08, 1.25, 2.65), "facade_dark", kind="raw")
        for side in (-1, 1):
            box((-h + 0.3, side * 1.205 - 0.004, 1.9), (h - 0.3, side * 1.205 + 0.004, 2.2), "fabric_teal" if stripe == "strip_cyan" else stripe, kind="raw")
            for k in range(1, int(length)):
                box((-h + k * length / int(length) - 0.03, side * 1.2 - 0.02, 0.15), (-h + k * length / int(length) + 0.03, side * 1.2 + 0.02, 1.8), "facade_grey", kind="raw")
        if collide:
            cbox((-h, -1.2, 0.0), (h, 1.2, 2.6), tag="cargo")


def cone(p):
    f, r, u = p
    box((f - 0.18, r - 0.18, u), (f + 0.18, r + 0.18, u + 0.03), "hazard", kind="raw")
    revolve((f, r, u + 0.03), Z, [(0.0, 0.13), (0.5, 0.03)], ["hazard"], n=8, kind="raw")


def screen_board(centre, facing, width, height, rng, rows=6, slot="screen", frame="facade_dark", depth=0.12):
    """A display board on a wall or hung: a dark frame, a glowing field with rows of text-like bars."""
    with kit.on_wall(centre, facing):
        h = width / 2
        box((-h, -depth, 0.0), (h, 0.0, height), frame, kind="trim")
        box((-h + 0.08, 0.0, 0.08), (h - 0.08, 0.012, height - 0.08), "decal_dark", kind="raw")
        for i in range(rows):
            u = height - 0.2 - (i + 0.5) * (height - 0.3) / rows
            x = -h + 0.18
            while x < h - 0.4:
                w = rng.uniform(0.12, 0.5) * min(1.0, width / 2.5)
                if x + w > h - 0.18:
                    break
                box((x, 0.012, u - 0.035), (x + w, 0.02, u + 0.035), slot if rng.random() < 0.8 else "sign_glow", kind="raw")
                x += w + rng.uniform(0.06, 0.3)
