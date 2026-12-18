"""The Anchorage's body: the block of engineering decks under the concourse and the works deck,
the yard behind the concourse (the body's lower roof, between the gallery windows and the
quarried rock), and the girders that tie it all back into the rock."""

from anchorage_kit import *
from anchorage_plan import *
import anchorage_rock as rock
import station_props as props

TOP = -1.2            # the top of the body under the concourse's floor slab


def hull(rng):
    # Under the concourse and the works deck; the lower block under the yard; the step under the works deck's back end.
    a_lo, a_hi = (BACK_F, BODY_R0, BODY_U0), (FACADE_F, BODY_R1, TOP)
    b_lo, b_hi = (BODY_F0, BODY_R0, BODY_U0), (BACK_F, BODY_R1, YARD_U)
    c_lo, c_hi = (WORKS[0], RIGHT_R, YARD_U), (BACK_F, BODY_R1, TOP)
    box(a_lo, a_hi, "iron_dark", kind="mass")
    box(b_lo, b_hi, "iron_dark", kind="mass")
    box(c_lo, c_hi, "iron_dark", kind="mass")
    cbox((BACK_F, BODY_R0, BODY_U0), (FACADE_F, BODY_R1, TOP), "exterior")
    cbox(b_lo, (BACK_F, BODY_R1, YARD_U), "exterior")
    cbox(c_lo, c_hi, "exterior")

    # Left side (seen from the tank farm and the small pad's edge).
    for (f0, f1, u1) in ((BODY_F0, BACK_F, YARD_U), (BACK_F, FACADE_F, TOP)):
        plate_face([V(f0, BODY_R0, BODY_U0), V(f1, BODY_R0, BODY_U0), V(f1, BODY_R0, u1), V(f0, BODY_R0, u1)], (0, -1, 0), rng, max_size=7.0, min_size=3.0)
    box((BACK_F + 1.0, BODY_R0 - 0.25, -8.6), (FACADE_F - 1.0, BODY_R0, -7.4), "guild_orange", kind="raw")
    window_row((BACK_F + 4.0, BODY_R0), (FACADE_F - 4.0, BODY_R0), (0, -1), -6.2, -4.8, 12, rng, lit=0.55)
    window_row((BACK_F + 4.0, BODY_R0), (FACADE_F - 16.0, BODY_R0), (0, -1), -13.5, -12.1, 9, rng, lit=0.4)
    window_row((BODY_F0 + 4.0, BODY_R0), (BACK_F - 3.0, BODY_R0), (0, -1), -17.0, -15.6, 6, rng, lit=0.5)
    # Right side (under the hopper frame).
    for (f0, f1, u1) in ((BODY_F0, WORKS[0], YARD_U), (WORKS[0], FACADE_F, TOP)):
        plate_face([V(f0, BODY_R1, BODY_U0), V(f1, BODY_R1, BODY_U0), V(f1, BODY_R1, u1), V(f0, BODY_R1, u1)], (0, 1, 0), rng, max_size=7.0, min_size=3.0)
    box((WORKS[0] + 1.0, BODY_R1, -8.6), (FACADE_F - 1.0, BODY_R1 + 0.25, -7.4), "guild_orange", kind="raw")
    window_row((WORKS[0] + 4.0, BODY_R1), (FACADE_F - 4.0, BODY_R1), (0, 1), -13.5, -12.1, 10, rng, lit=0.5)
    # Front (below the landing deck's slab) and back.
    plate_face([V(FACADE_F, BODY_R0, BODY_U0), V(FACADE_F, BODY_R1, BODY_U0), V(FACADE_F, BODY_R1, -DECK_SLAB), V(FACADE_F, BODY_R0, -DECK_SLAB)], (1, 0, 0), rng, max_size=8.0, min_size=3.5)
    window_row((FACADE_F, BODY_R0 + 6.0), (FACADE_F, BODY_R1 - 6.0), (1, 0), -13.0, -11.6, 12, rng, lit=0.5)
    window_row((FACADE_F, BODY_R0 + 6.0), (FACADE_F, BODY_R1 - 6.0), (1, 0), -21.0, -19.6, 12, rng, lit=0.35)
    plate_face([V(BODY_F0, BODY_R0, BODY_U0), V(BODY_F0, BODY_R1, BODY_U0), V(BODY_F0, BODY_R1, YARD_U), V(BODY_F0, BODY_R0, YARD_U)], (-1, 0, 0), rng, max_size=8.0, min_size=3.5)
    # The wall under the gallery windows, facing the yard (seen from the works deck and the yard).
    plate_face([V(BACK_F, BODY_R0, YARD_U), V(BACK_F, RIGHT_R, YARD_U), V(BACK_F, RIGHT_R, TOP), V(BACK_F, BODY_R0, TOP)], (-1, 0, 0), rng, max_size=4.5, min_size=2.0)
    window_row((BACK_F, BODY_R0 + 5.0), (BACK_F, RIGHT_R - 3.0), (-1, 0), -5.6, -4.2, 12, rng, lit=0.7)
    box((BACK_F - 0.25, BODY_R0 + 1.0, -3.2), (BACK_F, RIGHT_R - 0.5, -2.4), "guild_orange", kind="raw")
    plate_face([V(WORKS[0], RIGHT_R, YARD_U), V(WORKS[0], BODY_R1, YARD_U), V(WORKS[0], BODY_R1, TOP), V(WORKS[0], RIGHT_R, TOP)], (-1, 0, 0), rng, max_size=4.5, min_size=2.0)
    plate_face([V(WORKS[0], RIGHT_R, YARD_U), V(BACK_F, RIGHT_R, YARD_U), V(BACK_F, RIGHT_R, TOP), V(WORKS[0], RIGHT_R, TOP)], (0, -1, 0), rng, max_size=4.5, min_size=2.0)
    # The strip of roof beside the concourse's left wall: plating, with plant on it.
    plate_face([V(BACK_F, BODY_R0, TOP), V(FACADE_F, BODY_R0, TOP), V(FACADE_F, LEFT_R, TOP), V(BACK_F, LEFT_R, TOP)], (0, 0, 1), rng, max_size=5.0, min_size=2.0, height=0.05)
    # Underside: plates, and deep girders running fore and aft.
    plate_face([V(BODY_F0, BODY_R0, BODY_U0), V(FACADE_F, BODY_R0, BODY_U0), V(FACADE_F, BODY_R1, BODY_U0), V(BODY_F0, BODY_R1, BODY_U0)], (0, 0, -1), rng, max_size=11.0, min_size=5.0, height=0.12)
    for r in (-24.0, -8.0, 8.0, 24.0, 33.0):
        box((BODY_F0 - 2.0, r - 1.2, BODY_U0 - 3.5), (FACADE_F + 1.0, r + 1.2, BODY_U0), "iron_plate", kind="mass")
    for f in (-40.0, -20.0, 0.0, 16.0):
        box((f - 0.8, BODY_R0 + 1.0, BODY_U0 - 2.4), (f + 0.8, BODY_R1 - 1.0, BODY_U0), "iron_dark", kind="mass")


