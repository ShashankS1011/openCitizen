"""The Kiln's habitat: the hall block (one pressurised room with the galley walled off to its west and the
bunk room behind a glazed partition to its east), its airlock, the two buried modules east of it, the
dust banked against all of them, the radiator rank to the west, and the sun-shades over the lot."""

import math

from mathutils import Vector

import kiln_plan as plan
from kiln_kit import *                                          # noqa: F401,F403
from kiln_kit import TOP, Z, DUST, LAVA, PAVING, TILE, BURNT, FLOORS

(BF0, BF1), (BR0, BR1) = plan.BLOCK["f"], plan.BLOCK["r"]
(HF0, HF1), (HR0, HR1) = plan.HALL["f"], plan.HALL["r"]
H, RT, PP = plan.HALL_H, plan.ROOF_TOP, plan.PARAPET
DW, DH = plan.DOOR_W, plan.DOOR_H
(WR0, WR1), (WU0, WU1) = plan.WINDOW["r"], plan.WINDOW["u"]
(PF0, PF1), (PU0, PU1) = plan.PARTITION["f"], plan.PARTITION["u"]
INSIDE = "interior_panel"


def wall(lo, hi, faces=None, slot="hab_grey", collide=True):
    box(lo, hi, slot, kind="raw", faces=faces)
    if collide:
        cbox((lo[0], lo[1], 0.0), hi, tag="wall")


