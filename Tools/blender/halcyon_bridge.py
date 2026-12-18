"""The Halcyon's bridge: the pilot on the centreline under the windscreen with the three flight
displays on a binnacle in front, the navigator's and systems officer's stations behind, to port
and starboard of the aisle."""

from halcyon_kit import *                                        # noqa: F401,F403
from halcyon_plan import *                                       # noqa: F401,F403
from halcyon_props import *                                      # noqa: F401,F403

# The three flight displays the game draws on (as on the Wyvern). Each is one flat rectangle,
# 1.6 : 1, that squarely faces the pilot's eye: its middle lies `distance` metres from the eye
# along the line `azimuth` degrees right of straight ahead and `down` degrees below the horizon.
# Straight ahead the cowl hides everything lower than about 11 degrees and the game's picture
# (84 degrees across, 16:9) ends 26.9 degrees down: the displays fill the space between.
DISPLAY_SPECS = {   # slot: (azimuth, down, distance of the panel face from the eye, height of the picture)
    "display_left": (-21.0, 19.6, 1.68, 0.24),
    "display_centre": (0.0, 19.4, 1.65, 0.36),
    "display_right": (21.0, 19.6, 1.68, 0.24),
}
CREW_SEAT_F, CREW_SEAT_R = 15.3, 1.58


