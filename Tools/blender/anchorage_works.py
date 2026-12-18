"""The Anchorage's works: the smelter (a blast furnace with its stack, stoves, dust catcher and
cast house, standing on a platform in a notch quarried from the rock's flank), the ore hoppers
beside the works deck, the conveyor that brings ore across the yard from the quarry and the skip
incline that carries it up to the furnace's top."""

from anchorage_kit import *
from anchorage_plan import *
import anchorage_rock as rock

FC = V(FURNACE[0], FURNACE[1], 0.0)
BASE = SMELTER_U
HEARTH_R = 11.0
CHARGE_U = (66.0, 75.0)                 # the charging house on the furnace's top
INCLINE_FOOT = V(0.0, 54.0, -2.0)       # on the aft face of the transfer house at the docking arm's root
INCLINE_HEAD = V(FURNACE[0] + 5.5, FURNACE[1] + 1.0, 70.0)


def ring_deck(centre, r0, r1, u, n=24, slot="floor_grate", rail=True, posts=None):
    """A ring of walkway round a vertical axis, with a rail round its outer edge."""
    c = Vector((centre[0], centre[1], 0.0))
    revolve((c[0], c[1], u - 0.25), (0, 0, 1), [(0.0, r0), (0.0, r1), (0.25, r1), (0.25, r0)], [slot, "iron_dark", slot, "iron_dark"], n=n, kind="raw", loop=True)
    if rail:
        for h, t in ((1.1, 0.07), (0.55, 0.04)):
            revolve((c[0], c[1], u + h - t), (0, 0, 1), [(0.0, r1 - 0.08), (0.0, r1), (t, r1), (t, r1 - 0.08)], "guild_orange" if h > 1 else "iron_dark", n=n, kind="raw", loop=True)
        for k in range(posts or n):
            a = 2 * math.pi * (k + 0.5) / (posts or n)
            p = V(c[0] + math.cos(a) * (r1 - 0.04) * math.cos(math.pi / n), c[1] + math.sin(a) * (r1 - 0.04) * math.cos(math.pi / n), u)
            box((p[0] - 0.05, p[1] - 0.05, u), (p[0] + 0.05, p[1] + 0.05, u + 1.1), "iron_dark", kind="raw")
    # brackets under it
    for k in range(n // 2):
        a = 2 * math.pi * (2 * k + 0.5) / n
        d = V(math.cos(a), math.sin(a), 0)
        bar(c + d * (r0 - 0.2) + V(0, 0, u - 2.2), c + d * (r1 - 0.4) + V(0, 0, u - 0.25), 0.18, 0.18, "iron_dark", kind="raw")


def torus(centre, radius, tube, slot, n=24, m=8, axis=(0, 0, 1)):
    profile = [(math.sin(2 * math.pi * k / m) * tube, radius + math.cos(2 * math.pi * k / m) * tube) for k in range(m)]
    revolve(centre, axis, profile, slot, n=n, kind="raw", loop=True)


def platform(rng):
    """The smelter's platform in the rock's notch: a plated slab with rails round its open edges."""
    f0, f1, r0, r1 = SMELTER
    plated_box((f0, r0, BASE - 9.0), (f1, r1, BASE), rng, sides="+f+r+u-f", max_size=6.0, min_size=2.8, height=0.08, collide="exterior")
    box((f0 - 0.2, r1, BASE - 2.4), (f1 + 0.2, r1 + 0.25, BASE - 1.4), "guild_orange", kind="raw")
    box((f1, r0 + 26.0, BASE - 2.4), (f1 + 0.25, r1, BASE - 1.4), "guild_orange", kind="raw")
    for p0, p1 in ((V(f1 - 0.3, BODY_R1 + 1.0, BASE), V(f1 - 0.3, r1 - 0.3, BASE)), (V(f1 - 0.3, r1 - 0.3, BASE), V(f0 + 0.3, r1 - 0.3, BASE))):
        rail_run(p0, p1, post_gap=3.0, collide=False, kind="raw")
    # Struts from the platform's outer edge down and back to the rock.
    c, ax = rock.C, rock.AX
    for start, aim in ((V(f1 - 6.0, r1 - 3.0, BASE - 9.0), V(-100.0, 60.0, -60.0)), (V(-70.0, r1 - 3.0, BASE - 9.0), V(-120.0, 70.0, -50.0)), (V(f0 + 8.0, r1 - 3.0, BASE - 9.0), V(-140.0, 80.0, -30.0))):
        d = Vector(((aim[0] - c[0]) / ax[0], (aim[1] - c[1]) / ax[1], (aim[2] - c[2]) / ax[2])).normalized()
        end, _ = rock.rock_point(d)
        end = end + (c - end).normalized() * 3.0
        cyl(start, end, 1.4, "iron_plate", n=10, kind="raw")
        axis = (end - start).normalized()
        flange(start.lerp(end, 0.5), axis, 1.4, "guild_orange", thick=0.9, lip=0.3, n=10)
        flange(end - axis * 3.5, axis, 1.4, "iron_dark", thick=1.5, lip=1.2, n=10)
    # Work lamps on masts.
    for f, r in ((f1 - 2.0, 60.0), (f1 - 2.0, r1 - 2.0), (-88.0, r1 - 2.0), (f0 + 3.0, 40.0)):
        lattice_mast(V(f, r, BASE), 12.0, half=0.45, bays=5)
        box((f - 1.0, r - 1.0, BASE + 12.0), (f + 1.0, r + 1.0, BASE + 12.2), "iron_dark", kind="raw")
        box((f - 0.8, r - 0.8, BASE + 11.86), (f + 0.8, r + 0.8, BASE + 12.0), "light_sodium", kind="raw")
    note_light("smelter_lamp", (f1 - 4.0, 62.0, BASE + 10.0), (1.0, 0.72, 0.40), 400000, 60.0)
    note_light("smelter_lamp", (-90.0, r1 - 4.0, BASE + 10.0), (1.0, 0.72, 0.40), 400000, 60.0)


def furnace(rng):
    c = V(FC[0], FC[1], BASE)
    n = 24
    # Foundation, then the shell from hearth to throat as one turned solid.
    revolve(c, (0, 0, 1), [(0.0, 15.5), (2.0, 15.5), (2.0, 14.0)], "iron_dark", n=8, kind="raw")
    shell = [(2.0, HEARTH_R), (10.0, HEARTH_R), (18.0, 13.0), (24.0, 13.0), (66.0, 8.0), (72.0, 8.0), (80.0, 4.6)]
    revolve(c, (0, 0, 1), shell, ["iron_dark", "rust", "rust", "iron_plate", "iron_dark", "rust", "rust"], n=n, kind="raw")
    cloft_rings = [ngon(HEARTH_R, BASE, 8, centre=(FC[0], FC[1])), ngon(13.0, BASE + 21.0, 8, centre=(FC[0], FC[1])), ngon(8.0, BASE + 66.0, 8, centre=(FC[0], FC[1])),
                   ngon(6.0, BASE + 89.0, 8, centre=(FC[0], FC[1]))]
    cloft(cloft_rings, "exterior")
    # Hoops and cooling staves on the shaft.
    for k in range(9):
        u = 24.0 + k * 4.7
        radius = lerp(13.0, 8.0, (u - 24.0) / 42.0)
        revolve(c + V(0, 0, u - 0.3), (0, 0, 1), [(0.0, radius + 0.25), (0.6, radius + 0.25 - 0.07), (0.6, radius - 0.2), (0.0, radius - 0.1)], "iron_dark" if k % 3 else "guild_orange", n=n, kind="raw", loop=True)
    for k in range(n):
        a = 2 * math.pi * (k + 0.5) / n
        d = V(math.cos(a), math.sin(a), 0)
        bar(c + d * 13.12 * math.cos(math.pi / n) + V(0, 0, 24.3), c + d * 8.12 * math.cos(math.pi / n) + V(0, 0, 65.8), 0.5, 0.22, "iron_dark" if k % 4 else "rust", kind="raw", up=d)
    for u in (4.0, 8.0):
        revolve(c + V(0, 0, u - 0.25), (0, 0, 1), [(0.0, HEARTH_R + 0.2), (0.5, HEARTH_R + 0.2), (0.5, HEARTH_R - 0.1), (0.0, HEARTH_R - 0.1)], "iron_dark", n=n, kind="raw", loop=True)
    # The bustle pipe round the bosh, tuyeres down from it with glowing peep sights.
    bustle_u, bustle_r = 14.0, 15.6
    torus(c + V(0, 0, bustle_u), bustle_r, 1.15, "iron_plate", n=n, m=8)
    for k in range(16):
        a = 2 * math.pi * k / 16
        d = V(math.cos(a), math.sin(a), 0)
        pipe([c + d * bustle_r + V(0, 0, bustle_u - 1.0), c + d * (bustle_r - 0.6) + V(0, 0, 10.4), c + d * (HEARTH_R + 0.5) + V(0, 0, 8.6)], 0.32, "iron_dark", n=6, kind="raw")
        cyl(c + d * (HEARTH_R + 1.3) + V(0, 0, 8.6), c + d * (HEARTH_R + 1.42) + V(0, 0, 8.6), 0.2, "slag_glow", n=6, kind="raw")
        cyl(c + d * (HEARTH_R + 0.4) + V(0, 0, 8.6), c + d * (HEARTH_R + 1.3) + V(0, 0, 8.6), 0.3, "iron_dark", n=6, kind="raw")
        if k % 2 == 0:
            bar(c + d * bustle_r + V(0, 0, bustle_u + 1.1), c + d * 13.0 + V(0, 0, 21.0), 0.25, 0.25, "iron_dark", kind="raw")
    # Walkways: the tuyere floor, the bustle gallery, one half-way up, the throat, the top.
    ring_deck(c, HEARTH_R + 0.1, 17.8, BASE + 6.0, n=n)
    ring_deck(c, 13.3, 18.2, BASE + 17.0, n=n)
    ring_deck(c, lerp(13.0, 8.0, 18.0 / 42.0) + 0.4, lerp(13.0, 8.0, 18.0 / 42.0) + 3.0, BASE + 42.0, n=n)
    ring_deck(c, 8.3, 11.4, BASE + 66.0, n=n)
    # Legs under the bustle gallery and a stair tower up the aft side, with bridges to each walkway.
    for k in range(8):
        a = 2 * math.pi * (k + 0.5) / 8
        d = V(math.cos(a), math.sin(a), 0)
        box_truss(c + d * 17.4, c + d * 17.4 + V(0, 0, 16.6), 0.45, 0.45, 5, chord=0.16, web=0.09, slot="iron_dark", up=d)
    tower = V(FC[0] - 21.5, FC[1] - 6.0, BASE)
    box_truss(tower, tower + V(0, 0, 82.0), 2.0, 1.4, 20, chord=0.22, web=0.12, slot="iron_dark", up=(1, 0, 0))
    for k in range(40):
        u0 = k * 2.05
        a, b = (-1.2, 1.2) if k % 2 == 0 else (1.2, -1.2)
        bar(tower + V(0, a, u0), tower + V(0, b, u0 + 2.05), 1.0, 0.12, "floor_grate", kind="raw")
    for u, radius in ((6.0, 17.8), (17.0, 18.2), (42.0, lerp(13.0, 8.0, 18.0 / 42.0) + 3.0), (66.0, 11.4)):
        d = (V(tower[0], tower[1], 0) - V(FC[0], FC[1], 0)).normalized()
        start = V(FC[0], FC[1], BASE + u) + d * (radius - 0.3)
        end = V(tower[0], tower[1], BASE + u) - d * 1.4
        bar(start + V(0, 0, -0.12), end + V(0, 0, -0.12), 1.3, 0.22, "floor_grate", kind="raw")
        side = V(-d[1], d[0], 0)
        for s in (-0.62, 0.62):
            bar(start + side * s + V(0, 0, 1.05), end + side * s + V(0, 0, 1.05), 0.07, 0.07, "guild_orange", kind="raw")
            bar(start + side * s + V(0, 0, 0.5), end + side * s + V(0, 0, 0.5), 0.05, 0.05, "iron_dark", kind="raw")
    # The charging house on top: where the skips tip.
    lo, hi = CHARGE_U
    revolve(V(FC[0], FC[1], lo), (0, 0, 1), [(0.0, 6.0), (hi - lo - 1.2, 6.0), (hi - lo, 4.6)], ["iron_plate", "iron_dark"], n=12, kind="raw")
    revolve(V(FC[0], FC[1], lo + 3.0), (0, 0, 1), [(0.0, 6.12), (1.2, 6.12), (1.2, 5.9), (0.0, 5.9)], "guild_orange", n=12, kind="raw", loop=True)
    for k in range(12):
        if k % 3 == 0:
            continue
        a = 2 * math.pi * (k + 0.5) / 12
        d = V(math.cos(a), math.sin(a), 0)
        side = V(-d[1], d[0], 0)
        at = V(FC[0], FC[1], lo + 6.0) + d * 6.0 * math.cos(math.pi / 12)
        hexa([at - side * 0.9 - d * 0.1, at + side * 0.9 - d * 0.1, at + side * 0.9 + d * 0.06, at - side * 0.9 + d * 0.06,
              at - side * 0.9 - d * 0.1 + V(0, 0, 1.3), at + side * 0.9 - d * 0.1 + V(0, 0, 1.3), at + side * 0.9 + d * 0.06 + V(0, 0, 1.3), at - side * 0.9 + d * 0.06 + V(0, 0, 1.3)],
             "furnace_glow", kind="raw")
    # Four offtakes climb outside the charging house and lean in to the stack.
    stack0 = hi
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        d = V(math.cos(a), math.sin(a), 0)
        pipe([V(FC[0], FC[1], BASE + 70.0) + d * 7.6, V(FC[0], FC[1], BASE + 74.0) + d * 8.6, V(FC[0], FC[1], lo + 20.0) + d * 8.6, V(FC[0], FC[1], lo + 33.0) + d * 2.4],
             1.05, "rust" if k % 2 else "iron_plate", n=8, kind="raw")
        flange(V(FC[0], FC[1], lo + 8.0) + d * 8.6, (0, 0, 1), 1.05, "iron_dark", thick=0.5, lip=0.25, n=8)
        flange(V(FC[0], FC[1], lo + 16.0) + d * 8.6, (0, 0, 1), 1.05, "guild_orange", thick=0.5, lip=0.25, n=8)
        bar(V(FC[0], FC[1], lo + 12.0) + d * 7.6, V(FC[0], FC[1], lo + 12.0) + d * 3.2, 0.3, 0.3, "iron_dark", kind="raw")
    # The stack.
    stack = [(0.0, 3.5), (STACK_TOP - stack0 - 14.0, 2.7), (STACK_TOP - stack0 - 12.0, 3.1), (STACK_TOP - stack0 - 2.0, 3.0), (STACK_TOP - stack0, 3.3), (STACK_TOP - stack0, 2.5), (STACK_TOP - stack0 - 1.5, 2.5)]
    revolve(V(FC[0], FC[1], stack0), (0, 0, 1), stack, ["iron_plate", "iron_dark", "rust", "iron_dark", "iron_dark", "slag_glow", "slag_glow"], n=16, kind="raw")
    for k in range(8):
        u = stack0 + 8.0 + k * 5.2
        radius = lerp(3.5, 2.7, (u - stack0) / (STACK_TOP - stack0 - 14.0))
        if u < STACK_TOP - 16.0:
            revolve(V(FC[0], FC[1], u), (0, 0, 1), [(0.0, radius + 0.14), (0.45, radius + 0.13), (0.45, radius - 0.1), (0.0, radius - 0.1)], "guild_orange" if k % 3 == 1 else "iron_dark", n=16, kind="raw", loop=True)
    # Glowing vents round the stack's head, in two rows, and a gallery with warning lamps below them.
    for row, u in enumerate((STACK_TOP - 10.6, STACK_TOP - 6.4)):
        for k in range(8):
            a = 2 * math.pi * (k + 0.5 * row) / 8
            d = V(math.cos(a), math.sin(a), 0)
            side = V(-d[1], d[0], 0)
            at = V(FC[0], FC[1], u) + d * 3.02
            hexa([at - side * 0.42 - d * 0.2, at + side * 0.42 - d * 0.2, at + side * 0.42 + d * 0.1, at - side * 0.42 + d * 0.1,
                  at - side * 0.42 - d * 0.2 + V(0, 0, 2.6), at + side * 0.42 - d * 0.2 + V(0, 0, 2.6), at + side * 0.42 + d * 0.1 + V(0, 0, 2.6), at - side * 0.42 + d * 0.1 + V(0, 0, 2.6)],
                 "slag_glow", kind="raw")
            for dz in (0.0, 2.6):
                bar(at - side * 0.55 + d * 0.16 + V(0, 0, dz), at + side * 0.55 + d * 0.16 + V(0, 0, dz), 0.16, 0.2, "iron_dark", kind="raw", up=d)
    ring_deck(V(FC[0], FC[1], 0), 2.9, 5.0, STACK_TOP - 15.0, n=16, posts=16)
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        ball(V(FC[0] + math.cos(a) * 4.9, FC[1] + math.sin(a) * 4.9, STACK_TOP - 13.6), 0.32, "light_red", n=8, kind="raw")
    kit.LIGHTS.append({"kind": "beacon_stack", "point": [FC[0], FC[1] + 5.2, STACK_TOP - 13.0], "colour": [1.0, 0.1, 0.05], "lumens_suggested": 60000, "radius_m": 150.0})
    note_light("stack_glow", (FC[0], FC[1], STACK_TOP + 2.0), (1.0, 0.45, 0.12), 900000, 90.0)
    kit.COLLIDERS.append(([p for ring in (ngon(4.0, stack0, 8, centre=(FC[0], FC[1])), ngon(3.4, STACK_TOP, 8, centre=(FC[0], FC[1]))) for p in ring],
                          [(i, (i + 1) % 8, 8 + (i + 1) % 8, 8 + i) for i in range(8)] + [list(range(8)), list(range(15, 7, -1))], "exterior"))
    # The tap hole on the forward side, its runner glowing out to the slag yard, ladle cars on rails there.
    tap = c + V(HEARTH_R, 0, 0)
    box((tap[0] - 0.3, tap[1] - 1.6, BASE + 2.0), (tap[0] + 1.4, tap[1] + 1.6, BASE + 6.0), "iron_dark", kind="raw")
    box((tap[0] + 1.4, tap[1] - 0.7, BASE + 2.6), (tap[0] + 1.46, tap[1] + 0.7, BASE + 4.0), "slag_glow", kind="raw")
    run_end = SMELTER[1] - 14.0
    hexa([V(tap[0] + 1.4, tap[1] - 0.9, BASE), V(run_end, tap[1] - 0.9, BASE), V(run_end, tap[1] + 0.9, BASE), V(tap[0] + 1.4, tap[1] + 0.9, BASE),
          V(tap[0] + 1.4, tap[1] - 0.9, BASE + 2.4), V(run_end, tap[1] - 0.9, BASE + 0.9), V(run_end, tap[1] + 0.9, BASE + 0.9), V(tap[0] + 1.4, tap[1] + 0.9, BASE + 2.4)], "iron_dark", kind="raw")
    hexa([V(tap[0] + 1.4, tap[1] - 0.4, BASE + 2.3), V(run_end, tap[1] - 0.4, BASE + 0.8), V(run_end, tap[1] + 0.4, BASE + 0.8), V(tap[0] + 1.4, tap[1] + 0.4, BASE + 2.3),
          V(tap[0] + 1.4, tap[1] - 0.4, BASE + 2.46), V(run_end, tap[1] - 0.4, BASE + 0.96), V(run_end, tap[1] + 0.4, BASE + 0.96), V(tap[0] + 1.4, tap[1] + 0.4, BASE + 2.46)], "slag_glow", kind="raw")
    note_light("slag_runner", (tap[0] + 6.0, tap[1], BASE + 4.0), (1.0, 0.45, 0.12), 300000, 30.0)
    track_f = run_end + 2.6
    for df in (-0.9, 0.9):
        box((track_f + df - 0.08, 40.0, BASE), (track_f + df + 0.08, SMELTER[3] - 3.0, BASE + 0.18), "metal_dark", kind="raw")
    for k in range(20):
        r = 40.5 + k * 2.1
        box((track_f - 1.3, r, BASE), (track_f + 1.3, r + 0.3, BASE + 0.1), "iron_dark", kind="raw")
    for r, full in ((tap[1], True), (tap[1] + 9.0, True), (tap[1] + 17.0, False), (tap[1] - 8.0, False)):
        with placed((track_f, r, BASE + 0.18), forward=(0, 1, 0)):
            ladle_car(full)


def ladle_car(full=True):
    """A slag ladle on a rail car: local F along the track, standing on the rail tops."""
    for f in (-1.8, 1.8):
        for r in (-0.9, 0.9):
            cyl((f, r - 0.1, 0.4), (f, r + 0.1, 0.4), 0.4, "metal_dark", n=10, kind="raw")
    box((-2.6, -0.8, 0.4), (2.6, 0.8, 0.8), "iron_dark", kind="raw")
    for f in (-1.9, 1.9):
        prism([V(f - 0.2, -1.0, 0.8), V(f + 0.2, -1.0, 0.8), V(f + 0.2, -1.0, 2.6), V(f - 0.2, -1.0, 2.6)], (0, 2.0, 0), "iron_plate", kind="raw")
    revolve((0, 0, 0.9), (0, 0, 1), [(0.0, 0.9), (0.4, 1.3), (2.2, 1.65), (2.4, 1.65), (2.4, 1.45), (2.25, 1.45)], "rust", n=12, kind="raw")
    cyl((0, 0, 2.9), (0, 0, 3.15), 1.45, "slag_glow" if full else "decal_dark", n=12, kind="raw")
    for f in (-1.7, 1.7):
        cyl((f * 0.97, 0, 2.5), (f * 1.15, 0, 2.5), 0.22, "metal_dark", n=6, kind="raw")


def cast_house(rng):
    """The cast house on the furnace's inboard side: an iron shed with glowing bays and a lit roof vent."""
    f0, f1, r0, r1 = FC[0] - 12.0, FC[0] + 12.0, 14.0, FC[1] - 6.0
    eave, ridge = BASE + 9.0, BASE + 12.4
    bays_f = [(r0 + 2.0 + k * 7.4, r0 + 7.6 + k * 7.4) for k in range(3)]           # openings on the forward face
    box((f0 + 0.6, r0 + 0.6, BASE), (f1 - 0.6, r1, eave), "decal_dark", kind="raw")
    box((f0 + 0.8, r0 + 0.8, BASE + 0.05), (f1 - 0.7, r1 - 0.2, BASE + 0.4), "furnace_glow", kind="raw")
    # Forward face in piers and a lintel, plated.
    cursor = r0
    for a, b in bays_f + [(r1, r1)]:
        if a - cursor > 0.2:
            plated_box((f1 - 0.6, cursor, BASE), (f1, a, eave), rng, sides="+f", max_size=3.0, min_size=1.4, height=0.07)
        cursor = b
    for a, b in bays_f:
        plated_box((f1 - 0.6, a, BASE + 6.6), (f1, b, eave), rng, sides="+f", max_size=3.0, min_size=1.4, height=0.07)
        box((f1 - 0.5, a, BASE), (f1 - 0.44, b, BASE + 6.6), "furnace_glow", kind="raw")
        for k in range(1, 4):
            r = lerp(a, b, k / 4)
            box((f1 - 0.44, r - 0.08, BASE), (f1 - 0.3, r + 0.08, BASE + 6.6), "iron_dark", kind="raw")
        box((f1 - 0.44, a, BASE + 3.2), (f1 - 0.3, b, BASE + 3.4), "iron_dark", kind="raw")
        box((f1, a - 0.3, BASE + 6.6), (f1 + 0.5, b + 0.3, BASE + 7.0), "guild_orange", kind="raw")
    plated_box((f0, r0, BASE), (f0 + 0.6, r1, eave), rng, sides="-f", max_size=4.0, min_size=1.8, height=0.07)
    plated_box((f0, r0, BASE), (f1, r0 + 0.6, eave), rng, sides="-r", max_size=4.0, min_size=1.8, height=0.07)
    # The roof: two pitches to a ridge along R, with a raised vent along the ridge that glows.
    mid = (f0 + f1) / 2
    for a, b, sgn in ((f0 - 0.5, mid - 1.2, -1), (mid + 1.2, f1 + 0.5, 1)):
        lo_f, hi_f = (a, b) if sgn < 0 else (b, a)
        hexa([V(lo_f, r0 - 0.5, eave), V(hi_f, r0 - 0.5, ridge), V(hi_f, r1 + 0.3, ridge), V(lo_f, r1 + 0.3, eave),
              V(lo_f, r0 - 0.5, eave + 0.3), V(hi_f, r0 - 0.5, ridge + 0.3), V(hi_f, r1 + 0.3, ridge + 0.3), V(lo_f, r1 + 0.3, eave + 0.3)], "rust", kind="raw")
        for k in range(12):
            r = lerp(r0 - 0.3, r1, (k + 0.5) / 12)
            hexa([V(lo_f, r - 0.12, eave + 0.3), V(hi_f, r - 0.12, ridge + 0.3), V(hi_f, r + 0.12, ridge + 0.3), V(lo_f, r + 0.12, eave + 0.3),
                  V(lo_f, r - 0.12, eave + 0.5), V(hi_f, r - 0.12, ridge + 0.5), V(hi_f, r + 0.12, ridge + 0.5), V(lo_f, r + 0.12, eave + 0.5)], "iron_dark", kind="raw")
    for r in (r0 - 0.5, r1 - 0.1):
        prism([V(f0, r, eave), V(f1, r, eave), V(mid + 1.2, r, ridge), V(mid - 1.2, r, ridge)], (0, 0.4, 0), "iron_plate", kind="raw")
    box((mid - 1.2, r0 - 0.5, ridge - 0.2), (mid + 1.2, r1 + 0.3, ridge + 1.8), "iron_dark", kind="raw")
    for f in (mid - 1.26, mid + 1.2):
        box((f, r0, ridge + 0.5), (f + 0.06, r1, ridge + 1.5), "furnace_glow", kind="raw")
        for k in range(10):
            r = lerp(r0, r1, (k + 0.5) / 10)
            box((f - 0.03, r - 0.1, ridge + 0.4), (f + 0.09, r + 0.1, ridge + 1.6), "iron_dark", kind="raw")
    box((mid - 1.6, r0 - 0.7, ridge + 1.8), (mid + 1.6, r1 + 0.5, ridge + 2.1), "rust", kind="raw")
    note_light("cast_house", (f1 + 3.0, (r0 + r1) / 2, BASE + 4.0), (1.0, 0.40, 0.10), 400000, 40.0)
    cbox((f0, r0, BASE), (f1, r1, ridge + 2.0), "exterior")
    # Iron pigs cooling on the apron in front of the bays, and the name on the lintel.
    for k in range(5):
        for j in range(4):
            box((f1 + 2.0 + j * 1.3, r0 + 3.0 + k * 4.2, BASE + 0.05), (f1 + 3.0 + j * 1.3, r0 + 5.8 + k * 4.2, BASE + 0.4), "furnace_glow" if (k + j) % 5 == 0 else ("metal_bare" if (k * j) % 3 else "rust"), kind="raw")
    sign("CAST HOUSE", (f1 + 0.08, (r0 + r1) / 2, BASE + 7.2), (1, 0, 0), 0.2, "pad_paint", depth=0.08)


def stoves(rng):
    """Three hot-blast stoves and their chimney aft and outboard of the furnace, the hot-blast main to the bustle pipe,
    the dust catcher and the downcomer from the stack."""
    places = ((FC[0] - 20.0, FC[1] + 20.0), (FC[0] - 8.0, FC[1] + 27.0), (FC[0] - 27.0, FC[1] + 8.0))
    for k, (f, r) in enumerate(places):
        p = V(f, r, BASE)
        revolve(p, (0, 0, 1), [(0.0, 5.3), (1.0, 5.3), (1.0, 5.0), (44.0, 5.0), (47.0, 4.3), (49.5, 2.6), (50.6, 0.0)], ["iron_dark", "iron_dark", "iron_plate", "rust", "rust", "rust"], n=16, kind="raw")
        for j, u in enumerate((8.0, 18.0, 28.0, 38.0, 44.0)):
            revolve(p + V(0, 0, u), (0, 0, 1), [(0.0, 5.12), (0.7, 5.12), (0.7, 4.9), (0.0, 4.9)], "guild_orange" if j == 2 else "iron_dark", n=16, kind="raw", loop=True)
        d = (V(FC[0], FC[1], 0) - V(f, r, 0)).normalized()
        side = V(-d[1], d[0], 0)
        at = p + d * 4.9 + V(0, 0, 2.0)
        hexa([at - side * 0.9 - d * 0.2, at + side * 0.9 - d * 0.2, at + side * 0.9 + d * 0.5, at - side * 0.9 + d * 0.5,
              at - side * 0.9 - d * 0.2 + V(0, 0, 2.2), at + side * 0.9 - d * 0.2 + V(0, 0, 2.2), at + side * 0.9 + d * 0.5 + V(0, 0, 2.2), at - side * 0.9 + d * 0.5 + V(0, 0, 2.2)], "iron_dark", kind="raw")
        hexa([at - side * 0.6 + d * 0.5, at + side * 0.6 + d * 0.5, at + side * 0.6 + d * 0.56, at - side * 0.6 + d * 0.56,
              at - side * 0.6 + d * 0.5 + V(0, 0, 1.6), at + side * 0.6 + d * 0.5 + V(0, 0, 1.6), at + side * 0.6 + d * 0.56 + V(0, 0, 1.6), at - side * 0.6 + d * 0.56 + V(0, 0, 1.6)], "furnace_glow", kind="raw")
        # the hot-blast outlet high on the stove, down to the main
        reach = (V(FC[0], FC[1], 0) - V(f, r, 0)).length - 17.6
        pipe_run([p + d * 4.8 + V(0, 0, 36.0), p + d * reach + V(0, 0, 36.0), p + d * reach + V(0, 0, 27.3)], 0.9, "iron_plate", n=8, flanges=0)
        cbox((f - 5.0, r - 5.0, BASE), (f + 5.0, r + 5.0, BASE + 50.0), "exterior")
    # The main: a ring segment round the furnace's aft-outboard side at the height of the bustle gallery's roof, dropping to the bustle pipe.
    mains = []
    for k in range(9):
        a = math.radians(70.0 + k * 13.0)
        mains.append(V(FC[0] + math.cos(a) * 17.6, FC[1] + math.sin(a) * 17.6, BASE + 26.4))
    mains.append(V(FC[0] + math.cos(math.radians(174.0)) * 15.6, FC[1] + math.sin(math.radians(174.0)) * 15.6, BASE + 26.4))
    mains.append(V(FC[0] + math.cos(math.radians(174.0)) * 15.6, FC[1] + math.sin(math.radians(174.0)) * 15.6, BASE + 15.0))
    pipe(mains, 1.2, "guild_orange", n=10, kind="raw")
    for k in range(1, 9, 2):
        flange(mains[k], mains[k + 1] - mains[k - 1], 1.2, "iron_dark", thick=0.5, lip=0.3, n=10)
        bar(mains[k] + V(0, 0, -1.2), V(mains[k][0], mains[k][1], BASE + 17.0), 0.3, 0.3, "iron_dark", kind="raw", up=(1, 0, 0))
    # The stoves' chimney.
    chim = V(FC[0] - 30.0, FC[1] + 24.0, BASE)
    revolve(chim, (0, 0, 1), [(0.0, 2.6), (3.0, 2.2), (86.0, 1.4), (88.0, 1.7), (88.0, 1.2), (86.5, 1.2)], ["iron_dark", "iron_plate", "iron_dark", "iron_dark", "decal_dark"], n=12, kind="raw")
    for u in (20.0, 40.0, 60.0, 78.0):
        revolve(chim + V(0, 0, u), (0, 0, 1), [(0.0, lerp(2.2, 1.4, u / 86.0) + 0.12), (0.5, lerp(2.2, 1.4, u / 86.0) + 0.12), (0.5, 1.2), (0.0, 1.2)], "guild_orange" if u == 60.0 else "iron_dark", n=12, kind="raw", loop=True)
    ball(chim + V(0, 0, 89.0), 0.35, "light_red", n=8, kind="raw")
    cbox((chim[0] - 2.2, chim[1] - 2.2, BASE), (chim[0] + 2.2, chim[1] + 2.2, BASE + 88.0), "exterior")
    for (f, r) in places[:2]:
        pipe_run([V(f, r, BASE + 3.0) + (chim - V(f, r, BASE)).normalized() * 4.9, V(chim[0], chim[1], BASE + 3.0) + (V(f, r, BASE) - chim).normalized() * 2.0], 1.0, "iron_dark", n=8, flanges=6.0)
    # The dust catcher forward and outboard of the furnace, and the downcomer to it from the stack.
    dc = V(FC[0] + 19.0, FC[1] + 22.0, BASE)
    revolve(dc, (0, 0, 1), [(10.0, 0.9), (20.0, 5.0), (38.0, 5.0), (44.0, 1.6), (46.0, 1.6)], ["rust", "iron_plate", "rust", "iron_dark"], n=14, kind="raw")
    for u in (22.0, 30.0, 37.0):
        revolve(dc + V(0, 0, u), (0, 0, 1), [(0.0, 5.12), (0.6, 5.12), (0.6, 4.9), (0.0, 4.9)], "iron_dark" if u != 30.0 else "guild_orange", n=14, kind="raw", loop=True)
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        d = V(math.cos(a), math.sin(a), 0)
        box_truss(dc + d * 4.6, dc + d * 4.6 + V(0, 0, 21.0), 0.4, 0.4, 6, chord=0.16, web=0.09, slot="iron_dark", up=d)
    cyl(dc + V(0, 0, 4.0), dc + V(0, 0, 10.2), 0.9, "iron_dark", n=8, kind="raw")
    box((dc[0] - 1.8, dc[1] - 1.8, BASE), (dc[0] + 1.8, dc[1] + 1.8, BASE + 4.0), "iron_plate", kind="raw")
    cbox((dc[0] - 5.0, dc[1] - 5.0, BASE), (dc[0] + 5.0, dc[1] + 5.0, BASE + 46.0), "exterior")
    d = (V(dc[0], dc[1], 0) - V(FC[0], FC[1], 0)).normalized()
    top = V(FC[0], FC[1], CHARGE_U[1] + 26.0) + d * 3.0
    pipe([top - d * 1.0, top + d * 3.0 + V(0, 0, -1.0), dc + V(0, 0, 50.0) - d * 2.0, dc + V(0, 0, 46.0)], 1.5, "iron_plate", n=10, kind="raw")
    for t in (0.2, 0.5, 0.8):
        p = (top + d * 3.0 + V(0, 0, -1.0)).lerp(dc + V(0, 0, 50.0) - d * 2.0, t)
        flange(p, (dc + V(0, 0, 50.0) - d * 2.0) - (top + d * 3.0), 1.5, "guild_orange" if t == 0.5 else "iron_dark", thick=0.7, lip=0.3, n=10)
    # Gas main from the dust catcher back along the platform to the stoves.
    pipe_run([dc + V(-1.8, 0, 2.0), V(-60.0, 79.5, BASE + 2.0), V(-76.0, 79.5, BASE + 2.0)], 0.8, "pipe_green", n=8, flanges=8.0)


def hoppers(rng):
    """Three ore hoppers on a frame outboard of the works deck, the tripper gallery over them, the feeder under them."""
    r = HOPPER_R
    top, waist, outlet = 14.0, 5.0, -4.0
    frame_u = BODY_U0 + 12.0
    # Outriggers from the body carry the frame.
    for f in (HOPPER_F[0] - 5.0, HOPPER_F[0] + 5.0, HOPPER_F[1] + 5.0, HOPPER_F[2] + 5.0):
        box((f - 0.6, BODY_R1 - 0.5, frame_u - 2.4), (f + 0.6, r + 5.6, frame_u), "iron_plate", kind="mass")
        bar(V(f, BODY_R1, frame_u - 12.0), V(f, r + 5.0, frame_u - 2.2), 0.9, 0.9, "iron_dark", kind="raw", up=(1, 0, 0))
    for rr in (r - 5.0, r + 5.0):
        box((HOPPER_F[0] - 5.6, rr - 0.6, frame_u - 1.8), (HOPPER_F[2] + 5.6, rr + 0.6, frame_u), "iron_plate", kind="mass")
    for k, f in enumerate(HOPPER_F):
        h = 5.0
        for df in (-h + 0.4, h - 0.4):
            for dr in (-h + 0.4, h - 0.4):
                box((f + df - 0.4, r + dr - 0.4, frame_u), (f + df + 0.4, r + dr + 0.4, waist + 0.4), "iron_dark", kind="raw")
        for df, dr, across in ((-h + 0.4, 0, 1), (h - 0.4, 0, 1), (0, -h + 0.4, 0), (0, h - 0.4, 0)):
            a = V(f + df - (h - 0.4 if not across else 0), r + dr - (h - 0.4 if across else 0), frame_u + 0.3)
            b = V(f + df + (h - 0.4 if not across else 0), r + dr + (h - 0.4 if across else 0), waist - 0.6)
            bar(a, b, 0.22, 0.22, "iron_dark", kind="raw")
            bar(V(a[0], a[1], b[2]), V(b[0], b[1], a[2]), 0.22, 0.22, "iron_dark", kind="raw")
        # the bin: plated box above, pyramid below, stiffeners, a band with its number
        slot = ("rust", "iron_plate", "rust")[k]
        box((f - h, r - h, waist), (f + h, r + h, top), "iron_dark", kind="raw")
        for (a, b, out) in (((f - h, r - h), (f + h, r - h), (0, -1, 0)), ((f + h, r + h), (f - h, r + h), (0, 1, 0)), ((f - h, r + h), (f - h, r - h), (-1, 0, 0)), ((f + h, r - h), (f + h, r + h), (1, 0, 0))):
            plate_face([V(a[0], a[1], waist), V(b[0], b[1], waist), V(b[0], b[1], top), V(a[0], a[1], top)], out, rng, slot=slot, alt=(("iron_dark", 0.15), ("rust", 0.2)), grid=(4, 3), height=0.09, gap=0.06)
            o = V(*out)
            for t in (0.0, 0.25, 0.5, 0.75, 1.0):
                p = V(lerp(a[0], b[0], t), lerp(a[1], b[1], t), 0)
                bar(p + o * 0.2 + V(0, 0, waist - 0.2), p + o * 0.2 + V(0, 0, top + 0.3), 0.3, 0.3, "iron_dark", kind="raw", up=o)
            bar(V(a[0], a[1], top - 2.2) + o * 0.24, V(b[0], b[1], top - 2.2) + o * 0.24, 0.1, 1.3, "guild_orange", kind="raw")
        sign(str(k + 1), (f, r - h - 0.3, top - 2.7), (0, -1, 0), 0.14, "pad_paint", depth=0.05)
        hexa([V(f - h, r - h, waist), V(f + h, r - h, waist), V(f + h, r + h, waist), V(f - h, r + h, waist),
              V(f - 1.0, r - 1.0, outlet), V(f + 1.0, r - 1.0, outlet), V(f + 1.0, r + 1.0, outlet), V(f - 1.0, r + 1.0, outlet)], slot, kind="raw")
        box((f - 1.2, r - 1.2, outlet - 1.2), (f + 1.2, r + 1.2, outlet), "iron_dark", kind="raw")
        # ore heaped in the top
        hexa([V(f - h + 0.3, r - h + 0.3, top - 0.6), V(f + h - 0.3, r - h + 0.3, top - 0.6), V(f + h - 0.3, r + h - 0.3, top - 0.6), V(f - h + 0.3, r + h - 0.3, top - 0.6),
              V(f - 1.5, r - 2.0, top + 1.2 + k * 0.4), V(f + 2.0, r - 1.0, top + 1.6), V(f + 1.0, r + 2.0, top + 1.3), V(f - 2.0, r + 1.2, top + 1.7)], "ore", kind="raw")
        cbox((f - h, r - h, outlet), (f + h, r + h, top), "exterior")
    # The feeder gallery under the outlets, running forward to the transfer house.
    f0, f1 = HOPPER_F[0] - 4.0, 0.5
    box((f0, r - 1.5, outlet - 4.0), (f1, r + 1.5, outlet - 1.2), "iron_plate", kind="raw")
    window_row((f0 + 1.0, r - 1.5), (f1 - 1.0, r - 1.5), (0, -1), outlet - 3.0, outlet - 2.2, 9, rng, lit=0.6)
    box((f0 - 0.2, r - 1.7, outlet - 1.2), (f1, r + 1.7, outlet - 1.0), "guild_orange", kind="raw")
    for f in spread(f0 + 1.0, f1 - 2.0, 5):
        box((f - 0.2, r - 1.3, frame_u), (f + 0.2, r + 1.3, outlet - 4.0), "iron_dark", kind="raw")
    # The tripper gallery over the hoppers, on posts, with the conveyor from the quarry arriving at its aft end.
    g0, g1, gu0, gu1 = HOPPER_F[0] - 6.0, HOPPER_F[2] + 8.8, top + 3.0, top + 6.2
    box((g0, r - 2.0, gu0), (g1, r + 2.0, gu1), "iron_plate", kind="raw")
    prism([V(g0 - 0.3, r - 2.3, gu1), V(g0 - 0.3, r + 2.3, gu1), V(g0 - 0.3, r, gu1 + 0.9)], (g1 - g0 + 0.6, 0, 0), "rust", kind="raw")
    window_row((g0 + 1.0, r - 2.0), (g1 - 1.0, r - 2.0), (0, -1), gu0 + 1.2, gu0 + 2.2, 12, rng, lit=0.6)
    window_row((g0 + 1.0, r + 2.0), (g1 - 1.0, r + 2.0), (0, 1), gu0 + 1.2, gu0 + 2.2, 12, rng, lit=0.5)
    box((g0, r - 2.06, gu0 + 0.2), (g1, r + 2.06, gu0 + 0.6), "guild_orange", kind="raw")
    for f in HOPPER_F:
        for df in (-4.0, 4.0):
            for dr in (-1.7, 1.7):
                box((f + df - 0.15, r + dr - 0.15, top), (f + df + 0.15, r + dr + 0.15, gu0), "iron_dark", kind="raw")
        box((f - 1.2, r - 1.2, top + 0.6), (f + 1.2, r + 1.2, gu0), "iron_dark", kind="raw")
    cbox((g0, r - 2.0, gu0), (g1, r + 2.0, gu1 + 0.9), "exterior")
    # The elevator tower at its forward end, up from the transfer house's roof.
    box((g1 - 3.4, r - 1.8, 3.0), (g1, r + 1.8, gu1 + 2.6), "iron_plate", kind="raw")
    box((g1 - 3.5, r - 1.9, gu1 + 2.6), (g1 + 0.1, r + 1.9, gu1 + 3.0), "guild_orange", kind="raw")
    window_row((g1, r - 1.2), (g1, r + 1.2), (1, 0), 8.0, 9.2, 2, rng, lit=1.0)
    cbox((g1 - 3.4, r - 1.8, 3.0), (g1, r + 1.8, gu1 + 3.0), "exterior")
    note_light("hopper_lamp", (HOPPER_F[1], r - 7.0, top + 2.0), (1.0, 0.72, 0.40), 300000, 45.0)
    return (g0, r, (gu0 + gu1) / 2)


def conveyor(p0, p1, half=1.5, slot="iron_plate", trestles=(), rng=None, tag="exterior", windows=True):
    """An enclosed conveyor gallery from p0 to p1 (centre line), with a ridged roof and trestle bents down to given feet."""
    p0, p1 = Vector(p0), Vector(p1)
    axis, side, up = frame_of(p1 - p0)
    ring = [side * -half - up * half, side * half - up * half, side * half + up * half, side * -half + up * half]
    hexa([p0 + o for o in ring] + [p1 + o for o in ring], slot, kind="raw")
    prism([p0 + side * (-half - 0.2) + up * half, p0 + side * (half + 0.2) + up * half, p0 + up * (half + 0.7)], p1 - p0, "rust", kind="raw")
    length = (p1 - p0).length
    count = max(2, int(length / 6.0))
    for k in range(count + 1):
        at = p0.lerp(p1, k / count)
        outer = [at + side * (-half - 0.12) - up * (half + 0.12), at + side * (half + 0.12) - up * (half + 0.12), at + side * (half + 0.12) + up * (half + 0.05), at + side * (-half - 0.12) + up * (half + 0.05)]
        hexa([p - axis * 0.15 for p in outer] + [p + axis * 0.15 for p in outer], "guild_orange" if k % 4 == 2 else "iron_dark", kind="raw")
        if windows and k < count:
            mid = p0.lerp(p1, (k + 0.5) / count)
            for s in (-1, 1):
                quad = [mid + side * s * (half + 0.03) - axis * 1.0 - up * 0.2, mid + side * s * (half + 0.03) + axis * 1.0 - up * 0.2,
                        mid + side * s * (half + 0.03) + axis * 1.0 + up * 0.5, mid + side * s * (half + 0.03) - axis * 1.0 + up * 0.5]
                hexa([q - side * s * 0.06 for q in quad] + [q + side * s * 0.02 for q in quad], "window_lit" if (k * 7 + s) % 3 else "decal_dark", kind="raw")
    for t, foot_u in trestles:
        at = p0.lerp(p1, t) - up * half
        for s in (-1, 1):
            foot = V(at[0], at[1], foot_u) + side * s * (half + 1.0 + (at[2] - foot_u) * 0.08)
            box_truss(foot, at + side * s * half * 0.8, 0.45, 0.45, max(3, int((at[2] - foot_u) / 4.0)), chord=0.16, web=0.09, slot="iron_dark", up=axis)
            box((foot[0] - 0.9, foot[1] - 0.9, foot_u), (foot[0] + 0.9, foot[1] + 0.9, foot_u + 0.4), "iron_dark", kind="raw")
        levels = max(1, int((at[2] - foot_u) / 9.0))
        for j in range(1, levels + 1):
            z = lerp(foot_u, at[2], j / (levels + 1))
            w = half + 1.0 + (at[2] - foot_u) * 0.08
            w *= (at[2] - z) / (at[2] - foot_u) * 0.75 + 0.25
            bar(V(at[0], at[1], z) - side * w, V(at[0], at[1], z) + side * w, 0.2, 0.2, "iron_dark", kind="raw")
    e1 = side * (half + 0.2)
    e2 = up * (half + 0.4)
    chexa([p0 - e1 - e2, p0 + e1 - e2, p0 + e1 + e2, p0 - e1 + e2, p1 - e1 - e2, p1 + e1 - e2, p1 + e1 + e2, p1 - e1 + e2], tag)


def conveyors(rng, tripper_end):
    # From the head house on the quarry's first bench across the yard to the tripper gallery's aft end.
    lo, limit = rock.BENCHES[1][0], rock.BENCHES[1][2]
    start = V(QUARRY_F + 1.0, 2.5, lo + 6.0)
    end = V(tripper_end[0] + 0.3, tripper_end[1], tripper_end[2])
    conveyor(start, end, half=1.4, trestles=((0.3, YARD_U), (0.62, YARD_U)), rng=rng)
    # The skip incline: an open lattice bridge with two tracks, from the transfer house up to the charging house.
    a, b = INCLINE_FOOT, INCLINE_HEAD
    axis, side, up = frame_of(b - a)
    box_truss(a, b, 2.2, 1.6, 16, chord=0.5, web=0.26, slot="guild_orange", web_slot="iron_dark")
    for s in (-1.1, 1.1):
        for dr in (-0.5, 0.5):
            bar(a + side * (s + dr) + up * 1.9, b + side * (s + dr) + up * 1.9, 0.12, 0.16, "metal_dark", kind="raw", up=up)
    bar(a + up * 1.72, b + up * 1.72, 4.6, 0.14, "iron_dark", kind="raw", up=up)
    for t, loaded in ((0.22, True), (0.71, False)):
        at = a.lerp(b, t) + up * 2.0 + side * (1.1 if loaded else -1.1)
        ring = [side * -0.9, side * 0.9, side * 0.9 + up * 1.6, side * -0.9 + up * 1.6]
        hexa([at - axis * 1.6 + o for o in ring] + [at + axis * 1.6 + o for o in ring], "rust", kind="raw")
        if loaded:
            ring = [side * -0.75 + up * 1.5, side * 0.75 + up * 1.5, side * 0.5 + up * 2.1, side * -0.4 + up * 2.2]
            hexa([at - axis * 1.4 + o for o in ring] + [at + axis * 1.2 + o for o in ring], "ore", kind="raw")
        bar(at + axis * 1.6 + up * 0.8, b + up * 2.8, 0.05, 0.05, "metal_dark", kind="raw", up=up)
    e1, e2 = side * 2.5, up * 2.0
    chexa([a - e1 - e2, a + e1 - e2, a + e1 + e2 * 1.6, a - e1 + e2 * 1.6, b - e1 - e2, b + e1 - e2, b + e1 + e2 * 1.6, b - e1 + e2 * 1.6], "exterior")
    # Two tall bents carry it over the slag yard.
    for t in (0.62, 0.82):
        at = a.lerp(b, t) - up * 1.6
        for s in (-1, 1):
            foot = V(at[0] + 2.0, at[1] + s * (5.0 + (at[2] - BASE) * 0.05), BASE)
            box_truss(foot, at + side * s * 1.8, 0.7, 0.7, max(4, int((at[2] - BASE) / 5.0)), chord=0.24, web=0.13, slot="iron_dark", up=(1, 0, 0))
            box((foot[0] - 1.4, foot[1] - 1.4, BASE), (foot[0] + 1.4, foot[1] + 1.4, BASE + 0.6), "iron_dark", kind="raw")
        for j in range(1, 5):
            z = lerp(BASE, at[2], j / 5)
            w = (5.0 + (at[2] - BASE) * 0.05) * (1.0 - j / 5) + 1.8 * (j / 5)
            x = lerp(at[0] + 2.0, at[0], j / 5)
            bar(V(x, at[1] - w, z), V(x, at[1] + w, z), 0.3, 0.3, "iron_dark", kind="raw")
    # The winding house at the head, on the charging house's forward side.
    head = b + up * 0.5
    box((head[0] - 1.0, head[1] - 3.2, head[2] - 1.0), (head[0] + 3.0, head[1] + 3.2, head[2] + 4.2), "iron_plate", kind="raw")
    box((head[0] - 1.2, head[1] - 3.4, head[2] + 4.2), (head[0] + 3.2, head[1] + 3.4, head[2] + 4.6), "guild_orange", kind="raw")
    for r in (head[1] - 1.6, head[1] + 1.6):
        cyl(V(head[0] + 1.0, r - 0.25, head[2] + 5.8), V(head[0] + 1.0, r + 0.25, head[2] + 5.8), 1.5, "iron_dark", n=12, kind="raw")
        bar(V(head[0] + 1.0, r, head[2] + 4.6), V(head[0] + 1.0, r, head[2] + 5.8), 0.3, 0.6, "iron_dark", kind="raw", up=(1, 0, 0))


def build_works(rng_of):
    with section("smelter_platform"):
        platform(rng_of(91))
    with section("furnace"):
        furnace(rng_of(92))
    with section("cast_house"):
        cast_house(rng_of(93))
    with section("stoves"):
        stoves(rng_of(94))
    with section("hoppers"):
        tripper_end = hoppers(rng_of(95))
    with section("conveyors"):
        conveyors(rng_of(96), tripper_end)
    return {}
