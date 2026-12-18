"""The Anchorage's docking arm and tank farm. The arm is a lattice girder 270 m long reaching out
to the right from the transfer house beside the hoppers, with two gantry cranes that run its
length, ore pods racked along it and an ore barge moored on its forward side. The tank farm
hangs off the body's left side: gas spheres, bullet tanks and a flare boom."""

from anchorage_kit import *
from anchorage_plan import *

ARM_F0, ARM_F1 = 0.0, 16.0
ARM_U0, ARM_U1 = -8.0, 2.0
HOUSE_R = (38.0, 58.0)                 # the transfer house at the arm's root
ARM_END = 330.0
POD_SLOTS = ("rust", "guild_orange", "iron_plate", "rust", "iron_dark", "cargo_rust", "guild_orange", "pipe_green")


def pod(lo, hi, slot, long_axis=1):
    """An ore pod: a ribbed box with corner castings."""
    a = [min(lo[i], hi[i]) for i in range(3)]
    b = [max(lo[i], hi[i]) for i in range(3)]
    box(a, b, slot, kind="raw")
    short = 1 - long_axis
    count = max(2, int((b[long_axis] - a[long_axis]) / 2.4))
    for i in range(count):
        c, d = list(a), list(b)
        c[long_axis], d[long_axis] = lerp(a[long_axis], b[long_axis], (i + 0.25) / count), lerp(a[long_axis], b[long_axis], (i + 0.75) / count)
        c[short] -= 0.12
        d[short] += 0.12
        c[2] += 0.4
        d[2] -= 0.4
        box(c, d, slot, kind="raw")
    for end in (a[long_axis], b[long_axis]):
        c, d = [a[0] - 0.1, a[1] - 0.1, a[2] - 0.1], [b[0] + 0.1, b[1] + 0.1, b[2] + 0.1]
        c[long_axis], d[long_axis] = end - 0.2, end + 0.2
        box(c, d, "iron_dark", kind="raw")


def transfer_house(rng):
    r0, r1 = HOUSE_R
    plated_box((ARM_F0, r0, -12.0), (ARM_F1, r1, 3.0), rng, sides="+f-f+r+u-u", max_size=4.5, min_size=2.0, height=0.08, collide="exterior")
    box((ARM_F0 - 0.2, r0, -1.6), (ARM_F1 + 0.2, r1 + 0.2, -0.6), "guild_orange", kind="raw")
    window_row((ARM_F1, r0 + 2.0), (ARM_F1, r1 - 2.0), (1, 0), -5.5, -4.1, 7, rng, lit=0.7)
    window_row((ARM_F1, r0 + 2.0), (ARM_F1, r1 - 2.0), (1, 0), -9.5, -8.1, 7, rng, lit=0.4)
    window_row((ARM_F0, r0 + 12.0), (ARM_F0, r1 - 1.0), (-1, 0), -5.5, -4.1, 3, rng, lit=0.6)
    sign("ORE DOCK", (ARM_F1 + 0.1, (r0 + r1) / 2, 0.2), (1, 0, 0), 0.24, "pad_paint", depth=0.1)
    # Joined to the body under the works deck by two box girders, and a rail round the roof.
    for f in (ARM_F0 + 2.0, ARM_F1 - 2.0):
        box((f - 1.2, BODY_R1 - 0.5, -10.0), (f + 1.2, r0 + 0.5, -6.0), "iron_plate", kind="mass")
    for p0, p1 in ((V(ARM_F1 - 0.2, r0 + 0.2, 3.0), V(ARM_F1 - 0.2, r1 - 0.2, 3.0)), (V(ARM_F0 + 0.2, r0 + 9.0, 3.0), V(ARM_F0 + 0.2, r1 - 0.2, 3.0)), (V(ARM_F0 + 0.2, r1 - 0.2, 3.0), V(ARM_F1 - 0.2, r1 - 0.2, 3.0))):
        rail_run(p0, p1, post_gap=3.0, collide=False, kind="raw", slot="hazard")
    # Plant on the roof: a winch house for the incline, vents.
    box((ARM_F0 + 0.5, 50.5, 3.0), (ARM_F0 + 5.0, 57.5, 7.0), "iron_plate", kind="raw")
    box((ARM_F0 + 0.3, 50.3, 7.0), (ARM_F0 + 5.2, 57.7, 7.4), "guild_orange", kind="raw")
    for f, r in ((11.0, 41.0), (11.0, 52.0), (13.0, 47.0)):
        cyl((f, r, 3.0), (f, r, 5.6), 0.9, "rust", n=10, kind="raw", radius1=0.7)
    note_light("ore_dock", (ARM_F1 + 4.0, (r0 + r1) / 2, 4.0), (1.0, 0.72, 0.40), 200000, 40.0)


