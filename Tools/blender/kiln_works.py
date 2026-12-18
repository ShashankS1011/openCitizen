"""The Kiln's works, north of the hall: the drill derrick over the shaft head and its winch house, the
conveyor climbing to the ore hopper, the smelter with its glowing crucible mouth and its radiators, the
lumenite store with cut crystal glowing behind a grille, the tanks under their own shade, the rover
park, the paved works road and aprons, the spoil heaps, and out on the claim the cable runs, survey
marks, stakes and stones."""

import math

from mathutils import Vector

import kiln_plan as plan
from kiln_kit import *                                          # noqa: F401,F403
from kiln_kit import TOP, Z, DUST, LAVA, PAVING, TILE, BURNT
from kiln_hab import bank
from tycho_field import flood_mast, pad_console
from tycho_works import bullet_tank, loader, rover, sphere_tank


def clad_box(lo, hi, rng, size=1.5, burnt=0.1, plinth=0.5, sides="nsew", body="hab_grey"):
    """A plain building: a body, heat tiles on the faces named, a burnt coping round its roof."""
    f0, r0, u0 = lo
    f1, r1, u1 = hi
    box((f0, r0, -0.3), (f1, r1, u1), body, kind="raw")
    faces = {"s": ((f0, r1), (f0, r0), (-1, 0, 0)), "n": ((f1, r0), (f1, r1), (1, 0, 0)), "w": ((f0, r0), (f1, r0), (0, -1, 0)), "e": ((f1, r1), (f0, r1), (0, 1, 0))}
    for side in sides:
        a, b, out = faces[side]
        tiles(a, b, plinth, u1 - 0.05, out, rng, size=size, burnt=burnt)
        o = Vector(out) * 0.06
        bar((a[0] + o[0], a[1] + o[1], plinth / 2), (b[0] + o[0], b[1] + o[1], plinth / 2), 0.12, plinth + 0.02, PAVING, kind="raw")
    box((f0 - 0.14, r0 - 0.14, u1), (f1 + 0.14, r1 + 0.14, u1 + 0.16), BURNT, kind="raw")
    box((f0 + 0.3, r0 + 0.3, u1 + 0.16), (f1 - 0.3, r1 - 0.3, u1 + 0.19), "foil_gold", kind="raw")


# ----------------------------------------------------------------------------------------------
# Paving.
# ----------------------------------------------------------------------------------------------

def build_paving(rng):
    with section("works_paving"):
        road("works_road", plan.WORKS_ROAD, pitch=5.5)
        road("derrick_link", plan.DERRICK_LINK, chamfer="ew", pitch=3.6)
        road("drill_floor", plan.DRILL_FLOOR, pitch=4.6)
        road("rover_park", plan.ROVER_PARK, chamfer="nw", pitch=3.8)
        road("smelter_apron", plan.SMELTER_APRON, chamfer="nw", pitch=4.0)
        road("hopper_apron", plan.HOPPER_APRON, chamfer="nsew", pitch=3.4)
        road("store_apron", plan.STORE_APRON, chamfer="ew", pitch=3.2)
        road("tank_apron", plan.TANK_APRON, chamfer="new", pitch=4.6)
        (f0, f1), (r0, r1) = plan.WORKS_ROAD["f"], plan.WORKS_ROAD["r"]
        paint_line(((f0 + f1) / 2, r0 + 1.0), ((f0 + f1) / 2, r1 - 1.0), 0.14, slot="hull_accent")
        (lf0, lf1), (lr0, lr1) = plan.DERRICK_LINK["f"], plan.DERRICK_LINK["r"]
        for side in (-1, 1):
            with placed((lf0 + 0.6, side * (lr1 - 0.5) - 0.15, TOP), forward=(1, 0, 0)):
                stripes(lf1 - lf0 - 1.2, 0.3, thick=0.0055, pitch=0.5)
        lamp_post((f0 - 0.9, -12.0), arm=(1.4, 0.0))
        lamp_post((f0 - 0.9, 8.0), arm=(1.4, 0.0))


# ----------------------------------------------------------------------------------------------
# The derrick over the shaft head, and its winch house.
# ----------------------------------------------------------------------------------------------