def build_shell(rng):
    with section("hall_shell"):
        # the floor of the whole block, and the solid galley west of the hall
        box((BF0, HR0, -0.3), (BF1, BR1, TOP), "deck_pale", kind="raw")
        cbox((BF0, HR0, -0.3), (BF1, BR1, TOP), tag="floor")
        FLOORS.append({"name": "hall", "kind": "rect", "f": [HF0, HF1], "r": [HR0, HR1], "top": TOP})
        wall((BF0, BR0, -0.3), (BF1, HR0, H), faces={"+r": INSIDE})
        # south wall, with the doorway
        wall((BF0, HR0, -0.3), (HF0, -DW / 2, H), faces={"+f": INSIDE})
        wall((BF0, DW / 2, -0.3), (HF0, BR1, H), faces={"+f": INSIDE})
        box((BF0, -DW / 2, DH), (HF0, DW / 2, H), "hab_grey", kind="raw", faces={"+f": INSIDE})
        cbox((BF0, -DW / 2, DH), (HF0, DW / 2, H), tag="wall")
        # north wall, with the window on to the works
        box((HF1, HR0, -0.3), (BF1, WR0, H), "hab_grey", kind="raw", faces={"-f": INSIDE})
        box((HF1, WR1, -0.3), (BF1, BR1, H), "hab_grey", kind="raw", faces={"-f": INSIDE})
        box((HF1, WR0, -0.3), (BF1, WR1, WU0), "hab_grey", kind="raw", faces={"-f": INSIDE})
        box((HF1, WR0, WU1), (BF1, WR1, H), "hab_grey", kind="raw", faces={"-f": INSIDE})
        cbox((HF1, HR0, 0.0), (BF1, BR1, H), tag="wall")
        # east wall of the hall, with the glazed partition on to the bunks; the block's own east wall
        box((HF0, HR1, -0.3), (PF0, HR1 + 0.5, H), "hab_grey", kind="raw", faces={"-r": INSIDE, "+r": INSIDE})
        box((PF1, HR1, -0.3), (HF1, HR1 + 0.5, H), "hab_grey", kind="raw", faces={"-r": INSIDE, "+r": INSIDE})
        box((PF0, HR1, -0.3), (PF1, HR1 + 0.5, PU0), "hab_grey", kind="raw", faces={"-r": INSIDE, "+r": INSIDE})
        box((PF0, HR1, PU1), (PF1, HR1 + 0.5, H), "hab_grey", kind="raw", faces={"-r": INSIDE, "+r": INSIDE})
        cbox((HF0, HR1, 0.0), (HF1, HR1 + 0.5, H), tag="wall")
        wall((HF0, BR1 - 0.5, -0.3), (HF1, BR1, H), faces={"-r": INSIDE})
        # the roof: gold foil on top, a ceramic parapet with a burnt coping
        box((BF0, BR0, H), (BF1, BR1, RT), "hab_grey", kind="raw", faces={"-u": "hab_white", "+u": "foil_gold"})
        cbox((BF0, BR0, H), (BF1, BR1, RT), tag="ceiling")
        for lo, hi in (((BF0 - 0.12, BR0 - 0.12), (BF0 + 0.3, BR1 + 0.12)), ((BF1 - 0.3, BR0 - 0.12), (BF1 + 0.12, BR1 + 0.12)),
                       ((BF0 + 0.3, BR0 - 0.12), (BF1 - 0.3, BR0 + 0.3)), ((BF0 + 0.3, BR1 - 0.3), (BF1 - 0.3, BR1 + 0.12))):
            box((lo[0], lo[1], RT - 0.5), (hi[0], hi[1], PP), TILE, kind="raw")
        for lo, hi in (((BF0 - 0.18, BR0 - 0.18), (BF0 + 0.36, BR1 + 0.18)), ((BF1 - 0.36, BR0 - 0.18), (BF1 + 0.18, BR1 + 0.18)),
                       ((BF0 + 0.36, BR0 - 0.18), (BF1 - 0.36, BR0 + 0.36)), ((BF0 + 0.36, BR1 - 0.36), (BF1 - 0.36, BR1 + 0.18))):
            box((lo[0], lo[1], PP), (hi[0], hi[1], PP + 0.14), BURNT, kind="raw")
        # roof plant, under the shade
        box((9.0, -10.5, RT), (12.0, -7.0, RT + 1.2), "hab_grey", kind="raw")
        grille((9.3, -10.52, RT + 0.25), (11.7, -10.48, RT + 1.0), 2, pitch=0.12)
        box((14.0, -5.0, RT), (16.0, -3.0, RT + 0.7), TILE, kind="raw", faces={"+u": "hab_grey"})
        cyl((15.0, 4.0, RT), (15.0, 4.0, RT + 1.5), 0.45, "hab_grey", n=10, kind="raw")
        cyl((15.0, 4.0, RT + 1.5), (15.0, 4.0, RT + 1.7), 0.55, BURNT, n=10, kind="raw")
        box((7.5, 5.0, RT), (8.7, 6.2, RT + 0.25), "hab_grey", kind="raw", faces={"+u": "hazard"})
        pipe([(10.5, -7.0, RT + 0.3), (10.5, 2.0, RT + 0.3), (15.0, 2.0, RT + 0.3), (15.0, 3.6, RT + 0.3)], 0.14, "hull_accent", n=6, kind="raw")
        cyl((16.8, 10.5, RT), (16.8, 10.5, RT + 2.2), 0.06, "hab_grey", n=6, kind="raw")
        dish((16.8, 10.5, RT + 2.5), (-0.7, 0.3, 0.6), 1.6, slot="hab_white", back="hab_grey")

    with section("hall_glazing"):
        # the window on to the works: a pane, mullions, a ledge to lean on with a heater under it
        box((HF1 + 0.22, WR0, WU0), (HF1 + 0.27, WR1, WU1), "glass", kind="raw")
        for k in range(4):
            r = lerp(WR0, WR1, k / 3)
            box((HF1 - 0.03, r - 0.07, WU0), (BF1 + 0.04, r + 0.07, WU1), "hab_white", kind="trim")
        box((HF1 - 0.03, WR0 - 0.07, WU1 - 0.02), (BF1 + 0.04, WR1 + 0.07, WU1 + 0.12), "hab_white", kind="trim")
        box((HF1 - 0.42, WR0 - 0.1, WU0), (BF1 + 0.06, WR1 + 0.1, WU0 + 0.07), "hab_grey", kind="hard")
        box((HF1 - 0.3, WR0 + 0.2, 0.12), (HF1, WR1 - 0.2, WU0 - 0.08), "hab_white", kind="raw")
        grille((HF1 - 0.32, WR0 + 0.4, 0.2), (HF1 - 0.3, WR1 - 0.4, 0.8), 2, pitch=0.1)
        box((HF1 - 0.306, WR0 + 0.2, 0.82), (HF1 - 0.3, WR1 - 0.2, 0.86), "sign_glow", kind="raw")
        cbox((HF1 - 0.42, WR0 - 0.1, 0.0), (HF1, WR1 + 0.1, WU0 + 0.07), tag="rail")
        # the glazed partition on to the bunk room
        box((PF0, HR1 + 0.22, PU0), (PF1, HR1 + 0.27, PU1), "glass", kind="raw")
        for k in range(4):
            f = lerp(PF0, PF1, k / 3)
            box((f - 0.06, HR1 - 0.03, PU0), (f + 0.06, HR1 + 0.53, PU1), "hab_white", kind="trim")
        box((PF0 - 0.06, HR1 - 0.03, PU1 - 0.02), (PF1 + 0.06, HR1 + 0.53, PU1 + 0.1), "hab_white", kind="trim")
        box((PF0 - 0.06, HR1 - 0.06, PU0 - 0.06), (PF1 + 0.06, HR1 + 0.56, PU0), "hab_grey", kind="trim")
        # a shut crew door in the east wall, behind the dock desk
        sign("CREW", (7.05, HR1 - 0.004, 2.3), (0, -1, 0), 0.04, "sign_glow", depth=0.012, sink=0.0)
        box((6.6, HR1 - 0.04, TOP), (7.5, HR1 + 0.02, 2.12), "hab_white", kind="trim")
        box((6.52, HR1 - 0.034, TOP), (7.58, HR1, 2.2), "hull_accent", kind="raw")
        box((7.34, HR1 - 0.07, 1.0), (7.4, HR1 - 0.04, 1.2), "metal_bare", kind="raw")

    with section("hall_finishes"):
        # ceiling beams and luminous panels between them
        for f in (9.0, 12.0, 15.0):
            box((f - 0.15, HR0, H - 0.32), (f + 0.15, HR1, H), "interior_dark", kind="raw")
        for f in (7.5, 10.5, 13.5, 16.5):
            for r in (-5.2, 0.0, 5.2):
                if f == 16.5 and r != 0.0:
                    continue
                ceiling_panel((f - 0.55, r - 1.3, H - 0.05), (f + 0.55, r + 1.3, H), slot="light_warm" if r else "light_white")
        for f, r in ((8.6, -3.6), (8.6, 3.6), (14.4, -3.2), (14.4, 3.2)):
            note_light("hall", (f, r, H - 0.5), colour=(1.0, 0.9, 0.74), lumens=20000, radius=12.0)
        note_light("hall_window", (16.6, 0.0, H - 0.5), colour=(1.0, 0.95, 0.88), lumens=10000, radius=8.0)
        # a dado with the Guild's stripe round the walls that show
        for lo, hi in (((HF0, HR0, TOP), (HF0 + 0.03, -DW / 2 - 0.35, 1.0)), ((HF0, DW / 2 + 0.35, TOP), (HF0 + 0.03, HR1, 1.0)),
                       ((HF1 - 0.03, HR0, TOP), (HF1, WR0 - 0.12, 1.0)), ((HF1 - 0.03, WR1 + 0.12, TOP), (HF1, HR1, 1.0)),
                       ((HF0, HR0, TOP), (HF1, HR0 + 0.03, 1.0)), ((HF0, HR1 - 0.03, TOP), (PF0 - 0.08, HR1, 1.0))):
            box(lo, hi, "hab_grey", kind="raw")
            grow = [0.006 if abs(hi[i] - lo[i]) < 0.05 else 0.0 for i in range(2)]
            box((lo[0] - grow[0], lo[1] - grow[1], 1.0), (hi[0] + grow[0], hi[1] + grow[1], 1.07), "hull_accent", kind="raw")
        # the floor: joints, a guide line from the door, a hazard threshold
        for f in (9.0, 12.0, 15.0):
            box((f - 0.012, HR0, TOP - 0.012), (f + 0.012, HR1, TOP + 0.002), "hab_grey", kind="raw")
        for r in (-4.0, 4.0):
            box((HF0, r - 0.012, TOP - 0.012), (HF1, r + 0.012, TOP + 0.002), "hab_grey", kind="raw")
        band(HF0 + 0.3, 9.4, -0.06, 0.06, "hull_accent", thick=0.003)
        band(HF0 + 0.02, HF0 + 0.3, -DW / 2, DW / 2, "hazard", thick=0.003)

        # lockers on the north wall west of the window, a first-aid box, an extinguisher by the door
        for k in range(4):
            r = HR0 + 0.35 + k * 0.92
            box((HF1 - 0.5, r, TOP), (HF1 - 0.03, r + 0.88, 2.0), "hab_grey", kind="hard")
            box((HF1 - 0.512, r + 0.08, 1.45), (HF1 - 0.5, r + 0.8, 1.75), "hull_accent" if k % 2 == 0 else "interior_dark", kind="raw")
            box((HF1 - 0.53, r + 0.7, 0.95), (HF1 - 0.5, r + 0.76, 1.15), "metal_bare", kind="raw")
        cbox((HF1 - 0.5, HR0 + 0.35, 0.0), (HF1, HR0 + 0.35 + 4 * 0.92, 2.0), tag="furniture")
        box((HF0 + 0.03, 1.9, 1.3), (HF0 + 0.13, 2.25, 1.7), "light_red", kind="raw")
        box((HF0 + 0.03, 1.7, 1.2), (HF0 + 0.05, 2.45, 1.8), "hab_white", kind="raw")
        cyl((HF0 + 0.16, -1.95, 0.3), (HF0 + 0.16, -1.95, 0.85), 0.08, "light_red", n=8, kind="raw")
        cyl((HF0 + 0.16, -1.95, 0.85), (HF0 + 0.16, -1.95, 0.95), 0.03, "metal_dark", n=6, kind="raw")
        # conduits under the ceiling along the south wall
        for u, rad, slot in ((3.05, 0.05, "hull_accent"), (3.2, 0.04, "metal_bare")):
            pipe([(HF0 + 0.12, HR0 + 0.05, u), (HF0 + 0.12, HR1 - 0.05, u)], rad, slot, n=6, kind="raw")

    with section("bunk_room"):
        (bf0, bf1), (br0, br1) = plan.BUNKS["f"], plan.BUNKS["r"]
        # two tiers of bunks along the far wall, lockers at the north end, a dim warm lamp
        x0 = br1 - 0.95
        for k in range(5):
            f = bf0 + 0.35 + k * 2.2
            if f + 2.0 > bf1 - 1.3:
                break
            for sf in (f, f + 2.0):
                box((sf - 0.03, x0 - 0.03, TOP), (sf + 0.03, x0 + 0.03, 2.25), "metal_dark", kind="raw")
            for tier, u in enumerate((0.42, 1.52)):
                box((f, x0, u - 0.06), (f + 2.0, br1, u), "hab_grey", kind="raw")
                box((f + 0.04, x0 + 0.04, u), (f + 1.96, br1 - 0.04, u + 0.12), "canvas_light", kind="raw")
                box((f + 0.08, x0 + 0.1, u + 0.12), (f + 0.5, br1 - 0.1, u + 0.2), "hab_white", kind="raw")
                box((f + 0.75, x0 + 0.02, u + 0.12), (f + 1.94, br1 - 0.02, u + 0.17), ("canvas_awning", "fabric_teal", "seat_fabric", "cargo_rust")[(k + tier) % 4], kind="raw")
                box((f + 0.06, br1 - 0.03, u + 0.55), (f + 0.2, br1, u + 0.62), "light_warm", kind="raw")
        for k in range(2):
            box((bf1 - 0.65, br0 + 0.3 + k * 0.75, TOP), (bf1 - 0.04, br0 + 0.95 + k * 0.75, 2.0), ("hull_accent", "hab_grey")[k], kind="raw")
        box((bf0 + 0.3, br0 + 0.2, TOP), (bf0 + 1.1, br0 + 0.9, 0.75), "hab_grey", kind="raw")
        ceiling_panel((10.4, br0 + 1.5, H - 0.05), (11.8, br0 + 2.1, H), slot="light_warm")
        note_light("bunk_room", (11.1, (br0 + br1) / 2 + 0.2, 2.6), colour=(1.0, 0.72, 0.45), lumens=9000, radius=7.0)