def girder(rng):
    r0, r1 = HOUSE_R[1], ARM_END
    mid_f, mid_u = (ARM_F0 + ARM_F1) / 2, (ARM_U0 + ARM_U1) / 2
    half_w, half_h = (ARM_F1 - ARM_F0) / 2 - 0.6, (ARM_U1 - ARM_U0) / 2 - 0.6
    box_truss(V(mid_f, r0, mid_u), V(mid_f, r1, mid_u), half_w, half_h, 20, chord=1.2, web=0.6, slot="iron_plate", web_slot="iron_dark")
    cbox((ARM_F0, r0, ARM_U0), (ARM_F1, r1, ARM_U1), "exterior")
    # The spine inside the lattice: a pressurised tube with ports, and pipes beside it.
    cyl(V(mid_f, r0, mid_u), V(mid_f, r1 - 6.0, mid_u), 2.2, "iron_dark", n=10, kind="raw")
    for r in spread(r0 + 6.8, r1 - 6.8, 19):
        revolve(V(mid_f, r - 0.4, mid_u), (0, 1, 0), [(0.0, 2.36), (0.8, 2.36), (0.8, 2.1), (0.0, 2.1)], "guild_orange" if int(r) % 3 == 0 else "iron_plate", n=10, kind="raw", loop=True)
    for df, du, radius, slot in ((-4.4, 2.6, 0.5, "pipe_green"), (4.4, 2.6, 0.4, "guild_orange"), (4.2, -2.8, 0.6, "iron_plate")):
        pipe_run([V(mid_f + df, r0, mid_u + du), V(mid_f + df, r1 - 8.0, mid_u + du)], radius, slot, n=8, flanges=13.6)
    # The deck on top: a plated way down the middle between the crane rails.
    box((mid_f - 3.0, r0, ARM_U1), (mid_f + 3.0, r1 - 2.0, ARM_U1 + 0.3), "iron_dark", kind="raw")
    plate_face([V(mid_f - 3.0, r0, ARM_U1 + 0.3), V(mid_f + 3.0, r0, ARM_U1 + 0.3), V(mid_f + 3.0, r1 - 2.0, ARM_U1 + 0.3), V(mid_f - 3.0, r1 - 2.0, ARM_U1 + 0.3)], (0, 0, 1), rng,
               grid=(1, 60), height=0.06, gap=0.06, alt=(("floor_grate", 0.3), ("rust", 0.1)))
    for f in (ARM_F0 + 0.6, ARM_F1 - 0.6):
        box((f - 0.25, HOUSE_R[0] + 2.0, ARM_U1 + 0.6), (f + 0.25, r1 - 1.0, ARM_U1 + 1.2), "metal_dark", kind="raw")
    for f in (ARM_F0 + 0.6, ARM_F1 - 0.6):
        box((f - 0.3, HOUSE_R[1], ARM_U1 - 0.6), (f + 0.3, r1 - 1.0, ARM_U1 + 0.6), "iron_plate", kind="raw")
    # The arm's end: a control cabin, bumpers, the beacon mast, the berth's name.
    plated_box((ARM_F0 - 1.0, r1 - 8.0, ARM_U0 - 1.0), (ARM_F1 + 1.0, r1, ARM_U1 + 5.0), rng, sides="+f-f+r-r+u", max_size=5.0, min_size=2.2, height=0.08, collide="exterior")
    box((ARM_F0 - 1.2, r1 - 8.2, ARM_U1 + 1.0), (ARM_F1 + 1.2, r1 + 0.2, ARM_U1 + 2.0), "guild_orange", kind="raw")
    window_row((ARM_F1 + 1.0, r1 - 7.0), (ARM_F1 + 1.0, r1 - 1.0), (1, 0), ARM_U1 + 3.0, ARM_U1 + 4.2, 4, rng, lit=0.8)
    window_row((ARM_F0 + 1.0, r1), (ARM_F1 - 1.0, r1), (0, 1), ARM_U1 + 3.0, ARM_U1 + 4.2, 6, rng, lit=0.8)
    lattice_mast(V(mid_f, r1 - 4.0, ARM_U1 + 5.0), 16.0, half=0.6, bays=7)
    ball(V(mid_f, r1 - 4.0, ARM_U1 + 21.4), 0.4, "light_red", n=8, kind="raw")
    kit.LIGHTS.append({"kind": "beacon_arm", "point": [mid_f, r1 - 4.0, ARM_U1 + 21.8], "colour": [1.0, 0.1, 0.05], "lumens_suggested": 60000, "radius_m": 150.0})
    box((ARM_F1 + 1.0, r1 - 1.6, ARM_U0), (ARM_F1 + 1.3, r1 - 0.4, ARM_U0 + 2.0), "light_green", kind="raw")
    box((ARM_F0 - 1.3, r1 - 1.6, ARM_U0), (ARM_F0 - 1.0, r1 - 0.4, ARM_U0 + 2.0), "light_red", kind="raw")
    # Light masts along the arm.
    for r in (110.0, 190.0, 270.0):
        base = V(ARM_F0 + 1.6, r, ARM_U1 + 0.3)
        lattice_mast(base, 14.0, half=0.45, bays=6)
        flood_head(base + V(0.9, 0, 14.4), (0.7, 0.2, -0.7), size=1.0)
        flood_head(base + V(0.9, 0, 14.4), (0.7, -0.5, -0.5), size=1.0)
    note_light("arm_flood", (ARM_F1 + 6.0, 190.0, ARM_U1 + 10.0), (1.0, 0.96, 0.88), 500000, 90.0)


