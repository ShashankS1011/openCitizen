"""The rest of the Halcyon's fit-out: the avionics racks in the neck, the crew quarters and mess,
the midships hall with the dorsal gunner's station, the gunnery on the lower deck with the
ventral gunner's station and the weapons capacitor, and the cargo bay."""

from halcyon_kit import *                                        # noqa: F401,F403
from halcyon_plan import *                                       # noqa: F401,F403
from halcyon_props import *                                      # noqa: F401,F403

L = DECK_LOWER


# ----------------------------------------------------------------------------------------------
# Avionics passage.
# ----------------------------------------------------------------------------------------------

def rack_bank(count, rng, computer):
    """A bank of equipment racks. Local origin on the floor at the wall; local F runs along the
    wall, local R is out into the room."""
    width, depth, height = 1.0, 0.55, 2.05
    for k in range(count):
        x0 = k * width
        box((x0 + 0.008, 0.0, 0.0), (x0 + width - 0.008, depth - 0.03, height), "interior_dark", kind="hard")
        box((x0 + 0.04, depth - 0.03, 0.08), (x0 + width - 0.04, depth - 0.004, height - 0.05), "metal_dark", kind="trim")
        u = 0.14
        while u < height - 0.24:
            h = rng.choice((0.10, 0.14, 0.14, 0.20))
            if computer and k == count // 2 and 0.86 < u < 1.5:
                # A pull-out shelf with a keyboard, and a screen over it.
                box((x0 + 0.07, depth - 0.02, 0.96), (x0 + width - 0.07, depth + 0.30, 1.0), "metal_dark", kind="trim")
                switch_bank((x0 + 0.12, depth + 0.03, 0.99), (x0 + width - 0.12, depth + 0.26, 1.0), 4, 12, rng)
                with placed((x0 + width / 2, depth - 0.01, 1.30), forward=(0, 1, 0)):
                    mfd(0.70, 0.46, buttons=8)
                u = 1.56
                continue
            box((x0 + 0.07, depth - 0.01, u), (x0 + width - 0.07, depth + 0.012, u + h - 0.016), "interior_panel" if rng.random() < 0.55 else "interior_dark", kind="trim")
            for x in (x0 + 0.10, x0 + width - 0.10):
                box((x - 0.012, depth + 0.012, u + 0.02), (x + 0.012, depth + 0.032, u + h - 0.036), "metal_bare", kind="raw")
            style = rng.random()
            if style < 0.6:
                led_row((x0 + 0.18, depth + 0.012, u + h / 2 - 0.008), (0.045, 0, 0), rng.randint(4, 13), rng, size=0.016)
            elif style < 0.8:
                box((x0 + 0.18, depth + 0.012, u + 0.025), (x0 + 0.52, depth + 0.015, u + h - 0.04), "screen", kind="raw")
                led_row((x0 + 0.60, depth + 0.012, u + h / 2 - 0.008), (0.045, 0, 0), 4, rng, size=0.016)
            else:
                grille((x0 + 0.18, depth + 0.012, u + 0.02), (x0 + width - 0.18, depth + 0.02, u + h - 0.036), 0, pitch=0.035)
            u += h
        box((x0 + 0.28, 0.08, height), (x0 + 0.72, 0.40, height + 0.30), "metal_dark", kind="trim")
    for u in (0.03, height - 0.02):
        box((0.0, depth - 0.03, u - 0.03), (count * width, depth + 0.005, u + 0.02), "hull_accent" if u > 1 else "metal_dark", kind="raw")
    prop((0.0, 0.0, 0.0), (count * width, depth, height))


def build_avionics():
    rng = random.Random(81)
    (f0, f1), (r0, r1), (u0, u1) = ROOMS["avionics"]
    with section("avionics"):
        with placed((9.15, r0, 0.0)):
            rack_bank(3, rng, True)
        with placed((12.15, r1, 0.0), forward=(-1, 0, 0)):
            rack_bank(3, rng, False)
        # Floor edging in front of the racks.
        for side in (-1, 1):
            box((9.15, side * 0.93, -0.004), (12.15, side * 0.87, 0.001), "hazard", kind="raw")
    note_component("avionics", "avionics", (10.65, r0 + 0.28, 1.0), (10.65, -0.25, 0.0), (0, -1, 0), (3.0, 0.55, 2.05),
                   note="the flight computer racks on the port side of the passage")
    note_station("security_bridge", "security", (12.15, 0.55, 0.0), (-1, 0, 0), (12.15, 0.55, 0.0), note="a standing post by the bridge door")