def build_derrick(rng):
    f, r = plan.DERRICK
    top_u, b, t = plan.DERRICK_H, plan.DERRICK_HALF, 1.1
    corners = ((-1, -1), (1, -1), (1, 1), (-1, 1))
    with section("derrick"):
        for sf, sr in corners:
            box((f + sf * b - 0.7, r + sr * b - 0.7, -0.3), (f + sf * b + 0.7, r + sr * b + 0.7, 0.6), PAVING, kind="raw", faces={"+u": "hull_accent"})
            bar((f + sf * b, r + sr * b, 0.6), (f + sf * t, r + sr * t, top_u), 0.3, 0.3, "hab_grey", kind="raw")
            cbox((f + sf * b - 0.7, r + sr * b - 0.7, 0.0), (f + sf * b + 0.7, r + sr * b + 0.7, 3.5), tag="derrick")
        bays = 8
        for i in range(bays):
            u_a, u_b = lerp(0.6, top_u, i / bays), lerp(0.6, top_u, (i + 1) / bays)
            s_a, s_b = lerp(b, t, i / bays), lerp(b, t, (i + 1) / bays)
            for k in range(4):
                a, c = corners[k], corners[(k + 1) % 4]
                if not (i == 0 and k == 0):                 # (the south face's lowest bay is left open: the way in to the drill floor)
                    first, second = (a, c) if (i + k) % 2 == 0 else (c, a)
                    bar((f + first[0] * s_a, r + first[1] * s_a, u_a), (f + second[0] * s_b, r + second[1] * s_b, u_b), 0.13, 0.13, "hab_grey", kind="raw")
                bar((f + a[0] * s_b, r + a[1] * s_b, u_b), (f + c[0] * s_b, r + c[1] * s_b, u_b), 0.14, 0.14, "hull_accent" if i % 3 == 1 else "hab_grey", kind="raw")
        # the crown: a platform, the sheave in its housing, a rail, the beacon
        box((f - 1.7, r - 1.7, top_u), (f + 1.7, r + 1.7, top_u + 0.2), "hab_grey", kind="raw")
        for sf, sr in corners:
            bar((f + sf * 1.6, r + sr * 1.6, top_u + 0.2), (f + sf * 1.6, r + sr * 1.6, top_u + 1.2), 0.06, 0.06, "hull_accent", kind="raw")
        for k in range(4):
            a, c = corners[k], corners[(k + 1) % 4]
            bar((f + a[0] * 1.6, r + a[1] * 1.6, top_u + 1.2), (f + c[0] * 1.6, r + c[1] * 1.6, top_u + 1.2), 0.06, 0.06, "hull_accent", kind="raw")
        box((f - 0.5, r - 0.75, top_u + 0.2), (f + 0.5, r + 0.75, top_u + 0.5), "metal_dark", kind="raw")
        for s in (-1, 1):
            hexa([(f + s * 0.38 - 0.05, r - 0.7, top_u + 0.5), (f + s * 0.38 + 0.05, r - 0.7, top_u + 0.5), (f + s * 0.38 + 0.05, r + 0.7, top_u + 0.5), (f + s * 0.38 - 0.05, r + 0.7, top_u + 0.5),
                  (f + s * 0.38 - 0.05, r - 0.2, top_u + 1.9), (f + s * 0.38 + 0.05, r - 0.2, top_u + 1.9), (f + s * 0.38 + 0.05, r + 0.2, top_u + 1.9), (f + s * 0.38 - 0.05, r + 0.2, top_u + 1.9)], "hab_grey", kind="raw")
        cyl((f - 0.3, r, top_u + 1.3), (f + 0.3, r, top_u + 1.3), 0.75, "metal_dark", n=14, kind="raw")
        cyl((f - 0.34, r, top_u + 1.3), (f + 0.34, r, top_u + 1.3), 0.2, "hull_accent", n=8, kind="raw")
        cyl((f, r + 0.5, top_u + 1.9), (f, r + 0.5, top_u + 3.4), 0.04, "hab_grey", n=5, kind="raw")
        ball((f, r + 0.5, top_u + 3.55), 0.2, "light_red", n=8, kind="raw")
        note_light("derrick_beacon", (f, r + 0.5, top_u + 3.9), colour=(1.0, 0.12, 0.08), lumens=30000, radius=60.0)
        # the travelling block on its lines, the drill string down into the shaft
        block_u = top_u * 0.44
        for s in (-1, 1):
            bar((f, r + s * 0.25, top_u + 0.6), (f, r + s * 0.18, block_u + 1.3), 0.035, 0.035, "metal_dark", kind="raw")
        box((f - 0.4, r - 0.4, block_u), (f + 0.4, r + 0.4, block_u + 1.3), "hull_accent", kind="raw")
        box((f - 0.42, r - 0.42, block_u + 0.5), (f + 0.42, r + 0.42, block_u + 0.8), "hazard", kind="raw")
        cyl((f, r, block_u - 0.7), (f, r, block_u), 0.2, "metal_dark", n=8, kind="raw")
        cyl((f, r, 0.3), (f, r, block_u - 0.7), 0.11, "metal_bare", n=8, kind="raw")
        # the monkey board two thirds of the way up, drill pipe racked beside it
        board_u = top_u * 0.6
        s_board = lerp(b, t, 0.6)
        box((f + 0.5, r - s_board, board_u), (f + s_board, r + s_board, board_u + 0.12), "floor_grate", kind="raw")
        bar((f + 0.5, r - s_board, board_u + 1.1), (f + 0.5, r + s_board, board_u + 1.1), 0.06, 0.06, "hull_accent", kind="raw")
        for k in range(8):
            rr = r - 1.4 + k * 0.4
            cyl((f + 1.5 + 0.25 * (k % 2), rr, 0.75), (f + 1.25 + 0.2 * (k % 2), rr, board_u + 1.6), 0.07, "metal_bare" if k % 3 else "rust", n=6, kind="raw")
        box((f + 1.1, r - 1.8, TOP), (f + 2.1, r + 1.8, 0.75), "metal_dark", kind="raw")
        cbox((f + 1.1, r - 1.8, 0.0), (f + 2.1, r + 1.8, 3.0), tag="derrick")
        # the shaft's collar and the rotary table over it; the shaft itself is a black well
        revolve((f, r, -0.2), Z, [(0.0, 1.95), (0.9, 1.9), (0.9, 1.5), (0.0, 1.5)], PAVING, n=20, kind="raw", loop=True)
        revolve((f, r, 0.62), Z, [(0.0, 1.96), (0.1, 1.96), (0.1, 1.44), (0.0, 1.44)], BURNT, n=20, kind="raw", loop=True)
        cyl((f, r, -0.2), (f, r, 0.2), 1.5, "decal_dark", n=20, kind="raw")
        bar((f - 1.6, r, 0.62), (f + 1.6, r, 0.62), 0.5, 0.16, "hab_grey", kind="raw")
        bar((f, r - 1.6, 0.6), (f, r + 1.6, 0.6), 0.5, 0.16, "hab_grey", kind="raw")
        cyl((f, r, 0.7), (f, r, 0.95), 0.75, "hull_accent", n=14, kind="raw")
        cyl((f, r, 0.95), (f, r, 1.02), 0.45, "metal_dark", n=12, kind="raw")
        cprism([at((f, r), 45.0 * i + 22.5, 2.1, 0.0) for i in range(8)], (0, 0, 1.0), tag="derrick")
        # work lamps on the first girt, a hazard border round the floor
        girt_u = lerp(0.6, top_u, 1 / bays)
        s_g = lerp(b, t, 1 / bays)
        for sr in (-1, 1):
            box((f - s_g - 0.1, r + sr * 1.6 - 0.3, girt_u - 0.32), (f - s_g + 0.1, r + sr * 1.6 + 0.3, girt_u - 0.08), "metal_dark", kind="raw")
            box((f - s_g - 0.02, r + sr * 1.6 - 0.25, girt_u - 0.345), (f - s_g + 0.1, r + sr * 1.6 + 0.25, girt_u - 0.32), "light_white", kind="raw")
        note_light("derrick_work", (f - 1.5, r, girt_u - 0.8), colour=(1.0, 0.96, 0.88), lumens=60000, radius=26.0)
        (df0, df1), (dr0, dr1) = plan.DRILL_FLOOR["f"], plan.DRILL_FLOOR["r"]
        for a, c in (((df0 + 0.5, dr0 + 0.5), (df0 + 0.5, -3.2)), ((df0 + 0.5, 3.2), (df0 + 0.5, dr1 - 0.5)), ((df0 + 0.5, dr0 + 0.5), (df1 - 0.5, dr0 + 0.5)), ((df0 + 0.5, dr1 - 0.5), (df1 - 0.5, dr1 - 0.5)), ((df1 - 0.5, dr0 + 0.5), (df1 - 0.5, dr1 - 0.5))):
            paint_line(a, c, 0.2, slot="hazard")
        sign("SHAFT 1", (f - lerp(b, t, 2 / bays) - 0.09, r, lerp(0.6, top_u, 2 / bays) + 0.25), (-1, 0, 0), 0.085, "sign_glow", depth=0.03, sink=0.0)
        box((f - lerp(b, t, 2 / bays) - 0.07, r - 2.4, lerp(0.6, top_u, 2 / bays) + 0.1), (f - lerp(b, t, 2 / bays) + 0.0, r + 2.4, lerp(0.6, top_u, 2 / bays) + 1.0), "decal_dark", kind="raw")
        spot("worker", (df0 + 2.0, -1.6, TOP), (1, 0.25), note="a driller on the drill floor, watching the string turn in the shaft")
        # a rack of drill pipe along the floor's west side, the driller's cabin in its north-east corner, an ore car by the tipple
        for ff in (df0 + 3.6, df1 - 3.6):
            box((ff - 0.12, dr0 + 0.7, TOP), (ff + 0.12, dr0 + 2.0, 0.55), "hab_grey", kind="raw")
            for s in (dr0 + 0.7, dr0 + 1.94):
                box((ff - 0.08, s, 0.55), (ff + 0.08, s + 0.06, 1.15), "hull_accent", kind="raw")
        for i in range(2):
            for k in range(5 - i):
                cyl((df0 + 2.4, dr0 + 0.9 + k * 0.23 + i * 0.115, 0.64 + i * 0.2), (df1 - 2.4, dr0 + 0.9 + k * 0.23 + i * 0.115, 0.64 + i * 0.2), 0.1, "metal_bare" if (k + i) % 3 else "rust", n=6, kind="raw")
        cbox((df0 + 2.4, dr0 + 0.7, 0.0), (df1 - 2.4, dr0 + 2.0, 1.15), tag="prop")
        box((df1 - 2.9, dr1 - 2.9, TOP), (df1 - 0.5, dr1 - 0.5, 2.5), TILE, kind="raw")
        box((df1 - 3.0, dr1 - 3.0, 2.5), (df1 - 0.4, dr1 - 0.4, 2.62), BURNT, kind="raw")
        box((df1 - 2.92, dr1 - 2.5, 1.2), (df1 - 2.9, dr1 - 0.9, 2.1), "glass_tower", kind="raw")
        box((df1 - 2.5, dr1 - 2.92, 1.2), (df1 - 1.5, dr1 - 2.9, 2.1), "glass_tower", kind="raw")
        box((df1 - 1.3, dr1 - 2.93, TOP), (df1 - 0.6, dr1 - 2.9, 2.05), "hull_accent", kind="raw")
        box((df1 - 2.6, dr1 - 2.6, 2.62), (df1 - 2.3, dr1 - 2.3, 2.9), "light_amber", kind="raw")
        cbox((df1 - 2.9, dr1 - 2.9, 0.0), (df1 - 0.5, dr1 - 0.5, 2.6), tag="exterior")
        with placed((f - 3.2, r + 6.4, TOP)):
            loft_solid([[(-0.5, -0.35, 0.3), (0.5, -0.35, 0.3), (0.5, 0.35, 0.3), (-0.5, 0.35, 0.3)], [(-0.8, -0.6, 1.1), (0.8, -0.6, 1.1), (0.8, 0.6, 1.1), (-0.8, 0.6, 1.1)]], "hull_accent", kind="raw")
            box((-0.72, -0.52, 1.02), (0.72, 0.52, 1.18), LAVA, kind="raw")
            ball((0.2, 0.1, 1.2), 0.16, "lumenite_ore", n=6, kind="raw", squash=0.7)
            for sx in (-0.45, 0.45):
                for sy in (-0.42, 0.42):
                    cyl((sx, sy - 0.05, 0.16), (sx, sy + 0.05, 0.16), 0.16, "metal_dark", n=8, kind="raw")
            box((-0.6, -0.3, 0.2), (0.6, 0.3, 0.32), "metal_dark", kind="raw")
            cbox((-0.8, -0.6, 0.0), (0.8, 0.6, 1.18), tag="prop")

    (wf0, wf1), (wr0, wr1) = plan.WINCH["f"], plan.WINCH["r"]
    with section("winch_house"):
        clad_box((wf0, wr0, 0.0), (wf1, wr1, 3.4), rng, size=1.4)
        cbox((wf0, wr0, 0.0), (wf1, wr1, 3.4), tag="exterior")
        # the drum shows in an opening on the east face; its line runs up to the crown
        mid = (wf0 + wf1) / 2
        box((mid - 1.5, wr1 - 0.02, 0.7), (mid + 1.5, wr1 + 0.1, 2.9), "decal_dark", kind="raw")
        cyl((mid - 1.2, wr1 + 0.5, 1.6), (mid + 1.2, wr1 + 0.5, 1.6), 0.7, "metal_bare", n=14, kind="raw")
        for s in (-1, 1):
            cyl((mid + s * 1.25 - 0.06, wr1 + 0.5, 1.6), (mid + s * 1.25 + 0.06, wr1 + 0.5, 1.6), 0.95, "hull_accent", n=14, kind="raw")
            box((mid + s * 1.4 - 0.1, wr1, 0.0), (mid + s * 1.4 + 0.1, wr1 + 1.0, 1.7), "hab_grey", kind="raw")
        cbox((mid - 1.6, wr1, 0.0), (mid + 1.6, wr1 + 1.5, 2.6), tag="exterior")
        bar((mid, wr1 + 0.5, 2.3), (f, r - 0.3, top_u + 1.0), 0.04, 0.04, "metal_dark", kind="raw")
        box((wf0 - 0.06, wr0 + 1.6, 0.0), (wf0, wr0 + 2.7, 2.15), "hull_accent", kind="raw")
        box((wf0 - 0.09, wr0 + 1.7, 0.08), (wf0 - 0.05, wr0 + 2.6, 2.05), "hab_grey", kind="raw")
        box((wf0 - 0.1, wr0 + 3.0, 1.2), (wf0 - 0.05, wr0 + 3.3, 1.6), "screen", kind="raw")
        cyl((wf1 - 1.2, wr0 + 1.2, 3.4), (wf1 - 1.2, wr0 + 1.2, 4.6), 0.3, "hab_grey", n=8, kind="raw")


