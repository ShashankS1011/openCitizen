"""Fits out the Citadel's rooms: the bridge in the tower, flight control over the bays, the ready
room, armoury, workshop and sick bay and the deck carts on the hangar deck, and deck B's quarters,
mess, briefing room and CIC. (Engineering is in citadel_engineering.py.) She is fitted out more
sparsely than the Bastion, room for room: there is five times the floor to cover."""

from citadel_kit import *                                        # noqa: F401,F403
from citadel_plan import *                                       # noqa: F401,F403
from citadel_machines import rack_bank, bunk_bay, strapped, workbench
from citadel_rooms import stair_hole, rail, lean_text

# The three flight displays the game draws on (as on the Wyvern and the Halcyon). Each is one flat
# rectangle, 1.6 : 1, that squarely faces the pilot's eye: its middle lies `distance` metres from
# the eye along the line `azimuth` degrees right of straight ahead and `down` degrees below the
# horizon. The window sill ahead is about 8 degrees down and the game's picture (84 degrees across,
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
    floor_u = DECK_D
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
    # The desk that carries them: across the nose under the windscreen, its top falling toward the pilot.
    import citadel_hull as hull
    back = faces["display_centre"].at(0.0, -DISPLAY_SPECS["display_centre"][3] / 2 - 0.095, -0.02)
    f0, top0 = back[0] - 0.02, back[2] - floor_u - 0.02
    sill = hull.nose_line(0.86, -0.02)                          # the wall's inner face at the desk's height (starboard to port)
    f_box = ROOMS["bridge"][0][1]
    wide = lambda f: 4.5 + (NOSE_HALF - 4.5) * (f - f_box) / (NOSE_F - f_box) - 0.02
    low = [V(f0, -wide(f0), floor_u), V(f0, wide(f0), floor_u), V(sill[1][0], sill[1][1], floor_u), V(sill[2][0], sill[2][1], floor_u)]
    hexa(low + [low[0] + Vector((0, 0, top0)), low[1] + Vector((0, 0, top0)), low[2] + Vector((0, 0, 0.86)), low[3] + Vector((0, 0, 0.86))], "interior_dark", kind="hard")
    box((f0 - 0.02, -wide(f0), floor_u + top0 - 0.03), (f0 + 0.02, wide(f0), floor_u + top0 + 0.01), "hull_accent", kind="trim")
    cprism(low, (0, 0, 0.9), "prop")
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


# ----------------------------------------------------------------------------------------------
# Small furniture shared by the rooms.
# ----------------------------------------------------------------------------------------------

def table(length, width=0.84):
    """A mess table on two pedestals with a bench each side. Local origin on the floor under its middle; it runs along local F."""
    box((-length / 2, -width / 2, 0.72), (length / 2, width / 2, 0.76), "interior_panel", kind="hard")
    for x in (-length / 2 + 0.4, length / 2 - 0.4):
        box((x - 0.06, -0.06, 0.03), (x + 0.06, 0.06, 0.72), "metal_dark", kind="trim")
        box((x - 0.3, -0.3, 0.0), (x + 0.3, 0.3, 0.03), "metal_dark", kind="trim")
    for side in (-1, 1):
        y = side * (width / 2 + 0.33)
        box((-length / 2 + 0.1, y - 0.16, 0.42), (length / 2 - 0.1, y + 0.16, 0.47), "seat_fabric", kind="soft")
        for x in (-length / 2 + 0.4, length / 2 - 0.4):
            box((x - 0.04, y - 0.04, 0.0), (x + 0.04, y + 0.04, 0.42), "metal_dark", kind="raw")
    prop((-length / 2, -width / 2 - 0.5, 0.0), (length / 2, width / 2 + 0.5, 0.78))