# ----------------------------------------------------------------------------------------------
# Crew quarters and mess.
# ----------------------------------------------------------------------------------------------

def bunk_bay(length, rng, number):
    """Two berths, one over the other, between partitions. Local origin on the floor at the wall;
    local F runs along the wall, local R is out into the room."""
    depth = 0.95
    for f in (0.0, length):
        box((f - 0.03, 0.0, 0.0), (f + 0.03, depth, 2.25), "interior_panel", kind="hard")
    box((0.0, 0.0, 2.19), (length, depth, 2.25), "interior_panel", kind="trim")
    for level, u in enumerate((0.32, 1.30)):
        box((0.03, 0.0, u), (length - 0.03, depth, u + 0.09), "metal_dark", kind="trim")
        box((0.03, depth - 0.03, u + 0.09), (length - 0.03, depth, u + 0.21), "metal_dark", kind="trim")
        box((0.08, 0.05, u + 0.09), (length - 0.08, depth - 0.06, u + 0.22), "seat_fabric", kind="soft")
        box((0.13, 0.14, u + 0.22), (0.52, depth - 0.18, u + 0.31), "interior_panel", kind="soft")
        box((length * 0.52, 0.06, u + 0.215), (length - 0.10, depth - 0.07, u + 0.265), "hull_secondary", kind="soft")
        box((length * 0.52, 0.06, u + 0.265), (length * 0.52 + 0.22, depth - 0.07, u + 0.285), "hull_accent", kind="soft")
        # Reading light, a shelf and a small screen at the head; a curtain on its rail.
        box((0.06, 0.012, u + 0.66), (0.44, 0.13, u + 0.70), "metal_dark", kind="trim")
        lamp("bunk", "light_white", (0.10, 0.03, u + 0.652), (0.40, 0.11, u + 0.66))
        box((length - 0.62, 0.012, u + 0.42), (length - 0.20, 0.035, u + 0.72), "metal_dark", kind="trim")
        box((length - 0.59, 0.035, u + 0.50), (length - 0.23, 0.038, u + 0.70), "screen", kind="raw")
        pipe([V(0.04, depth - 0.015, u + 0.86), V(length - 0.04, depth - 0.015, u + 0.86)], 0.012, "metal_bare", n=6, kind="raw")
        folds = 5
        for k in range(folds):
            x = 0.05 + k * 0.075
            box((x, depth - 0.035 - (k % 2) * 0.02, u + 0.20), (x + 0.07, depth + 0.005 - (k % 2) * 0.02, u + 0.86), "hull_secondary", kind="soft")
        BUNKS.append({"name": f"bunk_{number}_{'upper' if level else 'lower'}", "point": point_dict(world((length / 2, depth + 0.35, 0.0))),
                      "bed": rounded(world((length / 2, depth / 2, u + 0.22))), "faces": rounded(world_dir((0, -1, 0)))})
    for k in range(2):
        x0 = 0.06 + k * (length / 2 - 0.03)
        box((x0, depth - 0.02, 0.04), (x0 + length / 2 - 0.09, depth + 0.004, 0.29), "interior_panel", kind="trim")
        box((x0 + length / 4 - 0.14, depth + 0.004, 0.19), (x0 + length / 4 + 0.05, depth + 0.024, 0.22), "metal_bare", kind="fine")
    # A ladder up to the top berth, on the far partition.
    for x in (length - 0.40, length - 0.09):
        pipe([V(x, depth + 0.035, 0.05), V(x, depth + 0.035, 1.72)], 0.016, "metal_bare", n=6, kind="raw")
    for k in range(5):
        pipe([V(length - 0.40, depth + 0.035, 0.30 + k * 0.30), V(length - 0.09, depth + 0.035, 0.30 + k * 0.30)], 0.013, "metal_bare", n=6, kind="raw")
    prop((-0.03, 0.0, 0.0), (length + 0.03, depth + 0.04, 2.25))


