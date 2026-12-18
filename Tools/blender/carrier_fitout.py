"""Fits out the Bastion's rooms: the bridge in the island, flight control over the hangar, the
gallery, the crew's quarters, the pilots' ready room, the lobby, the armoury and the deck stores
with their carts. (Engineering is in carrier_engineering.py.)"""

from carrier_kit import *                                        # noqa: F401,F403
from carrier_plan import *                                       # noqa: F401,F403
from carrier_machines import rack_bank, bunk_bay, strapped
from carrier_rooms import FC_WINDOWS, stair_hole, rail

# The three flight displays the game draws on (as on the Wyvern and the Halcyon). Each is one flat
# rectangle, 1.6 : 1, that squarely faces the pilot's eye: its middle lies `distance` metres from
# the eye along the line `azimuth` degrees right of straight ahead and `down` degrees below the
# horizon. The window sill ahead is 12.4 degrees down and the game's picture (84 degrees across,
# 16:9) ends 26.9 degrees down: the displays fill the space between.
DISPLAY_SPECS = {   # slot: (azimuth, down, distance of the panel face from the eye, height of the picture)
    "display_left": (-21.0, 20.6, 1.68, 0.25),
    "display_centre": (0.0, 20.3, 1.65, 0.34),
    "display_right": (21.0, 20.6, 1.68, 0.25),
}


def note_post(name, role, stand, faces, note=""):
    """A standing post (a guard): no seat."""
    entry = {"name": name, "role": role, "stand": point_dict(stand), "faces": rounded(faces)}
    if note:
        entry["note"] = note
    STATIONS.append(entry)


def seat_at(point, facing, name=None, role=None, stand=None, stick=False, note=""):
    """A flight seat on a low plinth at a floor point (ship space), with its collider and, if
    named, its entry in the report."""
    with placed(point, forward=facing):
        box((-0.42, -0.32, 0.0), (0.36, 0.32, 0.06), "metal_dark", kind="trim")
        with placed((0.0, 0.0, 0.06)):
            pilot_seat(stick=stick)
            seat_collider()
    if name:
        note_station(name, role, point, facing, stand, note=note)


def console_desk(width, rng, screens=3, depth=0.62):
    """A crew console: a desk with a sloped key panel and a riser of screens. Local origin on the
    floor at the middle of its front (operator's) edge; local F points away from the operator."""
    w = width / 2
    hexa([V(0.0, -w, 0.0), V(0.0, w, 0.0), V(0.0, w, 0.70), V(0.0, -w, 0.70),
          V(depth, -w, 0.0), V(depth, w, 0.0), V(depth, w, 0.80), V(depth, -w, 0.80)], "interior_dark", kind="hard")
    box((-0.02, -w - 0.01, 0.70), (0.02, w + 0.01, 0.74), "hull_accent", kind="trim")
    with placed((depth / 2, 0.0, 0.752), forward=(0.0, 1.0, 0.0), up=(-0.16, 0.0, 1.0)):
        box((-w + 0.05, -depth / 2 + 0.05, -0.01), (w - 0.05, depth / 2 - 0.05, 0.008), "metal_dark", kind="trim")
        switch_bank((-w + 0.10, -0.20, 0.0), (-0.28, 0.20, 0.008), 6, max(3, int((w - 0.38) / 0.07)), rng)
        box((-0.22, -0.16, 0.008), (0.22, 0.18, 0.012), "screen", kind="raw")
        switch_bank((0.28, -0.20, 0.0), (w - 0.10, 0.20, 0.008), 6, max(3, int((w - 0.38) / 0.07)), rng)
    box((depth - 0.04, -w, 0.80), (depth + 0.06, w, 0.86), "metal_dark", kind="trim")
    for k in range(screens):
        y = (k - (screens - 1) / 2) * (2 * w - 0.5) / max(screens, 1) * (1.0 if screens > 1 else 0.0)
        with placed((depth - 0.02, y, 1.08), forward=(-1.0, 0.0, 0.28), up=(0.28, 0.0, 1.0)):
            mfd(min(0.50, (2 * w - 0.3) / screens - 0.06), 0.40, buttons=6)
    box((depth + 0.01, -w + 0.05, 0.86), (depth + 0.07, w - 0.05, 1.26), "interior_dark", kind="trim")
    prop((0.0, -w, 0.0), (depth + 0.07, w, 1.26))


def bench(length):
    """A bench against a wall: local origin on the floor at the wall, local F along it, local R out."""
    box((0.0, 0.0, 0.40), (length, 0.42, 0.46), "metal_dark", kind="trim")
    box((0.02, 0.03, 0.46), (length - 0.02, 0.40, 0.52), "seat_fabric", kind="soft")
    box((0.02, 0.0, 0.60), (length - 0.02, 0.06, 0.95), "seat_fabric", kind="soft")
    for x in (0.08, length - 0.08):
        box((x - 0.03, 0.03, 0.0), (x + 0.03, 0.39, 0.40), "metal_dark", kind="trim")
    prop((0.0, 0.0, 0.0), (length, 0.42, 0.55))


# ----------------------------------------------------------------------------------------------
# The bridge.
# ----------------------------------------------------------------------------------------------

