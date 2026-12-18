"""Things that stand about on Highport's deck and in its hall: railings, crates, drums, benches,
planters, lamps, carts. Each is built in the current local frame and records its own collider."""

from station_kit import *
from station_plan import *


def railing(p0, p1, height=RAIL_H, glass=False, post_gap=1.8, collide=True, slot="metal_bare", kick=True, ends=(True, True)):
    """A railing along the floor from p0 to p1 (both at floor level)."""
    p0, p1 = Vector(p0), Vector(p1)
    length = (p1 - p0).length
    if length < 0.05:
        return
    with placed(p0, forward=p1 - p0):
        count = max(1, int(round(length / post_gap)))
        for i in range(count + 1):
            if (i == 0 and not ends[0]) or (i == count and not ends[1]):
                continue
            f = length * i / count
            box((f - 0.03, -0.03, 0.0), (f + 0.03, 0.03, height - 0.03), "metal_dark", kind="trim")
            box((f - 0.07, -0.07, 0.0), (f + 0.07, 0.07, 0.025), "metal_dark", kind="raw")
        box((-0.03, -0.045, height - 0.05), (length + 0.03, 0.045, height), slot, kind="trim")
        if glass:
            for i in range(count):
                f0, f1 = length * i / count + 0.028, length * (i + 1) / count - 0.028
                box((f0, -0.008, 0.12), (f1, 0.008, height - 0.05), "glass", kind="raw")
            box((0.0, -0.02, 0.07), (length, 0.02, 0.12), "metal_dark", kind="raw")
        else:
            box((0.0, -0.018, height * 0.52), (length, 0.018, height * 0.52 + 0.04), slot, kind="raw")
            if kick:
                box((0.0, -0.012, 0.02), (length, 0.012, 0.14), "metal_dark", kind="raw")
        if collide:
            cbox((0.0, -0.05, -0.02), (length, 0.05, height), "railing")


def crate(lo, hi, slot="hull_secondary", collide=True, label=True):
    """A cargo crate between two corners: body, corner posts, two bands, a label."""
    a = [min(lo[i], hi[i]) for i in range(3)]
    b = [max(lo[i], hi[i]) for i in range(3)]
    size = [b[i] - a[i] for i in range(3)]
    w = min(0.09, min(size) * 0.14)
    e = w * 0.4
    box(a, b, slot, kind="hard")
    for f in (a[0] - e, b[0] - w + e):
        for r in (a[1] - e, b[1] - w + e):
            box((f, r, a[2]), (f + w, r + w, b[2] + e), "metal_dark", kind="trim")
    for u in (a[2] + size[2] * 0.12, b[2] - size[2] * 0.12 - w):
        box((a[0] - e * 0.6, a[1] - e * 0.6, u), (b[0] + e * 0.6, b[1] + e * 0.6, u + w), slot, kind="trim")
    if label:
        mid = (a[2] + b[2]) / 2
        box((a[0] - 0.004, lerp(a[1], b[1], 0.2), mid - size[2] * 0.1), (a[0] + 0.01, lerp(a[1], b[1], 0.55), mid + size[2] * 0.1), "pad_paint", kind="raw")
        box((b[0] - 0.01, lerp(a[1], b[1], 0.45), mid - size[2] * 0.1), (b[0] + 0.004, lerp(a[1], b[1], 0.8), mid + size[2] * 0.1), "hazard", kind="raw")
    if collide:
        cbox(a, b, "prop")


def drum(point, radius=0.3, height=0.9, slot="hull_accent", collide=True):
    f, r, u = point
    profile = [(0.0, radius * 0.96), (0.03, radius), (height * 0.3, radius), (height * 0.32, radius * 1.04), (height * 0.36, radius * 1.04), (height * 0.38, radius),
               (height * 0.64, radius), (height * 0.66, radius * 1.04), (height * 0.70, radius * 1.04), (height * 0.72, radius), (height - 0.03, radius), (height, radius * 0.96),
               (height - 0.025, radius * 0.9), (height - 0.025, 0.0)]
    revolve((f, r, u), (0, 0, 1), profile, slot, n=12, kind="raw")
    cyl((f + radius * 0.5, r, u + height - 0.03), (f + radius * 0.5, r, u + height + 0.015), 0.035, "metal_dark", n=6, kind="raw")
    if collide:
        cbox((f - radius, r - radius, u), (f + radius, r + radius, u + height), "prop")