def lockers(count, front_axis, front_sign, origin, step=0.56, height=1.95, depth=0.5):
    """A row of lockers from `origin` (ship space, the row's low corner at the wall) along the other horizontal axis."""
    f, r, u = origin
    for k in range(count):
        if front_axis == 1:
            lo, hi = (f + k * step, min(r, r + front_sign * depth), u), (f + k * step + step - 0.02, max(r, r + front_sign * depth), u + height)
        else:
            lo, hi = (min(f, f + front_sign * depth), r + k * step, u), (max(f, f + front_sign * depth), r + k * step + step - 0.02, u + height)
        locker(lo, hi, front_axis, front_sign, label=k % 2 == 0)
    if front_axis == 1:
        prop((f, min(r, r + front_sign * depth), u), (f + count * step, max(r, r + front_sign * depth), u + height))
    else:
        prop((min(f, f + front_sign * depth), r, u), (max(f, f + front_sign * depth), r + count * step, u + height))


def wall_screen(point, facing, width=1.6, height=0.9, u=1.15):
    """A big display on a wall: `point` is on the floor at the wall, `facing` the way the wall looks."""
    with on_wall(point, facing):
        box((-width / 2 - 0.05, -0.01, u - 0.05), (width / 2 + 0.05, 0.05, u + height + 0.05), "metal_dark", kind="hard")
        box((-width / 2, 0.05, u), (width / 2, 0.054, u + height), "screen", kind="raw")


def crates(lo, hi, rng, slot="hull_secondary"):
    """A strapped stack filling the box lo..hi (ship space)."""
    strapped(lo, hi, slot, straps=2)


def bed(length=2.0):
    """A sick-bay bed with a monitor arm. Local origin on the floor at the wall by its head; it runs along local F out into the room."""
    box((0.0, -0.45, 0.0), (0.12, 0.45, 1.15), "metal_dark", kind="trim")
    box((0.1, -0.42, 0.50), (length, 0.42, 0.58), "metal_bare", kind="hard")
    box((0.14, -0.40, 0.58), (length - 0.04, 0.40, 0.70), "seat_fabric", kind="soft")
    box((0.16, -0.30, 0.70), (0.55, 0.30, 0.78), "interior_panel", kind="soft")
    for x in (0.3, length - 0.25):
        box((x - 0.04, -0.38, 0.0), (x + 0.04, 0.38, 0.50), "metal_dark", kind="raw")
    box((0.0, 0.50, 1.25), (0.08, 0.95, 1.65), "metal_dark", kind="trim")
    box((0.08, 0.54, 1.29), (0.084, 0.91, 1.61), "screen", kind="raw")
    prop((0.0, -0.45, 0.0), (length, 0.45, 0.78))


# ----------------------------------------------------------------------------------------------
# The bridge and the tower.
# ----------------------------------------------------------------------------------------------