def pods(rng):
    """Ore pods clamped along the arm: two tiers on its aft side, a run on the forward side clear of the berth."""
    size_r, size_f, size_u = 11.0, 5.0, 4.6
    r = HOUSE_R[1] + 6.0
    index = 0
    while r + size_r < ARM_END - 12.0:
        for tier in range(2):
            if rng.random() < 0.22:
                continue
            u0 = ARM_U0 + 0.2 + tier * (size_u + 0.4)
            pod((ARM_F0 - 0.5 - size_f, r, u0), (ARM_F0 - 0.5, r + size_r, u0 + size_u), POD_SLOTS[(index + tier * 3) % len(POD_SLOTS)])
            box((ARM_F0 - 0.7, r + size_r * 0.3, u0 + size_u * 0.4), (ARM_F0 + 0.4, r + size_r * 0.7, u0 + size_u * 0.6), "iron_dark", kind="raw")
        if not (128.0 < r + size_r and r < 262.0) and rng.random() < 0.8:
            u0 = ARM_U0 + 2.6
            pod((ARM_F1 + 0.5, r, u0), (ARM_F1 + 0.5 + size_f, r + size_r, u0 + size_u), POD_SLOTS[(index + 5) % len(POD_SLOTS)])
            box((ARM_F1 - 0.4, r + size_r * 0.3, u0 + size_u * 0.4), (ARM_F1 + 0.7, r + size_r * 0.7, u0 + size_u * 0.6), "iron_dark", kind="raw")
        r += size_r + 2.6
        index += 1
    cbox((ARM_F0 - 6.0, HOUSE_R[1] + 6.0, ARM_U0), (ARM_F0, ARM_END - 12.0, ARM_U1), "exterior")


