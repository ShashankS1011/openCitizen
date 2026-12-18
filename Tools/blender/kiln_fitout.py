"""What stands in the Kiln's hall, and where its people are: the canteen bar (the Crucible) along the west
wall, the mechanic's bench and the dock desk either side of the door, the assay and store counter in the
north-east corner with its case of cut lumenite, the mess table in the middle, the ledge under the
window on to the works.

Each keeper stands behind the open end of a counter, where a straight line reaches the hall's walk."""

import math

from mathutils import Vector

import kiln_plan as plan
from kiln_kit import *                                          # noqa: F401,F403
from kiln_kit import TOP, Z

(HF0, HF1), (HR0, HR1) = plan.HALL["f"], plan.HALL["r"]
H = plan.HALL_H
SEAT = "canvas_awning"


def crystal(p, height, radius, rng, slot="lumenite_glow"):
    """A cut prism of lumenite standing at p."""
    turn = rng.uniform(0, 1.0)
    revolve(p, Z, [(0.0, radius), (height * 0.8, radius * 0.92), (height, radius * 0.25)], slot, n=6, kind="raw", start=turn)


def build_bar(rng):
    (f0, f1), (r0, r1) = plan.BAR["f"], plan.BAR["r"]
    with section("hall_bar"):
        counter((f0, r0), (f1, r1), body="interior_dark", top="wood_dark", front="e", flush="s")
        counter((f0 - 0.6, HR0), (f0, r1), body="interior_dark", top="wood_dark", front="s", flush="nw")
        # the back bar against the west wall: a cabinet, bottles on lit shelves
        mid = (f0 + f1 + 0.4) / 2
        with on_wall((mid, HR0, TOP), (0, 1)):
            half = (f1 + 0.4 - f0) / 2
            box((-half, 0.0, 0.0), (half, 0.55, 0.92), "hab_grey", kind="hard")
            box((-half - 0.02, 0.0, 0.92), (half + 0.02, 0.6, 0.97), "metal_bare", kind="hard")
            cbox((-half, 0.0, 0.0), (half, 0.6, 0.97), tag="counter")
            box((-half, 0.0, 0.97), (half, 0.03, 2.9), "interior_dark", kind="raw")
            shelves(-half + 0.1, half - 0.1, rng, goods="bottles", levels=(1.35, 1.75, 2.15, 2.55), depth=0.3, top=2.9)
            # an urn, a stack of trays, a sink
            cyl((half - 0.6, 0.3, 0.97), (half - 0.6, 0.3, 1.3), 0.16, "metal_bare", n=10, kind="raw")
            cyl((half - 0.6, 0.3, 1.3), (half - 0.6, 0.3, 1.36), 0.1, "metal_dark", n=8, kind="raw")
            box((-half + 0.3, 0.12, 0.97), (-half + 0.9, 0.48, 1.09), "hab_white", kind="raw")
            box((-0.5, 0.1, 0.972), (0.3, 0.5, 0.98), "metal_dark", kind="raw")
        # on the counter: taps, glasses, a till
        for f in (f0 + 1.3, f0 + 3.4):
            for k in range(3):
                box((f + k * 0.16 - 0.02, r0 + 0.12, 1.06), (f + k * 0.16 + 0.02, r0 + 0.16, 1.34), "brass", kind="raw")
                box((f + k * 0.16 - 0.02, r0 + 0.12, 1.3), (f + k * 0.16 + 0.02, r0 + 0.3, 1.34), "brass", kind="raw")
        for f, r in ((f0 + 0.7, r1 - 0.25), (f0 + 2.3, r1 - 0.3), (f0 + 2.5, r1 - 0.2), (f0 + 4.3, r1 - 0.28)):
            cyl((f, r, 1.06), (f, r, 1.2), 0.035, "glass_tower_pale", n=6, kind="raw")
        terminal((f1 - 0.45, r0 + 0.3, 1.06), (0, -1))
        # stools along the front, a foot rail
        stools = [f0 + 0.9 + k * 0.9 for k in range(5)]
        for f in stools:
            stool((f, r1 + 0.6, TOP), seat=SEAT)
        box((f0 + 0.1, r1 + 0.06, 0.2), (f1 - 0.1, r1 + 0.1, 0.24), "brass", kind="raw")
        for f in (f0 + 0.15, (f0 + f1) / 2, f1 - 0.15):
            box((f - 0.02, r1, 0.2), (f + 0.02, r1 + 0.1, 0.24), "brass", kind="raw")
        fascia((f0, r1 + 0.05), (f1, r1 + 0.05), "THE CRUCIBLE", (0, 1), ceiling=H)
        note_light("bar", ((f0 + f1) / 2, r1 + 0.2, 2.4), colour=(1.0, 0.76, 0.45), lumens=12000, radius=8.0)
        spot("bartender", (f1 - 0.05, -6.5, TOP), (0, 1), note="behind the Crucible's bar, bottles at their back, by the open north end of the counter")
        spot("traveller", (stools[1], r1 + 0.6, TOP), (0, -1), pose="sit", note="on a bar stool (seat top 0.74 above the floor), facing the bar")
        # a plan of the claim on the wall north of the bar
        with on_wall((16.9, HR0, TOP), (0, 1)):
            board(-0.9, 0.9, 1.15, 2.55, rng, y=0.03, rows=6, slot="lumenite_glow", other="sign_glow")