def build_quarters():
    rng = random.Random(82)
    (f0, f1), (r0, r1), (u0, u1) = ROOMS["quarters"]
    with section("quarters"):
        # Three double bunks along the port wall: six berths.
        for number, start in enumerate((1.58, 3.71, 5.84)):
            with placed((start, r0, 0.0)):
                bunk_bay(2.05, rng, number + 1)
        # Lockers along the starboard wall, aft: one each.
        for k in range(6):
            locker((1.50 + k * 0.46, r1 - 0.50, 0.0), (1.50 + (k + 1) * 0.46 - 0.01, r1, 2.0), 1, -1)
        prop((1.50, r1 - 0.50, 0.0), (4.26, r1, 2.0))
        # The mess: a table with a bench along the wall and three stools on the aisle side.
        t0, t1, tr0, tr1 = 4.95, 6.95, 1.22, 2.12
        box((t0, tr0, 0.72), (t1, tr1, 0.76), "interior_panel", kind="hard")
        box((t0 - 0.012, tr0 - 0.012, 0.69), (t1 + 0.012, tr1 + 0.012, 0.725), "hull_accent", kind="trim")
        for f in (t0 + 0.35, t1 - 0.35):
            cyl((f, (tr0 + tr1) / 2, 0.02), (f, (tr0 + tr1) / 2, 0.70), 0.06, "metal_bare", n=12)
            cyl((f, (tr0 + tr1) / 2, 0.0), (f, (tr0 + tr1) / 2, 0.03), 0.24, "metal_dark", n=16)
        prop((t0, tr0, 0.0), (t1, tr1, 0.76))
        box((t0 - 0.15, r1 - 0.50, 0.0), (t1 + 0.15, r1, 0.40), "interior_dark", kind="hard")
        box((t0 - 0.13, r1 - 0.49, 0.40), (t1 + 0.13, r1 - 0.04, 0.47), "seat_fabric", kind="soft")
        for k in range(3):
            a = t0 - 0.13 + k * (t1 - t0 + 0.26) / 3
            box((a + 0.02, r1 - 0.10, 0.50), (a + (t1 - t0 + 0.26) / 3 - 0.02, r1 - 0.02, 1.02), "seat_fabric", kind="soft")
        prop((t0 - 0.15, r1 - 0.50, 0.0), (t1 + 0.15, r1, 0.47))
        for f in (t0 + 0.30, (t0 + t1) / 2, t1 - 0.30):
            cyl((f, 0.82, 0.0), (f, 0.82, 0.03), 0.17, "metal_dark", n=14)
            cyl((f, 0.82, 0.03), (f, 0.82, 0.42), 0.04, "metal_bare", n=10)
            cyl((f, 0.82, 0.42), (f, 0.82, 0.48), 0.17, "seat_fabric", n=16, kind="soft")
            prop((f - 0.17, 0.65, 0.0), (f + 0.17, 0.99, 0.48))
        # Things left on the table.
        for f, r in ((5.35, 1.50), (6.10, 1.86), (6.55, 1.45)):
            cyl((f, r, 0.76), (f, r, 0.86), 0.04, "hull_primary" if f < 6 else "hull_accent", n=10)
        box((5.60, 1.55, 0.76), (5.98, 1.82, 0.775), "metal_dark", kind="trim")
        box((5.63, 1.58, 0.775), (5.95, 1.79, 0.778), "screen", kind="raw")
        # A screen on the wall over the bench.
        box((5.35, r1 - 0.06, 1.25), (6.55, r1 - 0.02, 1.90), "metal_dark", kind="trim")
        box((5.40, r1 - 0.064, 1.30), (6.50, r1 - 0.06, 1.85), "screen", kind="raw")
        # The galley, against the forward wall: counter, sink, dispenser, cupboards over.
        g0 = f1 - 0.58
        box((g0, 0.98, 0.0), (f1, r1, 0.86), "interior_dark", kind="hard")
        box((g0 - 0.02, 0.96, 0.86), (f1, r1, 0.90), "metal_bare", kind="hard")
        for k in range(4):
            a = 1.0 + k * 0.47
            box((g0 - 0.02, a + 0.01, 0.10), (g0, a + 0.45, 0.82), "interior_panel", kind="trim")
            box((g0 - 0.04, a + 0.36, 0.44), (g0 - 0.02, a + 0.39, 0.60), "metal_bare", kind="fine")
        box((g0 + 0.10, 1.30, 0.895), (f1 - 0.10, 1.80, 0.905), "armor_dark", kind="raw")
        pipe([V(f1 - 0.07, 1.55, 0.90), V(f1 - 0.07, 1.55, 1.12), V(f1 - 0.22, 1.55, 1.12), V(f1 - 0.22, 1.55, 1.07)], 0.016, "metal_bare", n=6)
        box((g0 + 0.12, 2.15, 0.90), (f1 - 0.04, 2.60, 1.32), "interior_panel", kind="hard")
        box((g0 + 0.115, 2.20, 1.10), (g0 + 0.12, 2.55, 1.28), "screen", kind="raw")
        box((g0 + 0.10, 2.25, 0.92), (g0 + 0.12, 2.50, 1.04), "armor_dark", kind="raw")
        box((f1 - 0.36, 0.98, 1.46), (f1, r1, 2.06), "interior_dark", kind="hard")
        for k in range(4):
            a = 1.0 + k * 0.47
            box((f1 - 0.38, a + 0.01, 1.49), (f1 - 0.36, a + 0.45, 2.03), "interior_panel", kind="trim")
        box((f1 - 0.34, 1.05, 1.44), (f1 - 0.06, r1 - 0.1, 1.46), "metal_dark", kind="raw")
        lamp("cabin", "light_white", (f1 - 0.30, 1.15, 1.434), (f1 - 0.10, r1 - 0.2, 1.44))
        prop((g0 - 0.02, 0.96, 0.0), (f1, r1, 0.90))
        prop((f1 - 0.38, 0.98, 1.46), (f1, r1, 2.06))
        # On the aft wall, port of the door: the duty board and an extinguisher.
        box((f0, -1.85, 1.15), (f0 + 0.04, -0.98, 1.80), "metal_dark", kind="trim")
        box((f0 + 0.04, -1.80, 1.20), (f0 + 0.044, -1.03, 1.75), "screen", kind="raw")
        cyl((f0 + 0.10, -1.30, 0.30), (f0 + 0.10, -1.30, 0.78), 0.07, "hull_accent", n=14)
        cyl((f0 + 0.10, -1.30, 0.78), (f0 + 0.10, -1.30, 0.86), 0.028, "metal_dark", n=10)
    NOTES["quarters"] = {"berths": 6, "lockers": 6, "table_seats": 6}
    # Where the crew sit to eat and talk off watch: the three stools on the aisle side (the bench is behind the table),
    # each with the aisle point it is taken from; and where one stands at the galley counter.
    NOTES["mess"] = [{"name": f"stool_{k + 1}", "seat": {"f": f, "r": 0.82, "u": 0.0}, "stand": {"f": f, "r": 0.30, "u": 0.0}, "faces": [0.0, 1.0, 0.0]}
                     for k, f in enumerate((t0 + 0.30, (t0 + t1) / 2, t1 - 0.30))]
    NOTES["galley"] = {"stand": {"f": round(g0 - 0.45, 3), "r": 1.60, "u": 0.0}, "faces": [1.0, 0.0, 0.0]}