def build_binnacle(rng):
    """The pilot's binnacle, built in ship space (the displays are placed from the pilot's eye)."""
    faces = {slot: Facet.facing_eye(azimuth, down, distance) for slot, (azimuth, down, distance, _) in DISPLAY_SPECS.items()}
    floor_u = DECK_C
    for slot, face in faces.items():
        h = DISPLAY_SPECS[slot][3]
        w = h * DISPLAY_ASPECT
        face.block(-w / 2 - 0.04, w / 2 + 0.04, -h / 2 - 0.095, h / 2 + 0.028, -0.30, -0.002, "interior_dark", kind="hard")
        face.block(-(w / 2 + 0.016), w / 2 + 0.016, -(h / 2 + 0.07), h / 2 + 0.010, -0.004, BEZEL_OUT, "metal_dark", kind="hard")
        flight_display(face, slot, w, h)
        count = 9 if slot == "display_centre" else 6
        face.keys(spread(-w / 2 + 0.07, w / 2 - 0.07, count), -(h / 2 + 0.038), BEZEL_OUT, rng)
        for x in (-w / 2 + 0.022, w / 2 - 0.022):
            face.knob(x, -(h / 2 + 0.038), BEZEL_OUT, radius=0.011)
        face.block(-w / 2 - 0.04, w / 2 + 0.04, h / 2 + 0.028, h / 2 + 0.040, -0.30, 0.04, "metal_dark", kind="hard")       # hood
    # The desk that carries them: from wall to wall under the windscreen, its top falling toward the pilot.
    f_wall = ROOMS["bridge"][0][1]
    r0, r1 = ROOMS["bridge"][1]
    back = faces["display_centre"].at(0.0, -DISPLAY_SPECS["display_centre"][3] / 2 - 0.095, -0.02)
    f0, top0 = back[0] - 0.02, back[2] - floor_u - 0.02
    hexa([V(f0, r0, floor_u), V(f0, r1, floor_u), V(f0, r1, floor_u + top0), V(f0, r0, floor_u + top0),
          V(f_wall, r0, floor_u), V(f_wall, r1, floor_u), V(f_wall, r1, floor_u + 0.86), V(f_wall, r0, floor_u + 0.86)], "interior_dark", kind="hard")
    box((f0 - 0.02, r0, floor_u + top0 - 0.03), (f0 + 0.02, r1, floor_u + top0 + 0.01), "hull_accent", kind="trim")
    # The pedestal between the pilot's knees, with the gear lever and a key pad on its sloping face.
    hexa([V(f0 - 0.55, SEAT_R - 0.19, floor_u), V(f0 - 0.55, SEAT_R + 0.19, floor_u), V(f0 - 0.30, SEAT_R + 0.16, floor_u + 0.46), V(f0 - 0.30, SEAT_R - 0.16, floor_u + 0.46),
          V(f0, SEAT_R - 0.22, floor_u), V(f0, SEAT_R + 0.22, floor_u), V(f0, SEAT_R + 0.20, floor_u + 0.56), V(f0, SEAT_R - 0.20, floor_u + 0.56)], "interior_dark", kind="hard")
    face = Facet((f0 - 0.43, SEAT_R, floor_u + 0.235), (-0.46, 0.0, 0.25), (0.0, 1.0, 0.0))
    face.slab([(-0.13, -0.18), (0.13, -0.18), (0.115, 0.20), (-0.115, 0.20)], -0.004, 0.006, "metal_dark", kind="hard")
    for y in (0.15, 0.11):
        face.keys(spread(-0.075, 0.075, 4), y, 0.006, rng)
    cyl(face.at(0.0, 0.02, 0.004), face.at(0.0, 0.02, 0.09), 0.009, "metal_bare", n=8)
    cyl(face.at(-0.04, 0.02, 0.094), face.at(0.04, 0.02, 0.094), 0.017, "hazard", n=10)
    for x, slot in ((-0.06, "light_red"), (0.06, "light_green")):
        face.block(x - 0.024, x + 0.024, -0.14, -0.095, 0.004, 0.012, slot, kind="raw")
    NOTES["display_specs"] = {slot: {"azimuth_deg": s[0], "down_deg": s[1], "distance_m": s[2], "height_m": s[3]} for slot, s in DISPLAY_SPECS.items()}
    return f0