def build_binnacle(shell, rng):
    faces = {slot: Facet.facing_eye(azimuth, down, distance) for slot, (azimuth, down, distance, _) in DISPLAY_SPECS.items()}
    with mirrored(False):
        for slot, face in faces.items():
            h = DISPLAY_SPECS[slot][3]
            w = h * DISPLAY_ASPECT
            face.block(-w / 2 - 0.04, w / 2 + 0.04, -h / 2 - 0.095, h / 2 + 0.028, -0.24, -0.002, "interior_dark", kind="hard")
            face.block(-(w / 2 + 0.016), w / 2 + 0.016, -(h / 2 + 0.07), h / 2 + 0.010, -0.004, BEZEL_OUT, "metal_dark", kind="hard")
            flight_display(face, slot, w, h)
            count = 9 if slot == "display_centre" else 6
            face.keys(spread(-w / 2 + 0.07, w / 2 - 0.07, count), -(h / 2 + 0.038), BEZEL_OUT, rng)
            for x in (-w / 2 + 0.022, w / 2 - 0.022):
                face.knob(x, -(h / 2 + 0.038), BEZEL_OUT, radius=0.011)
            # A hood along the top edge.
            face.block(-w / 2 - 0.04, w / 2 + 0.04, h / 2 + 0.028, h / 2 + 0.042, -0.24, 0.045, "metal_dark", kind="hard")
        # The pedestal under the middle display, with the gear lever and a key pad on its sloping face.
        hexa([V(19.02, -0.19, 0.0), V(19.02, 0.19, 0.0), V(19.36, 0.16, 0.50), V(19.36, -0.16, 0.50),
              V(19.92, -0.22, 0.0), V(19.92, 0.22, 0.0), V(19.92, 0.20, 0.62), V(19.92, -0.20, 0.62)], "interior_dark", kind="hard")
        face = Facet((19.19, 0.0, 0.255), (-0.50, 0.0, 0.34), (0.0, 1.0, 0.0))
        face.slab([(-0.13, -0.20), (0.13, -0.20), (0.115, 0.24), (-0.115, 0.24)], -0.004, 0.006, "metal_dark", kind="hard")
        for y in (0.19, 0.15):
            face.keys(spread(-0.075, 0.075, 4), y, 0.006, rng)
        cyl(face.at(0.0, 0.04, 0.004), face.at(0.0, 0.04, 0.09), 0.009, "metal_bare", n=8)
        cyl(face.at(-0.04, 0.04, 0.094), face.at(0.04, 0.04, 0.094), 0.017, "hazard", n=10)
        for x, slot in ((-0.06, "light_red"), (0.06, "light_green")):
            face.block(x - 0.024, x + 0.024, -0.14, -0.095, 0.004, 0.012, slot, kind="raw")
        # The shelf that carries the side displays out to the walls, and the glare shield that
        # falls away from the hoods to the foot of the windscreen.
        centre, side = faces["display_centre"], faces["display_right"]
        hc, hs = DISPLAY_SPECS["display_centre"][3], DISPLAY_SPECS["display_right"][3]
        brow_f = centre.at(0.0, hc / 2 + 0.04, -0.20)[0]
        brow_u = centre.at(0.0, hc / 2 + 0.04, -0.20)[2]
        edge = lambda f, u: shell.half_width(f, u, inner=True) + 0.04
        f_back, f_front = brow_f - 0.16, F_COWL - 0.10
        u_front = 0.76
        for side in (-1, 1):                                              # it falls away to the sides too, under the sills
            eb, ef = side * edge(f_back, brow_u - 0.2), side * edge(f_front, u_front)
            hexa([V(f_back, 0.0, brow_u - 0.045), V(f_back, eb, brow_u - 0.215), V(f_back, eb, brow_u - 0.17), V(f_back, 0.0, brow_u),
                  V(f_front, 0.0, u_front - 0.045), V(f_front, ef, u_front - 0.085), V(f_front, ef, u_front - 0.04), V(f_front, 0.0, u_front)],
                 "interior_dark", kind="hard")
        for r in (-0.42, 0.42):                                           # demist vents let into it
            with placed((mix((f_back, 0, brow_u), (f_front, 0, u_front), 0.55)[0], r, mix((f_back, 0, brow_u), (f_front, 0, u_front), 0.55)[2]),
                        forward=(f_front - f_back, 0.0, u_front - brow_u)):
                grille((-0.12, -0.20, 0.0), (0.12, 0.20, 0.006), 0, pitch=0.045)
    # Each side: a wing from the side display back along the wall to the pilot's side console.
    with mirrored(True):
        side = faces["display_right"]
        hs = DISPLAY_SPECS["display_right"][3]
        ws = hs * DISPLAY_ASPECT
        outer_top, outer_bottom = side.at(ws / 2 + 0.04, hs / 2 + 0.028, -0.01), side.at(ws / 2 + 0.04, -hs / 2 - 0.095, -0.01)
        wall_f = 18.75
        wall = lambda f: shell.half_width(f, 0.55, inner=True) + 0.03
        hexa([outer_bottom, outer_top, outer_top + Vector((0.22, 0.06, 0.0)), outer_bottom + Vector((0.22, 0.06, 0.0)),
              V(wall_f, wall(wall_f), 0.40), V(wall_f, wall(wall_f), 0.70), V(wall_f + 0.30, wall(wall_f + 0.30), 0.70), V(wall_f + 0.30, wall(wall_f + 0.30), 0.40)], "interior_dark", kind="hard")
    DISPLAY_NOTE = {slot: spec for slot, spec in DISPLAY_SPECS.items()}
    NOTES["display_specs"] = {slot: {"azimuth_deg": s[0], "down_deg": s[1], "distance_m": s[2], "height_m": s[3]} for slot, s in DISPLAY_NOTE.items()}


def side_console(rng):
    """The pilot's side console, built for the right-hand side: a low box with a sloping top."""
    f0, f1, r0, r1 = SEAT_F - 0.50, SEAT_F + 1.05, 0.56, 1.06
    hexa([V(f0, r0, 0.0), V(f0, r1, 0.0), V(f0, r1, 0.70), V(f0, r0, 0.60),
          V(f1, r0, 0.0), V(f1, r1, 0.0), V(f1, r1, 0.70), V(f1, r0, 0.60)], "interior_dark", kind="hard")
    with placed(((f0 + f1) / 2, (r0 + r1) / 2, 0.65), up=(0.0, -0.2, 1.0)):
        box((-0.74, -0.22, -0.01), (0.74, 0.22, 0.008), "metal_dark", kind="trim")
        switch_bank((-0.70, -0.18, 0.0), (-0.20, 0.18, 0.008), 6, 5, rng)
        with placed((0.10, 0.0, 0.0), forward=(0, 0, 1), up=(1, 0, 0)):
            mfd(0.34, 0.36, buttons=5)
        switch_bank((0.40, -0.18, 0.0), (0.70, 0.18, 0.008), 4, 5, rng)
    prop((f0, r0, 0.0), (f1, r1, 0.70))