def suit(p, facing, stripe="hull_accent"):
    """A pressure suit hung on a wall rack at floor point p, its front toward `facing`."""
    with on_wall((p[0], p[1], TOP), facing):
        box((-0.3, 0.0, 1.72), (0.3, 0.12, 1.78), "metal_dark", kind="raw")
        box((-0.24, 0.04, 0.95), (0.24, 0.3, 1.55), "hab_white", kind="trim")
        box((-0.2, 0.3, 1.05), (0.2, 0.37, 1.4), "hab_grey", kind="raw")
        box((-0.25, 0.035, 1.3), (0.25, 0.305, 1.36), stripe, kind="raw")
        for s in (-1, 1):
            box((s * 0.05, 0.06, 0.12), (s * 0.23, 0.28, 0.95), "hab_white", kind="raw")
            box((s * 0.04, 0.05, 0.02), (s * 0.24, 0.36, 0.14), "metal_dark", kind="raw")
            box((s * 0.25, 0.06, 0.8), (s * 0.37, 0.26, 1.52), "hab_white", kind="raw")
        ball((0.0, 0.2, 1.72), 0.17, "hab_white", n=8, kind="raw")
        box((-0.11, 0.3, 1.66), (0.11, 0.37, 1.8), "glass_tower", kind="raw")