def build_bridge():
    rng = random.Random(51)
    (f0, f1), (r0, r1), (u0, u1) = ROOMS["bridge"]
    half = (r1 - r0) / 2
    with section("bridge"), mirrored(False):
        with grouped("dash"):
            desk_f = build_binnacle(random.Random(52))
        cbox((desk_f, r0, u0), (f1, r1, u0 + 0.9), "prop")
        cbox((desk_f - 0.55, SEAT_R - 0.22, u0), (desk_f, SEAT_R + 0.22, u0 + 0.55), "prop")
        with placed((0.0, SEAT_R, u0)):
            # The pilot's seat on its plinth, pedals, and a side console each side.
            box((SEAT_F - 0.46, -0.34, 0.0), (SEAT_F + 0.40, 0.34, SEAT_RISE), "metal_dark", kind="hard")
            with placed((SEAT_F, 0.0, SEAT_RISE)):
                pilot_seat()
            cbox((SEAT_F - 0.46, -0.34, 0.0), (SEAT_F + 0.40, 0.34, 1.3), "prop")
            for side in (-1, 1):
                box((SEAT_F + 0.78, side * 0.12, 0.03), (SEAT_F + 0.82, side * 0.26, 0.24), "metal_bare", kind="trim")
                bar((SEAT_F + 0.80, side * 0.19, 0.04), (SEAT_F + 0.98, side * 0.17, 0.06), 0.03, 0.03, "metal_dark", kind="raw")
                a, b = SEAT_F - 0.50, SEAT_F + 0.92
                c0, c1 = sorted((side * 0.56, side * 1.06))
                hexa([V(a, c0, 0.0), V(a, c1, 0.0), V(a, c1, 0.66), V(a, c0, 0.66), V(b, c0, 0.0), V(b, c1, 0.0), V(b, c1, 0.56), V(b, c0, 0.56)], "interior_dark", kind="hard")
                with placed(((a + b) / 2, side * 0.81, 0.612), forward=(b - a, 0.0, -0.10)):
                    box((-(b - a) / 2 + 0.04, -0.22, -0.01), ((b - a) / 2 - 0.04, 0.22, 0.008), "metal_dark", kind="trim")
                    switch_bank((-(b - a) / 2 + 0.08, -0.18, 0.0), (-0.20, 0.18, 0.008), 6, 5, rng)
                    with placed((0.08, 0.0, 0.0), forward=(0, 0, 1), up=(1, 0, 0)):
                        mfd(0.34, 0.36, buttons=5)
                    switch_bank((0.34, -0.18, 0.0), ((b - a) / 2 - 0.08, 0.18, 0.008), 4, 5, rng)
                prop((a, c0, 0.0), (b, c1, 0.67))
            # Navigator (port) and systems officer (starboard) behind the pilot, facing forward.
            for side in (-1, 1):
                with placed((13.75, side * 1.55, 0.0)):
                    console_desk(1.7, rng)
            # The tactical officer aft on the port side, facing forward; a chart table to starboard of the aisle forward of the door.
            with placed((11.75, -1.55, 0.0)):
                console_desk(1.7, rng, screens=2)
            # Overhead: a switch panel over the pilot's shoulders.
            box((SEAT_F - 0.55, -0.42, u1 - u0 - 0.20), (SEAT_F + 0.15, 0.42, u1 - u0 + 0.02), "interior_dark", kind="hard")
            switch_bank((SEAT_F - 0.50, -0.38, u1 - u0 - 0.14), (SEAT_F + 0.10, 0.38, u1 - u0 - 0.20), 6, 11, rng)
            # Lockers against the aft bulkhead on the port side, a grab handle by the door.
            locker((f0, -half + 0.05, 0.0), (f0 + 0.45, -half + 1.25, 1.92), 0, 1)
            prop((f0, -half + 0.05, 0.0), (f0 + 0.45, -half + 1.25, 1.92))
            handhold((f0 + 0.03, 0.40, 1.10), (f0 + 0.03, 0.40, 1.55), (1, 0, 0), slot="hazard")
        seat_at((13.10, SEAT_R - 1.55, u0), (1, 0, 0), "navigator", "navigator", (13.10, SEAT_R - 0.55, u0))
        seat_at((13.10, SEAT_R + 1.55, u0), (1, 0, 0), "systems", "engineer", (13.10, SEAT_R + 0.55, u0))
        seat_at((11.10, SEAT_R - 1.55, u0), (1, 0, 0), "tactical", "navigator", (11.10, SEAT_R - 0.55, u0), note="the third bridge station: sensors and communications")
        note_station("pilot", "pilot", (SEAT_F, SEAT_R, u0), (1, 0, 0), (SEAT_F - 0.90, SEAT_R, u0),
                     note="seat is the floor point under the seat; the seat stands on a %.2f m plinth" % SEAT_RISE)
    NOTES["stand_by_seat"] = {"f": SEAT_F - 0.90, "r": SEAT_R, "u": u0}


def build_island_hall():
    rng = random.Random(53)
    (f0, f1), (r0, r1), (u0, u1) = ROOMS["island_hall"]
    with section("island_hall"), mirrored(False):
        # Chart lockers aft, a bench under the windows, the guard's post by the bridge door.
        locker((f0, r0 + 0.1, u0), (f0 + 0.45, r0 + 1.3, u0 + 1.92), 0, 1)
        locker((f0, r0 + 1.35, u0), (f0 + 0.45, r0 + 2.55, u0 + 1.92), 0, 1)
        prop((f0, r0 + 0.1, u0), (f0 + 0.45, r0 + 2.55, u0 + 1.92))
        with placed((6.4, r1, u0), forward=(-1, 0, 0)):
            bench(2.4)
        with on_wall((f1 - 0.04, -8.25, u0), (-1, 0, 0)):
            box((-0.30, -0.01, 1.30), (0.30, 0.05, 1.80), "metal_dark", kind="hard")
            box((-0.26, 0.05, 1.40), (0.26, 0.054, 1.76), "screen", kind="raw")
    note_post("security_bridge", "security", (f1 - 0.75, -6.05, u0), (-1, 0, 0), note="stands by the bridge door, back to the bulkhead")


# ----------------------------------------------------------------------------------------------
# Flight control, the gallery, the quarters.
# ----------------------------------------------------------------------------------------------

def plot_table(rng):
    """A plotting table: a lit chart top on a pedestal with a rail of keys. Local origin on the floor at its middle."""
    box((-0.9, -0.5, 0.0), (0.9, 0.5, 0.12), "metal_dark", kind="hard")
    box((-0.7, -0.35, 0.12), (0.7, 0.35, 0.78), "interior_dark", kind="hard")
    box((-1.25, -0.75, 0.78), (1.25, 0.75, 0.90), "metal_dark", kind="hard")
    box((-1.15, -0.65, 0.90), (1.15, 0.65, 0.906), "screen", kind="raw")
    for y in (-0.72, 0.72):
        switch_bank((-1.0, y - 0.03, 0.89), (1.0, y + 0.03, 0.90), 1, 22, rng)
    for x, y in ((-0.6, -0.2), (0.3, 0.25), (0.7, -0.3)):
        box((x - 0.05, y - 0.05, 0.906), (x + 0.05, y + 0.05, 0.94), "hull_accent" if x > 0 else "light_green", kind="raw")
    note_light("plot_table", (0, 0, 1.0), both_sides=False)
    prop((-1.25, -0.75, 0.0), (1.25, 0.75, 0.92))