def build_bridge():
    rng = random.Random(51)
    (f0, f1), (r0, r1), (u0, u1) = ROOMS["bridge"]
    with section("bridge"), mirrored(False):
        with grouped("dash"):
            desk_f = build_binnacle(random.Random(52))
        cbox((desk_f - 0.55, SEAT_R - 0.22, u0), (desk_f, SEAT_R + 0.22, u0 + 0.55), "prop")
        with placed((0.0, SEAT_R, u0)):
            # The helm: the pilot's seat on its plinth, pedals, and a side console each side.
            box((SEAT_F - 0.46, -0.34, 0.0), (SEAT_F + 0.40, 0.34, SEAT_RISE), "metal_dark", kind="hard")
            with placed((SEAT_F, 0.0, SEAT_RISE)):
                pilot_seat()
            cbox((SEAT_F - 0.46, -0.34, 0.0), (SEAT_F + 0.40, 0.34, 1.3), "prop")
            for side in (-1, 1):
                box((SEAT_F + 0.78, side * 0.12, 0.03), (SEAT_F + 0.82, side * 0.26, 0.24), "metal_bare", kind="trim")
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
            # Navigator (port) and systems officer (starboard) behind the helm, facing forward, out at the sides.
            for side in (-1, 1):
                with placed((SEAT_F - 0.9, side * 3.05, 0.0)):
                    console_desk(1.9, rng)
            # The captain's dais: a low platform on the centreline aft, a chair, a repeater each side.
            box((CAPTAIN_F - 0.75, -1.15, 0.0), (CAPTAIN_F + 0.95, 1.15, 0.10), "metal_dark", kind="hard")
            box((CAPTAIN_F + 0.90, -1.15, 0.0), (CAPTAIN_F + 0.95, 1.15, 0.102), "hazard", kind="raw")
            cbox((CAPTAIN_F - 0.75, -1.15, 0.0), (CAPTAIN_F + 0.95, 1.15, 0.10), "floor")
            for side in (-1, 1):
                with placed((CAPTAIN_F + 0.55, side * 0.80, 0.10), forward=(1.0, 0.0, 0.0)):
                    box((-0.2, -0.18, 0.0), (0.2, 0.18, 0.92), "interior_dark", kind="hard")
                    with placed((0.0, 0.0, 0.93), forward=(0, 1, 0), up=(-0.5, 0.0, 1.0)):
                        mfd(0.30, 0.26, buttons=4)
                    prop((-0.2, -0.18, 0.0), (0.2, 0.18, 1.1))
            # Overhead: a switch panel over the helm.
            box((SEAT_F - 0.55, -0.42, u1 - u0 - 0.20), (SEAT_F + 0.15, 0.42, u1 - u0 + 0.02), "interior_dark", kind="hard")
            switch_bank((SEAT_F - 0.50, -0.38, u1 - u0 - 0.14), (SEAT_F + 0.10, 0.38, u1 - u0 - 0.20), 6, 11, rng)
            # A tactical plot aft on the starboard side, lockers aft on the port side.
            with placed((f0 + 0.02, 3.0, 0.0), forward=(0.0, -1.0, 0.0)):
                box((-1.2, 0.0, 0.9), (1.2, 0.08, 2.1), "metal_dark", kind="hard")
                box((-1.12, 0.08, 0.98), (1.12, 0.085, 2.02), "screen", kind="raw")
        lockers(2, 0, 1, (f0, r0 + 0.3, u0), step=0.6)
        seat_at((SEAT_F - 1.55, SEAT_R - 3.05, u0), (1, 0, 0), "navigator", "navigator", (SEAT_F - 1.55, SEAT_R - 2.2, u0))
        seat_at((SEAT_F - 1.55, SEAT_R + 3.05, u0), (1, 0, 0), "systems", "engineer", (SEAT_F - 1.55, SEAT_R + 2.2, u0))
        seat_at((CAPTAIN_F, SEAT_R, u0 + 0.10), (1, 0, 0), "captain", "captain", (CAPTAIN_F, SEAT_R + 1.5, u0),
                note="the captain's chair, on a dais 0.10 m high behind the helm")
        note_station("pilot", "pilot", (SEAT_F, SEAT_R, u0), (1, 0, 0), (SEAT_F - 0.90, SEAT_R + 0.85, u0),
                     note="the helm. seat is the floor point under the seat; the seat stands on a %.2f m plinth" % SEAT_RISE)
    NOTES["stand_by_seat"] = {"f": SEAT_F - 0.20, "r": SEAT_R + 1.6, "u": u0}


def build_tower_rooms():
    rng = random.Random(53)
    c, d = DECK_C, DECK_D
    with section("tower_fit"), mirrored(False):
        (f0, f1), (r0, r1), _ = ROOMS["tower_hall"]
        lockers(4, 0, -1, (f1, 0.6, c), step=0.6)
        wall_screen((f1 - 0.03, -1.6, c), (-1, 0, 0), width=1.8)
        with placed((-14.0, r1, c), forward=(-1, 0, 0)):
            bench(2.4)
        (f0, f1), (r0, r1), _ = ROOMS["tower_landing"]
        lockers(3, 1, -1, (-16.6, r1, d), step=0.6)
        wall_screen((f0 + 0.03, -2.6, d), (1, 0, 0), width=1.4)
    note_post("security_bridge", "security", (-13.4, 1.9, d), (-1, 0, 0), note="stands by the bridge door, back to the bulkhead")
    note_post("security_tower", "security", (-12.3, 3.5, DECK_B), (-1, 0, 0), note="stands in deck B's tower lobby at the foot of the stair")