def rock_ties(rng):
    """Girders from the body's keel back and down into the rock, and tension cables from the rock's girdle."""
    c, ax = rock.C, rock.AX
    for start, aim in ((V(-30.0, -24.0, BODY_U0 - 2.0), V(-110.0, -70.0, -80.0)), (V(-30.0, 8.0, BODY_U0 - 2.0), V(-100.0, 0.0, -90.0)),
                       (V(-10.0, -8.0, BODY_U0 - 2.0), V(-90.0, -30.0, -95.0)), (V(-30.0, 33.0, BODY_U0 - 2.0), V(-120.0, 30.0, -70.0)),
                       (V(BODY_F0 + 6.0, BODY_R0 + 1.0, -16.0), V(-110.0, -110.0, -20.0)), (V(BODY_F0 + 6.0, BODY_R0 + 1.0, -28.0), V(-100.0, -100.0, -50.0))):
        d = Vector(((aim[0] - c[0]) / ax[0], (aim[1] - c[1]) / ax[1], (aim[2] - c[2]) / ax[2])).normalized()
        end, _ = rock.rock_point(d)
        end = end + (c - end).normalized() * 3.0
        axis = (end - start).normalized()
        cyl(start, end, 1.5, "iron_plate", n=10, kind="raw")
        for t in (0.04, 0.5):
            flange(start.lerp(end, t), axis, 1.5, "guild_orange" if t > 0.3 else "iron_dark", thick=0.9, lip=0.3, n=10)
        flange(end - axis * 3.6, axis, 1.5, "iron_dark", thick=1.6, lip=1.3, n=10)
        e1, e2 = perpendiculars(axis)
        ring = [e1 * 1.5 + e2 * 1.5, e1 * 1.5 - e2 * 1.5, -e1 * 1.5 - e2 * 1.5, -e1 * 1.5 + e2 * 1.5]
        chexa([start + o for o in ring] + [end + o for o in ring], "exterior")