def build_bench(rng):
    (f0, f1), (r0, r1) = plan.BENCH["f"], plan.BENCH["r"]
    with section("hall_mechanic"):
        counter((f0, r0), (f1, r1), height=0.96, body="hab_grey", top="metal_dark", accent="hazard", front="n", flush="w")
        # on the bench: a vice, an engine bell, a tool box, a helmet, a clamp lamp
        box((f0 + 0.15, r0 + 0.5, 0.96), (f0 + 0.4, r0 + 0.75, 1.12), "metal_dark", kind="raw")
        box((f0 + 0.1, r0 + 0.55, 1.12), (f0 + 0.45, r0 + 0.62, 1.2), "metal_bare", kind="raw")
        box((f0 + 0.1, r0 + 0.67, 1.12), (f0 + 0.45, r0 + 0.74, 1.2), "metal_bare", kind="raw")
        revolve((f0 + 0.4, r0 + 1.7, 0.96), Z, [(0.0, 0.3), (0.12, 0.3), (0.5, 0.16), (0.56, 0.2), (0.56, 0.0)], "metal_dark", n=10, kind="raw")
        box((f0 + 0.12, r0 + 2.5, 0.96), (f0 + 0.52, r0 + 3.2, 1.2), "hull_accent", kind="raw")
        box((f0 + 0.27, r0 + 2.7, 1.2), (f0 + 0.37, r0 + 3.0, 1.26), "metal_dark", kind="raw")
        ball((f0 + 0.4, r1 - 0.6, 1.13), 0.17, "hab_white", n=8, kind="raw")
        box((f0 + 0.52, r1 - 0.7, 1.08), (f0 + 0.58, r1 - 0.5, 1.2), "glass_tower", kind="raw")
        cyl((f1 - 0.12, r0 + 1.1, 0.96), (f1 - 0.12, r0 + 1.1, 1.5), 0.015, "metal_dark", n=4, kind="raw")
        bar((f1 - 0.12, r0 + 1.1, 1.5), (f1 - 0.45, r0 + 1.25, 1.42), 0.03, 0.03, "metal_dark", kind="raw")
        box((f1 - 0.55, r0 + 1.17, 1.36), (f1 - 0.4, r0 + 1.33, 1.42), "light_warm", kind="raw")
        # behind, on the south wall: a tool board, parts shelves
        with on_wall((HF0, -6.3, TOP), (1, 0)):
            box((-1.5, 0.03, 1.1), (1.5, 0.07, 2.4), "interior_dark", kind="trim")
            for k in range(11):
                x = -1.3 + k * 0.26
                hgt = rng.uniform(0.25, 0.7)
                box((x - 0.03, 0.07, 2.2 - hgt), (x + 0.03, 0.09, 2.2), rng.choice(("metal_bare", "metal_bare", "hull_accent", "hazard")), kind="raw")
                if k % 3 == 0:
                    box((x - 0.09, 0.07, 2.2 - hgt), (x + 0.09, 0.095, 2.28 - hgt), "metal_bare", kind="raw")
            box((-1.3, 0.07, 1.2), (-0.3, 0.085, 1.26), "sign_glow", kind="raw")
        with on_wall((HF0, -3.4, TOP), (1, 0)):
            shelves(-1.25, 1.25, rng, goods="parts", depth=0.38)
            cbox((-1.3, 0.0, 0.0), (1.3, 0.4, 2.85), tag="furniture")
        # a rover wheel against the bench's front, a crate of parts
        wheel((f1 + 0.24, r0 + 0.8, TOP + 0.5), (1, 0, 0), radius=0.5, width=0.36)
        crate((f1 + 0.06, r0 + 1.6, TOP), (f1 + 0.7, r0 + 2.5, 0.62), slot="hab_grey", band="hazard", collide=False)
        cbox((f1, r0 + 0.2, 0.0), (f1 + 0.72, r0 + 2.55, 1.0), tag="furniture")
        fascia((f1 - 0.1, r0 + 0.3), (f1 - 0.1, r1 - 0.2), "REPAIRS", (1, 0), ceiling=H, accent="hazard", lamps="light_white")
        spot("mechanic", (7.05, -3.6, TOP), (1, 0), note="the Guild's mechanic behind the repair bench, at its open end by the door")