# ----------------------------------------------------------------------------------------------
# Midships hall, with the dorsal gunner's station under the turret ring.
# ----------------------------------------------------------------------------------------------

def gunner_station(name, seat, facing, rng, floor_u, turret):
    """A gunner's seat and console. `seat` is the floor point under the seat; the console stands
    0.75 m further along `facing`."""
    f = Vector(facing)
    side = Vector((-f[1], f[0], 0.0))
    with placed(seat, forward=facing):
        box((-0.42, -0.32, 0.0), (0.36, 0.32, 0.06), "metal_dark", kind="trim")
        with placed((0.0, 0.0, 0.06)):
            pilot_seat(stick=False)
            seat_collider()
    with placed(Vector(seat) + f * 1.30, forward=-f):
        gunner_console(rng)
    stand = Vector(seat) - side * 0.85 if name == "gunner_dorsal" else Vector(seat) + side * 0.85
    note_station(name, "gunner", seat, facing, stand, note=f"works the {turret} turret")


def build_hall():
    rng = random.Random(83)
    (f0, f1), (r0, r1), (u0, u1) = ROOMS["hall"]
    t = TURRET_DORSAL
    with section("hall"):
        gunner_station("gunner_dorsal", (t["f"], 1.70, 0.0), (0, 1, 0), rng, 0.0, "dorsal")
        # The turret trunk in the ceiling over the aisle: a ring with a hatch, and its feed chute down the wall.
        with placed((t["f"], 0.0, u1)):
            revolve((0, 0, 0), (0, 0, -1), [(-0.02, 0.86), (0.20, 0.86), (0.26, 0.78), (0.26, 0.62), (-0.02, 0.62)],
                    ["metal_dark", "metal_bare", "metal_bare", "metal_dark", "metal_dark"], n=36, loop=True)
            revolve((0, 0, 0), (0, 0, -1), [(-0.02, 0.62), (0.16, 0.62), (0.19, 0.56), (0.19, 0.0)], "hull_secondary", n=36)
            box((-0.42, -0.04, -0.23), (0.42, 0.04, -0.19), "metal_dark", kind="trim")
            cyl((0, 0, -0.26), (0, 0, -0.19), 0.10, "metal_bare", n=14)
            bolt_circle((0, 0, -0.20), (0, 0, -1), 0.82, 14, size=0.02)
            for i in range(4):
                a = math.pi / 4 + math.pi / 2 * i
                box((math.cos(a) * 0.72 - 0.06, math.sin(a) * 0.72 - 0.06, -0.275), (math.cos(a) * 0.72 + 0.06, math.sin(a) * 0.72 + 0.06, -0.26), "hazard", kind="raw")
        box((t["f"] - 0.16, 0.86, u1 - 0.22), (t["f"] + 0.16, r1 - 0.02, u1 - 0.02), "metal_dark", kind="trim")
        box((t["f"] - 0.16, r1 - 0.22, 1.62), (t["f"] + 0.16, r1 - 0.02, u1 - 0.02), "metal_dark", kind="trim")
        # Suit lockers along the starboard wall, aft; a bench in front of them.
        for k in range(4):
            locker((-8.70 + k * 0.56, r1 - 0.60, 0.0), (-8.70 + (k + 1) * 0.56 - 0.01, r1, 2.05), 1, -1, slot="hull_secondary")
        prop((-8.70, r1 - 0.60, 0.0), (-6.46, r1, 2.05))
        # Tool lockers on the port wall, aft of the stair well.
        for k in range(3):
            locker((-8.70 + k * 0.62, r0, 0.0), (-8.70 + (k + 1) * 0.62 - 0.01, r0 + 0.52, 1.95), 1, 1)
        prop((-8.70, r0, 0.0), (-6.84, r0 + 0.52, 1.95))
        # Forward, port: emergency air bottles in clips, a first-aid locker over them.
        for k in range(4):
            f = -1.75 + k * 0.42
            cyl((f, r0 + 0.20, 0.12), (f, r0 + 0.20, 0.92), 0.13, "hull_accent", n=14)
            ball((f, r0 + 0.20, 0.92), 0.13, "hull_accent", n=14, squash=0.7)
            cyl((f, r0 + 0.20, 1.0), (f, r0 + 0.20, 1.08), 0.035, "metal_bare", n=8)
        for u in (0.40, 0.78):
            box((-2.0, r0, u), (-0.25, r0 + 0.36, u + 0.04), "metal_dark", kind="trim")
        box((-2.0, r0, 0.0), (-0.25, r0 + 0.38, 0.10), "metal_dark", kind="trim")
        prop((-2.0, r0, 0.0), (-0.25, r0 + 0.38, 1.1))
        box((-1.55, r0, 1.30), (-0.70, r0 + 0.16, 1.85), "interior_panel", kind="hard")
        box((-1.22, r0 + 0.16, 1.48), (-1.03, r0 + 0.165, 1.67), "light_red", kind="raw")
        box((-1.18, r0 + 0.165, 1.44), (-1.07, r0 + 0.168, 1.71), "interior_panel", kind="raw")
        box((-1.26, r0 + 0.165, 1.52), (-0.99, r0 + 0.168, 1.63), "interior_panel", kind="raw")
        # Forward, starboard: the damage-control board (a big schematic screen) over a bench.
        box((-2.82, r1 - 0.07, 1.02), (-1.48, r1 - 0.012, 1.94), "metal_dark", kind="trim")
        box((-2.76, r1 - 0.074, 1.08), (-1.54, r1 - 0.07, 1.88), "screen", kind="raw")
        box((-2.8, r1 - 0.42, 0.0), (-0.3, r1, 0.42), "interior_dark", kind="hard")
        box((-2.78, r1 - 0.41, 0.42), (-0.32, r1 - 0.03, 0.48), "seat_fabric", kind="soft")
        prop((-2.8, r1 - 0.42, 0.0), (-0.3, r1, 0.48))
        # Deck markings: a lane down the middle.
        for r in (-0.80, 1.05):
            box((f0 + 0.3, r - 0.03, -0.004), (f1 - 0.3, r + 0.03, 0.001), "hazard", kind="raw")