def crew_station(rng):
    """One of the two rear stations, built for the starboard side (the systems officer's; the
    navigator's to port is its mirror image): a seat facing forward, a desk in front of it with
    three screens on a riser, and a second desk along the wall under the window."""
    f, r = CREW_SEAT_F, CREW_SEAT_R
    box((f - 0.42, r - 0.32, 0.0), (f + 0.36, r + 0.32, 0.06), "metal_dark", kind="trim")
    with placed((f, r, 0.06)):
        pilot_seat(stick=False)
        seat_collider()
    # The desk in front.
    d0, d1 = f + 0.62, f + 1.16
    hexa([V(d0, 0.95, 0.0), V(d0, 2.72, 0.0), V(d0, 2.72, 0.70), V(d0, 0.95, 0.70),
          V(d1, 0.95, 0.0), V(d1, 2.60, 0.0), V(d1, 2.60, 0.80), V(d1, 0.95, 0.80)], "interior_dark", kind="hard")
    box((d0 - 0.02, 0.93, 0.70), (d0 + 0.02, 2.72, 0.74), "hull_accent", kind="trim")
    with placed(((d0 + d1) / 2, 1.82, 0.752), forward=(0.0, 1.0, 0.0), up=(-0.18, 0.0, 1.0)):
        box((-0.84, -0.24, -0.01), (0.80, 0.24, 0.008), "metal_dark", kind="trim")
        switch_bank((-0.80, -0.20, 0.0), (-0.30, 0.20, 0.008), 6, 7, rng)
        box((-0.22, -0.16, 0.008), (0.28, 0.18, 0.012), "screen", kind="raw")
        switch_bank((0.36, -0.20, 0.0), (0.76, 0.20, 0.008), 6, 5, rng)
    # The riser behind it with three screens, leaning back toward the reader.
    box((d1 - 0.04, 0.95, 0.80), (d1 + 0.06, 2.55, 0.86), "metal_dark", kind="trim")
    for k, rr in enumerate((1.22, 1.78, 2.30)):
        with placed((d1 - 0.02, rr, 1.08), forward=(-1.0, 0.0, 0.28), up=(0.28, 0.0, 1.0)):
            mfd(0.46, 0.40, buttons=6)
    box((d1 + 0.01, 1.0, 0.86), (d1 + 0.07, 2.50, 1.26), "interior_dark", kind="trim")
    # The side desk along the wall, under the window sill.
    s0, s1 = f - 0.55, d0
    hexa([V(s0, 2.22, 0.0), V(s0, 2.80, 0.0), V(s0, 2.80, 0.80), V(s0, 2.22, 0.70),
          V(s1, 2.22, 0.0), V(s1, 2.80, 0.0), V(s1, 2.80, 0.80), V(s1, 2.22, 0.70)], "interior_dark", kind="hard")
    with placed(((s0 + s1) / 2, 2.50, 0.752), up=(0.0, -0.17, 1.0)):
        box((-0.52, -0.25, -0.01), (0.52, 0.25, 0.008), "metal_dark", kind="trim")
        with placed((-0.20, 0.0, 0.0), forward=(0, 0, 1), up=(1, 0, 0)):
            mfd(0.38, 0.44, buttons=5)
        switch_bank((0.10, -0.20, 0.0), (0.48, 0.20, 0.008), 5, 6, rng)
    prop((d0, 0.95, 0.0), (d1 + 0.07, 2.72, 1.26))
    prop((s0, 2.22, 0.0), (s1, 2.80, 0.80))