def build_flight_control():
    rng = random.Random(54)
    (f0, f1), (r0, r1), (u0, u1) = ROOMS["flight_control"]
    with section("flight_control"), mirrored(False):
        # The long desk under the windows: three positions, low screens so the deck stays in view.
        d0, d1 = FC_WINDOWS[0][0] + 0.2, FC_WINDOWS[-1][1] - 0.2
        with placed((0.0, r1, u0)):
            hexa([V(d0, -0.80, 0.0), V(d1, -0.80, 0.0), V(d1, -0.80, 0.74), V(d0, -0.80, 0.74),
                  V(d0, 0.0, 0.0), V(d1, 0.0, 0.0), V(d1, 0.0, 0.86), V(d0, 0.0, 0.86)], "interior_dark", kind="hard")
            box((d0 - 0.01, -0.82, 0.74), (d1 + 0.01, -0.78, 0.78), "hull_accent", kind="trim")
            for f in (-14.6, -10.0, -5.4):
                with placed((f, -0.40, 0.806), forward=(1.0, 0.0, 0.0), up=(0.0, -0.15, 1.0)):
                    box((-1.3, -0.30, -0.01), (1.3, 0.30, 0.008), "metal_dark", kind="trim")
                    switch_bank((-1.25, -0.24, 0.0), (-0.55, 0.24, 0.008), 7, 9, rng)
                    box((-0.45, -0.20, 0.008), (0.45, 0.22, 0.012), "screen", kind="raw")
                    switch_bank((0.55, -0.24, 0.0), (1.25, 0.24, 0.008), 7, 9, rng)
                    cyl((0.0, -0.26, 0.008), (0.0, -0.26, 0.05), 0.03, "light_red", n=10, kind="raw")
            prop((d0, -0.80, 0.0), (d1, 0.0, 0.88))
        for f, name in ((-14.6, None), (-10.0, "flight_control"), (-5.4, None)):
            seat_at((f, r1 - 1.42, u0), (0, 1, 0), name, "pilot" if name else None, (f + 0.85, r1 - 1.55, u0) if name else None,
                    note="the air boss: faces the hangar through flight control's windows")
        with placed((-7.2, -9.2, u0)):
            plot_table(rng)
        # Avionics: a bank of equipment racks across the aft wall.
        with placed((f0, r0 + 5.9, u0), forward=(0, -1, 0)):
            rack_bank(5, rng, True)
        note_component("avionics", "avionics", (f0 + 0.28, r0 + 3.4, u0 + 1.0), (f0 + 1.35, r0 + 3.4, u0), (-1, 0, 0), (0.55, 5.0, 2.05))
        # A status wall on the forward bulkhead: three big screens.
        for k in range(3):
            with on_wall((f1 - 0.03, r0 + 0.8 + k * 1.2, u0), (-1, 0, 0)):
                box((-0.55, -0.01, 1.15), (0.55, 0.05, 1.95), "metal_dark", kind="hard")
                box((-0.50, 0.05, 1.20), (0.50, 0.054, 1.90), "screen", kind="raw")
    # The two gunners, against the port wall, facing outboard.
    for name, f, turret in (("gunner_a", -15.0, "dorsal"), ("gunner_b", -11.6, "ventral")):
        seat = (f, r0 + 1.36, u0)
        with section("flight_control"), mirrored(False):
            seat_at(seat, (0, -1, 0))
            with placed((f, r0, u0), forward=(0, 1, 0)):
                gunner_console(rng)
        note_station(name, "gunner", seat, (0, -1, 0), (f + 0.95, r0 + 2.2, u0), note=f"works the {turret} turret")


def build_gallery():
    rng = random.Random(55)
    (f0, f1), (r0, r1), (u0, u1) = ROOMS["gallery"]
    with section("gallery"), mirrored(False):
        # A leaning rail inside the arches, benches against the aft wall, lockers in the nook behind the stairs.
        for a, b in [(-0.9 + k * 2.45, 1.35 + k * 2.45) for k in range(4)]:
            pipe([V(a + 0.05, r1 - 0.10, u0 + 1.12), V(b - 0.05, r1 - 0.10, u0 + 1.12)], 0.028, "metal_bare", n=8)
            for f in (a + 0.12, b - 0.12):
                pipe([V(f, r1 - 0.10, u0 + 1.12), V(f, r1 - 0.01, u0 + 1.02)], 0.018, "metal_dark", n=6, kind="raw")
        with placed((f0, r0 + 3.6, u0), forward=(0, -1, 0)):
            bench(2.4)
        hole = stair_hole(S1)
        for k in range(3):
            a = hole[1] + 0.35 + k * 0.62
            locker((a, r0, u0), (a + 0.6, r0 + 0.5, u0 + 1.95), 1, 1)
        prop((hole[1] + 0.35, r0, u0), (hole[1] + 2.21, r0 + 0.5, u0 + 1.95))
        sign("FLIGHT DECK BELOW", (3.9, r1 - 0.03, u0 + 2.46), (0, -1, 0), 0.02, "hazard", depth=0.005, sink=0.004)