def build_desk(rng):
    (f0, f1), (r0, r1) = plan.DESK["f"], plan.DESK["r"]
    with section("hall_dock_desk"):
        counter((f0, r0), (f1, r1), front="n", flush="e")
        terminal((f0 + 0.3, r0 + 0.9, 1.06), (-1, 0))
        terminal((f0 + 0.3, r0 + 2.8, 1.06), (-1, 0))
        for r in (r0 + 1.5, r0 + 3.5):
            box((f0 + 0.2, r, 1.06), (f0 + 0.5, r + 0.42, 1.085), "hab_white", kind="raw")
        box((f1 - 0.2, r0 + 0.15, 1.06), (f1 - 0.08, r0 + 0.55, 1.3), "decal_dark", kind="raw")
        box((f1 - 0.075, r0 + 0.18, 1.1), (f1 - 0.07, r0 + 0.52, 1.26), "sign_glow", kind="raw")
        # behind, on the south wall: the pad board and a plan of the field
        with on_wall((HF0, 5.2, TOP), (1, 0)):
            board(-2.6, 0.3, 1.15, 2.7, rng, y=0.03, rows=7)
            box((0.6, 0.03, 1.15), (2.6, 0.1, 2.7), "decal_dark", kind="trim")
            box((0.9, 0.1, 1.3), (1.75, 0.106, 2.15), "screen", kind="raw")             # pad 1
            box((1.95, 0.1, 1.4), (2.45, 0.106, 1.9), "screen", kind="raw")             # pad 2
            box((1.28, 0.1, 2.15), (1.36, 0.106, 2.5), "sign_glow", kind="raw")
            box((2.16, 0.1, 1.9), (2.24, 0.106, 2.5), "sign_glow", kind="raw")
            box((0.9, 0.1, 2.5), (2.45, 0.106, 2.56), "sign_glow", kind="raw")
        fascia((f1 - 0.1, r0 + 0.2), (f1 - 0.1, r1 - 0.3), "DOCK", (1, 0), ceiling=H, lamps="light_white")
        spot("dock_master", (7.05, 3.6, TOP), (1, 0), note="the dock master behind the dock desk, the pad board at their back, at the desk's open end by the door")