def pallet(lo, hi):
    """A flat cargo pallet (top at hi[2])."""
    box((lo[0], lo[1], hi[2] - 0.035), hi, "metal_dark", kind="trim")
    for k in range(3):
        f = lerp(lo[0] + 0.08, hi[0] - 0.08, k / 2)
        box((f - 0.06, lo[1], lo[2]), (f + 0.06, hi[1], hi[2] - 0.035), "metal_dark", kind="raw")


def crate_stack(origin, rng, cols=2, rows=1, levels=2, size=(1.2, 1.0, 0.9), slots=("hull_secondary", "cargo_teal", "hull_accent", "cargo_rust", "hull_primary")):
    """Crates on a pallet. Local origin is the pallet's low corner."""
    f0, r0, u0 = origin
    gap = 0.06
    width, depth = cols * (size[0] + gap) + gap, rows * (size[1] + gap) + gap
    pallet((f0, r0, u0), (f0 + width, r0 + depth, u0 + 0.14))
    top = u0 + 0.14
    highest = top
    for i in range(cols):
        for j in range(rows):
            u = top
            for level in range(levels):
                if level > 0 and rng.random() < 0.35:
                    break
                h = size[2] * rng.choice((1.0, 1.0, 0.7))
                shrink = rng.uniform(0.0, 0.08)
                crate((f0 + gap + i * (size[0] + gap) + shrink, r0 + gap + j * (size[1] + gap) + shrink, u),
                      (f0 + gap + i * (size[0] + gap) + size[0] - shrink, r0 + gap + j * (size[1] + gap) + size[1] - shrink, u + h), rng.choice(slots), collide=False)
                u += h
                highest = max(highest, u)
    cbox((f0, r0, u0), (f0 + width, r0 + depth, highest), "prop")


def bench(length=2.4, back=True, slot="seat_fabric", collide=True):
    """A bench along local F from 0 to length; people sit facing local +R. Seat top at 0.46."""
    for f in (0.12, length - 0.12):
        box((f - 0.04, -0.20, 0.0), (f + 0.04, 0.24, 0.40), "metal_dark", kind="trim")
        if back:
            hexa([V(f - 0.03, -0.24, 0.36), V(f + 0.03, -0.24, 0.36), V(f + 0.03, -0.17, 0.36), V(f - 0.03, -0.17, 0.36),
                  V(f - 0.03, -0.34, 0.95), V(f + 0.03, -0.34, 0.95), V(f + 0.03, -0.28, 0.95), V(f - 0.03, -0.28, 0.95)], "metal_dark", kind="trim")
    box((0.0, -0.22, 0.38), (length, 0.26, 0.41), "metal_bare", kind="trim")
    box((0.03, -0.20, 0.41), (length - 0.03, 0.25, 0.47), slot, kind="soft")
    if back:
        hexa([V(0.03, -0.215, 0.52), V(length - 0.03, -0.215, 0.52), V(length - 0.03, -0.17, 0.53), V(0.03, -0.17, 0.53),
              V(0.03, -0.31, 0.96), V(length - 0.03, -0.31, 0.96), V(length - 0.03, -0.265, 0.97), V(0.03, -0.265, 0.97)], slot, kind="soft")
    if collide:
        cbox((0.0, -0.34 if back else -0.22, 0.0), (length, 0.26, 0.47), "prop")
        if back:
            cbox((0.0, -0.34, 0.0), (length, -0.17, 0.97), "prop")


def stool(point, height=0.74):
    f, r, u = point
    revolve((f, r, u), (0, 0, 1), [(0.0, 0.19), (0.02, 0.19), (0.04, 0.035), (height - 0.09, 0.035), (height - 0.07, 0.15)], "metal_bare", n=10, kind="raw")
    revolve((f, r, u + 0.24), (0, 0, 1), [(0.0, 0.14), (0.015, 0.14), (0.015, 0.125), (0.0, 0.125)], "metal_dark", n=10, kind="raw", loop=True)
    revolve((f, r, u + height - 0.07), (0, 0, 1), [(0.0, 0.16), (0.02, 0.185), (0.06, 0.185), (0.075, 0.15), (0.075, 0.0)], "seat_fabric", n=12, kind="raw")
    cbox((f - 0.17, r - 0.17, u), (f + 0.17, r + 0.17, u + height), "prop")