def build_quarters():
    rng = random.Random(56)
    (f0, f1), (r0, r1), (u0, u1) = ROOMS["quarters"]
    with section("quarters"), mirrored(False):
        number = 1
        for k in range(3):                                                # three bays of berths along the port wall
            with placed((f0 + 0.25 + k * 2.12, r0, u0), forward=(1, 0, 0)):
                bunk_bay(2.05, rng, number)
            number += 1
        for k in range(2):                                                # two more across the forward wall
            with placed((f1, r0 + 1.9 + k * 2.12, u0), forward=(0, 1, 0)):
                bunk_bay(2.05, rng, number)
            number += 1
        # Lockers along the starboard wall, a table with two benches.
        for k in range(9):
            a = f0 + 1.3 + k * 0.56
            locker((a, r1 - 0.5, u0), (a + 0.54, r1, u0 + 1.95), 1, -1)
        prop((f0 + 1.3, r1 - 0.5, u0), (f0 + 1.3 + 9 * 0.56, r1, u0 + 1.95))
        with placed((12.6, -7.6, u0)):
            box((-0.9, -0.42, 0.72), (0.9, 0.42, 0.76), "interior_panel", kind="hard")
            cyl((0, 0, 0.0), (0, 0, 0.72), 0.07, "metal_dark", n=10)
            prism(ngon(0.36, 0.0, n=8), (0, 0, 0.03), "metal_dark", kind="trim")
            for side in (-1, 1):
                box((-0.8, side * 0.60, 0.42), (0.8, side * 0.90, 0.46), "seat_fabric", kind="soft")
                for x in (-0.6, 0.6):
                    cyl((x, side * 0.75, 0.0), (x, side * 0.75, 0.42), 0.035, "metal_dark", n=8)
            box((-0.2, -0.1, 0.76), (0.1, 0.12, 0.80), "hull_accent", kind="trim")
            prop((-0.9, -0.9, 0.0), (0.9, 0.9, 0.78))
    NOTES["quarters"] = {"berths": len(BUNKS), "lockers": 9, "note": "five bays of two berths: the three fighter pilots and six crew, one spare"}


# ----------------------------------------------------------------------------------------------
# Deck A: the ready room, the lobby, the armoury, the deck stores.
# ----------------------------------------------------------------------------------------------

def build_ready_room():
    rng = random.Random(57)
    (f0, f1), (r0, r1), (u0, u1) = ROOMS["ready_room"]
    with section("ready_room"), mirrored(False):
        # The briefing wall aft: one big screen and two small ones; three seats facing it.
        with on_wall((f0 + 0.03, (r0 + r1) / 2, u0), (1, 0, 0)):
            box((-1.5, -0.01, 0.95), (1.5, 0.07, 2.25), "metal_dark", kind="hard")
            box((-1.42, 0.07, 1.03), (1.42, 0.075, 2.17), "screen", kind="raw")
            for x in (-2.3, 2.3):
                box((x - 0.5, -0.01, 1.2), (x + 0.5, 0.05, 1.9), "metal_dark", kind="hard")
                box((x - 0.45, 0.05, 1.25), (x + 0.45, 0.054, 1.85), "screen", kind="raw")
            box((-1.5, -0.01, 0.78), (1.5, 0.16, 0.86), "interior_dark", kind="trim")
            switch_bank((-1.4, 0.02, 0.85), (1.4, 0.14, 0.86), 1, 30, rng)
        # Flight-gear lockers along the port wall, helmets on a shelf over a bench forward.
        for k in range(6):
            a = f0 + 3.3 + k * 0.72
            locker((a, r0, u0), (a + 0.7, r0 + 0.55, u0 + 2.0), 1, 1, slot="hull_secondary")
        prop((f0 + 3.3, r0, u0), (f0 + 3.3 + 6 * 0.72, r0 + 0.55, u0 + 2.0))
        with placed((f1, r0 + 0.8, u0), forward=(0, 1, 0)):
            bench(3.0)
            box((0.1, 0.0, 1.55), (2.9, 0.34, 1.59), "metal_dark", kind="trim")
            for k in range(4):
                ball((0.5 + k * 0.65, 0.17, 1.74), 0.15, "hull_primary" if k != 1 else "hull_accent", n=14, squash=1.0)
                box((0.5 + k * 0.65 - 0.11, 0.26, 1.70), (0.5 + k * 0.65 + 0.11, 0.30, 1.78), "glass", kind="raw")
        # A map table by the door.
        with placed((-11.0, -6.3, u0)):
            box((-0.7, -0.45, 0.0), (0.7, 0.45, 0.84), "interior_dark", kind="hard")
            box((-0.75, -0.5, 0.84), (0.75, 0.5, 0.90), "metal_dark", kind="hard")
            box((-0.66, -0.42, 0.90), (0.66, 0.42, 0.905), "screen", kind="raw")
            prop((-0.75, -0.5, 0.0), (0.75, 0.5, 0.9))
    for k, r in enumerate((-9.9, -8.3, -6.7), 1):
        with section("ready_room"), mirrored(False):
            seat_at((-14.4, r, u0), (-1, 0, 0))
        note_station(f"ready_{k}", "pilot", (-14.4, r, u0), (-1, 0, 0), (-13.3, r, u0), note=f"fighter pilot {k}: waits here for bay {k}")