def build_assay(rng):
    (f0, f1), (r0, r1) = plan.ASSAY["f"], plan.ASSAY["r"]
    (cf0, cf1), (cr0, cr1) = plan.CASE["f"], plan.CASE["r"]
    with section("hall_assay"):
        counter((f0, r0), (f1, r1), top="metal_bare", front="w", flush="n")
        # the display case: cut lumenite under glass
        box((cf0, cr0, TOP - 0.02), (cf1, cr1, 0.9), "hab_white", kind="hard")
        box((cf0 + 0.04, cr0 + 0.04, 0.9), (cf1 - 0.04, cr1, 0.93), "decal_dark", kind="raw")
        box((cf0 + 0.02, cr0 + 0.02, 0.93), (cf1 - 0.02, cr1, 1.3), "glass", kind="raw")
        box((cf0 - 0.01, cr0 + 0.06, 0.2), (cf0, cr1 - 0.06, 0.8), "interior_dark", kind="raw")
        box((cf0 - 0.012, cr0 + 0.06, 0.82), (cf0, cr1 - 0.06, 0.88), "lumenite_glow", kind="raw")
        for k in range(5):
            r = cr0 + 0.3 + k * 0.36
            crystal((cf0 + 0.35 + 0.08 * (k % 2), r, 0.93), rng.uniform(0.16, 0.3), rng.uniform(0.05, 0.085), rng)
        cbox((cf0, cr0, 0.0), (cf1, cr1, 1.3), tag="counter")
        # on the counter: a balance, a tray of raw ore, a screen
        c = Vector((f0 + 1.2, (r0 + r1) / 2, 1.06))
        box((c[0] - 0.12, c[1] - 0.12, c[2]), (c[0] + 0.12, c[1] + 0.12, c[2] + 0.03), "brass", kind="raw")
        box((c[0] - 0.015, c[1] - 0.015, c[2]), (c[0] + 0.015, c[1] + 0.015, c[2] + 0.42), "brass", kind="raw")
        box((c[0] - 0.3, c[1] - 0.012, c[2] + 0.4), (c[0] + 0.3, c[1] + 0.012, c[2] + 0.43), "brass", kind="raw")
        for s in (-1, 1):
            cyl((c[0] + s * 0.28, c[1], c[2] + 0.17), (c[0] + s * 0.28, c[1], c[2] + 0.19), 0.1, "brass", n=8, kind="raw")
            box((c[0] + s * 0.28 - 0.004, c[1] - 0.004, c[2] + 0.19), (c[0] + s * 0.28 + 0.004, c[1] + 0.004, c[2] + 0.4), "metal_dark", kind="raw")
        ball((c[0] - 0.28, c[1], c[2] + 0.23), 0.05, "lumenite_ore", n=6, kind="raw")
        box((f0 + 2.0, r0 + 0.12, 1.06), (f0 + 2.7, r0 + 0.58, 1.1), "metal_dark", kind="raw")
        for k in range(4):
            ball((f0 + 2.12 + k * 0.16, r0 + 0.3 + 0.08 * (k % 2), 1.13), 0.055, "lumenite_ore" if k != 2 else "regolith_lava", n=6, kind="raw", squash=0.8)
        crystal((f0 + 2.55, r0 + 0.46, 1.1), 0.13, 0.04, rng)
        terminal((f0 + 0.5, r1 - 0.25, 1.06), (0, 1))
        box((f0 + 3.0, r0 + 0.15, 1.06), (f0 + 3.5, r0 + 0.55, 1.3), "metal_dark", kind="raw")
        box((f0 + 3.1, r0 + 0.14, 1.14), (f0 + 3.4, r0 + 0.15, 1.22), "brass", kind="raw")
        # the east wall behind: the strong room's door and the price board
        with on_wall((16.1, HR1, TOP), (0, -1)):
            board(-1.75, 0.5, 1.2, 2.7, rng, y=0.03, rows=7, slot="lumenite_glow", other="sign_glow")
            box((0.75, 0.0, 0.0), (1.95, 0.08, 2.25), "hull_accent", kind="trim")
            cyl((1.35, 0.08, 1.2), (1.35, 0.2, 1.2), 0.5, "metal_bare", n=14, kind="round")
            cyl((1.35, 0.2, 1.2), (1.35, 0.26, 1.2), 0.13, "metal_dark", n=8, kind="raw")
            for k in range(3):
                a = math.pi * k / 3
                bar((1.35 - 0.3 * math.cos(a), 0.24, 1.2 - 0.3 * math.sin(a)), (1.35 + 0.3 * math.cos(a), 0.24, 1.2 + 0.3 * math.sin(a)), 0.03, 0.03, "brass", kind="raw", up=(0, 1, 0))
        # the north wall: the store's shelves
        with on_wall((HF1, (r1 + HR1) / 2, TOP), (-1, 0)):
            half = (HR1 - r1) / 2
            shelves(-half + 0.08, -0.05, rng, goods="boxes", depth=0.4)
            shelves(0.05, half - 0.08, rng, goods="ore", depth=0.4)
            cbox((-half, 0.0, 0.0), (half, 0.42, 2.85), tag="furniture")
        fascia((f0 + 0.1, r0 + 0.1), (f1 - 0.15, r0 + 0.1), "ASSAY AND STORES", (0, -1), ceiling=H, lamps="light_white")
        note_light("assay", (15.6, 6.2, 2.4), colour=(0.62, 1.0, 0.92), lumens=11000, radius=8.0)
        spot("trader", (14.6, 5.6, TOP), (0, -1), note="the Guild's assayer and storekeeper behind the assay counter, at its open south end by the lumenite case")
        spot("traveller", (15.7, r0 - 0.5, TOP), (0, 1), pose="lean", note="a prospector leaning on the assay counter, waiting for a price")