# ----------------------------------------------------------------------------------------------
# Gunnery (lower deck, forward): the ventral gunner's station and the weapons capacitor.
# ----------------------------------------------------------------------------------------------

def weapons_capacitor(rng):
    """A bank of capacitors under a breaker box. Local origin on the floor at the wall; local F
    points into the room."""
    box((0.0, -1.4, 0.0), (0.74, 1.4, 0.14), "metal_dark", kind="hard")
    box((0.72, -1.4, 0.0), (0.75, 1.4, 0.14), "hazard", kind="raw")
    box((0.0, -1.4, 0.14), (0.08, 1.4, 1.62), "interior_dark", kind="trim")
    for k in range(6):
        r = -1.14 + k * 0.456
        cyl((0.38, r, 0.14), (0.38, r, 1.30), 0.195, "hull_secondary", n=18)
        ball((0.38, r, 1.30), 0.195, "hull_secondary", n=18, squash=0.5)
        for u in (0.45, 0.95):
            torus((0.38, r, u), (0, 0, 1), 0.20, 0.022, "hull_accent", n=18, m=4, kind="raw")
        cyl((0.38, r, 1.38), (0.38, r, 1.52), 0.04, "metal_bare", n=8)
        box((0.56, r - 0.06, 0.62), (0.585, r + 0.06, 0.74), "light_green" if rng.random() < 0.8 else "light_red", kind="raw")
    box((0.30, -1.30, 1.50), (0.46, 1.30, 1.56), "hull_accent", kind="trim")
    box((0.05, -1.4, 1.62), (0.70, 1.4, 1.90), "hull_secondary", kind="hard")
    for k in range(7):
        box((0.70, -1.3 + k * 0.4, 1.64), (0.704, -1.1 + k * 0.4, 1.70), "hazard", kind="raw")
    box((0.70, -0.30, 1.72), (0.76, 0.30, 1.87), "metal_dark", kind="trim")
    box((0.76, -0.26, 1.75), (0.764, 0.02, 1.85), "screen", kind="raw")
    cyl((0.76, 0.16, 1.80), (0.86, 0.16, 1.80), 0.02, "metal_bare", n=8)
    cyl((0.86, 0.12, 1.80), (0.86, 0.20, 1.80), 0.03, "light_red", n=10)
    prop((0.0, -1.4, 0.0), (0.75, 1.4, 1.90))