def build_airlock(rng):
    (lf0, lf1), (lr0, lr1) = plan.LOCK["f"], plan.LOCK["r"]
    out = plan.LOCK_OUT
    h = plan.LOCK_H
    w = plan.WALL
    with section("airlock"):
        box((out, lr0, -0.3), (BF0, lr1, TOP), "floor_grate", kind="raw")
        cbox((out, lr0 - w, -0.3), (BF0, lr1 + w, TOP), tag="floor")
        FLOORS.append({"name": "airlock", "kind": "rect", "f": [out, HF0], "r": [lr0, lr1], "top": TOP})
        for side, face in ((-1, "+r"), (1, "-r")):
            a = lr0 - w if side < 0 else lr1
            box((out, a, -0.3), (BF0, a + w, h), "hab_grey", kind="raw", faces={face: "interior_dark"})
            cbox((out, a, 0.0), (BF0, a + w, h + 0.4), tag="wall")
            inner = lr0 if side < 0 else lr1
            box((lf0 + 0.2, inner - (0.0 if side < 0 else 0.012), 0.95), (lf1 - 0.2, inner + (0.012 if side < 0 else 0.0), 1.12), "hazard", kind="raw")
            # pressure suits on racks, a helmet shelf
            for k in range(3):
                suit((lf0 + 0.85 + k * 1.1, inner), (0, -side), stripe=("hull_accent", "hazard", "hull_accent")[k])
            cbox((lf0 + 0.4, inner, 0.0), (lf0 + 3.5, inner - side * 0.38, 1.9), tag="furniture")
        box((out + 0.03, lr0 - w, h), (BF0, lr1 + w, h + 0.4), "interior_dark", kind="raw", faces={"+u": "foil_gold", "-f": "hab_grey", "-r": "hab_grey", "+r": "hab_grey"})
        cbox((out, lr0 - w, h), (BF0, lr1 + w, h + 0.4), tag="ceiling")
        ceiling_panel((lf0 + 0.9, -0.8, h - 0.05), (lf1 - 0.9, 0.8, h), slot="light_amber")
        note_light("airlock", ((lf0 + lf1) / 2, 0.0, 2.3), colour=(1.0, 0.7, 0.25), lumens=14000, radius=8.0)
        # two heavy door frames, the leaves run back into the walls
        portal(((out + lf0) / 2, 0.0), (-1, 0, 0), width=DW, height=DH, depth=lf0 - out, jamb=lr1 - DW / 2, slot="hull_accent", accent="hazard", collide=False)
        for side in (-1, 1):
            cbox((out, side * DW / 2, 0.0), (lf0, side * lr1, h), tag="wall")
        cbox((out, lr0, DH), (lf0, lr1, h), tag="wall")
        portal(((BF0 + HF0) / 2, 0.0), (-1, 0, 0), width=DW, height=DH, depth=HF0 - BF0 + 0.12, jamb=0.3, slot="hull_accent", accent="hazard", collide=False)
        # outside: a hood over the outer door, lamps, tiles on the flanks, the name on a board above
        box((out - 1.1, lr0 - w - 0.3, h + 0.4), (out + 0.4, lr1 + w + 0.3, h + 0.55), BURNT, kind="raw")
        box((out - 0.9, -1.2, h + 0.34), (out - 0.5, 1.2, h + 0.4), "light_white", kind="raw")
        for side in (-1, 1):
            bar((out - 1.0, side * (lr1 + w + 0.15), h + 0.4), (out, side * (lr1 + w + 0.15), h - 0.6), 0.08, 0.08, "hab_grey", kind="raw")
            box((out - 0.05, side * 1.95 - 0.07, 1.5), (out, side * 1.95 + 0.07, 2.0), "light_amber", kind="raw")
            tiles((out + 0.5, side * (lr1 + w)), (BF0, side * (lr1 + w)), 0.3, h + 0.35, (0, side, 0), rng, size=1.2)
            box((out + 0.4, side * (lr1 + w) - 0.03, -0.2), (BF0, side * (lr1 + w) + 0.03, 0.3), PAVING, kind="raw")
        box((out - 0.16, -3.0, h + 0.55), (out + 0.1, 3.0, h + 1.5), "decal_dark", kind="raw")
        box((out - 0.2, -3.08, h + 1.5), (out + 0.14, 3.08, h + 1.6), BURNT, kind="raw")
        for side in (-1, 1):
            box((out - 0.2, side * 3.08 - 0.05, h + 0.55), (out + 0.14, side * 3.08 + 0.05, h + 1.5), BURNT, kind="raw")
    sign("THE KILN", (out - 0.16, 0.0, h + 0.72), (-1, 0, 0), 0.088, "sign_glow", depth=0.03, sink=0.0)
    note_light("forecourt", (out - 1.6, 0.0, h + 0.1), colour=(1.0, 0.86, 0.6), lumens=30000, radius=16.0)
    spot("guard", (out - 1.1, 3.3, TOP), (-1, 0), note="a Guild guard on the forecourt beside the airlock's outer door")