def gantry(r, rng, reach_f=44.0, load=True):
    """A gantry crane astride the arm at R = r: two portal frames on the arm's rails, a beam cantilevered forward over the berth."""
    rail_u = ARM_U1 + 1.2
    beam_u = rail_u + 21.0
    wide = 9.0
    legs = []
    for dr in (-wide / 2, wide / 2):
        for f in (ARM_F0 + 0.6, ARM_F1 - 0.6):
            box((f - 0.9, r + dr - 1.5, rail_u), (f + 0.9, r + dr + 1.5, rail_u + 1.3), "iron_dark", kind="raw")
            bar(V(f, r + dr, rail_u + 1.3), V(f, r + dr * 0.72, beam_u), 1.0, 1.0, "guild_orange", kind="raw", up=(1, 0, 0))
        bar(V(ARM_F0 + 0.6, r + dr * 0.86, rail_u + 11.0), V(ARM_F1 - 0.6, r + dr * 0.86, rail_u + 11.0), 0.6, 0.6, "guild_orange", kind="raw")
        bar(V(ARM_F0 + 0.6, r + dr, rail_u + 1.6), V(ARM_F1 - 0.6, r + dr * 0.86, rail_u + 11.0), 0.35, 0.35, "iron_dark", kind="raw")
        bar(V(ARM_F1 - 0.6, r + dr, rail_u + 1.6), V(ARM_F0 + 0.6, r + dr * 0.86, rail_u + 11.0), 0.35, 0.35, "iron_dark", kind="raw")
    # The beam: a box truss from behind the arm out over the berth.
    b0, b1 = V(ARM_F0 - 12.0, r, beam_u + 1.6), V(reach_f, r, beam_u + 1.6)
    box_truss(b0, b1, wide * 0.36, 1.6, 12, chord=0.7, web=0.35, slot="guild_orange", web_slot="iron_dark")
    for f in (ARM_F0 + 0.6, ARM_F1 - 0.6):
        box((f - 1.0, r - wide * 0.4, beam_u - 0.4), (f + 1.0, r + wide * 0.4, beam_u + 0.2), "iron_dark", kind="raw")
    # A-frame and stays over the beam.
    apex = V((ARM_F0 + ARM_F1) / 2, r, beam_u + 13.0)
    for f in (ARM_F0 + 0.6, ARM_F1 - 0.6):
        for dr in (-wide * 0.36, wide * 0.36):
            bar(V(f, r + dr, beam_u + 3.2), apex + V(0, dr * 0.2, 0), 0.5, 0.5, "guild_orange", kind="raw")
    for end in (b0 + V(1.0, 0, 1.6), b1 + V(-1.0, 0, 1.6), b1.lerp(apex, 0.0) + V(-14.0, 0, 1.6)):
        for dr in (-wide * 0.3, wide * 0.3):
            bar(apex + V(0, dr * 0.2, 0), end + V(0, dr, 0), 0.16, 0.16, "iron_dark", kind="raw")
    ball(apex + V(0, 0, 0.8), 0.35, "light_red", n=8, kind="raw")
    # The cab and machinery house on the beam, the trolley, the hoist and its load.
    box((ARM_F0 - 11.0, r - 3.0, beam_u + 3.2), (ARM_F0 - 3.0, r + 3.0, beam_u + 7.0), "iron_plate", kind="raw")
    box((ARM_F0 - 11.2, r - 3.2, beam_u + 7.0), (ARM_F0 - 2.8, r + 3.2, beam_u + 7.4), "guild_orange", kind="raw")
    box((ARM_F1 + 1.0, r + wide * 0.36, beam_u - 2.6), (ARM_F1 + 4.4, r + wide * 0.36 + 2.6, beam_u), "iron_plate", kind="raw")
    box((ARM_F1 + 4.4, r + wide * 0.36 + 0.2, beam_u - 1.9), (ARM_F1 + 4.5, r + wide * 0.36 + 2.4, beam_u - 0.6), "window_lit", kind="raw")
    box((ARM_F1 + 1.2, r + wide * 0.36 - 0.1, beam_u - 1.9), (ARM_F1 + 4.2, r + wide * 0.36, beam_u - 0.6), "window_lit", kind="raw")
    trolley_f = reach_f - 13.0 if load else ARM_F1 + 14.0
    box((trolley_f - 2.0, r - 2.6, beam_u - 1.2), (trolley_f + 2.0, r + 2.6, beam_u - 0.1), "iron_dark", kind="raw")
    drop = 9.0 if load else 4.0
    for df in (-1.4, 1.4):
        for dr in (-2.0, 2.0):
            cyl(V(trolley_f + df, r + dr, beam_u - 1.2), V(trolley_f + df, r + dr, beam_u - 1.2 - drop), 0.06, "metal_dark", n=4, kind="raw")
    box((trolley_f - 2.2, r - 2.4, beam_u - 2.0 - drop), (trolley_f + 2.2, r + 2.4, beam_u - 1.2 - drop), "hazard", kind="raw")
    if load:
        pod((trolley_f - 2.5, r - 5.5, beam_u - 6.6 - drop), (trolley_f + 2.5, r + 5.5, beam_u - 2.0 - drop), "guild_orange")
    for f in (reach_f - 3.0, ARM_F1 + 6.0):
        flood_head(V(f, r, beam_u - 0.4), (0.1, 0, -1), size=1.1)
    # Colliders: the legs as two slabs, the beam as a box.
    for dr in (-wide / 2, wide / 2):
        cbox((ARM_F0, r + dr - 1.5, rail_u), (ARM_F1, r + dr + 1.5, beam_u), "exterior")
    cbox((ARM_F0 - 12.0, r - wide * 0.4, beam_u - 0.4), (reach_f, r + wide * 0.4, beam_u + 3.4), "exterior")