def build_gunnery():
    rng = random.Random(84)
    (f0, f1), (r0, r1), (u0, u1) = ROOMS["gunnery"]
    t = TURRET_VENTRAL
    with section("gunnery"):
        gunner_station("gunner_ventral", (f1 - 1.30, 0.0, L), (1, 0, 0), rng, L, "ventral")
        # The turret trunk: a hatch flush in the floor with a warning ring round it.
        with placed((t["f"], 0.0, L)):
            revolve((0, 0, 0), (0, 0, 1), [(-0.03, 0.92), (0.004, 0.92), (0.004, 0.0)], "metal_dark", n=36)
            revolve((0, 0, 0), (0, 0, 1), [(-0.03, 1.04), (0.002, 1.04), (0.002, 0.94), (-0.03, 0.94)], "hazard", n=36, loop=True, kind="raw")
            for i in range(4):
                a = math.pi / 4 + math.pi / 2 * i
                box((math.cos(a) * 0.72 - 0.07, math.sin(a) * 0.72 - 0.045, 0.004), (math.cos(a) * 0.72 + 0.07, math.sin(a) * 0.72 + 0.045, 0.007), "metal_bare", kind="raw")
            box((-0.30, -0.02, 0.004), (0.30, 0.02, 0.007), "metal_bare", kind="raw")
        with placed((0.80, r1, L), forward=(0, -1, 0)):
            weapons_capacitor(rng)
        note_component("weapons_capacitor", "weapons_capacitor", (0.80, r1 - 0.38, L + 0.95), (0.80, r1 - 1.45, L), (0, 1, 0), (2.8, 0.75, 1.9))
        # Port wall: the magazine, shells in racks, and a hoist rail over it.
        box((-0.6, r0, L), (2.7, r0 + 0.50, L + 0.10), "metal_dark", kind="hard")
        for f in (-0.6, 0.5, 1.6, 2.7):
            box((f - 0.03, r0, L), (f + 0.03, r0 + 0.50, L + 1.85), "metal_dark", kind="trim")
        for level, u in enumerate((0.42, 0.92, 1.42)):
            box((-0.6, r0, L + u - 0.05), (2.7, r0 + 0.50, L + u), "metal_dark", kind="trim")
            for k in range(10):
                f = -0.42 + k * 0.33
                if (k + level) % 7 == 3:
                    continue
                cyl((f, r0 + 0.06, L + u + 0.13), (f, r0 + 0.44, L + u + 0.13), 0.125, "hull_primary" if level != 1 else "hull_secondary", n=14)
                cyl((f, r0 + 0.44, L + u + 0.13), (f, r0 + 0.47, L + u + 0.13), 0.09, "hazard" if level == 0 else "metal_bare", n=12, kind="raw")
        prop((-0.63, r0, L), (2.73, r0 + 0.50, L + 1.85))
        box((-0.9, r0 + 0.74, u1 - 0.16), (4.2, r0 + 0.86, u1 - 0.02), "metal_dark", kind="trim")
        box((1.0, r0 + 0.70, u1 - 0.30), (1.3, r0 + 0.90, u1 - 0.16), "hazard", kind="hard")
        # Forward wall, either side of the gunner's console: fire-control cabinets.
        for side in (-1, 1):
            lo, hi = sorted((side * 1.25, side * 2.45))
            box((f1 - 0.45, lo, L), (f1, hi, L + 1.9), "interior_dark", kind="hard")
            box((f1 - 0.47, lo + 0.05, L + 0.10), (f1 - 0.45, hi - 0.05, L + 1.84), "metal_dark", kind="trim")
            box((f1 - 0.474, lo + 0.14, L + 1.20), (f1 - 0.47, hi - 0.14, L + 1.70), "screen", kind="raw")
            led_row((f1 - 0.47, lo + 0.16, L + 1.05), (0, 0.07, 0), 13, rng, depth_axis=0, sign=-1.0)
            grille((f1 - 0.482, lo + 0.14, L + 0.22), (f1 - 0.47, hi - 0.14, L + 0.80), 2, pitch=0.07)
            prop((f1 - 0.47, lo, L), (f1, hi, L + 1.9))