def yard(rng):
    """The yard behind the concourse, 11 m below the gallery's windows: plated, lit, cluttered."""
    f0, f1, r0, r1, u = BODY_F0, BACK_F, BODY_R0, BODY_R1, YARD_U
    plate_face([V(f0, r0, u), V(f1, r0, u), V(f1, r1, u), V(f0, r1, u)], (0, 0, 1), rng, max_size=4.0, min_size=1.8, height=0.05, gap=0.05,
               alt=(("iron_dark", 0.2), ("rust", 0.1), ("floor_grate", 0.08)))
    # Painted lanes and hazard edges.
    for r in (-16.0, 9.0):
        for dr in (-1.9, 1.9):
            bar(V(f0 + 2.0, r + dr, u + 0.055), V(f1 - 8.0, r + dr, u + 0.055), 0.2, 0.02, "hazard", kind="raw")
    with placed((f0 + 0.2, r0, u + 0.05), forward=(0, 1, 0)):
        stripes(r1 - r0, 0.8, thick=0.02, pitch=1.0, sink=0.0)
    # Kerb and rail along the yard's open left edge.
    rail_run(V(f0 + 1.0, r0 + 0.3, u), V(f1 - 0.5, r0 + 0.3, u), slot="hazard", collide=False)
    # Ore tubs on the rails that run out of the adits.
    for (r, fs) in ((-16.0, (-45.0, -41.2, -37.4)), (9.0, (-44.0, -40.2))):
        for f in fs:
            with placed((f, r, u + 0.14), forward=(1, 0, 0)):
                ore_tub(rng)
    # A row of vertical tanks against the wall under the gallery, with a pipe manifold.
    for k, r in enumerate((-26.0, -21.5, -4.0, 0.5, 5.0)):
        slot = ("iron_plate", "pipe_green", "iron_plate", "rust", "iron_plate")[k]
        cyl((f1 - 2.6, r, u), (f1 - 2.6, r, u + 6.4), 1.8, slot, n=14, kind="raw")
        revolve((f1 - 2.6, r, u + 6.4), (0, 0, 1), [(0.0, 1.8), (0.5, 1.5), (0.9, 0.8), (1.0, 0.0)], slot, n=14, kind="raw")
        revolve((f1 - 2.6, r, u + 3.0), (0, 0, 1), [(0.0, 1.86), (0.5, 1.86), (0.5, 1.78), (0.0, 1.78)], "guild_orange" if k % 2 == 0 else "iron_dark", n=14, kind="raw", loop=True)
        pipe_run([V(f1 - 2.6, r, u + 7.4), V(f1 - 2.6, r, u + 8.2), V(f1 - 0.5, r, u + 8.2)], 0.22, "iron_plate", n=6, flanges=0)
    pipe_run([V(f1 - 0.5, -27.0, u + 8.2), V(f1 - 0.5, 19.0, u + 8.2)], 0.3, "pipe_green", n=8, flanges=7.0)
    pipe_run([V(f1 - 0.55, -27.0, u + 7.3), V(f1 - 0.55, 19.0, u + 7.3)], 0.2, "foil_gold", n=6, flanges=9.0)
    # A pipe rack across the yard, from the tank farm side to the smelter side.
    rack_f = -33.0
    for r in spread(r0 + 2.0, r1 - 2.0, 7):
        for df in (-1.4, 1.4):
            box((rack_f + df - 0.15, r - 0.15, u), (rack_f + df + 0.15, r + 0.15, u + 5.2), "iron_dark", kind="raw")
        box((rack_f - 1.7, r - 0.15, u + 5.0), (rack_f + 1.7, r + 0.15, u + 5.3), "iron_dark", kind="raw")
        box((rack_f - 1.7, r - 0.15, u + 3.6), (rack_f + 1.7, r + 0.15, u + 3.85), "iron_dark", kind="raw")
    for df, radius, slot, level in ((-1.1, 0.34, "iron_plate", 5.3), (-0.3, 0.26, "guild_orange", 5.3), (0.45, 0.3, "pipe_green", 5.3), (1.15, 0.2, "foil_gold", 5.3),
                                    (-0.8, 0.3, "rust", 3.85), (0.2, 0.36, "iron_plate", 3.85), (1.0, 0.18, "metal_bare", 3.85)):
        pipe_run([V(rack_f + df, r0 - 6.0, u + level + radius), V(rack_f + df, r1 + 3.0, u + level + radius)], radius, slot, n=8, flanges=8.0)
    # Stacks of cast slabs waiting to go up to the deck, a mobile crane, drums, crates, lamps.
    for (f, r, n) in ((-46.0, -4.0, 4), (-46.0, 0.0, 3), (-42.0, -3.0, 2), (-27.0, 13.0, 3), (-27.0, 17.5, 2)):
        for k in range(n):
            box((f - 1.6, r - 0.9, u + 0.06 + k * 0.5), (f + 1.6, r + 0.9, u + 0.46 + k * 0.5), "metal_bare" if (k + int(f)) % 3 else "rust", kind="raw")
            box((f - 1.2, r - 1.0, u + 0.46 + k * 0.5), (f - 0.9, r + 1.0, u + 0.56 + k * 0.5), "iron_dark", kind="raw")
            box((f + 0.9, r - 1.0, u + 0.46 + k * 0.5), (f + 1.2, r + 1.0, u + 0.56 + k * 0.5), "iron_dark", kind="raw")
    with placed((-40.0, 22.0, u), forward=(0.3, -1, 0)):
        box((-2.4, -1.5, 0.0), (2.4, -0.9, 0.8), "rubber", kind="raw")
        box((-2.4, 0.9, 0.0), (2.4, 1.5, 0.8), "rubber", kind="raw")
        box((-2.0, -1.0, 0.4), (2.0, 1.0, 1.5), "iron_dark", kind="raw")
        box((-1.8, -1.3, 1.5), (1.4, 1.3, 3.2), "guild_orange", kind="raw")
        box((1.0, -1.2, 2.0), (1.42, 0.2, 3.0), "window_lit", kind="raw")
        box_truss(V(0.6, 0.6, 3.0), V(9.5, 0.6, 9.0), 0.4, 0.4, 7, chord=0.1, web=0.06, slot="hazard")
        cyl(V(9.5, 0.6, 9.0), V(9.5, 0.6, 3.6), 0.03, "metal_dark", n=4, kind="raw")
        box((9.2, 0.3, 3.0), (9.8, 0.9, 3.6), "iron_dark", kind="raw")
    for (f, r) in ((-49.0, 30.0), (-48.2, 31.0), (-49.2, 32.2), (-26.5, -11.0), (-27.4, -11.6)):
        props.drum((f, r, u + 0.05), radius=0.45, height=1.3, slot=rng.choice(("guild_orange", "rust", "pipe_green")), collide=False)
    for (f, r) in ((-49.5, -26.0), (-38.0, -26.5), (-49.0, 20.0), (-38.0, 3.0), (-27.0, 26.0), (-46.0, 34.0)):
        lattice_mast(V(f, r, u), 6.0, half=0.3, chord=0.09, web=0.05, bays=3)
        box((f - 0.7, r - 0.7, u + 6.0), (f + 0.7, r + 0.7, u + 6.2), "iron_dark", kind="raw")
        box((f - 0.55, r - 0.55, u + 5.9), (f + 0.55, r + 0.55, u + 6.0), "light_sodium", kind="raw")
    note_light("yard_lamp", (-42.0, 0.0, u + 6.0), (1.0, 0.72, 0.40), 320000, 50.0)
    # A control hut on stilts in the left-hand corner, with a lit window toward the gallery.
    hf, hr = -29.0, -27.0
    for df in (-1.8, 1.8):
        for dr in (-1.8, 1.8):
            box((hf + df - 0.12, hr + dr - 0.12, u), (hf + df + 0.12, hr + dr + 0.12, u + 2.6), "iron_dark", kind="raw")
    box((hf - 2.2, hr - 2.2, u + 2.6), (hf + 2.2, hr + 2.2, u + 5.4), "iron_plate", kind="raw")
    box((hf - 2.4, hr - 2.4, u + 5.4), (hf + 2.4, hr + 2.4, u + 5.6), "guild_orange", kind="raw")
    box((hf - 2.25, hr - 1.6, u + 3.7), (hf - 2.15, hr + 1.6, u + 4.9), "window_lit", kind="raw")
    box((hf - 1.6, hr + 2.15, u + 3.7), (hf + 1.6, hr + 2.25, u + 4.9), "window_lit", kind="raw")
    cbox((f0, r0, u - 0.5), (f1, r1, u), "exterior")