def build_facade(rng):
    lr1 = plan.LOCK["r"][1] + plan.WALL
    with section("facade"):
        # the south wall either side of the airlock: a fused plinth, heat tiles, the Guild's name and the claim's
        for side in (-1, 1):
            a, b = (BF0, side * lr1), (BF0, side * BR1)
            box((BF0 - 0.1, min(a[1], b[1]), -0.3), (BF0, max(a[1], b[1]), 0.6), PAVING, kind="raw")
            tiles(a if side > 0 else b, b if side > 0 else a, 0.6, RT - 0.5, (-1, 0, 0), rng, size=1.45, burnt=0.1)
            # a lamp strip, a conduit, a locker, a bench
            box((BF0 - 0.12, side * 7.6 - 1.4, 2.95), (BF0 - 0.04, side * 7.6 + 1.4, 3.03), "light_amber", kind="raw")
            pipe([(BF0 - 0.14, side * 12.8, 0.0), (BF0 - 0.14, side * 12.8, 3.2), (BF0 - 0.14, side * 2.6, 3.2)], 0.05, "hull_accent" if side < 0 else "hab_grey", n=6, kind="raw")
        box((BF0 - 0.55, 9.6, 0.0), (BF0 - 0.05, 11.4, 1.9), "hab_grey", kind="raw")
        box((BF0 - 0.57, 9.7, 1.0), (BF0 - 0.55, 11.3, 1.25), "hazard", kind="raw")
        cbox((BF0 - 0.55, 9.6, 0.0), (BF0, 11.4, 1.9), tag="prop")
        for k in range(3):
            cyl((BF0 - 0.4, -11.2 - k * 0.55, 0.0), (BF0 - 0.4, -11.2 - k * 0.55, 1.45), 0.2, ("hull_accent", "hab_white", "hull_accent")[k], n=8, kind="raw")
            cyl((BF0 - 0.4, -11.2 - k * 0.55, 1.45), (BF0 - 0.4, -11.2 - k * 0.55, 1.58), 0.06, "metal_bare", n=6, kind="raw")
        cbox((BF0 - 0.65, -12.55, 0.0), (BF0, -10.95, 1.58), tag="prop")
        # the Guild's badge: a cut crystal in an orange ring
        c = Vector((BF0 - 0.1, -7.6, 2.05))
        revolve(c, (-1, 0, 0), [(0.0, 0.62), (0.07, 0.62), (0.07, 0.5), (0.0, 0.5)], "hull_accent", n=16, kind="raw", loop=True)
        revolve(c, (-1, 0, 0), [(0.0, 0.34), (0.1, 0.22), (0.14, 0.0)], "lumenite_glow", n=6, kind="raw")
    sign("MINERS GUILD", (BF0 - 0.06, -7.6, 1.05), (-1, 0, 0), 0.052, "hull_accent", depth=0.03, sink=0.0)
    sign("CLAIM 7 CINDER", (BF0 - 0.06, 7.6, 2.3), (-1, 0, 0), 0.05, "hull_accent", depth=0.03, sink=0.0)