# ----------------------------------------------------------------------------------------------
# Cargo bay.
# ----------------------------------------------------------------------------------------------

def strapped(lo, hi, slot="hull_secondary", straps=1):
    crate(lo, hi, slot)
    prop(lo, hi)
    for k in range(straps):
        f = lerp(lo[0], hi[0], (k + 1) / (straps + 1))
        box((f - 0.035, lo[1] - 0.012, lo[2]), (f + 0.035, hi[1] + 0.012, hi[2] + 0.012), "rubber", kind="raw")


def build_cargo():
    rng = random.Random(85)
    (f0, f1), (r0, r1), (u0, u1) = ROOMS["cargo"]
    with section("cargo"):
        # Cargo along the starboard wall, and aft on the port side; drums forward.
        strapped((-9.60, 1.40, L), (-8.20, 2.60, L + 1.20), straps=2)
        strapped((-9.40, 1.62, L + 1.20), (-8.50, 2.50, L + 1.86), slot="hull_accent")
        strapped((-8.00, 1.50, L), (-6.90, 2.60, L + 0.90), slot="interior_panel")
        strapped((-6.70, 1.35, L), (-5.30, 2.60, L + 1.30), straps=2)
        strapped((-6.50, 1.60, L + 1.30), (-5.60, 2.50, L + 1.95), slot="interior_panel")
        strapped((-5.10, 1.60, L), (-4.20, 2.60, L + 0.80), slot="hull_accent")
        strapped((-4.00, 1.70, L), (-3.30, 2.60, L + 1.10))
        strapped((-10.70, -2.60, L), (-9.30, -1.50, L + 1.10), straps=2)
        strapped((-9.10, -2.60, L), (-8.00, -1.70, L + 0.80), slot="interior_panel")
        strapped((-5.20, -2.52, L), (-4.45, -1.78, L + 0.66), slot="hull_accent")
        for k, (f, r) in enumerate(((-2.75, 2.28), (-2.12, 2.30), (-2.44, 1.78))):
            cyl((f, r, L), (f, r, L + 0.92), 0.28, "hull_primary" if k != 1 else "hull_accent", n=18)
            for u in (0.30, 0.62):
                torus((f, r, L + u), (0, 0, 1), 0.285, 0.018, "metal_dark", n=18, m=4, kind="raw")
            cyl((f + 0.12, r, L + 0.92), (f + 0.12, r, L + 0.95), 0.05, "metal_dark", n=8, kind="raw")
        prop((-3.05, 1.5, L), (-1.82, 2.6, L + 0.92))
        # Tie-down rings let into the floor, in a grid.
        for f in breaks_floor(RAMP_HINGE_F + 0.9, f1 - 0.9, 1.2):
            for r in (-1.8, -0.6, 0.6, 1.8):
                revolve((f, r, L), (0, 0, 1), [(-0.004, 0.085), (0.002, 0.085), (0.002, 0.055), (-0.004, 0.055)], "metal_bare", n=12, loop=True, kind="raw")
                box((f - 0.014, r - 0.05, L - 0.002), (f + 0.014, r + 0.05, L + 0.003), "metal_dark", kind="raw")
        # An overhead crane rail down the middle of the bay, with its trolley and hook over the ramp.
        box((f0 + 0.2, -0.07, u1 - 0.20), (f1 - 0.3, 0.07, u1 - 0.02), "metal_dark", kind="trim")
        box((f0 + 0.2, -0.13, u1 - 0.23), (f1 - 0.3, 0.13, u1 - 0.20), "metal_dark", kind="trim")
        tf = -13.2
        box((tf - 0.28, -0.20, u1 - 0.40), (tf + 0.28, 0.20, u1 - 0.23), "hazard", kind="hard")
        pipe([V(tf, 0, u1 - 0.40), V(tf, 0, u1 - 0.66)], 0.022, "metal_bare", n=6)
        pipe([V(tf, 0, u1 - 0.66), V(tf + 0.07, 0, u1 - 0.74), V(tf, 0, u1 - 0.82), V(tf - 0.07, 0, u1 - 0.76)], 0.02, "metal_dark", n=6)
        # The ramp's control panel on the starboard wall by the hinge; floods on the header.
        box((-10.95, r1 - 0.07, L + 1.10), (-10.60, r1 - 0.03, L + 1.62), "metal_dark", kind="trim")
        box((-10.91, r1 - 0.075, L + 1.36), (-10.64, r1 - 0.07, L + 1.58), "screen", kind="raw")
        box((-10.90, r1 - 0.078, L + 1.16), (-10.80, r1 - 0.07, L + 1.26), "light_red", kind="raw")
        box((-10.75, r1 - 0.078, L + 1.16), (-10.65, r1 - 0.07, L + 1.26), "light_green", kind="raw")
        for r in (-1.7, 1.7):
            box((f0 + 0.03, r - 0.30, u1 - 0.30), (f0 + 0.12, r + 0.30, u1 - 0.06), "metal_dark", kind="trim")
            lamp("ramp_flood", "light_white", (f0 + 0.12, r - 0.25, u1 - 0.26), (f0 + 0.128, r + 0.25, u1 - 0.10))
        # Lane markings.
        for r in (-0.92, 1.25):
            box((RAMP_HINGE_F + 0.3, r - 0.03, L - 0.004), (f1 - 0.3, r + 0.03, L + 0.001), "hazard", kind="raw")
    note_station("security_ramp", "security", (-10.45, 1.95, L), (-1, 0, 0), (-10.45, 1.95, L), note="a standing post at the head of the ramp")
    NOTES["cargo_floor"] = {"f": [RAMP_HINGE_F, f1], "r": [r0, r1], "u": [L, u1],
                            "note": "the clear lane is the middle 2.5 m; cargo is stowed along the starboard wall and aft to port"}


def breaks_floor(lo, hi, step):
    count = max(1, int(round((hi - lo) / step)))
    return [lo + (hi - lo) * i / count for i in range(count + 1)]