def barge(rng, r0=140.0, r1=250.0):
    """An ore barge moored on the arm's forward side: an open hull full of ore, a deckhouse aft, engines."""
    f0, f1 = ARM_F1 + 7.0, ARM_F1 + 27.0
    u0, u1 = ARM_U0 - 3.0, ARM_U1 - 1.0
    mid_f = (f0 + f1) / 2
    stations = [(r0, 0.45, 0.5), (r0 + 8.0, 0.9, 0.9), (r0 + 16.0, 1.0, 1.0), (r1 - 22.0, 1.0, 1.0), (r1 - 8.0, 0.92, 0.95), (r1, 0.7, 0.8)]
    rings = []
    for r, wide, deep in stations:
        hw, hd = (f1 - f0) / 2 * wide, (u1 - u0) * deep
        rings.append([V(mid_f - hw, r, u1), V(mid_f - hw, r, u1 - hd * 0.55), V(mid_f - hw * 0.72, r, u1 - hd), V(mid_f + hw * 0.72, r, u1 - hd), V(mid_f + hw, r, u1 - hd * 0.55), V(mid_f + hw, r, u1)])
    loft_solid(rings, lambda s, i: ("iron_dark", "iron_plate", "rust", "iron_plate", "iron_dark", "iron_dark")[i], kind="raw")
    cloft([[V(mid_f - 10.0, r, u0), V(mid_f + 10.0, r, u0), V(mid_f + 10.0, r, u1 + 3.0), V(mid_f - 10.0, r, u1 + 3.0)] for r in (r0, r1)], "exterior")
    # Coamings round four holds, ore heaped in three of them.
    hold0, hold1 = r0 + 18.0, r1 - 26.0
    for k in range(4):
        a, b = lerp(hold0, hold1, k / 4) + 1.0, lerp(hold0, hold1, (k + 1) / 4) - 1.0
        outer = [V(f0 + 2.0, a, u1), V(f1 - 2.0, a, u1), V(f1 - 2.0, b, u1), V(f0 + 2.0, b, u1)]
        inner = [V(f0 + 2.8, a + 0.8, u1), V(f1 - 2.8, a + 0.8, u1), V(f1 - 2.8, b - 0.8, u1), V(f0 + 2.8, b - 0.8, u1)]
        ring_frame(outer, inner, (0, 0, 1.4), "guild_orange" if k % 2 else "iron_plate", kind="raw")
        if k != 2:
            hexa([V(f0 + 2.8, a + 0.8, u1 + 0.6), V(f1 - 2.8, a + 0.8, u1 + 0.6), V(f1 - 2.8, b - 0.8, u1 + 0.6), V(f0 + 2.8, b - 0.8, u1 + 0.6),
                  V(mid_f - 3.0, a + 4.0, u1 + 2.6 + k * 0.3), V(mid_f + 2.0, a + 5.0, u1 + 3.2), V(mid_f + 3.0, b - 4.0, u1 + 2.8), V(mid_f - 2.0, b - 5.0, u1 + 3.4 - k * 0.2)], "ore", kind="raw")
        else:
            box((f0 + 2.8, a + 0.8, u1 - 3.0), (f1 - 2.8, b - 0.8, u1 - 2.8), "decal_dark", kind="raw")
    # Deckhouse aft (outboard end), a mast, engine pods.
    plated_box((mid_f - 6.0, r1 - 22.0, u1), (mid_f + 6.0, r1 - 9.0, u1 + 7.0), rng, sides="+f-f+r-r+u", max_size=4.0, min_size=1.8, height=0.07)
    window_row((mid_f + 6.0, r1 - 21.0), (mid_f + 6.0, r1 - 10.0), (1, 0), u1 + 4.6, u1 + 5.9, 6, rng, lit=0.8)
    window_row((mid_f - 5.0, r1 - 22.0), (mid_f + 5.0, r1 - 22.0), (0, -1), u1 + 4.6, u1 + 5.9, 5, rng, lit=0.8)
    box((mid_f - 6.3, r1 - 22.3, u1 + 7.0), (mid_f + 6.3, r1 - 8.7, u1 + 7.5), "guild_orange", kind="raw")
    cyl(V(mid_f, r1 - 14.0, u1 + 7.5), V(mid_f, r1 - 14.0, u1 + 13.0), 0.2, "iron_dark", n=6, kind="raw")
    ball(V(mid_f, r1 - 14.0, u1 + 13.3), 0.3, "light_white", n=8, kind="raw")
    for df in (-6.5, 6.5):
        revolve(V(mid_f + df, r1 - 9.0, u0 + 4.0), (0, 1, 0), [(0.0, 2.6), (6.0, 2.8), (9.0, 2.2), (12.0, 3.0), (12.0, 2.6), (9.0, 1.7), (9.0, 0.0)], "rust", n=12, kind="raw")
    sign("GRETE 7", (f1 - 0.2, r0 + 40.0, u1 - 3.4), (1, 0, 0), 0.3, "pad_paint", depth=0.5)
    # Mooring: clamps from the arm to the hull, and a gangway.
    for r in (r0 + 14.0, (r0 + r1) / 2, r1 - 14.0):
        box((ARM_F1 - 0.5, r - 1.2, ARM_U0 + 3.0), (f0 + 1.0, r + 1.2, ARM_U0 + 5.4), "iron_dark", kind="raw")
        box((f0 - 0.6, r - 2.0, ARM_U0 + 2.2), (f0 + 0.3, r + 2.0, ARM_U0 + 6.2), "hazard", kind="raw")
    bar(V(ARM_F1 - 0.5, r0 + 30.0, ARM_U1 + 0.4), V(f0 + 2.0, r0 + 30.0, u1 + 0.3), 1.4, 0.2, "floor_grate", kind="raw")