def bank(a, b, rng, crest=2.4, reach=3.6, lip=0.7, taper=(True, True), collide=True):
    """Dust banked against a wall along the line a -> b (f, r), running out to the left of it."""
    berm([a, b], rng, crest=crest, reach=reach, lip=lip, slot=DUST, taper=taper)
    if collide:
        a3, b3 = Vector((a[0], a[1], 0.0)), Vector((b[0], b[1], 0.0))
        along = (b3 - a3).normalized()
        out = Vector((along[1], -along[0], 0.0))
        chexa([a3, a3 + out * (lip + reach * 0.9), a3 + out * lip + Z * crest * 0.9, a3 + Z * crest * 0.9,
               b3, b3 + out * (lip + reach * 0.9), b3 + out * lip + Z * crest * 0.9, b3 + Z * crest * 0.9], tag="berm")


def build_berms(rng):
    with section("berms"):
        # the west wall, the north wall either side of the window's well, the east wall (to the first module)
        bank((BF0 + 0.6, BR0), (BF1 + 0.4, BR0), rng, crest=2.6, reach=3.8, taper=(True, False))
        bank((BF1, BR0 - 0.6), (BF1, WR0 - 0.75), rng, crest=2.5, reach=3.2, taper=(False, False))
        bank((BF1, WR1 + 0.75), (BF1, BR1 + 0.6), rng, crest=2.5, reach=3.2, taper=(False, False))
        mound((BF1 + 0.9, BR0 - 1.0), 3.4, 2.3, rng, slot=DUST)
        mound((BF1 + 0.9, BR1 + 1.0), 3.4, 2.3, rng, slot=DUST)
        # the window well: two retaining walls of fused block with burnt caps
        for side in (-1, 1):
            r = side * (WR1 + 0.55)
            pts = [(BF1, r - 0.18, -0.3), (BF1, r + 0.18, -0.3), (BF1, r + 0.18, 2.9), (BF1, r - 0.18, 2.9),
                   (BF1 + 3.6, r - 0.18, -0.3), (BF1 + 3.6, r + 0.18, -0.3), (BF1 + 3.6, r + 0.18, 0.5), (BF1 + 3.6, r - 0.18, 0.5)]
            hexa(pts, PAVING, kind="raw")
            chexa(pts, tag="wall")
            bar((BF1, r, 2.95), (BF1 + 3.6, r, 0.55), 0.5, 0.1, BURNT, kind="raw")
        # the north wall's tiles above the banks, and a strip under the window
        tiles((BF1, BR1), (BF1, WR1 + 0.75), 2.0, RT - 0.5, (1, 0, 0), rng)
        tiles((BF1, WR0 - 0.75), (BF1, BR0), 2.0, RT - 0.5, (1, 0, 0), rng)
        tiles((BF1, WR1 + 0.35), (BF1, WR0 - 0.35), 0.0, WU0 - 0.06, (1, 0, 0), rng, size=1.0)
        tiles((BF1, WR1 + 0.35), (BF1, WR0 - 0.35), WU1 + 0.14, RT - 0.5, (1, 0, 0), rng, size=0.95)
        tiles((BF0, BR0), (BF1, BR0), 2.2, RT - 0.5, (0, -1, 0), rng)
        tiles((BF1, BR1), (BF0, BR1), 2.2, RT - 0.5, (0, 1, 0), rng)