def build_bridge(shell):
    rng = random.Random(51)
    with section("bridge"), mirrored(False):
        # The pilot's seat on its plinth.
        box((SEAT_F - 0.46, -0.34, 0.0), (SEAT_F + 0.40, 0.34, SEAT_RISE), "metal_dark", kind="hard")
        with placed((SEAT_F, 0.0, SEAT_RISE)):
            pilot_seat()
        cbox((SEAT_F - 0.46, -0.34, 0.0), (SEAT_F + 0.40, 0.34, 1.3), "prop")
        note_station("pilot", "pilot", (SEAT_F, 0.0, 0.0), (1, 0, 0), (SEAT_F - 0.90, 0.0, 0.0),
                     note="seat is the floor point under the seat; the seat stands on a %.2f m plinth" % SEAT_RISE)
        with mirrored(True):
            side_console(rng)
            crew_station(rng)
        for side, name in ((-1, "navigator"), (1, "systems")):
            note_station(name, name, (CREW_SEAT_F, side * CREW_SEAT_R, 0.0), (1, 0, 0), (CREW_SEAT_F - 0.15, side * 0.72, 0.0))
        # Rudder pedals.
        for side in (-1, 1):
            box((SEAT_F + 0.78, side * 0.12, 0.03), (SEAT_F + 0.82, side * 0.26, 0.24), "metal_bare", kind="trim")
            bar((SEAT_F + 0.80, side * 0.19, 0.04), (SEAT_F + 0.98, side * 0.17, 0.06), 0.03, 0.03, "metal_dark", kind="raw")
        with grouped("dash"):
            build_binnacle(shell, random.Random(52))
        cbox((19.0, -1.2, 0.0), (20.3, 1.2, 0.95), "prop")
        # The bulkhead that closes off the chin, under the glare shield.
        outline = clip_polygon(shell.outline(F_COWL - 0.08, inner=True, inset=-0.05), 2, 0.74, True)
        prism(outline, (0.06, 0, 0), "interior_dark", kind="raw")
        # Overhead: a switch panel over the pilot's shoulders with strip lights either side of it.
        roof = shell.top(17.1, 0.0, inner=True)
        box((16.72, -0.42, roof - 0.26), (17.42, 0.42, roof + 0.05), "interior_dark", kind="hard")
        switch_bank((16.77, -0.38, roof - 0.20), (17.37, 0.38, roof - 0.26), 6, 11, rng)
        for f in (14.2, 15.6):
            roof = shell.top(f + 0.5, 0.0, inner=True)
            box((f, -0.16, roof - 0.07), (f + 1.0, 0.16, roof + 0.02), "metal_dark", kind="trim")
            lamp("cockpit", "light_white", (f + 0.05, -0.11, roof - 0.078), (f + 0.95, 0.11, roof - 0.07))
        with mirrored(True):
            f = 16.2
            roof = shell.top(f, 1.6, inner=True)
            box((f - 0.5, 1.45, roof - 0.10), (f + 0.5, 1.75, roof + 0.05), "metal_dark", kind="trim")
            lamp("cockpit", "light_white", (f - 0.45, 1.50, roof - 0.108), (f + 0.45, 1.70, roof - 0.10))
            # Lockers against the bulkhead, either side of the door; a grab handle by it.
            face = DOORS["bridge"]["f"] + SLAB
            wide = shell.half_width(face + 0.45, 1.0, inner=True)
            locker((face, 1.12, 0.0), (face + 0.45, min(1.85, wide - 0.1), 1.92), 0, 1)
            prop((face, 1.12, 0.0), (face + 0.45, min(1.85, wide - 0.1), 1.92))
            handhold((face + 0.47, 0.80, 1.10), (face + 0.47, 0.80, 1.55), (1, 0, 0), slot="hazard")
    NOTES["stand_by_seat"] = {"f": SEAT_F - 0.90, "r": 0.0, "u": 0.0}