def ore_tub(rng):
    """A mine tub on rails: local F along the track, standing on the rail tops."""
    for f in (-1.0, 1.0):
        for r in (-0.7, 0.7):
            cyl((f, r - 0.07, 0.3), (f, r + 0.07, 0.3), 0.3, "metal_dark", n=10, kind="raw")
    box((-1.5, -0.6, 0.3), (1.5, 0.6, 0.55), "iron_dark", kind="raw")
    hexa([V(-1.3, -0.75, 0.55), V(1.3, -0.75, 0.55), V(1.3, 0.75, 0.55), V(-1.3, 0.75, 0.55),
          V(-1.7, -1.1, 1.9), V(1.7, -1.1, 1.9), V(1.7, 1.1, 1.9), V(-1.7, 1.1, 1.9)], rng.choice(("rust", "guild_orange", "iron_plate")), kind="raw")
    hexa([V(-1.55, -0.98, 1.85), V(1.55, -0.98, 1.85), V(1.55, 0.98, 1.85), V(-1.55, 0.98, 1.85),
          V(-0.9, -0.5, 2.3 + rng.uniform(0, 0.3)), V(0.8, -0.4, 2.35), V(0.9, 0.5, 2.25), V(-0.7, 0.45, 2.4)], "ore", kind="raw")
    box((-1.9, -0.08, 0.36), (-1.5, 0.08, 0.5), "metal_dark", kind="raw")
    box((1.5, -0.08, 0.36), (1.9, 0.08, 0.5), "metal_dark", kind="raw")