def build_modules(rng):
    half, crown = plan.MODULE_HALF, plan.MODULE_CROWN
    wall_h = 1.5
    outer = arch(half, wall_h, crown, steps=8, grow=0.3)
    hoop = arch(half, wall_h, crown, steps=8, grow=0.42)
    hoop_in = arch(half, wall_h, crown, steps=8, grow=0.2)
    for index, module in enumerate(plan.MODULES):
        c = module["r"]
        f0, f1 = module["f"]
        length = f1 - f0
        with section("modules"):
            with placed((f0, c, 0.0), forward=(1, 0, 0)):
                prism([(0.0, y, z if z > 0 else -0.3) for y, z in outer], (length, 0, 0), TILE, kind="raw", cap_slot="hab_grey")
                count = max(2, int(round(length / 3.2)))
                for k in range(count + 1):
                    x = lerp(0.14, length - 0.14, k / count)
                    slot = BURNT if k in (0, count) else "hab_grey"
                    shell_run([(x - 0.12, y, z) for y, z in hoop], [(x - 0.12, y, z) for y, z in hoop_in], [(x + 0.12, y, z) for y, z in hoop], [(x + 0.12, y, z) for y, z in hoop_in], slot, kind="raw")
                # gold foil over the crown between the hoops
                crown_out = [(y, z + 0.035) for y, z in outer[3:8]]
                crown_in = [(y, z - 0.05) for y, z in outer[3:8]]
                shell_run([(0.3, y, z) for y, z in crown_out], [(0.3, y, z) for y, z in crown_in], [(length - 0.3, y, z) for y, z in crown_out], [(length - 0.3, y, z) for y, z in crown_in], "foil_gold", kind="raw")
                # the south end: a shut hatch in an orange frame, a port, a lamp
                box((-0.1, -0.75, 0.0), (0.0, 0.75, 2.1), "hull_accent", kind="raw")
                box((-0.14, -0.6, 0.1), (-0.08, 0.6, 1.95), "hab_grey", kind="raw")
                box((-0.17, -0.3, 1.3), (-0.13, 0.3, 1.65), "glass_tower", kind="raw")
                box((-0.17, 0.38, 0.9), (-0.13, 0.5, 1.15), "metal_bare", kind="raw")
                box((-0.12, -0.5, 2.25), (-0.02, 0.5, 2.33), "light_amber", kind="raw")
                cbox((0.0, -half - 0.3, 0.0), (length, half + 0.3, crown + 0.3), tag="exterior")
            sign(module["name"], (f0 - 0.02, c, 2.5), (-1, 0, 0), 0.04, "hull_accent", depth=0.02, sink=0.0)
            # dust banked against both flanks, heaped round the north end
            last = index == len(plan.MODULES) - 1
            bank((f0 + 0.8, c - half - 0.1), (f1 - 0.3, c - half - 0.1), rng, crest=2.2, reach=1.0 if index else 1.3, lip=0.4, taper=(True, False), collide=False)
            bank((f1 - 0.3, c + half + 0.1), (f0 + 0.8, c + half + 0.1), rng, crest=2.2, reach=2.9 if last else 1.1, lip=0.4, taper=(False, True), collide=False)
            mound((f1 + 0.6, c), half + 1.6, 2.6, rng, slot=DUST)
            cbox((f0 + 0.8, c - half - 2.6, 0.0), (f1 + 2.5, c + half + 2.6, 1.6), tag="berm")
    with section("modules"):
        # between the block and the first module the dust fills the gap; a duct crosses from roof to crown
        bank((BF1 + 0.2, BR1), (BF0 + 0.8, BR1), rng, crest=2.5, reach=2.0, lip=0.5, taper=(False, True))
        m0, m1 = plan.MODULES
        bar((11.0, BR1 - 0.3, RT + 0.2), (11.0, m0["r"], crown + 0.45), 0.5, 0.4, "hab_grey", kind="raw")
        bar((13.0, m0["r"], crown + 0.3), (13.0, m1["r"], crown + 0.3), 0.36, 0.3, "hull_accent", kind="raw")
        # the power module's own little radiators on its crown, and its cable trunk north to the works
        for k in range(4):
            f = m1["f"][0] + 2.0 + k * 1.3
            box((f - 0.04, m1["r"] - 1.1, crown + 0.12), (f + 0.04, m1["r"] + 1.1, crown + 1.5), "radiator_glow", kind="raw")
            box((f - 0.06, m1["r"] - 1.16, crown + 1.5), (f + 0.06, m1["r"] + 1.16, crown + 1.58), BURNT, kind="raw")
        box((m1["f"][0] + 1.6, m1["r"] - 0.2, crown + 0.1), (m1["f"][0] + 6.4, m1["r"] + 0.2, crown + 0.34), "hab_grey", kind="raw")
        cable_run([(m1["f"][1] - 1.0, m1["r"], crown + 0.25), (m1["f"][1] + 1.6, m1["r"], 3.1), (m1["f"][1] + 6.2, m1["r"], 0.35), (25.6, m1["r"] - 1.5, 0.35)], radius=0.09, slot="hull_accent", posts=0.3)