def tank_farm(rng):
    """Gas and fuel storage on a lattice frame off the body's left side."""
    u = TANKS_U
    r_in, r_out = BODY_R0, -112.0
    f0, f1 = -46.0, 18.0
    for f in (-42.0, -22.0, -2.0, 14.0):
        box_truss(V(f, r_in, u - 2.2), V(f, r_out, u - 2.2), 1.3, 2.0, 12, chord=0.7, web=0.36, slot="iron_plate", web_slot="iron_dark")
    for r in (r_out + 1.0, -86.0, -60.0, -36.0):
        box_truss(V(f0, r, u - 2.2), V(f1, r, u - 2.2), 1.0, 1.6, 9, chord=0.5, web=0.28, slot="iron_dark")
    # Diagonal props back to the body's keel.
    for f in (-42.0, -2.0, 14.0):
        bar(V(f, r_in + 0.5, BODY_U0 + 2.0), V(f, -80.0, u - 4.0), 1.2, 1.2, "iron_plate", kind="raw", up=(1, 0, 0))
    # Walkways of grating on the frame, with rails.
    for r0, r1 in ((-37.5, -34.5), (-87.5, -84.5)):
        box((f0, r0, u - 0.25), (f1, r1, u), "floor_grate", kind="raw")
        rail_run(V(f0, r0 + 0.1, u), V(f1, r0 + 0.1, u), post_gap=3.2, collide=False, kind="raw", slot="hazard")
        rail_run(V(f0, r1 - 0.1, u), V(f1, r1 - 0.1, u), post_gap=3.2, collide=False, kind="raw", slot="hazard")
    box((-23.5, r_out + 2.0, u - 0.25), (-20.5, r_in, u), "floor_grate", kind="raw")
    cbox((f0, r_out, u - 4.4), (f1, r_in, u), "exterior")
    # Three gas spheres aft.
    for k, r in enumerate((-50.0, -72.0, -99.0)):
        radius = 9.0 if k < 2 else 10.5
        c = V(-33.0 + (2.0 if k == 2 else 0.0), r, u + 2.0 + radius)
        sphere_tank(c, radius, slot=("iron_plate", "pipe_green", "iron_plate")[k], legs=8, foot_u=u, band_slot="guild_orange" if k != 1 else "iron_dark")
        sign(("G1", "G2", "G3")[k], (c[0] + radius * 0.96, r, c[2] + 1.5), (1, 0, 0), 0.3, "pad_paint", depth=0.9)
        pipe_run([c + V(0, 0, radius * 1.1), c + V(0, 0, radius + 2.0), c + V(12.0, 0, radius + 2.0), V(c[0] + 12.0, r, u + 0.5)], 0.35, "iron_dark", n=6, flanges=0)
        cbox((c[0] - radius * 0.8, c[1] - radius * 0.8, u), (c[0] + radius * 0.8, c[1] + radius * 0.8, c[2] + radius), "exterior")
    # Six bullet tanks forward, in two tiers on saddles.
    for tier in range(2):
        for k, r in enumerate((-44.0, -53.5, -63.0)):
            if tier == 1 and k == 2:
                continue
            cu = u + 4.2 + tier * 8.6
            cr = r + tier * 4.75
            bullet_tank(V(-14.0, cr, cu), V(15.0, cr, cu), 4.0, slot=("rust", "iron_plate", "iron_plate", "pipe_green", "iron_plate", "rust")[tier * 3 + k], bands=3, n=14)
            for f in (-8.0, 0.5, 9.0):
                box((f - 0.4, cr - 3.4, cu - 4.4 - (4.4 if tier else 0.0) * 0), (f + 0.4, cr + 3.4, cu - 2.4), "iron_dark", kind="raw")
                if tier:
                    for dr in (-3.2, 3.2):
                        box((f - 0.3, cr + dr - 0.3, u), (f + 0.3, cr + dr + 0.3, cu - 2.4), "iron_dark", kind="raw")
    cbox((-14.0, -68.0, u), (15.0, -39.0, u + 17.0), "exterior")
    # Two tall receivers outboard and a manifold of pipes back to the body and across the yard.
    for k, f in enumerate((4.0, -9.0)):
        p = V(f, -100.0, u)
        revolve(p, (0, 0, 1), [(0.0, 4.2), (2.0, 4.6), (24.0, 4.6), (26.5, 3.4), (27.6, 0.0)], ["iron_dark", "iron_plate" if k else "rust", "iron_dark", "iron_dark"], n=14, kind="raw")
        for h in (8.0, 16.0, 23.0):
            revolve(p + V(0, 0, h), (0, 0, 1), [(0.0, 4.72), (0.6, 4.72), (0.6, 4.5), (0.0, 4.5)], "guild_orange" if h == 16.0 else "iron_dark", n=14, kind="raw", loop=True)
        cbox((f - 4.6, -104.6, u), (f + 4.6, -95.4, u + 27.0), "exterior")
    for k, (f, radius, slot) in enumerate(((-18.0, 0.5, "pipe_green"), (-16.6, 0.4, "guild_orange"), (-15.4, 0.35, "iron_plate"), (-19.4, 0.3, "foil_gold"))):
        pipe_run([V(f, r_out + 6.0, u + 1.0 + k * 0.1), V(f, r_in - 0.5, u + 1.0 + k * 0.1), V(f, r_in - 0.5, YARD_U + 4.0 + k * 0.5), V(f, r_in + 0.5, YARD_U + 4.0 + k * 0.5)], radius, slot, n=8, flanges=9.0)
    for r in spread(r_out + 8.0, r_in - 4.0, 9):
        box((-20.2, r - 0.12, u), (-14.8, r + 0.12, u + 0.5), "iron_dark", kind="raw")
    # The flare: a lattice boom raked out past the corner of the frame, burning off at its tip.
    root, tip = V(f0 + 4.0, r_out + 2.0, u), V(f0 - 22.0, r_out - 34.0, u + 46.0)
    box_truss(root, tip, 1.2, 1.2, 14, chord=0.3, web=0.16, slot="iron_dark")
    axis = (tip - root).normalized()
    pipe([root + V(0.6, 0, 0.3), tip + V(0.6, 0, 0.3) + axis * 2.0], 0.3, "rust", n=6, kind="raw")
    revolve(tip + axis * 1.6, axis, [(0.0, 0.3), (0.6, 0.8), (2.4, 0.9), (2.4, 0.6), (0.8, 0.5)], "rust", n=10, kind="raw")
    revolve(tip + axis * 3.6, axis, [(0.0, 0.6), (1.0, 1.0), (2.6, 0.7), (4.4, 0.0)], "slag_glow", n=8, kind="raw")
    for t in (0.35, 0.7):
        at = root.lerp(tip, t)
        bar(at, V(root[0] + 6.0, root[1] + 10.0, u + 18.0 * t + 6.0), 0.12, 0.12, "iron_dark", kind="raw")
    box((root[0] + 5.5, root[1] + 9.5, u), (root[0] + 6.5, root[1] + 10.5, u + 19.0), "iron_dark", kind="raw")
    kit.LIGHTS.append({"kind": "flare", "point": [round(tip[0] + axis[0] * 5.5, 2), round(tip[1] + axis[1] * 5.5, 2), round(tip[2] + axis[2] * 5.5, 2)], "colour": [1.0, 0.5, 0.15],
                       "lumens_suggested": 800000, "radius_m": 110.0})
    kit.COLLIDERS.append(([root + V(a, b, 0) for a, b in ((-1.5, -1.5), (1.5, -1.5), (1.5, 1.5), (-1.5, 1.5))] + [tip + V(a, b, 0) for a, b in ((-1.5, -1.5), (1.5, -1.5), (1.5, 1.5), (-1.5, 1.5))],
                          [(0, 1, 2, 3), (7, 6, 5, 4)] + [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)], "exterior"))
    # Lamps.
    for f, r in ((f1 - 1.0, -36.0), (f0 + 1.0, -86.0), (f1 - 1.0, -86.0)):
        lattice_mast(V(f, r, u), 9.0, half=0.35, chord=0.1, web=0.06, bays=4)
        box((f - 0.8, r - 0.8, u + 9.0), (f + 0.8, r + 0.8, u + 9.2), "iron_dark", kind="raw")
        box((f - 0.65, r - 0.65, u + 8.88), (f + 0.65, r + 0.65, u + 9.0), "light_sodium", kind="raw")
    note_light("tank_farm", (2.0, -70.0, u + 14.0), (1.0, 0.72, 0.40), 300000, 60.0)


def build_arm(rng_of):
    with section("transfer_house"):
        transfer_house(rng_of(101))
    with section("arm"):
        girder(rng_of(102))
        pods(rng_of(103))
    with section("cranes"):
        gantry(104.0, rng_of(104), load=False)
        gantry(196.0, rng_of(105), load=True)
    with section("barge"):
        barge(rng_of(106))
    with section("tank_farm"):
        tank_farm(rng_of(107))
    return {}