# ----------------------------------------------------------------------------------------------
# Deck M: flight control and the gallery.
# ----------------------------------------------------------------------------------------------

def control_desk(d0, d1, positions, rng):
    """A long desk under a row of windows, low so the view stays clear. Local frame: F along the wall, the wall at R = 0, the room at R < 0."""
    hexa([V(d0, -0.80, 0.0), V(d1, -0.80, 0.0), V(d1, -0.80, 0.74), V(d0, -0.80, 0.74),
          V(d0, 0.0, 0.0), V(d1, 0.0, 0.0), V(d1, 0.0, 0.86), V(d0, 0.0, 0.86)], "interior_dark", kind="hard")
    box((d0 - 0.01, -0.82, 0.74), (d1 + 0.01, -0.78, 0.78), "hull_accent", kind="trim")
    for f in positions:
        with placed((f, -0.40, 0.806), forward=(1.0, 0.0, 0.0), up=(0.0, -0.15, 1.0)):
            box((-1.1, -0.30, -0.01), (1.1, 0.30, 0.008), "metal_dark", kind="trim")
            switch_bank((-1.05, -0.24, 0.0), (-0.50, 0.24, 0.008), 6, 7, rng)
            box((-0.42, -0.20, 0.008), (0.42, 0.22, 0.012), "screen", kind="raw")
            switch_bank((0.50, -0.24, 0.0), (1.05, 0.24, 0.008), 6, 7, rng)
    prop((d0, -0.80, 0.0), (d1, 0.0, 0.88))


def build_flight_control():
    rng = random.Random(54)
    (f0, f1), (r0, r1), (u0, u1) = ROOMS["flight_control"]
    with section("flight_control"), mirrored(False):
        # The air boss's desk under the inboard windows (over the runway): three positions.
        spots = (19.4, 22.4, 25.4)
        with placed((0.0, r1, u0)):
            control_desk(18.0, 27.0, spots, rng)
        for f, name in zip(spots, ("launch_officer", "flight_control", "recovery_officer")):
            seat_at((f, r1 - 1.42, u0), (0, 1, 0), name, "pilot" if name == "flight_control" else "navigator", (f + 0.9, r1 - 1.55, u0),
                    note="the air boss: faces the runway through flight control's inboard windows" if name == "flight_control" else "flight control: faces the runway")
        # The deck officer's desk under the aft windows (over the port bays): two positions, standing.
        with placed((f0, 0.0, u0), forward=(0, 1, 0)):
            control_desk(-17.2, -11.4, (-15.6, -13.0), rng)
        note_post("deck_officer", "navigator", (f0 + 1.5, -14.2, u0), (-1, 0, 0), note="stands at the aft windows, over the port bays")
        with placed((24.2, -14.7, u0)):
            plot_table(rng)
        # Avionics: a bank of equipment racks along the port wall, and a status wall forward.
        with placed((20.2, r0, u0), forward=(1, 0, 0)):
            rack_bank(6, rng, True)
        note_component("avionics", "avionics", (23.2, r0 + 0.28, u0 + 1.0), (23.2, r0 + 1.4, u0), (0, -1, 0), (6.0, 0.55, 2.05))
        for k in range(2):
            wall_screen((f1 - 0.03, -17.0 + k * 2.2, u0), (-1, 0, 0), width=1.8, height=1.0)
    with section("gallery"), mirrored(False):
        (f0, f1), (r0, r1), (u0, u1) = ROOMS["gallery"]
        for f in (31.0, 35.0):
            with placed((f, r0, u0), forward=(1, 0, 0)):
                bench(2.2)


# ----------------------------------------------------------------------------------------------
# Deck A: the ready room, the armoury, the deck carts, the workshop, the sick bay.
# ----------------------------------------------------------------------------------------------