def build_shades(rng):
    main = plan.SHADE_MAIN
    sun_shade(main["low"], main["length"], main["width"], main["tilt"], main["masts"], main["mast_h"], name="shade_main",
              props=((main["length"] - 1.5, -11.0), (main["length"] - 1.5, 11.0)))
    east = plan.SHADE_EAST
    sun_shade(east["low"], east["length"], east["width"], east["tilt"], east["masts"], east["mast_h"], yaw=east["yaw"], name="shade_east",
              props=((east["length"] - 1.2, 5.6),))
    with section("shade_main_masts"):
        # whips and a small dish on the main masts' heads
        for side in (-1, 1):
            f, r = main["low"][0] - 1.15, side * main["masts"][1]
            cyl((f + 0.2, r, main["mast_h"]), (f + 0.2, r, main["mast_h"] + 3.2), 0.025, "metal_dark", n=4, kind="raw")
        dish((main["low"][0] - 1.75, -main["masts"][1], main["mast_h"] - 1.6), (-0.9, -0.2, 0.3), 1.5, slot="hab_white", back="hab_grey")
        # the Guild's banner on each main mast: orange, a cut crystal on it
        for side in (-1, 1):
            f, r = main["low"][0] - 1.15, side * main["masts"][1]
            box((f - 0.98, r - 0.68, 2.9), (f - 0.93, r + 0.68, 5.9), "hull_accent", kind="raw")
            box((f - 0.985, r - 0.68, 5.25), (f - 0.98, r + 0.68, 5.4), "ceramic_white", kind="raw")
            box((f - 0.985, r - 0.68, 3.1), (f - 0.98, r + 0.68, 3.25), "ceramic_white", kind="raw")
            revolve((f - 0.98, r, 4.3), (-1, 0, 0), [(0.0, 0.44), (0.03, 0.3), (0.05, 0.0)], "lumenite_glow", n=6, kind="raw")
            for u in (3.0, 5.8):
                for s in (-1, 1):
                    bar((f - 0.55, r + s * 0.55, u), (f - 0.95, r + s * 0.6, u), 0.05, 0.05, "hab_grey", kind="raw")
    with section("cables"):
        # a cable tray from the block's north-west corner to a junction box at the works road
        cable_run([(BF1 + 0.3, BR0 + 0.5, 2.6), (BF1 + 3.2, BR0 - 1.2, 0.6), (25.2, BR0 - 1.2, 0.6)], radius=0.08, slot="hull_accent", posts=0.6)
        box((25.0, BR0 - 1.5, 0.0), (25.6, BR0 - 0.9, 0.9), "hab_grey", kind="raw", faces={"+u": "hazard"})


def build_radiators(rng):
    spec = plan.RADIATORS
    radiator_rank(spec, spec["count"], spec["h"], name="radiators", feed=(10.5, BR0 - 0.35))
    with section("radiators"):
        (f0, f1), (r0, r1) = spec["f"], spec["r"]
        sign("HOT", (f0 - 1.05, (r0 + r1) / 2, 0.95), (-1, 0, 0), 0.05, "hazard", depth=0.02, sink=0.0)
        box((f0 - 1.04, (r0 + r1) / 2 - 0.5, 0.85), (f0 - 0.98, (r0 + r1) / 2 + 0.5, 1.4), "decal_dark", kind="raw")
        for r in ((r0 + r1) / 2 - 0.4, (r0 + r1) / 2 + 0.4):
            box((f0 - 1.03, r - 0.03, 0.0), (f0 - 0.99, r + 0.03, 0.85), "hab_grey", kind="raw")


def build_hab(rng_of):
    build_shell(rng_of(11))
    build_airlock(rng_of(12))
    build_facade(rng_of(13))
    build_berms(rng_of(14))
    build_modules(rng_of(15))
    build_shades(rng_of(16))
    build_radiators(rng_of(17))