# ----------------------------------------------------------------------------------------------
# The conveyor and the ore hopper.
# ----------------------------------------------------------------------------------------------

def build_conveyor(rng):
    foot, head = Vector(plan.CONVEYOR[0]), Vector(plan.CONVEYOR[1])
    hf, hr = plan.HOPPER
    with section("conveyor"):
        along = (head - foot).normalized()
        side = Vector((1.0, 0.0, 0.0))
        upv = along.cross(side)
        if upv.z < 0:
            upv = -upv
        # the tipple at the shaft: a chute the skips empty into, on a frame
        rings = [[(foot[0] + sf * w, foot[1] - 0.6 + sr * w, u) for sf, sr in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for w, u in ((0.5, 2.5), (1.3, 3.8), (1.3, 4.2))]
        loft_solid(rings, "hull_accent", kind="raw")
        box((foot[0] - 1.15, foot[1] - 1.75, 4.0), (foot[0] + 1.15, foot[1] + 0.55, 4.25), LAVA, kind="raw")
        for sf in (-1, 1):
            for sr in (-1, 1):
                bar((foot[0] + sf * 1.2, foot[1] - 0.6 + sr * 1.2, 0.0), (foot[0] + sf * 1.2, foot[1] - 0.6 + sr * 1.2, 3.9), 0.16, 0.16, "hab_grey", kind="raw")
        cbox((foot[0] - 1.4, foot[1] - 2.0, 0.0), (foot[0] + 1.4, foot[1] + 4.2, 3.6), tag="exterior")
        # the gallery: two trusses, the belt between them, its load
        for s in (-1, 1):
            for lift in (0.0, 1.3):
                bar(foot + side * s * 0.95 + upv * lift, head + side * s * 0.95 + upv * lift, 0.14, 0.14, "hull_accent", kind="raw", up=upv)
        bays = 12
        for i in range(bays + 1):
            q = foot.lerp(head, i / bays)
            for s in (-1, 1):
                bar(q + side * s * 0.95, q + side * s * 0.95 + upv * 1.3, 0.08, 0.08, "hab_grey", kind="raw", up=along)
                if i < bays:
                    nxt = foot.lerp(head, (i + 1) / bays)
                    bar(q + side * s * 0.95 + upv * (1.3 if i % 2 else 0.0), nxt + side * s * 0.95 + upv * (0.0 if i % 2 else 1.3), 0.06, 0.06, "hab_grey", kind="raw", up=upv)
            bar(q - side * 0.95, q + side * 0.95, 0.08, 0.08, "hab_grey", kind="raw", up=upv)
        bar(foot + upv * 0.25, head + upv * 0.25, 1.4, 0.08, "rubber", kind="raw", up=upv)
        for i in range(16):
            q = foot.lerp(head, (i + rng.uniform(0.2, 0.8)) / 16) + upv * 0.33
            ball(q + side * rng.uniform(-0.3, 0.3), rng.uniform(0.2, 0.36), "lumenite_ore" if i % 4 == 1 else LAVA, n=6, kind="raw", squash=0.6, axis=upv)
        # a mirrored hood over the belt's upper half (the ore is kept out of the sun)
        for i in range(bays // 2, bays):
            a_, b_ = foot.lerp(head, i / bays) + upv * 1.42, foot.lerp(head, (i + 1) / bays) + upv * 1.42
            hexa([a_ - side * 1.1, a_ + side * 1.1, a_ + side * 1.1 + upv * 0.05, a_ - side * 1.1 + upv * 0.05,
                  b_ - along * 0.05 - side * 1.1, b_ - along * 0.05 + side * 1.1, b_ - along * 0.05 + side * 1.1 + upv * 0.05, b_ - along * 0.05 - side * 1.1 + upv * 0.05], "shade_mirror", kind="raw")
        for tt in (0.36, 0.7):
            q = foot.lerp(head, tt)
            for s in (-1, 1):
                bar(Vector((q[0] + s * 1.9, q[1], 0.0)), q + side * s * 0.95, 0.16, 0.16, "hab_grey", kind="raw")
            bar(Vector((q[0] - 1.45, q[1], q[2] * 0.5)), Vector((q[0] + 1.45, q[1], q[2] * 0.5)), 0.1, 0.1, "hab_grey", kind="raw")
            box((q[0] - 2.4, q[1] - 0.5, -0.3), (q[0] + 2.4, q[1] + 0.5, 0.25), PAVING, kind="raw")
            cbox((q[0] - 2.4, q[1] - 0.5, 0.0), (q[0] + 2.4, q[1] + 0.5, q[2]), tag="exterior")

    with section("hopper"):
        rings = [[(hf + sf * s, hr + sr * s, u) for sf, sr in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for s, u in ((0.8, 5.6), (2.6, 8.2), (2.6, 11.0), (2.45, 11.0))]
        loft_solid(rings, "hull_accent", kind="raw")
        box((hf - 2.62, hr - 2.62, 10.2), (hf + 2.62, hr + 2.62, 10.45), "hazard", kind="raw")
        ore_heap((hf, hr), 2.3, 0.9, rng)
        with placed((0.0, 0.0, 10.95)):
            ore_heap((hf, hr), 2.3, 0.9, rng, glints=5)
        for sf in (-1, 1):
            for sr in (-1, 1):
                bar((hf + sf * 2.5, hr + sr * 2.5, 0.0), (hf + sf * 2.5, hr + sr * 2.5, 8.3), 0.26, 0.26, "hab_grey", kind="raw")
                box((hf + sf * 2.5 - 0.45, hr + sr * 2.5 - 0.45, -0.3), (hf + sf * 2.5 + 0.45, hr + sr * 2.5 + 0.45, 0.3), PAVING, kind="raw")
            bar((hf + sf * 2.5, hr - 2.5, 0.4), (hf + sf * 2.5, hr + 2.5, 5.2), 0.1, 0.1, "hab_grey", kind="raw")
            bar((hf - 2.5, hr + sf * 2.5, 5.2), (hf + 2.5, hr + sf * 2.5, 0.4), 0.1, 0.1, "hab_grey", kind="raw")
            bar((hf + sf * 2.5, hr - 2.5, 5.3), (hf + sf * 2.5, hr + 2.5, 5.3), 0.14, 0.14, "hab_grey", kind="raw")
            bar((hf - 2.5, hr + sf * 2.5, 5.3), (hf + 2.5, hr + sf * 2.5, 5.3), 0.14, 0.14, "hab_grey", kind="raw")
        cbox((hf - 2.7, hr - 2.7, 0.0), (hf + 2.7, hr + 2.7, 11.0), tag="exterior")
        # the head house where the belt tips in
        box((hf - 1.3, hr - 3.6, 11.0), (hf + 1.3, hr - 1.6, 12.9), TILE, kind="raw")
        box((hf - 1.4, hr - 3.7, 12.9), (hf + 1.4, hr - 1.5, 13.05), BURNT, kind="raw")
        box((hf - 1.31, hr - 3.61, 11.9), (hf + 1.31, hr - 1.59, 12.15), "hull_accent", kind="raw")
        # the console on the apron, its keeper
        pad_console((hf, plan.HOPPER_APRON["r"][1] - 0.45), 180.0)
        spot("worker", (hf, plan.HOPPER_APRON["r"][1] - 1.7, TOP), (0, 1), note="the hopper's keeper at its console, under the conveyor's head")
        # the chute down to the smelter's charging hole
        (sf0, sf1), (sr0, sr1) = plan.SMELTER["f"], plan.SMELTER["r"]
        bar((hf - 0.6, hr, 5.9), (sf1 - 1.4, hr + 0.4, plan.SMELTER["h"] + 0.9), 1.0, 0.5, "hab_grey", kind="raw")
        bar((hf - 0.6, hr, 6.2), (sf1 - 1.4, hr + 0.4, plan.SMELTER["h"] + 1.2), 0.8, 0.06, "shade_mirror", kind="raw")


# ----------------------------------------------------------------------------------------------
# The smelter.
# ----------------------------------------------------------------------------------------------

def build_smelter(rng):
    (f0, f1), (r0, r1) = plan.SMELTER["f"], plan.SMELTER["r"]
    h = plan.SMELTER["h"]
    b0, b1, depth, bay_h = 37.3, 40.7, 2.8, 2.9         # the pour bay: its two jambs along f, how deep it runs east, its height
    with section("smelter"):
        # the body in four pieces round the pour bay, which opens west
        clad_box((f0, r0, 0.0), (b0, r1, h), rng, burnt=0.3, sides="swe", size=1.3)
        clad_box((b1, r0, 0.0), (f1, r1, h), rng, burnt=0.3, sides="nwe", size=1.3)
        box((b0, r0 + depth, -0.3), (b1, r1, h), "hab_grey", kind="raw", faces={"-r": BURNT})
        tiles((b1, r1), (b0, r1), 0.5, h - 0.05, (0, 1, 0), rng, size=1.3, burnt=0.3)
        box((b0, r0, bay_h), (b1, r0 + depth, h), "hab_grey", kind="raw", faces={"-u": BURNT, "-r": BURNT})
        box((b0 + 0.14, r0 - 0.14, h), (b1 - 0.14, r1 + 0.14, h + 0.16), BURNT, kind="raw")
        box((b0 - 0.3, r0 + 0.3, h + 0.16), (b1 + 0.3, r1 - 0.3, h + 0.19), "foil_gold", kind="raw")
        for lo, hi in (((f0, r0, 0.0), (b0, r1, h)), ((b1, r0, 0.0), (f1, r1, h)), ((b0, r0 + depth, 0.0), (b1, r1, h)), ((b0, r0, bay_h), (b1, r0 + depth, h))):
            cbox(lo, hi, tag="exterior")
        # the bay's burnt lining and frame
        box((b0, r0 - 0.05, 0.0), (b0 + 0.12, r0 + depth, bay_h), BURNT, kind="raw")
        box((b1 - 0.12, r0 - 0.05, 0.0), (b1, r0 + depth, bay_h), BURNT, kind="raw")
        box((b0 - 0.35, r0 - 0.16, 0.0), (b0, r0, bay_h + 0.4), BURNT, kind="raw")
        box((b1, r0 - 0.16, 0.0), (b1 + 0.35, r0, bay_h + 0.4), BURNT, kind="raw")
        box((b0, r0 - 0.16, bay_h), (b1, r0, bay_h + 0.4), BURNT, kind="raw")
        box((b0, r0, -0.3), (b1, r0 + depth, 0.12), PAVING, kind="raw")
        cbox((b0, r0, 0.0), (b1, r0 + depth, 0.12), tag="exterior")
        # the crucible: a pot tipped toward the door, its mouth full of melt
        mid = (b0 + b1) / 2
        c = Vector((mid, r0 + 1.75, 1.55))
        axis = Vector((0.0, -1.0, 0.42)).normalized()
        revolve(c - axis * 1.0, axis, [(0.0, 0.0), (0.0, 0.7), (0.5, 1.05), (1.25, 1.1), (1.45, 0.95), (1.45, 0.8), (1.3, 0.8)], [BURNT, "metal_dark", "metal_dark", BURNT, BURNT, "molten_glow"], n=14, kind="raw")
        for s in (-1, 1):
            cyl((mid + s * 1.05, c[1], c[2]), (mid + s * 1.5, c[1], c[2]), 0.14, "metal_bare", n=8, kind="raw")
            box((mid + s * 1.4 - 0.12, c[1] - 0.3, 0.12), (mid + s * 1.4 + 0.12, c[1] + 0.3, c[2] + 0.2), "metal_dark", kind="raw")
        cbox((b0, r0 + 0.5, 0.0), (b1, r0 + depth, bay_h), tag="exterior")
        # the lip, the pour channel out on to the apron, the mould bed with three ingots still hot
        box((mid - 0.2, r0 - 2.6, TOP - 0.02), (mid + 0.2, r0 + 0.8, 0.16), BURNT, kind="raw")
        box((mid - 0.09, r0 - 2.55, 0.16), (mid + 0.09, r0 + 0.8, 0.175), "molten_glow", kind="raw")
        bar((mid, r0 + 0.8, 0.17), (mid, r0 + 1.1, 0.75), 0.18, 0.03, "molten_glow", kind="raw")
        box((mid - 1.5, r0 - 4.2, TOP - 0.02), (mid + 1.5, r0 - 2.6, 0.2), BURNT, kind="raw")
        for k in range(5):
            f = mid - 1.2 + k * 0.6
            box((f - 0.2, r0 - 4.0, 0.2), (f + 0.2, r0 - 2.8, 0.26), "molten_glow" if k in (1, 2, 4) else "metal_dark", kind="raw")
        cbox((mid - 1.5, r0 - 4.2, 0.0), (mid + 1.5, r0, 0.26), tag="exterior")
        note_light("smelter_mouth", (mid, r0 - 1.0, 1.5), colour=(1.0, 0.5, 0.15), lumens=45000, radius=18.0)
        # stacked cold ingots on a pallet, tongs on a rack
        for i in range(3):
            for k in range(3 - i):
                box((b1 + 0.75 + k * 0.5 + i * 0.25, r0 - 1.45, TOP + 0.12 + i * 0.16), (b1 + 1.17 + k * 0.5 + i * 0.25, r0 - 0.25, TOP + 0.27 + i * 0.16), "metal_bare", kind="raw")
        box((b1 + 0.65, r0 - 1.55, TOP), (b1 + 2.3, r0 - 0.15, TOP + 0.12), "hab_grey", kind="raw")
        cbox((b1 + 0.65, r0 - 1.55, 0.0), (b1 + 2.3, r0 - 0.15, 0.75), tag="prop")
        # the roof: the charging hole under the chute, a stack with a burnt lip, vents
        box((f1 - 2.4, r0 + 3.4, h + 0.16), (f1 - 0.4, r0 + 5.6, h + 1.1), "hab_grey", kind="raw")
        box((f1 - 2.5, r0 + 3.3, h + 1.1), (f1 - 0.3, r0 + 5.7, h + 1.22), BURNT, kind="raw")
        cyl((f0 + 1.8, r1 - 1.8, h), (f0 + 1.8, r1 - 1.8, h + 6.5), 0.8, "hab_grey", n=12, kind="raw", radius1=0.62)
        cyl((f0 + 1.8, r1 - 1.8, h + 5.6), (f0 + 1.8, r1 - 1.8, h + 6.6), 0.7, BURNT, n=12, kind="raw")
        cyl((f0 + 1.8, r1 - 1.8, h + 2.6), (f0 + 1.8, r1 - 1.8, h + 2.9), 0.82, "hull_accent", n=12, kind="raw")
        for k in range(2):
            cyl((f0 + 1.5, r0 + 2.0 + k * 1.6, h + 0.16), (f0 + 1.5, r0 + 2.0 + k * 1.6, h + 0.9), 0.45, "hab_grey", n=8, kind="raw")
        # scorches on the apron, drums of flux by the road
        stain((mid + 0.3, r0 - 5.4), 1.3, rng, slot="decal_dark", top=TOP + 0.006)
        stain((mid + 2.6, r0 - 4.6), 0.9, rng, slot="decal_dark", top=TOP + 0.006)
        (af0, af1), (ar0, ar1) = plan.SMELTER_APRON["f"], plan.SMELTER_APRON["r"]
        for k, (df, dr) in enumerate(((0.0, 0.0), (0.7, 0.05), (0.35, 0.62), (1.05, 0.66))):
            cyl((af0 + 0.9 + df, ar1 - 1.6 + dr, TOP), (af0 + 0.9 + df, ar1 - 1.6 + dr, 0.98), 0.3, ("hull_accent", "hab_grey", "hazard", "hull_accent")[k], n=10, kind="raw")
            cyl((af0 + 0.9 + df, ar1 - 1.6 + dr, 0.98), (af0 + 0.9 + df, ar1 - 1.6 + dr, 1.0), 0.26, "metal_dark", n=10, kind="raw")
        cbox((af0 + 0.55, ar1 - 1.95, 0.0), (af0 + 2.3, ar1 - 0.6, 1.0), tag="prop")
        spot("worker", (mid + 0.5, plan.SMELTER_APRON["r"][0] + 1.7, TOP), (-0.1, 1), note="a smelter hand on the apron, watching the pour from a safe distance")
    sign("SMELTER", (f0 - 0.08, (r0 + r1) / 2, h - 1.05), (-1, 0, 0), 0.085, "sign_glow", depth=0.03, sink=0.0)
    with section("smelter"):
        box((f0 - 0.07, (r0 + r1) / 2 - 2.4, h - 1.2), (f0 - 0.04, (r0 + r1) / 2 + 2.4, h - 0.3), "decal_dark", kind="raw")
    spec = plan.SMELTER_RADIATORS
    radiator_rank(spec, spec["count"], spec["h"], name="smelter_radiators", feed=((f0 + f1) / 2, r1 + 0.3))
    ore_heap((47.5, 38.0), 3.4, 1.9, rng, glints=0)
    cprism([at((47.5, 38.0), 60.0 * i, 2.0, 0.0) for i in range(6)], (0, 0, 1.3), tag="berm")


# ----------------------------------------------------------------------------------------------
# The lumenite store.
# ----------------------------------------------------------------------------------------------

def build_store(rng):
    (f0, f1), (r0, r1) = plan.STORE["f"], plan.STORE["r"]
    h = plan.STORE["h"]
    g0, g1 = r0 + 1.4, r1 - 1.4                      # the grille's opening along r
    sill, head, deep = 0.5, 2.7, 3.2
    with section("lumenite_store"):
        # the vault: a solid back, two flanks, a sill and a head round the opening, a roof
        box((f0 + deep, r0, -0.3), (f1, r1, h), "hab_grey", kind="raw", faces={"-f": "interior_dark"})
        box((f0, r0, -0.3), (f0 + deep, g0, h), "hab_grey", kind="raw", faces={"+r": "interior_dark"})
        box((f0, g1, -0.3), (f0 + deep, r1, h), "hab_grey", kind="raw", faces={"-r": "interior_dark"})
        box((f0, g0, -0.3), (f0 + deep, g1, sill), "hab_grey", kind="raw", faces={"+u": "interior_dark"})
        box((f0, g0, head), (f0 + deep, g1, h), "hab_grey", kind="raw", faces={"-u": "interior_dark"})
        cbox((f0, r0, 0.0), (f1, r1, h), tag="exterior")
        tiles((f0, g0), (f0, r0), 0.5, h - 0.05, (-1, 0, 0), rng, size=1.2)
        tiles((f0, r1), (f0, g1), 0.5, h - 0.05, (-1, 0, 0), rng, size=1.2)
        tiles((f0, r1), (f1 - 3.0, r1), 2.2, h - 0.05, (0, 1, 0), rng, size=1.3)
        tiles((f1, r0), (f0, r0), 2.2, h - 0.05, (0, -1, 0), rng, size=1.3)
        tiles((f0 + 2.2, r1), (f0 + 3.4, r1), 0.5, 2.2, (0, 1, 0), rng, size=1.2)
        box((f0 - 0.06, r0, -0.2), (f0, r1, 0.5), PAVING, kind="raw")
        box((f0 - 0.14, r0 - 0.14, h), (f1 + 0.14, r1 + 0.14, h + 0.16), BURNT, kind="raw")
        box((f0 + 0.3, r0 + 0.3, h + 0.16), (f1 - 0.3, r1 - 0.3, h + 0.19), "foil_gold", kind="raw")
        # a heavy frame round the opening, the grille's bars
        for lo, hi in (((f0 - 0.12, g0 - 0.25, sill - 0.2), (f0 + 0.06, g0, head + 0.2)), ((f0 - 0.12, g1, sill - 0.2), (f0 + 0.06, g1 + 0.25, head + 0.2)),
                       ((f0 - 0.12, g0, sill - 0.2), (f0 + 0.06, g1, sill)), ((f0 - 0.12, g0, head), (f0 + 0.06, g1, head + 0.2))):
            box(lo, hi, "hull_accent", kind="raw")
        count = int(round((g1 - g0) / 0.27))
        for k in range(1, count):
            r = lerp(g0, g1, k / count)
            box((f0 + 0.0, r - 0.025, sill), (f0 + 0.05, r + 0.025, head), "metal_dark", kind="raw")
        for u in (sill + 0.7, sill + 1.5):
            box((f0 - 0.02, g0, u - 0.03), (f0 + 0.07, g1, u + 0.03), "metal_dark", kind="raw")
        # inside: racks of cut crystal, and a few big raw pieces
        for k in range(3):
            c = lerp(g0, g1, (k + 0.5) / 3)
            for tier, u in enumerate((sill, sill + 0.72, sill + 1.44)):
                box((f0 + 1.3, c - 0.85, u + 0.02), (f0 + 2.9, c + 0.85, u + 0.07), "metal_dark", kind="raw")
                for i in range(3):
                    for j in range(4):
                        if rng.random() < 0.12:
                            continue
                        p = (f0 + 1.55 + i * 0.5 + rng.uniform(-0.04, 0.04), c - 0.63 + j * 0.42 + rng.uniform(-0.04, 0.04), u + 0.07)
                        revolve(p, Z, [(0.0, rng.uniform(0.09, 0.13)), (rng.uniform(0.3, 0.46), 0.1), (rng.uniform(0.5, 0.58), 0.03)], "lumenite_glow", n=6, kind="raw", start=rng.uniform(0, 1))
            for s in (-1, 1):
                box((f0 + 1.28, c + s * 0.86 - 0.03, sill), (f0 + 1.34, c + s * 0.86 + 0.03, head), "metal_dark", kind="raw")
                box((f0 + 2.86, c + s * 0.86 - 0.03, sill), (f0 + 2.92, c + s * 0.86 + 0.03, head), "metal_dark", kind="raw")
        for f, r, size in ((f0 + 0.7, g0 + 0.8, 0.5), (f0 + 0.75, g1 - 1.2, 0.42), (f0 + 0.6, (g0 + g1) / 2 + 0.3, 0.36)):
            for k in range(4):
                a = rng.uniform(0, 2 * math.pi)
                tip = Vector((math.cos(a) * 0.35, math.sin(a) * 0.35, 1.0)).normalized()
                revolve((f + math.cos(a) * 0.12, r + math.sin(a) * 0.12, sill), tip, [(0.0, size * 0.3), (size * rng.uniform(0.9, 1.5), size * 0.24), (size * rng.uniform(1.6, 1.9), 0.0)], "lumenite_glow", n=6, kind="raw")
        note_light("lumenite_store", (f0 + 0.9, (g0 + g1) / 2, 1.7), colour=(0.3, 1.0, 0.88), lumens=30000, radius=14.0)
        # the door on the east flank, a key pad, a lamp over the grille
        box((f0 + 0.8, r1 - 0.02, 0.0), (f0 + 2.1, r1 + 0.1, 2.2), "hull_accent", kind="raw")
        box((f0 + 0.92, r1 + 0.08, 0.1), (f0 + 1.98, r1 + 0.14, 2.08), "metal_dark", kind="raw")
        cyl((f0 + 1.45, r1 + 0.14, 1.15), (f0 + 1.45, r1 + 0.2, 1.15), 0.22, "metal_bare", n=10, kind="raw")
        box((f0 + 2.25, r1 + 0.05, 1.2), (f0 + 2.5, r1 + 0.09, 1.55), "screen", kind="raw")
        box((f0 - 0.32, g0 + 0.3, h - 0.1), (f0 - 0.02, g1 - 0.3, h), "hab_grey", kind="raw")
        box((f0 - 0.28, g0 + 0.5, h - 0.13), (f0 - 0.08, g1 - 0.5, h - 0.1), "light_white", kind="raw")
        box((f0 - 0.05, g0 + 0.5, head + 0.2), (f0, g1 - 0.5, h - 0.14), "decal_dark", kind="raw")
        spot("guard", (plan.STORE_APRON["f"][0] + 0.9, r1 + 1.7, TOP), (-1, 0.2), note="a Guild guard on the lumenite store's apron, by its door")
    sign("LUMENITE", (f0 - 0.05, (g0 + g1) / 2, head + 0.26), (-1, 0, 0), 0.042, "lumenite_glow", depth=0.02, sink=0.0)
    # dust banked on three sides
    bank((f0 + 0.8, r0), (f1 + 0.3, r0), rng, crest=2.5, reach=3.0, taper=(True, False), collide=False)
    bank((f1, r0 - 0.4), (f1, r1 + 0.4), rng, crest=2.5, reach=3.0, taper=(False, False), collide=False)
    bank((f1 + 0.3, r1), (f0 + 3.2, r1), rng, crest=2.2, reach=2.4, taper=(False, True), collide=False)
    cbox((f0 + 0.8, r0 - 2.6, 0.0), (f1 + 2.6, r0, 1.4), tag="berm")
    cbox((f1, r0 - 2.6, 0.0), (f1 + 2.6, r1 + 2.2, 1.4), tag="berm")
    cbox((f0 + 3.2, r1, 0.0), (f1, r1 + 2.2, 1.4), tag="berm")


# ----------------------------------------------------------------------------------------------
# The tanks under their shade; the rover park.
# ----------------------------------------------------------------------------------------------

def build_tanks(rng):
    (f0, f1), (r0, r1) = plan.TANKS["f"], plan.TANKS["r"]
    with section("tanks"):
        bullet_tank((f0 + 1.3, r0 + 2.4, 1.9), (f1 - 0.8, r0 + 2.4, 1.9), 1.35, slot="foil_gold", band="hull_accent")
        bullet_tank((f0 + 1.3, r0 + 5.9, 1.9), (f1 - 0.8, r0 + 5.9, 1.9), 1.35, slot="ceramic_white", band="hull_accent")
        sphere_tank((f0 + 4.8, r1 - 3.3, 3.5), 2.5, rng, band="hull_accent")
        # the manifold along the south side, valve wheels, a rail to lean on
        for u, rad, slot in ((0.95, 0.12, "hull_accent"), (1.35, 0.1, "metal_bare")):
            pipe([(f0 + 0.55, r0 + 1.0, u), (f0 + 0.55, r1 - 1.5, u)], rad, slot, n=6, kind="raw")
        for r in (r0 + 2.4, r0 + 5.9, r1 - 3.3):
            pipe([(f0 + 0.55, r, 0.95), (f0 + 1.3, r, 0.95), (f0 + 1.6, r, 1.5)], 0.09, "hull_accent", n=6, kind="raw")
            cyl((f0 + 0.55, r, 1.35), (f0 + 0.2, r, 1.35), 0.03, "metal_dark", n=5, kind="raw")
            cyl((f0 + 0.2, r, 1.35), (f0 + 0.15, r, 1.35), 0.18, "hazard", n=10, kind="raw")
        for r in (r0 + 1.0, (r0 + r1) / 2, r1 - 1.5):
            box((f0 + 0.45, r - 0.1, -0.2), (f0 + 0.65, r + 0.1, 0.85), PAVING, kind="raw")
        rail((f0 - 0.25, r0 + 1.2, TOP), (f0 - 0.25, r1 - 2.0, TOP), slot="hull_accent", pitch=2.0)
        cbox((f0 + 0.1, r0 + 0.8, 0.0), (f0 + 0.9, r1 - 1.3, 1.6), tag="exterior")
        hose([(f0 + 0.55, r1 - 1.5, 0.95), (f0 + 0.6, r1 - 0.6, 0.5), (f0 + 0.5, r1 + 0.6, 0.12), (f0 + 0.9, r1 + 1.8, 0.12), (f0 + 2.0, r1 + 2.6, 0.12)], 0.05, slot="rubber")
        spot("worker", (f0 - 0.75, r0 + 5.0, TOP), (1, 0), pose="lean", note="a tank hand leaning on the rail in front of the manifold, reading the gauges")
        lamp_post((f0 - 0.2, r1 + 0.9), height=5.0, arm=(0.0, -1.3), slot="light_white", kind_name="tanks", lumens=26000, radius=18.0, colour=(1.0, 0.95, 0.85))
    spec = plan.SHADE_TANKS
    sun_shade(spec["low"], spec["length"], spec["width"], spec["tilt"], spec["masts"], spec["mast_h"], yaw=spec["yaw"], name="shade_tanks", props=((spec["length"] - 1.2, -4.6),))


def build_rover_park(rng):
    (f0, f1), (r0, r1) = plan.ROVER_PARK["f"], plan.ROVER_PARK["r"]
    with section("rover_park"):
        rover(((f0 + f1) / 2 + 0.3, (r0 + r1) / 2 + 0.6), 90.0, rng, stripe="hull_accent")
        # a charging pylon with its cable, a tool chest, bay lines
        box((f1 - 1.0, r0 + 0.5, TOP), (f1 - 0.4, r0 + 1.2, 2.1), "hab_grey", kind="raw")
        box((f1 - 1.02, r0 + 0.6, 1.2), (f1 - 1.0, r0 + 1.1, 1.7), "screen", kind="raw")
        box((f1 - 1.01, r0 + 0.5, 0.5), (f1 - 0.39, r0 + 1.21, 0.62), "hazard", kind="raw")
        hose([(f1 - 0.7, r0 + 1.2, 1.1), (f1 - 0.9, r0 + 1.7, 0.75), (f1 - 1.3, r0 + 2.3, 0.6), (f1 - 1.9, r0 + 2.9, 0.75), (f1 - 2.3, r0 + 3.2, 1.25)], 0.04, slot="hull_accent")
        cbox((f1 - 1.05, r0 + 0.45, 0.0), (f1 - 0.35, r0 + 1.25, 2.1), tag="prop")
        crate((f1 - 1.3, r1 - 1.4, TOP), (f1 - 0.4, r1 - 0.4, 0.85), slot="hull_accent", band="hab_grey", kind="raw")
        for r in (r0 + 0.3, r1 - 0.3):
            paint_line((f0 + 0.4, r), (f1 - 0.4, r), 0.14, slot="tarmac_paint")
        paint_line((f1 - 0.3, r0 + 0.3), (f1 - 0.3, r1 - 0.3), 0.14, slot="tarmac_paint")
        spot("worker", (f0 + 1.2, r0 + 2.6, TOP), (1, 0.35), note="a rover driver in the rover park, looking his machine over")
    with section("works_dressing"):
        loader((61.5, 12.0), 200.0, rng)
        flood_mast((33.4, -7.2), plan.DERRICK, height=10.0, heads=2, kind_name="works_flood", lumens=70000, radius=40.0)
        flood_mast((45.6, 16.6), (46.0, 29.0), height=10.0, heads=2, kind_name="works_flood", lumens=70000, radius=40.0)


# ----------------------------------------------------------------------------------------------
# Spoil, cable runs, survey marks, stones.
# ----------------------------------------------------------------------------------------------

def build_claim(rng):
    with section("spoil"):
        for c, radius, height, slot in plan.SPOIL:
            if slot == LAVA:
                ore_heap(c, radius, height, rng, slot=slot, glints=4)
            else:
                mound(c, radius, height, rng, slot=slot, n=12)
            cprism([at(c, 45.0 * i, radius * 0.6, 0.0) for i in range(8)], (0, 0, height * 0.7), tag="berm")
        # a tip chute from the drill floor's north side on to the nearest heap
        bar(Vector((57.4, -4.0, 2.4)), Vector((63.5, -11.0, 4.6)), 1.0, 0.12, "hab_grey", kind="raw")
        for p in ((58.4, -5.2), (61.8, -9.0)):
            bar(Vector((p[0], p[1], 0.0)), Vector((p[0], p[1], 3.9 if p[0] > 60 else 2.7)), 0.14, 0.14, "hab_grey", kind="raw")
    with section("cables"):
        # the power trunk crosses the works road overhead between two poles, then runs to the smelter and the hopper
        a, b = Vector((25.3, 26.4, 5.2)), Vector((32.7, 26.9, 5.2))
        for p in (a, b):
            box((p[0] - 0.25, p[1] - 0.25, -0.2), (p[0] + 0.25, p[1] + 0.25, 0.25), PAVING, kind="raw")
            cyl((p[0], p[1], 0.25), (p[0], p[1], 5.3), 0.07, "hab_grey", n=6, kind="raw")
            bar((p[0], p[1] - 0.4, 5.2), (p[0], p[1] + 0.4, 5.2), 0.06, 0.06, "hab_grey", kind="raw")
            cbox((p[0] - 0.25, p[1] - 0.25, 0.0), (p[0] + 0.25, p[1] + 0.25, 5.3), tag="post")
        for off in (-0.35, 0.35):
            pipe(catenary(a + Vector((0, off, 0)), b + Vector((0, off, 0)), 0.5, count=8), 0.03, "rubber", n=5, kind="raw")
        cable_run([(25.6, 26.0, 0.35), (25.3, 26.4, 0.35), (25.3, 26.4, 1.2)], radius=0.09, slot="hull_accent")
        cable_run([(32.7, 26.9, 1.2), (32.7, 26.9, 0.3), (33.6, 26.6, 0.3), (34.9, 26.6, 0.3)], radius=0.07, slot="hull_accent")
        # along the works road's north edge to the store and the tanks
        cable_run([(33.9, -8.0, 0.5), (34.6, -8.6, 0.3), (40.5, -9.0, 0.3), (46.2, -10.6, 0.3), (46.95, -11.0, 0.9)], radius=0.06, slot="hull_accent", posts=0.3)
    with section("claim_marks"):
        for az in (22.0, 58.0, 96.0, 128.0, 232.0, 268.0, 304.0, 338.0):
            p = at((0.0, 0.0), az, 101.0)
            survey_marker((p[0], p[1]), rng)
            for d in (-9.0, 9.0):
                q = at((0.0, 0.0), az + d, 102.5)
                stake((q[0], q[1]), rng)
        for p in ((56.0, -14.5), (59.5, 4.0), (22.5, -37.5), (-14.5, -42.0), (-16.0, 44.0)):
            survey_marker(p, rng, lamp="light_green")
        for p in ((84.0, -8.0), (86.0, 22.0), (80.0, -40.0), (52.0, 52.0), (20.0, 46.0)):
            stake(p, rng)
    with section("stones"):
        placed_count, tries = 0, 0
        while placed_count < 56 and tries < 3000:
            tries += 1
            az, d = rng.uniform(0, 360), rng.uniform(26.0, plan.SITE_RADIUS - 7.0)
            f, r = d * math.cos(math.radians(az)), d * math.sin(math.radians(az))
            if not plan.clear_ground(f, r, 2.0):
                continue
            boulder((f, r), rng.uniform(0.25, 1.0) if rng.random() < 0.82 else rng.uniform(1.2, 2.2), rng, slot=LAVA)
            placed_count += 1
        for c, radius, height in (((86.0, 40.0), 5.0, 1.1), ((-8.0, 62.0), 4.0, 0.9), ((30.0, -66.0), 6.0, 1.3), ((88.0, -44.0), 4.5, 1.0), ((-4.0, -60.0), 3.5, 0.8)):
            mound(c, radius, height, rng, slot=DUST, n=11)


def build_works(rng_of):
    build_paving(rng_of(51))
    build_derrick(rng_of(52))
    build_conveyor(rng_of(53))
    build_smelter(rng_of(54))
    build_store(rng_of(55))
    build_tanks(rng_of(56))
    build_rover_park(rng_of(57))
    build_claim(rng_of(58))