def build_centre(rng):
    (f0, f1), (r0, r1) = plan.TABLE["f"], plan.TABLE["r"]
    with section("hall_centre"):
        # the mess table and its two benches
        box((f0, r0, 0.7), (f1, r1, 0.75), "interior_panel", kind="hard")
        box((f0 - 0.004, r0 - 0.004, 0.71), (f1 + 0.004, r1 + 0.004, 0.735), "hull_accent", kind="raw")
        for f in (f0 + 0.55, f1 - 0.55):
            box((f - 0.05, r0 + 0.12, TOP - 0.02), (f + 0.05, r1 - 0.12, 0.7), "metal_dark", kind="raw")
            box((f - 0.25, r0 + 0.08, TOP - 0.02), (f + 0.25, r1 - 0.08, TOP + 0.02), "metal_dark", kind="raw")
        cbox((f0, r0, 0.0), (f1, r1, 0.75), tag="furniture")
        for side in (-1, 1):
            mess_bench(f0 + 0.1, f1 - 0.1, side * 0.97, seat=SEAT)
        # on the table: trays, mugs, a lumenite lantern
        for f, r in ((f0 + 0.6, 0.18), (f0 + 2.3, -0.2), (f1 - 0.8, 0.15)):
            box((f - 0.2, r - 0.14, 0.75), (f + 0.2, r + 0.14, 0.765), "metal_bare", kind="raw")
            cyl((f + 0.3, r, 0.75), (f + 0.3, r, 0.85), 0.04, "hab_white", n=6, kind="raw")
        mid = ((f0 + f1) / 2, 0.0)
        cyl((mid[0], mid[1], 0.75), (mid[0], mid[1], 0.78), 0.1, "metal_dark", n=8, kind="raw")
        crystal((mid[0], mid[1], 0.78), 0.2, 0.05, rng)
        cyl((mid[0], mid[1], 0.98), (mid[0], mid[1], 1.0), 0.1, "metal_dark", n=8, kind="raw")
        for k in range(3):
            a = 2 * math.pi * k / 3
            box((mid[0] + 0.085 * math.cos(a) - 0.006, mid[1] + 0.085 * math.sin(a) - 0.006, 0.78), (mid[0] + 0.085 * math.cos(a) + 0.006, mid[1] + 0.085 * math.sin(a) + 0.006, 0.98), "metal_dark", kind="raw")
        for f in (f0 + 0.9, f1 - 0.9):
            pendant((f, 0.0, H), drop=1.25)
        # the floor: a dark panel under the table, a standing line in front of each counter
        band(f0 - 0.5, f1 + 0.5, -1.7, 1.7, "interior_dark", thick=0.0032)
        band(plan.BAR["f"][0] + 0.2, plan.BAR["f"][1] - 0.2, -3.33, -3.27, "hull_accent", thick=0.0036)
        band(plan.ASSAY["f"][0] + 0.2, HF1 - 0.6, 3.17, 3.23, "hull_accent", thick=0.0036)
        band(9.37, 9.43, plan.DESK["r"][0] + 0.2, HR1 - 0.4, "hull_accent", thick=0.0036)
        band(9.47, 9.53, HR0 + 0.4, plan.BENCH["r"][1] - 0.2, "hazard", thick=0.0036)
        spot("traveller", (f0 + 0.8, 0.97, TOP), (0, -1), pose="sit", note="on the mess table's east bench (seat top 0.47 above the floor), facing the table")
        spot("traveller", (f1 - 0.9, -0.97, TOP), (0, 1), pose="sit", note="on the mess table's west bench (seat top 0.47 above the floor), facing the table")
        # at the window: someone leaning on the ledge, looking out at the derrick
        spot("traveller", (HF1 - 0.85, -1.6, TOP), (1, 0), pose="lean", note="leaning on the ledge under the window, looking out at the derrick")


def build_fitout(rng_of):
    build_bar(rng_of(21))
    build_bench(rng_of(22))
    build_desk(rng_of(23))
    build_assay(rng_of(24))
    build_centre(rng_of(25))