def build_lobby():
    rng = random.Random(58)
    (f0, f1), (r0, r1), (u0, u1) = ROOMS["lobby"]
    with section("lobby"), mirrored(False):
        # The duty desk by the hangar door, with its screen; benches along the aft wall; a rack of deck suits.
        with placed((6.3, -6.4, u0), forward=(-1, 0, 0)):
            box((0.0, -0.9, 0.0), (0.55, 0.9, 1.05), "interior_dark", kind="hard")
            box((-0.06, -0.95, 1.05), (0.60, 0.95, 1.10), "metal_dark", kind="hard")
            box((0.10, -0.5, 1.10), (0.16, 0.1, 1.42), "metal_dark", kind="trim")
            box((0.16, -0.46, 1.14), (0.164, 0.06, 1.38), "screen", kind="raw")
            box((-0.004, -0.6, 0.35), (0.0, 0.6, 0.75), "hazard", kind="raw")
            prop((0.0, -0.9, 0.0), (0.55, 0.9, 1.1))
        with placed((f0, r0 + 4.4, u0), forward=(0, -1, 0)):
            bench(2.6)
        for k in range(4):
            a = f0 + 0.2
            box((a, r1 - 2.6 + k * 0.6, u0 + 1.72), (a + 0.05, r1 - 2.6 + k * 0.6 + 0.5, u0 + 1.78), "metal_dark", kind="raw")
            box((a + 0.02, r1 - 2.55 + k * 0.6, u0 + 0.75), (a + 0.20, r1 - 2.15 + k * 0.6, u0 + 1.72), "hull_accent" if k % 2 else "hazard", kind="soft")
        sign("WELCOME ABOARD", (f0 + 0.03, -6.2, u0 + 2.2), (1, 0, 0), 0.02, "pad_paint", depth=0.005, sink=0.004)
    note_post("security_hangar_door", "security", (5.3, -5.5, u0), (-1, 0, 0), note="stands inside the lobby beside the hangar door")


def rifle_rack(count):
    """A wall rack of carbines standing upright. Local origin on the floor at the wall; local F along it, local R out."""
    box((0.0, 0.0, 0.25), (count * 0.22 + 0.1, 0.30, 0.33), "metal_dark", kind="trim")
    box((0.0, 0.0, 1.15), (count * 0.22 + 0.1, 0.12, 1.22), "metal_dark", kind="trim")
    box((0.0, 0.0, 0.25), (count * 0.22 + 0.1, 0.03, 1.60), "interior_dark", kind="trim")
    for k in range(count):
        x = 0.16 + k * 0.22
        box((x - 0.03, 0.08, 0.33), (x + 0.03, 0.24, 0.62), "armor_dark", kind="trim")          # stock
        box((x - 0.035, 0.07, 0.62), (x + 0.035, 0.20, 0.95), "metal_dark", kind="trim")         # receiver
        box((x - 0.025, 0.20, 0.66), (x + 0.025, 0.27, 0.86), "hull_accent" if k % 3 == 0 else "armor_dark", kind="raw")   # magazine
        cyl((x, 0.12, 0.95), (x, 0.12, 1.42), 0.016, "metal_dark", n=6, kind="raw")
        box((x - 0.02, 0.09, 1.0), (x + 0.02, 0.15, 1.2), "armor_dark", kind="raw")
    prop((0.0, 0.0, 0.0), (count * 0.22 + 0.1, 0.32, 1.6))


def build_armoury():
    rng = random.Random(59)
    (f0, f1), (r0, r1), (u0, u1) = ROOMS["armoury"]
    cage_f = 13.0
    with section("armoury"), mirrored(False):
        # The security post: a desk facing the door, a monitor wall behind it.
        with placed((11.4, -9.6, u0), forward=(0, -1, 0)):
            console_desk(1.8, rng, screens=3)
        seat_f, seat_r = 11.4, -8.9
        # The cage: a mesh partition with a gate standing open, weapons behind it.
        for a, b in ((r0, -8.4), (-6.9, r1)):
            box((cage_f - 0.03, a, u0), (cage_f + 0.03, b, u0 + 0.12), "metal_dark", kind="trim")
            box((cage_f - 0.03, a, u1 - 0.12), (cage_f + 0.03, b, u1), "metal_dark", kind="trim")
            for r in breaks(a, b, 0.75):
                box((cage_f - 0.03, r - 0.03, u0), (cage_f + 0.03, r + 0.03, u1), "metal_dark", kind="trim")
            for r in breaks(a + 0.02, b - 0.02, 0.125)[1:-1]:
                box((cage_f - 0.008, r - 0.008, u0 + 0.12), (cage_f + 0.008, r + 0.008, u1 - 0.12), "metal_bare", kind="raw")
            for u in breaks(u0 + 0.12, u1 - 0.12, 0.25)[1:-1]:
                box((cage_f - 0.008, a, u - 0.008), (cage_f + 0.008, b, u + 0.008), "metal_bare", kind="raw")
            cbox((cage_f - 0.04, a, u0), (cage_f + 0.04, b, u1), "wall")
        box((cage_f - 0.03, -8.4, u0 + 2.2), (cage_f + 0.03, -6.9, u1), "metal_dark", kind="trim")
        g0, g1 = cage_f + 0.02, cage_f + 1.42                                 # the gate, swung open into the cage
        for lo, hi in (((g0, -8.43, u0 + 0.04), (g1, -8.37, u0 + 0.12)), ((g0, -8.43, u0 + 2.12), (g1, -8.37, u0 + 2.2)),
                       ((g0, -8.43, u0 + 0.04), (g0 + 0.06, -8.37, u0 + 2.2)), ((g1 - 0.06, -8.43, u0 + 0.04), (g1, -8.37, u0 + 2.2))):
            box(lo, hi, "metal_dark", kind="trim")
        for f in breaks(g0 + 0.06, g1 - 0.06, 0.125)[1:-1]:
            box((f - 0.008, -8.408, u0 + 0.12), (f + 0.008, -8.392, u0 + 2.12), "metal_bare", kind="raw")
        for u in breaks(u0 + 0.12, u0 + 2.12, 0.25)[1:-1]:
            box((g0 + 0.06, -8.408, u - 0.008), (g1 - 0.06, -8.392, u + 0.008), "metal_bare", kind="raw")
        box((g1 - 0.16, -8.45, u0 + 1.0), (g1 - 0.04, -8.35, u0 + 1.16), "metal_dark", kind="hard")
        cbox((cage_f - 0.03, -8.44, u0), (cage_f + 1.4, -8.36, u0 + 2.2), "wall")
        box((cage_f - 0.03, -8.4, u0 - 0.004), (cage_f + 0.03, -6.9, u0 + 0.003), "hazard", kind="raw")
        with placed((cage_f + 0.4, r0, u0), forward=(1, 0, 0)):
            rifle_rack(9)
        with placed((cage_f + 2.6, r0, u0), forward=(1, 0, 0)):
            rifle_rack(9)
        with placed((f1, r0 + 1.0, u0), forward=(0, 1, 0)):
            rifle_rack(8)
        # Armour lockers on the forward wall, ammunition cases stacked along the starboard wall.
        for k in range(4):
            a = r0 + 3.3 + k * 0.72
            locker((f1 - 0.55, a, u0), (f1, a + 0.7, u0 + 2.0), 0, -1, slot="hull_secondary")
        prop((f1 - 0.55, r0 + 3.3, u0), (f1, r0 + 3.3 + 4 * 0.72, u0 + 2.0))
        for k, (a, w, h, slot) in enumerate(((13.4, 1.1, 0.55, "hull_secondary"), (14.6, 0.9, 0.7, "hull_accent"), (15.6, 1.2, 0.5, "hull_secondary"))):
            strapped((a, r1 - 0.7, u0), (a + w, r1 - 0.05, u0 + h), slot)
        strapped((13.5, r1 - 0.65, u0 + 0.55), (14.3, r1 - 0.1, u0 + 0.95), "interior_panel")
    seat_at((seat_f, seat_r, u0), (0, -1, 0))
    note_post("security_armoury", "security", (10.7, -7.4, u0), (-1, 0, 0), note="stands inside the armoury, watching the door")