def build_deck_a():
    rng = random.Random(57)
    a = DECK_A
    with section("ready_room"), mirrored(False):
        (f0, f1), (r0, r1), (u0, u1) = ROOMS["ready_room"]
        # Two benches of four pilots facing a briefing screen forward; lockers along the port wall.
        for row, f in enumerate((20.2, 22.0)):
            with placed((f, -13.9, u0), forward=(0, -1, 0)):
                bench(3.0)
            for k in range(4):
                number = row * 4 + k + 1
                r = -16.9 + 0.375 + k * 0.75
                note_station(f"ready_{number}", "pilot", (f + 0.22, r, u0), (1, 0, 0), (f + 0.95, r, u0), note=f"fighter pilot {number}: waits here for bay {number}")
        wall_screen((f1 - 0.03, -15.4, u0), (-1, 0, 0), width=2.4, height=1.1, u=1.0)
        lockers(8, 1, 1, (f0 + 0.6, r0, u0))
        with placed((27.4, -16.6, u0), forward=(-1, 0, 0)):
            console_desk(1.5, rng, screens=1)
    with section("armoury"), mirrored(False):
        (f0, f1), (r0, r1), (u0, u1) = ROOMS["armoury"]
        with placed((f0 + 0.6, r0, u0), forward=(1, 0, 0)):
            rifle_rack(12)
        with placed((f0 + 4.2, r0, u0), forward=(1, 0, 0)):
            rifle_rack(12)
        lockers(5, 0, -1, (f1, r0 + 0.6, u0), step=0.6)
        # A counter across the room with a gate at its inboard end.
        box((f0 + 3.2, r0 + 2.6, u0), (f1 - 1.2, r0 + 3.1, u0 + 1.05), "interior_dark", kind="hard")
        box((f0 + 3.15, r0 + 2.55, u0 + 1.05), (f1 - 1.15, r0 + 3.15, u0 + 1.09), "metal_bare", kind="trim")
        prop((f0 + 3.2, r0 + 2.6, u0), (f1 - 1.2, r0 + 3.1, u0 + 1.09))
        crates((f0 + 0.2, r1 - 1.3, u0), (f0 + 1.5, r1 - 0.2, u0 + 0.8), rng, "hull_accent")
    note_post("security_armoury", "security", (51.0, -14.0, a), (0, 1, 0), note="stands inside the armoury, watching the door")
    with section("deck_carts"), mirrored(False):
        # The fuel and arming carts (the deck stores they stood in made way for the vehicle hall): parked nose to tail
        # in a marked strip along the nave's port wall, opposite the hall's archway, clear of the runway and of the
        # roadway that runs in through the archway. A stack of stores and a row of drums stand at the strip's after end.
        r = -(NAVE - 1.4)
        carts = [("fuel", 19.3), ("arming", 23.5), ("fuel", 26.7), ("arming", 30.9)]
        for k, (kind, f) in enumerate(carts):
            with placed((f, r, a), forward=(1, 0, 0)):
                fuel_cart() if kind == "fuel" else arming_cart("missiles" if k == 1 else "cases")
        box((17.6, r + 0.95, -0.008), (32.5, r + 1.05, 0.003), "hazard", kind="raw")
        for f in (17.6, 32.4):
            box((f, r - 1.0, -0.008), (f + 0.1, r + 1.05, 0.003), "hazard", kind="raw")
        floor_text("CARTS", (25.0, r + 1.35, 0.0), (0, -1, 0), 0.05, "pad_paint", depth=0.003, sink=0.008)
        NOTES["carts"] = [{"kind": kind, "at": [f, r, 0.0]} for kind, f in carts]
    with section("workshop"), mirrored(False):
        (f0, f1), (r0, r1), (u0, u1) = ROOMS["workshop"]
        for f in (33.0, 40.0):
            with placed((f, r1, u0), forward=(0, -1, 0)):
                workbench(rng)
        with placed((f1, 14.2, u0), forward=(0, 1, 0)):
            rack_bank(3, rng, False)
        # An engine on a stand in the middle of the floor, a hoist rail over it.
        with placed((35.2, 15.4, u0)):
            for x in (-1.0, 1.0):
                box((x - 0.08, -0.6, 0.0), (x + 0.08, 0.6, 0.08), "metal_dark", kind="trim")
                box((x - 0.06, -0.06, 0.08), (x + 0.06, 0.06, 0.62), "metal_dark", kind="trim")
            revolve((-1.5, 0, 0.95), (1, 0, 0), [(0.0, 0.0), (0.0, 0.34), (0.5, 0.42), (2.2, 0.42), (2.6, 0.30), (3.0, 0.36), (3.0, 0.0)],
                    ["metal_dark", "hull_secondary", "hull_primary", "metal_dark", "metal_bare", "metal_dark"], n=16)
            box((-1.6, -0.05, 2.45), (1.6, 0.05, 2.62), "hull_accent", kind="hard")
            prop((-1.6, -0.6, 0.0), (1.6, 0.6, 1.4))
        crates((f0 + 0.15, r1 - 2.6, u0), (f0 + 0.75, r1 - 1.5, u0 + 0.9), rng)
    with section("sick_bay"), mirrored(False):
        (f0, f1), (r0, r1), (u0, u1) = ROOMS["sick_bay"]
        for k in range(3):
            with placed((47.0 + k * 3.0, r1, u0), forward=(0, -1, 0)):
                bed()
        with placed((f1 - 0.72, 14.6, u0), forward=(1, 0, 0)):
            console_desk(1.6, rng, screens=2)
        lockers(4, 0, 1, (f0, r0 + 2.9, u0), step=0.5, depth=0.45)
        # A scanner arch at the aft end.
        with placed((45.7, 15.0, u0)):
            for y in (-0.75, 0.75):
                box((-0.3, y - 0.08, 0.0), (0.3, y + 0.08, 2.1), "interior_panel", kind="hard")
            box((-0.3, -0.83, 2.1), (0.3, 0.83, 2.28), "interior_panel", kind="hard")
            box((-0.02, -0.67, 2.08), (0.02, 0.67, 2.10), "screen", kind="raw")
            cbox((-0.3, -0.83, 0.0), (0.3, -0.67, 2.28), "prop")
            cbox((-0.3, 0.67, 0.0), (0.3, 0.83, 2.28), "prop")
    note_post("medic", "engineer", (55.4, 14.6, a), (1, 0, 0), note="stands at the sick bay's console")
    note_post("security_hangar", "security", (16.2, -13.4, a), (-1, 0, 0), note="stands by the ready room's door in the port bays")