def roof_strip(rng):
    """Plant on the strip of the body's roof along the concourse's left wall."""
    r0, r1, u = BODY_R0, LEFT_R, TOP
    for f, w, h in ((-18.0, 5.0, 2.4), (-6.0, 4.0, 3.2), (6.0, 6.0, 2.2), (17.0, 3.5, 2.8)):
        box((f, r0 + 0.5, u), (f + w, r1 - 0.4, u + h), "iron_plate", kind="raw")
        grille((f + 0.4, r0 + 0.38, u + 0.4), (f + w - 0.4, r0 + 0.5, u + h - 0.4), 2, slot="iron_dark", pitch=0.3)
        box((f + 0.3, r0 + 0.9, u + h), (f + w - 0.3, r1 - 0.8, u + h + 0.2), "iron_dark", kind="raw")
    for u2, radius, slot in ((u + 4.6, 0.4, "iron_plate"), (u + 5.5, 0.28, "guild_orange"), (u + 6.2, 0.22, "pipe_green")):
        pipe_run([V(BACK_F + 0.5, LEFT_R - radius - 0.25, u2), V(FACADE_F - 0.5, LEFT_R - radius - 0.25, u2)], radius, slot, n=8, flanges=7.0)
    for f in spread(BACK_F + 2.0, FACADE_F - 2.0, 9):
        box((f - 0.08, LEFT_R - 1.1, u + 4.0), (f + 0.08, LEFT_R, u + 6.6), "iron_dark", kind="raw")
    rail_run(V(BACK_F + 0.3, r0 + 0.25, u), V(FACADE_F - 0.3, r0 + 0.25, u), slot="hazard", collide=False)


def build_body(rng_of):
    with section("body"):
        hull(rng_of(51))
        rock_ties(rng_of(52))
    with section("yard"):
        yard(rng_of(53))
        roof_strip(rng_of(54))
    return {}