def fuel_cart():
    """A fuel bowser: a tank on a four-wheeled chassis with a hose reel and a tow bar. Local
    origin on the floor under its middle; local F is its front."""
    for x in (-0.95, 0.95):
        for y in (-0.62, 0.62):
            cyl((x, y - 0.09 * sgn(y), 0.24), (x, y + 0.09 * sgn(y), 0.24), 0.24, "rubber", n=14)
            cyl((x, y + 0.09 * sgn(y), 0.24), (x, y + 0.10 * sgn(y), 0.24), 0.12, "metal_bare", n=10, kind="raw")
    box((-1.45, -0.55, 0.30), (1.45, 0.55, 0.44), "metal_dark", kind="hard")
    revolve((0, 0, 0.95), (1, 0, 0), [(-1.25, 0.0), (-1.25, 0.34), (-1.12, 0.50), (0.55, 0.50), (0.68, 0.34), (0.68, 0.0)], "hull_accent", n=20, kind="curve")
    for x in (-0.9, -0.1):
        torus((x, 0, 0.95), (1, 0, 0), 0.505, 0.03, "metal_dark", n=20, m=6)
        box((x - 0.06, -0.45, 0.44), (x + 0.06, 0.45, 0.60), "metal_dark", kind="trim")
    cyl((-0.3, 0, 1.44), (-0.3, 0, 1.52), 0.12, "metal_bare", n=12)
    box((0.80, -0.50, 0.44), (1.40, 0.50, 1.10), "interior_dark", kind="hard")
    revolve((1.10, 0.0, 0.80), (0, 1, 0), [(-0.52, 0.30), (-0.50, 0.30), (-0.50, 0.14), (0.50, 0.14), (0.50, 0.30), (0.52, 0.30), (0.52, 0.10), (-0.52, 0.10)], "metal_dark", n=16, loop=True)
    cyl((1.10, -0.46, 0.80), (1.10, 0.46, 0.80), 0.22, "rubber", n=16)
    box((1.40, -0.30, 0.62), (1.404, 0.10, 0.95), "screen", kind="raw")
    box((-1.452, -0.50, 0.46), (-1.44, 0.50, 0.58), "hazard", kind="raw")
    pipe([V(1.45, 0, 0.36), V(2.1, 0, 0.30), V(2.25, 0, 0.42)], 0.035, "metal_dark", n=6)
    torus((2.30, 0, 0.44), (0, 0, 1), 0.07, 0.02, "metal_bare", n=10, m=5)
    prop((-1.45, -0.72, 0.0), (1.45, 0.72, 1.5))