# ----------------------------------------------------------------------------------------------
# Deck B: quarters, mess, briefing, CIC, the lobby.
# ----------------------------------------------------------------------------------------------

def build_deck_b():
    rng = random.Random(56)
    b = DECK_B
    number = 1
    for room, bays in (("quarters_port", 6), ("quarters_stbd", 5)):
        (f0, f1), (r0, r1), (u0, u1) = ROOMS[room]
        s = 1 if r0 > 0 else -1
        inboard = r0 if s > 0 else r1                                     # the berths stand against the inboard wall
        with section("quarters"), mirrored(False):
            for k in range(bays):
                f = f0 + 0.4 + k * 2.15
                with placed((f + 2.05 if s < 0 else f, inboard, u0), forward=(s, 0, 0)):
                    bunk_bay(2.05, rng, number)
                number += 1
            outboard = r1 if s > 0 else r0
            door_f = DOORS[room]["at"][0]
            lockers(7, 1, -s, (f0 + 0.5, outboard, u0))
            lockers(7, 1, -s, (door_f + 2.0, outboard, u0))
            with placed((f1 - 3.2, (r0 + r1) / 2 + s * 0.6, u0)):
                table(1.8)
    NOTES["quarters"] = {"berths": len(BUNKS), "lockers": 28, "note": "crew to port (six bays of two berths), pilots to starboard (five bays): %d berths in all" % len(BUNKS)}
    with section("mess"), mirrored(False):
        (f0, f1), (r0, r1), (u0, u1) = ROOMS["mess"]
        for f in (-4.6, -0.4, 6.4):
            with placed((f, -6.0, u0), forward=(0, 1, 0)):
                table(2.6)
        # The galley counter along the forward wall: dispensers, a hatch, a screen.
        box((f1 - 0.75, r0 + 0.6, u0), (f1, r1 - 0.5, u0 + 0.95), "interior_dark", kind="hard")
        box((f1 - 0.80, r0 + 0.55, u0 + 0.95), (f1, r1 - 0.45, u0 + 0.99), "metal_bare", kind="trim")
        for k in range(4):
            r = r0 + 1.2 + k * 1.1
            box((f1 - 0.45, r - 0.28, u0 + 0.99), (f1 - 0.05, r + 0.28, u0 + 1.75), "metal_dark" if k % 2 else "hull_secondary", kind="hard")
            box((f1 - 0.455, r - 0.18, u0 + 1.45), (f1 - 0.45, r + 0.18, u0 + 1.68), "screen", kind="raw")
        prop((f1 - 0.80, r0 + 0.55, u0), (f1, r1 - 0.45, u0 + 1.75))
        wall_screen((f0 + 0.03, -7.0, u0), (1, 0, 0), width=2.2, height=1.1)
    with section("briefing"), mirrored(False):
        (f0, f1), (r0, r1), (u0, u1) = ROOMS["briefing"]
        wall_screen((f1 - 0.03, -7.0, u0), (-1, 0, 0), width=3.6, height=1.5, u=0.9)
        with placed((f1 - 1.6, -5.0, u0), forward=(1, 0, 0)):
            box((-0.3, -0.35, 0.0), (0.3, 0.35, 1.05), "interior_dark", kind="hard")
            box((-0.34, -0.39, 1.05), (0.34, 0.39, 1.09), "metal_bare", kind="trim")
            prop((-0.34, -0.39, 0.0), (0.34, 0.39, 1.09))
        for row in range(4):
            f = f0 + 1.6 + row * 2.2
            for r in (-6.7, -4.3):
                with placed((f, r, u0), forward=(0, -1, 0)):
                    bench(2.2)
    with section("cic"), mirrored(False):
        (f0, f1), (r0, r1), (u0, u1) = ROOMS["cic"]
        with placed((1.0, 6.4, u0)):
            plot_table(rng)
        # Four gunnery directors along the outboard side of the forward half, facing forward wall and aft wall in pairs.
        gunners = (("gunner_a", f1, 5.4, -1, "the forward dorsal turrets"), ("gunner_b", f1, 8.2, -1, "the midships and after dorsal turrets"),
                   ("gunner_c", f0, 5.4, 1, "the ventral turrets"), ("gunner_d", f0, 8.2, 1, "the flank turrets"))
        for name, wall_f, r, way, what in gunners:
            with placed((wall_f, r, u0), forward=(way, 0, 0)):
                gunner_console(rng)
            seat = (wall_f + way * 1.36, r, u0)
            seat_at(seat, (-way, 0, 0), name, "gunner", (wall_f + way * 2.2, r + (0.95 if r < 7 else -0.95), u0), note="directs " + what)
        for k in range(2):
            wall_screen((-4.0 + k * 6.0, r0 + 0.03, u0), (0, 1, 0), width=2.4, height=1.1)
    with section("lobby"), mirrored(False):
        (f0, f1), (r0, r1), (u0, u1) = ROOMS["lobby_b"]
        with placed((f1, 0.2, u0), forward=(0, 1, 0)):
            bench(2.4)
        wall_screen((f1 - 0.03, -1.0, u0), (-1, 0, 0), width=1.4)
    note_post("security_cic", "security", (3.4, 9.2, b), (0, -1, 0), note="stands inside the CIC's door")


def build_fitout():
    import citadel_engineering
    build_bridge()
    build_tower_rooms()
    build_flight_control()
    build_deck_a()
    build_deck_b()
    citadel_engineering.build_engineering()