def chair(point, facing):
    """A small chair; `facing` is the way the sitter looks."""
    with placed(point, forward=facing):
        for f in (-0.19, 0.19):
            for r in (-0.19, 0.19):
                box((f - 0.018, r - 0.018, 0.0), (f + 0.018, r + 0.018, 0.43), "metal_bare", kind="raw")
        box((-0.22, -0.22, 0.43), (0.22, 0.22, 0.47), "seat_fabric", kind="soft")
        hexa([V(-0.22, -0.21, 0.47), V(-0.19, -0.21, 0.47), V(-0.19, 0.21, 0.47), V(-0.22, 0.21, 0.47),
              V(-0.30, -0.21, 0.90), V(-0.27, -0.21, 0.90), V(-0.27, 0.21, 0.90), V(-0.30, 0.21, 0.90)], "seat_fabric", kind="trim")
        cbox((-0.30, -0.22, 0.0), (0.22, 0.22, 0.47), "prop")


def table(point, radius=0.5, height=0.74, top="counter_top"):
    f, r, u = point
    revolve((f, r, u), (0, 0, 1), [(0.0, radius * 0.55), (0.025, radius * 0.55), (0.05, 0.05), (height - 0.06, 0.05), (height - 0.04, 0.2)], "metal_dark", n=12, kind="raw")
    revolve((f, r, u + height - 0.04), (0, 0, 1), [(0.0, radius - 0.02), (0.012, radius), (0.04, radius), (0.04, 0.0)], top, n=20, kind="raw")
    cbox((f - radius * 0.7, r - radius * 0.7, u), (f + radius * 0.7, r + radius * 0.7, u + height), "prop")


def plant(point, height, rng, spread=0.45):
    """A leafy plant: a stem and fans of long leaves."""
    base = Vector(point)
    cyl(base, base + Vector((0, 0, height * 0.45)), 0.03, "plant_green", n=5, kind="raw")
    leaves = 9
    for k in range(leaves):
        a = 2 * math.pi * k / leaves + rng.uniform(-0.3, 0.3)
        lift = rng.uniform(0.35, 1.0)
        out = Vector((math.cos(a), math.sin(a), 0.0))
        side = Vector((-math.sin(a), math.cos(a), 0.0))
        root = base + Vector((0, 0, height * rng.uniform(0.15, 0.45)))
        mid = root + out * spread * 0.55 + Vector((0, 0, height * 0.5 * lift))
        tip = root + out * spread * rng.uniform(0.9, 1.3) + Vector((0, 0, height * 0.42 * lift))
        w = spread * 0.2
        hexa([root - side * 0.02, root + side * 0.02, root + side * 0.02 + Vector((0, 0, 0.012)), root - side * 0.02 + Vector((0, 0, 0.012)),
              mid - side * w, mid + side * w, mid + side * w + Vector((0, 0, 0.012)), mid - side * w + Vector((0, 0, 0.012))], "plant_green", kind="raw")
        hexa([mid - side * w, mid + side * w, mid + side * w + Vector((0, 0, 0.012)), mid - side * w + Vector((0, 0, 0.012)),
              tip - side * 0.015, tip + side * 0.015, tip + side * 0.015 + Vector((0, 0, 0.01)), tip - side * 0.015 + Vector((0, 0, 0.01))], "plant_green", kind="raw")