def arming_cart(load):
    """A weapons trolley: a low flatbed with cradles; `load` is "missiles" or "cases". Local origin on the floor under its middle."""
    for x in (-0.85, 0.85):
        for y in (-0.52, 0.52):
            cyl((x, y - 0.07 * sgn(y), 0.17), (x, y + 0.07 * sgn(y), 0.17), 0.17, "rubber", n=12)
    box((-1.30, -0.50, 0.24), (1.30, 0.50, 0.34), "hazard", kind="hard")
    box((-1.30, -0.50, 0.34), (1.30, 0.50, 0.36), "metal_dark", kind="raw")
    if load == "missiles":
        for y in (-0.24, 0.24):
            for x in (-0.7, 0.6):
                prism([V(x - 0.05, y - 0.16, 0.36), V(x - 0.05, y + 0.16, 0.36), V(x - 0.05, y + 0.12, 0.47), V(x - 0.05, y - 0.12, 0.47)], (0.10, 0, 0), "metal_dark", kind="trim")
            revolve((0, y, 0.56), (1, 0, 0), [(-0.95, 0.0), (-0.95, 0.085), (0.55, 0.085), (0.80, 0.05), (0.94, 0.0)], ["metal_dark", "hull_primary", "hull_primary", "hull_accent"], n=12)
            for a in (0, 1, 2, 3):
                ang = math.pi / 4 + a * math.pi / 2
                d = Vector((0, math.cos(ang), math.sin(ang)))
                prism([Vector((-0.92, y, 0.56)) + d * 0.08, Vector((-0.62, y, 0.56)) + d * 0.08, Vector((-0.80, y, 0.56)) + d * 0.20, Vector((-0.92, y, 0.56)) + d * 0.20],
                      Vector((0, -math.sin(ang), math.cos(ang))) * 0.012, "metal_dark", kind="raw")
    else:
        crate((-1.1, -0.42, 0.36), (-0.1, 0.42, 0.80), slot="hull_secondary")
        crate((0.05, -0.40, 0.36), (1.1, 0.40, 0.70), slot="hull_accent")
        crate((-0.9, -0.36, 0.80), (-0.25, 0.30, 1.08), slot="interior_panel")
    pipe([V(-1.30, -0.35, 0.34), V(-1.42, -0.35, 1.02), V(-1.42, 0.35, 1.02), V(-1.30, 0.35, 0.34)], 0.022, "metal_bare", n=8)
    prop((-1.3, -0.6, 0.0), (1.3, 0.6, 1.0))


def build_cart_bay():
    rng = random.Random(60)
    (f0, f1), (r0, r1), (u0, u1) = ROOMS["cart_bay"]
    with section("cart_bay"), mirrored(False):
        # A fuel cart and two arming carts parked nose-out, with an aisle past them to the back wall.
        with placed((-7.8, -8.9, u0), forward=(0, 1, 0)):
            fuel_cart()
        with placed((-6.0, -9.0, u0), forward=(0, 1, 0)):
            arming_cart("missiles")
        with placed((-4.4, -9.0, u0), forward=(0, 1, 0)):
            arming_cart("cases")
        # Along the back (port) wall: a missile rack, tool chests, drums.
        with placed((f0 + 0.3, r0, u0), forward=(1, 0, 0)):
            for level in range(3):
                box((0.0, 0.05, 0.35 + level * 0.55), (3.0, 0.70, 0.40 + level * 0.55), "metal_dark", kind="trim")
                for k in range(3):
                    y = 0.20 + k * 0.19
                    revolve((0.15, y, 0.50 + level * 0.55), (1, 0, 0), [(0.0, 0.0), (0.0, 0.085), (1.5, 0.085), (1.75, 0.05), (1.89, 0.0)],
                            ["metal_dark", "hull_primary", "hull_primary", "hull_accent"], n=10)
            for x in (0.03, 1.5, 2.97):
                box((x - 0.04, 0.02, 0.0), (x + 0.04, 0.74, 2.05), "metal_dark", kind="trim")
            prop((0.0, 0.0, 0.0), (3.0, 0.75, 2.05))
        for k in range(2):
            a = f0 + 3.8 + k * 1.15
            box((a, r0 + 0.05, u0), (a + 1.05, r0 + 0.65, u0 + 1.05), "hull_accent", kind="hard")
            for j in range(4):
                box((a + 0.04, r0 + 0.65, u0 + 0.10 + j * 0.23), (a + 1.01, r0 + 0.67, u0 + 0.30 + j * 0.23), "interior_dark", kind="trim")
                box((a + 0.35, r0 + 0.67, u0 + 0.18 + j * 0.23), (a + 0.70, r0 + 0.69, u0 + 0.21 + j * 0.23), "metal_bare", kind="fine")
            box((a - 0.02, r0 + 0.03, u0 + 1.05), (a + 1.07, r0 + 0.67, u0 + 1.09), "metal_dark", kind="trim")
        prop((f0 + 3.8, r0 + 0.05, u0), (f0 + 6.1, r0 + 0.67, u0 + 1.09))
        for k in range(3):
            c = (f1 - 0.4, r0 + 0.4 + k * 0.62, u0)
            cyl(c, (c[0], c[1], u0 + 0.95), 0.27, "hull_secondary" if k != 1 else "hazard", n=14)
            torus((c[0], c[1], u0 + 0.62), (0, 0, 1), 0.275, 0.018, "metal_dark", n=14, m=4, kind="raw")
            torus((c[0], c[1], u0 + 0.30), (0, 0, 1), 0.275, 0.018, "metal_dark", n=14, m=4, kind="raw")
        prop((f1 - 0.7, r0 + 0.1, u0), (f1 - 0.1, r0 + 1.95, u0 + 0.95))
        # Hose reels on the side walls, and a stencil over the opening.
        for f, way in ((f0, 1), (f1, -1)):
            with placed((f + way * 0.03, -6.2, u0 + 1.3), forward=(way, 0, 0)):
                cyl((0.0, 0, 0), (0.22, 0, 0), 0.42, "metal_dark", n=18)
                torus((0.11, 0, 0), (1, 0, 0), 0.36, 0.07, "hazard" if way > 0 else "rubber", n=18, m=6)
                cyl((0.22, 0, 0), (0.26, 0, 0), 0.10, "metal_bare", n=10)
    NOTES["carts"] = [{"kind": "fuel", "at": [-7.8, -8.9, 0.0]}, {"kind": "arming", "at": [-6.0, -9.0, 0.0]}, {"kind": "arming", "at": [-4.4, -9.0, 0.0]}]


def build_fitout():
    import carrier_engineering
    build_bridge()
    build_island_hall()
    build_flight_control()
    build_gallery()
    build_quarters()
    build_ready_room()
    build_lobby()
    build_armoury()
    build_cart_bay()
    carrier_engineering.build_engineering()