def planter(lo, hi, rng, plants=3, tall=1.0, slot="interior_dark", collide=True):
    """A planter trough between two corners with plants standing in it."""
    a = [min(lo[i], hi[i]) for i in range(3)]
    b = [max(lo[i], hi[i]) for i in range(3)]
    box(a, b, slot, kind="hard")
    box((a[0] - 0.02, a[1] - 0.02, b[2] - 0.07), (b[0] + 0.02, b[1] + 0.02, b[2] - 0.01), "metal_bare", kind="trim")
    box((a[0] + 0.05, a[1] + 0.05, b[2] - 0.02), (b[0] - 0.05, b[1] - 0.05, b[2] + 0.012), "rubber", kind="raw")
    along = 0 if (b[0] - a[0]) >= (b[1] - a[1]) else 1
    for k in range(plants):
        t = (k + 0.5) / plants
        p = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2, b[2]]
        p[along] = lerp(a[along] + 0.25, b[along] - 0.25, t)
        plant(p, tall * rng.uniform(0.75, 1.15), rng, spread=min(0.5, (b[1 - along] - a[1 - along]) * 0.9))
    if collide:
        cbox(a, b, "prop")


def bollard_light(point, height=1.0, slot="light_white"):
    f, r, u = point
    cyl((f, r, u), (f, r, u + height - 0.12), 0.07, "metal_dark", n=8, kind="raw")
    cyl((f, r, u + height - 0.12), (f, r, u + height - 0.02), 0.075, slot, n=8, kind="raw")
    cyl((f, r, u + height - 0.02), (f, r, u + height), 0.09, "metal_dark", n=8, kind="raw")
    revolve((f, r, u), (0, 0, 1), [(0.0, 0.13), (0.03, 0.13), (0.03, 0.07)], "hazard", n=8, kind="raw")
    cbox((f - 0.09, r - 0.09, u), (f + 0.09, r + 0.09, u + height), "prop")


def barrier(length=2.0):
    """A striped safety barrier block along local F from 0."""
    prism([V(0, -0.22, 0.0), V(0, 0.22, 0.0), V(0, 0.09, 0.85), V(0, -0.09, 0.85)], (length, 0, 0), "hazard", kind="hard")
    count = max(2, int(length / 0.5))
    for i in range(count):
        if i % 2 == 0:
            f0, f1 = length * i / count, length * (i + 1) / count
            prism([V(f0, -0.225, 0.25), V(f0, 0.225, 0.25), V(f0, 0.14, 0.70), V(f0, -0.14, 0.70)], (f1 - f0, 0, 0), "decal_dark", kind="raw")
    cbox((0, -0.22, 0), (length, 0.22, 0.85), "prop")


def floodlight(tilt=0.9, size=0.5):
    """A flood lamp on a yoke: local F is the way it throws light (before tilting down), origin at the mount."""
    box((-0.1, -size * 0.7, -0.08), (0.12, size * 0.7, 0.08), "metal_dark", kind="trim")
    down = Vector((math.cos(tilt), 0.0, -math.sin(tilt)))
    with placed((0.25, 0.0, 0.0), forward=down, up=(0, 0, 1)):
        box((-0.18, -size * 0.6, -size * 0.4), (0.16, size * 0.6, size * 0.4), "hull_secondary", kind="trim")
        box((0.16, -size * 0.52, -size * 0.32), (0.19, size * 0.52, size * 0.32), "light_white", kind="raw")
        for k in range(4):
            u = lerp(-size * 0.4, size * 0.4, (k + 0.5) / 4)
            box((-0.26, -size * 0.5, u - 0.01), (-0.18, size * 0.5, u + 0.01), "metal_dark", kind="raw")


def wall_screen(width, height, slot="screen", frame="metal_dark", rows=0, rng=None, row_slot="decal_dark"):
    """A display on a wall: local F runs along the wall, local U up, it faces local +R. Origin at
    the middle of its bottom edge on the wall face."""
    box((-width / 2 - 0.05, 0.0, -0.05), (width / 2 + 0.05, 0.06, height + 0.05), frame, kind="trim")
    box((-width / 2, 0.05, 0.0), (width / 2, 0.07, height), slot, kind="raw")
    if rows and rng:
        for k in range(rows):
            u = height * (1 - (k + 0.75) / (rows + 0.5))
            f = -width / 2 + width * 0.06
            for chunk in range(rng.randint(2, 4)):
                w = width * rng.uniform(0.08, 0.28)
                if f + w > width / 2 - width * 0.05:
                    break
                box((f, 0.068, u), (f + w, 0.074, u + height / (rows + 0.5) * 0.45), row_slot, kind="raw")
                f += w + width * 0.04
