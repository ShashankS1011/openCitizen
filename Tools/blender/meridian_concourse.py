"""Meridian's concourse: the public hall between the port and the plaza, 40 m by 25 m and 11 m high,
glass to the south (the pads) and to the north (the plaza) between deep white fins, under a floating
roof. Inside: the Exchange market counter and the lounge bar down the west side, the Port Authority
and Shipyard desks down the east, seating facing the pads, a ringed planter in the middle under the
Meridian rings. Floor at the paving level; every door is modelled open.

Fit-out against a wall is built in the wall's own frame (kit.on_wall): x along the wall, y out of
it into the room, z up."""

import math

from mathutils import Vector

import meridian_kit as kit
import meridian_plan as plan
from meridian_kit import (TOP, ball, band, bar, box, cbox, cyl, hexa, lerp, note_light, note_spot, paint_ring, pave, pipe, placed, prism,
                          revolve, ring_frame, section, sign, text)
from meridian_parts import Z, bench, bin_, kiosk, planter, screen_board, tree, yaw_frame

CON = plan.CONCOURSE
F0, F1 = CON["f"]
R0, R1 = CON["r"]
H = CON["h"]
WALL = CON["wall"]
BAYS = 8
DOOR_H = 2.9
PORTAL_H = 3.8
FOOTPRINTS = []


def spot(role, local, facing, pose="stand", note=""):
    """Records an NPC spot given in the frame being built in."""
    p = kit.world(local)
    d = kit.world_dir((facing[0], facing[1], 0.0))
    note_spot(role, (p[0], p[1], p[2]), (d[0], d[1]), pose=pose, note=note)


def glazed_wall(f, facing, openings, rng, name):
    """A long wall of the hall at `f`: deep fins outside every 5 m, glass between them from floor to roof, with door
    openings [(r0, r1, height)] left clear and framed in brass. `facing` is +1 if the outside is north, -1 if south."""
    out = facing
    fins = [lerp(R0, R1, i / BAYS) for i in range(BAYS + 1)]
    for r in fins:
        over = [oh for o0, o1, oh in openings if o0 < r < o1]
        foot = over[0] + 0.55 if over else 0.0
        box((f - 0.3 if out < 0 else f - 0.25, r - 0.2, foot), (f + 0.25 if out < 0 else f + 0.3, r + 0.2, H), "facade_white", kind="hard")
        hexa([(f + out * 0.25, r - 0.17, foot), (f + out * 0.25, r + 0.17, foot), (f + out * (1.5 if not over else 1.9), r + 0.1, foot), (f + out * (1.5 if not over else 1.9), r - 0.1, foot),
              (f + out * 0.25, r - 0.17, H + 0.2), (f + out * 0.25, r + 0.17, H + 0.2), (f + out * 2.6, r + 0.1, H + 0.2), (f + out * 2.6, r - 0.1, H + 0.2)], "facade_white", kind="hard")
        cbox((f - 0.3, r - 0.2, foot), (f + out * 1.5, r + 0.2, H), tag="wall")
    edges = [R0] + [v for o0, o1, oh in sorted(openings) for v in (o0, o1)] + [R1]
    for k in range(0, len(edges), 2):                          # the glass between the doors, as one wall each
        cbox((f - 0.06, edges[k], 0.0), (f + 0.06, edges[k + 1], H), tag="wall")
    for o0, o1, oh in openings:
        cbox((f - 0.06, o0, oh), (f + 0.06, o1, H), tag="wall")
    for o0, o1, oh in openings:
        if any(o0 < r < o1 for r in fins):                    # a header carries the fin that would stand in the doorway
            box((f - 0.32, o0 - 0.45, oh + 0.15), (f + 0.32, o1 + 0.45, oh + 0.6), "facade_white", kind="hard")
            box((f + out * 0.3, o0 - 0.45, oh + 0.15), (f + out * 2.4, o1 + 0.45, oh + 0.4), "facade_white", kind="hard")
            box((f + out * 0.4, o0 - 0.3, oh + 0.1), (f + out * 2.3, o1 + 0.3, oh + 0.15), "light_white", kind="raw")
    for i in range(BAYS):
        ra, rb = fins[i] + 0.2, fins[i + 1] - 0.2
        gaps = [(o0, o1, oh) for o0, o1, oh in openings if o0 < rb and o1 > ra]
        pieces = []                                           # (r0, r1, u0) glass rectangles up to the roof
        if gaps:
            o0, o1, oh = gaps[0]
            if o0 > ra:
                pieces.append((ra, o0, TOP))
            if o1 < rb:
                pieces.append((o1, rb, TOP))
            pieces.append((max(ra, o0), min(rb, o1), oh))
        else:
            pieces.append((ra, rb, TOP))
        for p0, p1, u0 in pieces:
            box((f - 0.02, p0, u0), (f + 0.02, p1, H), "glass", kind="raw")
            if u0 < 1.0:
                box((f - 0.06, p0, TOP), (f + 0.06, p1, TOP + 0.18), "facade_dark", kind="trim")
        mid = (ra + rb) / 2
        if not any(o0 < mid < o1 for o0, o1, oh in gaps):
            box((f - 0.05, mid - 0.04, TOP), (f + 0.05, mid + 0.04, H), "facade_white", kind="trim")
        else:
            box((f - 0.05, mid - 0.04, gaps[0][2]), (f + 0.05, mid + 0.04, H), "facade_white", kind="trim")
        for u in (DOOR_H + 0.0, 5.6, 8.3):
            if gaps and abs(u - DOOR_H) < 0.01 and gaps[0][2] > DOOR_H + 0.5:
                for p0, p1, u0 in pieces[:-1]:
                    box((f - 0.05, p0, u - 0.05), (f + 0.05, p1, u + 0.05), "facade_white", kind="trim")
                continue
            box((f - 0.05, ra, u - 0.05), (f + 0.05, rb, u + 0.05), "facade_white", kind="trim")
    for o0, o1, oh in openings:                               # the door portals: brass frames, leaves slid open behind the side panes
        ring_frame([(f - 0.16, o0 - 0.14, TOP), (f - 0.16, o0 - 0.14, oh + 0.14), (f - 0.16, o1 + 0.14, oh + 0.14), (f - 0.16, o1 + 0.14, TOP)],
                   [(f - 0.16, o0, TOP), (f - 0.16, o0, oh), (f - 0.16, o1, oh), (f - 0.16, o1, TOP)], (0.32, 0, 0), "brass", kind="trim", closed=False)
        w = (o1 - o0) / 2
        for side, edge in ((-1, o0), (1, o1)):
            box((f + 0.07 * -out, edge - 0.1 if side > 0 else edge - w + 0.1, TOP + 0.03), (f + 0.11 * -out, edge + w - 0.1 if side > 0 else edge + 0.1, oh - 0.05), "glass", kind="raw")
            a, b = (edge - 0.1, edge + w - 0.1) if side > 0 else (edge - w + 0.1, edge + 0.1)
            for r in (a, b):
                box((f + 0.06 * -out, r - 0.03, TOP + 0.02), (f + 0.12 * -out, r + 0.03, oh - 0.04), "brass", kind="raw")
        box((f - 0.2, o0, TOP - 0.01), (f + 0.2, o1, TOP + 0.006), "metal_bare", kind="raw")
        box((f + out * 0.2, o0 - 0.3, oh + 0.25), (f + out * 0.26, o1 + 0.3, oh + 0.6), "facade_dark", kind="raw")
        for k in range(3):
            box((f + out * 0.26, lerp(o0, o1, (k + 0.5) / 3) - 0.25, oh + 0.34), (f + out * 0.275, lerp(o0, o1, (k + 0.5) / 3) + 0.25, oh + 0.5), "light_green", kind="raw")


def side_wall(r, facing, rng):
    """An end wall (east or west): solid, white outside with a clerestory band of glass, lined inside."""
    out = -facing                                             # facing: +1 if the room is to the east of it (the west wall)
    r_out, r_in = (r, r + WALL) if facing > 0 else (r, r - WALL)
    box((F0 - 0.25, min(r_out, r_in), 0.0), (F1 + 0.25, max(r_out, r_in), 7.4), "facade_white", kind="hard", faces={"+r" if facing > 0 else "-r": "interior_panel"})
    box((F0 - 0.25, min(r_out, r_in), 10.2), (F1 + 0.25, max(r_out, r_in), H), "facade_white", kind="hard", faces={"+r" if facing > 0 else "-r": "interior_panel"})
    mid = (r_out + r_in) / 2
    box((F0, mid - 0.03, 7.4), (F1, mid + 0.03, 10.2), "glass", kind="raw")
    cbox((F0 - 0.25, min(r_out, r_in), 0.0), (F1 + 0.25, max(r_out, r_in), H), tag="wall")
    for i in range(11):
        f = lerp(F0, F1, i / 10)
        box((f - 0.1, min(r_out, r_in) - 0.02, 7.4), (f + 0.1, max(r_out, r_in) + 0.02, 10.2), "facade_white", kind="trim")
    # Outside: joint lines, a plinth, a line of light, vertical ribs.
    ro = r_out
    box((F0 - 0.3, ro - 0.05 if out < 0 else ro, 0.0), (F1 + 0.3, ro if out < 0 else ro + 0.05, 0.5), "facade_dark", kind="raw")
    for u in (2.6, 5.0):
        box((F0 - 0.26, ro - 0.012 if out < 0 else ro, u - 0.02), (F1 + 0.26, ro if out < 0 else ro + 0.012, u + 0.02), "facade_grey", kind="raw")
    box((F0 - 0.26, ro - 0.04 if out < 0 else ro, 7.1), (F1 + 0.26, ro if out < 0 else ro + 0.04, 7.3), "strip_cyan", kind="raw")
    for i in range(1, 10):
        f = lerp(F0, F1, i / 10)
        box((f - 0.12, ro - 0.5 if out < 0 else ro, 0.5), (f + 0.12, ro if out < 0 else ro + 0.5, H), "facade_white", kind="raw")


def shell(rng):
    with section("concourse_shell"):
        pave("concourse_floor", F0 - 0.3, F1 + 0.3, R0 - 0.5, R1 + 0.5, slot="floor_polished", joint="floor_inlay", pitch=2.5, phase=(0.3, 0.5), joint_width=0.03)
        FOOTPRINTS.append({"name": "concourse", "polygon": [[F0, R0], [F1, R0], [F1, R1], [F0, R1]]})
        # Inlays: a border, the two aisles from the south doors, the portal axis, rings round the middle.
        for a, b, c, d in ((F0 + 0.7, F0 + 0.95, R0 + 1.0, R1 - 1.0), (F1 - 0.95, F1 - 0.7, R0 + 1.0, R1 - 1.0)):
            band(a, b, c, d, "brass", thick=0.005)
        for d0, d1 in plan.SOUTH_DOORS:
            for r in (d0 - 0.3, d1 + 0.3):
                band(F0 - 0.2, -30.5, r - 0.03, r + 0.03, "brass", thick=0.005)
        for r in (plan.NORTH_DOOR[0] - 0.3, plan.NORTH_DOOR[1] + 0.3):
            band(-20.5, F1 + 0.2, r - 0.03, r + 0.03, "brass", thick=0.005)
        glazed_wall(F0, -1, [(a, b, DOOR_H) for a, b in plan.SOUTH_DOORS], rng, "south")
        glazed_wall(F1, 1, [(plan.NORTH_DOOR[0], plan.NORTH_DOOR[1], PORTAL_H)], rng, "north")
        side_wall(R0 - WALL, 1, rng)
        side_wall(R1 + WALL, -1, rng)
        # The roof: a slab floating past the walls on the fins, beams under it on every fin line, glowing panels between.
        over = 4.6
        box((F0 - over, R0 - 1.6, H + 0.2), (F1 + over, R1 + 1.6, H + 0.95), "facade_white", kind="hard")
        cbox((F0 - over, R0 - 1.6, H + 0.2), (F1 + over, R1 + 1.6, H + 0.95), tag="roof")
        for f in (F0 - over - 0.04, F1 + over - 0.02):
            box((f, R0 - 1.5, H + 0.3), (f + 0.06, R1 + 1.5, H + 0.5), "strip_cyan", kind="raw")
        for i in range(BAYS + 1):
            r = lerp(R0, R1, i / BAYS)
            box((F0 + 0.25, r - 0.18, H - 0.75), (F1 - 0.25, r + 0.18, H + 0.2), "facade_white", kind="hard")
        for i in range(BAYS):
            ra, rb = lerp(R0, R1, i / BAYS) + 0.18, lerp(R0, R1, (i + 1) / BAYS) - 0.18
            box((F0 + 0.25, ra, H + 0.05), (F1 - 0.25, rb, H + 0.2), "facade_white", kind="raw")
            for k in range(1, 6):
                f = lerp(F0, F1, k / 6)
                box((f - 0.06, ra, H - 0.25), (f + 0.06, rb, H + 0.05), "facade_white", kind="raw")
            if i in (1, 3, 4, 6):                              # luminous ceiling panels
                for fa, fb in ((F0 + 2.5, -27.5), (-23.5, F1 - 2.5)):
                    box((fa, ra + 0.9, H - 0.02), (fb, rb - 0.9, H + 0.05), "light_white", kind="raw")
                    box((fa - 0.12, ra + 0.78, H - 0.06), (fb + 0.12, rb - 0.78, H + 0.05), "facade_grey", kind="raw")
            else:                                             # skylights
                box((F0 + 4.0, ra + 1.2, H + 0.04), (F1 - 4.0, rb - 1.2, H + 1.2), "glass_tower_pale", kind="raw")
                box((F0 + 4.0, ra + 1.2, H - 0.01), (F1 - 4.0, rb - 1.2, H + 0.05), "window_cool", kind="raw")
        for r in (-12.5, 12.5):
            for f in (-31.5, -19.5):
                note_light("concourse_ceiling", (f, r, H - 1.2), colour=(1.0, 0.96, 0.9), lumens=70000, radius=20.0)
        note_light("concourse_ceiling", (-25.5, 0.0, H - 1.2), colour=(1.0, 0.96, 0.9), lumens=70000, radius=20.0)
        # Roof plant, kept low and back from the edge.
        for f, r, w, d, hgt in ((-33.0, -16.0, 5.0, 3.0, 1.6), (-20.0, 12.0, 4.0, 4.0, 1.8), (-27.0, 15.0, 3.0, 2.0, 1.3)):
            box((f, r, H + 0.95), (f + w, r + d, H + 0.95 + hgt), "facade_grey", kind="raw")
            box((f + 0.2, r + 0.2, H + 0.95 + hgt), (f + w - 0.2, r + d - 0.2, H + 1.05 + hgt), "facade_dark", kind="raw")
        ring_frame([(F0 - 2.0, R0, H + 0.95), (F1 + 2.0, R0, H + 0.95), (F1 + 2.0, R1, H + 0.95), (F0 - 2.0, R1, H + 0.95)],
                   [(F0 - 1.7, R0 + 0.3, H + 0.95), (F1 + 1.7, R0 + 0.3, H + 0.95), (F1 + 1.7, R1 - 0.3, H + 0.95), (F0 - 1.7, R1 - 0.3, H + 0.95)], (0, 0, 0.5), "facade_white", kind="raw")
        # The hall's name over each front, and lamps under the eaves.
        sign("MERIDIAN", (F0 - over - 0.05, 0.0, H + 1.25), (-1, 0, 0), 0.26, "strip_cyan", depth=0.2, sink=0.05)
        sign("MERIDIAN CONCOURSE", (F1 + over + 0.05, 0.0, H + 1.25), (1, 0, 0), 0.2, "strip_cyan", depth=0.2, sink=0.05)
        box((F0 - over + 0.2, -9.5, H + 0.95), (F0 - over + 0.5, 9.5, H + 3.35), "facade_dark", kind="raw")
        box((F1 + over - 0.5, -14.5, H + 0.95), (F1 + over - 0.2, 14.5, H + 2.95), "facade_dark", kind="raw")
        for r in (-12.5, -2.5, 7.5):
            for fa, fb in ((F0 - 4.0, F0 - 1.0), (F1 + 1.0, F1 + 4.0)):
                box((fa, r + 2.3, H + 0.15), (fb, r + 2.7, H + 0.2), "light_white", kind="raw")
        for f, kind_name in ((F0 - 2.6, "door_canopy"), (F1 + 2.6, "door_canopy")):
            for r in (-7.5, 7.5):
                note_light(kind_name, (f, r, H - 1.0), colour=(1.0, 0.95, 0.88), lumens=45000, radius=22.0)
        # Four columns between the nave and the counters.
        for f in (-30.5, -20.5):
            for r in (-10.0, 10.0):
                cyl((f, r, TOP), (f, r, 0.5), 0.5, "brass", n=14, kind="round")
                cyl((f, r, 0.5), (f, r, H - 1.4), 0.36, "facade_white", n=14, kind="round")
                revolve((f, r, H - 1.4), Z, [(0.0, 0.36), (0.65, 1.0), (0.65, 0.0)], "facade_white", n=14, kind="round")
                cyl((f, r, 2.9), (f, r, 3.0), 0.375, "strip_cyan", n=14, kind="raw")
                cbox((f - 0.4, r - 0.4, 0.0), (f + 0.4, r + 0.4, H), tag="post")


# ----------------------------------------------------------------------------------------------
# Fit-out.
# ----------------------------------------------------------------------------------------------

def counter(x0, x1, y0=1.9, depth=0.85, height=1.06, top="wood", body="interior_dark", accent="brass", collide=True):
    """A service counter in the wall's frame, its public face toward the room (y0 + depth)."""
    box((x0, y0, 0.0), (x1, y0 + depth - 0.06, height - 0.05), body, kind="hard")
    box((x0 - 0.05, y0 - 0.06, height - 0.05), (x1 + 0.05, y0 + depth, height), top, kind="hard")
    box((x0 + 0.05, y0 + depth - 0.06, 0.1), (x1 - 0.05, y0 + depth - 0.045, height - 0.12), "facade_white", kind="raw")
    box((x0 + 0.05, y0 + depth - 0.05, 0.74), (x1 - 0.05, y0 + depth - 0.03, 0.8), accent, kind="raw")
    box((x0 + 0.05, y0 + depth - 0.05, 0.03), (x1 - 0.05, y0 + depth - 0.035, 0.09), "strip_cyan", kind="raw")
    count = max(1, int((x1 - x0) / 1.2))
    for i in range(1, count):
        x = lerp(x0, x1, i / count)
        box((x - 0.008, y0 + depth - 0.048, 0.1), (x + 0.008, y0 + depth - 0.04, height - 0.12), "facade_grey", kind="raw")
    if collide:
        cbox((x0 - 0.05, y0 - 0.06, 0.0), (x1 + 0.05, y0 + depth, height), tag="counter")


def terminal(x, y, face=1):
    """A desk screen on a stalk, tilted, looking toward -y (the clerk) for face=1."""
    box((x - 0.06, y - 0.06, 1.06), (x + 0.06, y + 0.06, 1.1), "metal_dark", kind="raw")
    box((x - 0.02, y - 0.02, 1.1), (x + 0.02, y + 0.02, 1.26), "metal_dark", kind="raw")
    hexa([(x - 0.24, y - 0.02 * face, 1.2), (x + 0.24, y - 0.02 * face, 1.2), (x + 0.24, y + 0.02 * face, 1.2), (x - 0.24, y + 0.02 * face, 1.2),
          (x - 0.24, y + 0.06 * face, 1.5), (x + 0.24, y + 0.06 * face, 1.5), (x + 0.24, y + 0.1 * face, 1.5), (x - 0.24, y + 0.1 * face, 1.5)], "facade_dark", kind="trim")
    hexa([(x - 0.22, y - 0.025 * face, 1.22), (x + 0.22, y - 0.025 * face, 1.22), (x + 0.22, y - 0.02 * face, 1.22), (x - 0.22, y - 0.02 * face, 1.22),
          (x - 0.22, y + 0.055 * face, 1.48), (x + 0.22, y + 0.055 * face, 1.48), (x + 0.22, y + 0.06 * face, 1.48), (x - 0.22, y + 0.06 * face, 1.48)], "screen", kind="raw")


def fascia(x0, x1, string, slot="strip_cyan", u=4.2, pixel=0.1):
    """The band over a counter with its name, hung off the wall on brackets, lit from above."""
    box((x0, 0.0, u), (x1, 2.7, u + 0.16), "interior_dark", kind="hard")
    box((x0, 2.6, u - 0.5), (x1, 2.75, u + 0.6), "facade_dark", kind="hard")
    box((x0 + 0.1, 2.75, u - 0.42), (x1 - 0.1, 2.765, u - 0.36), "brass", kind="raw")
    text(string, ((x0 + x1) / 2, 2.75, u - 0.2), (1, 0, 0), (0, 0, 1), pixel, slot, depth=0.03, sink=0.02)
    count = max(2, int((x1 - x0) / 2.2))
    for i in range(count):
        x = lerp(x0, x1, (i + 0.5) / count)
        box((x - 0.5, 1.2, u - 0.03), (x + 0.5, 1.5, u), "light_white", kind="raw")


def shelf_wall(x0, x1, rng, goods="crates", levels=(0.5, 1.15, 1.8, 2.45, 3.1), depth=0.55, back="wood_dark"):
    """Shelving on the wall: a dark back, lit shelves, goods on them."""
    box((x0, 0.0, 0.0), (x1, 0.08, 3.8), back, kind="raw")
    for x in [lerp(x0, x1, i / max(1, int((x1 - x0) / 2.0))) for i in range(max(1, int((x1 - x0) / 2.0)) + 1)]:
        box((x - 0.04, 0.08, 0.0), (x + 0.04, depth, 3.8), "metal_dark", kind="raw")
    for u in levels:
        box((x0, 0.08, u - 0.04), (x1, depth, u), "interior_dark", kind="raw")
        box((x0 + 0.05, depth - 0.03, u - 0.06), (x1 - 0.05, depth, u - 0.04), "strip_cyan", kind="raw")
        x = x0 + 0.12
        while x < x1 - 0.3:
            if goods == "bottles":
                w = 0.09
                if rng.random() < 0.85:
                    hgt = rng.uniform(0.22, 0.36)
                    slot = rng.choice(("glass_tower_pale", "brass", "hull_accent", "fabric_teal", "facade_white", "plant_dark", "produce"))
                    cyl((x + 0.045, depth * 0.55, u), (x + 0.045, depth * 0.55, u + hgt), 0.04, slot, n=6, kind="raw")
                    cyl((x + 0.045, depth * 0.55, u + hgt), (x + 0.045, depth * 0.55, u + hgt + 0.08), 0.015, slot, n=4, kind="raw")
                x += w + rng.uniform(0.02, 0.07)
            elif goods == "parts":
                w = rng.uniform(0.3, 0.7)
                if x + w > x1 - 0.1:
                    break
                kind_ = rng.random()
                if kind_ < 0.4:
                    cyl((x + w / 2, depth * 0.5, u), (x + w / 2, depth * 0.5, u + rng.uniform(0.2, 0.45)), w * 0.38, rng.choice(("metal_bare", "metal_dark", "facade_grey")), n=10, kind="raw", radius1=w * rng.uniform(0.2, 0.38))
                elif kind_ < 0.8:
                    box((x, 0.14, u), (x + w, depth - 0.08, u + rng.uniform(0.15, 0.4)), rng.choice(("facade_grey", "facade_white", "hull_secondary", "hazard")), kind="raw")
                else:
                    revolve((x + w / 2, depth * 0.5, u + 0.2), (0, 1, 0), [(-0.05, 0.2), (0.05, 0.2), (0.05, 0.1), (-0.05, 0.1)], "metal_bare", n=10, kind="raw", loop=True)
                x += w + rng.uniform(0.08, 0.3)
            else:
                w = rng.uniform(0.3, 0.75)
                if x + w > x1 - 0.1:
                    break
                if rng.random() < 0.85:
                    hgt = rng.uniform(0.22, 0.5)
                    slot = rng.choice(("facade_white", "fabric_teal", "cargo_teal", "facade_grey", "canvas_light", "wood", "hull_accent", "brass"))
                    box((x, 0.14, u), (x + w, depth - 0.07, u + hgt), slot, kind="raw")
                    box((x + w * 0.2, depth - 0.07, u + hgt * 0.4), (x + w * 0.8, depth - 0.062, u + hgt * 0.7), "facade_white" if slot != "facade_white" else "facade_dark", kind="raw")
                x += w + rng.uniform(0.04, 0.2)


def stool(p, seat="fabric_teal", height=0.76, collide=False):
    f, r, u = p
    cyl((f, r, u), (f, r, u + 0.03), 0.22, "metal_bare", n=10, kind="raw")
    cyl((f, r, u + 0.03), (f, r, u + height - 0.08), 0.035, "metal_bare", n=6, kind="raw")
    cyl((f, r, u + 0.26), (f, r, u + 0.28), 0.16, "brass", n=10, kind="raw")
    cyl((f, r, u + height - 0.08), (f, r, u + height), 0.19, seat, n=10, kind="round")


def sofa(p, yaw_deg, length=2.2, slot="fabric_teal", collide=True):
    with yaw_frame(p, yaw_deg):
        h = length / 2
        box((-h, -0.42, 0.08), (h, 0.42, 0.3), "interior_dark", kind="hard")
        box((-h + 0.03, -0.4, 0.3), (h - 0.03, 0.36, 0.45), slot, kind="soft")
        box((-h, 0.2, 0.3), (h, 0.45, 0.85), slot, kind="soft")
        for x in (-h, h - 0.16):
            box((x, -0.42, 0.3), (x + 0.16, 0.42, 0.62), slot, kind="soft")
        for x in (-h + 0.1, h - 0.1):
            for y in (-0.34, 0.34):
                box((x - 0.03, y - 0.03, 0.0), (x + 0.03, y + 0.03, 0.08), "brass", kind="raw")
        if collide:
            cbox((-h, -0.42, 0.0), (h, 0.45, 0.85), tag="furniture")


def low_table(p, radius=0.5, collide=True):
    f, r, u = p
    cyl((f, r, u), (f, r, u + 0.03), radius * 0.6, "brass", n=12, kind="raw")
    cyl((f, r, u + 0.03), (f, r, u + 0.36), 0.05, "brass", n=6, kind="raw")
    cyl((f, r, u + 0.36), (f, r, u + 0.41), radius, "floor_polished", n=16, kind="round")
    if collide:
        cbox((f - radius * 0.7, r - radius * 0.7, u), (f + radius * 0.7, r + radius * 0.7, u + 0.41), tag="furniture")


def wall_lining(facing, r_wall, rng):
    """The inside of an end wall above the counters: upright timber slats with lines of light between."""
    with kit.on_wall(((F0 + F1) / 2, r_wall, TOP), (0, facing)):
        half = (F1 - F0) / 2 - 0.3
        box((-half, 0.0, 3.8), (half, 0.06, 7.3), "interior_dark", kind="raw")
        count = int(2 * half / 0.6)
        for i in range(count):
            x = -half + (i + 0.5) * 2 * half / count
            box((x - 0.09, 0.06, 4.9), (x + 0.09, 0.2, 7.3), "wood", kind="raw")
        for k in range(6):
            x = -half + (k + 0.5) * 2 * half / 6
            box((x - 0.04, 0.06, 4.9), (x + 0.04, 0.09, 7.3), "strip_cyan", kind="raw")
        box((-half, 0.0, 7.3), (half, 0.25, 7.42), "brass", kind="raw")


def market(rng):
    """West side, south end: the Exchange's market counter."""
    with section("concourse_market"):
        with kit.on_wall((-31.0, R0, TOP), (0, 1)):
            shelf_wall(-4.6, 4.6, rng, goods="crates")
            counter(-4.5, 4.5, y0=3.6)
            box((-4.55, 0.55, 0.0), (-4.4, 3.6, 1.06), "interior_dark", kind="hard")
            cbox((-4.6, 0.0, 0.0), (-4.4, 3.6, 1.06), tag="counter")
            fascia(-4.7, 4.7, "EXCHANGE MARKET", u=4.25, pixel=0.085)
            for x in (-3.0, 0.2, 3.2):
                terminal(x, 3.75)
            # Display cases on the counter and a pallet of sample goods in front of it.
            for x0, x1 in ((-2.3, -0.7), (1.0, 2.5)):
                box((x0, 3.9, 1.06), (x1, 4.35, 1.1), "brass", kind="raw")
                box((x0 + 0.03, 3.92, 1.1), (x1 - 0.03, 4.33, 1.42), "glass", kind="raw")
                for k in range(4):
                    x = lerp(x0 + 0.2, x1 - 0.2, k / 3)
                    box((x - 0.1, 4.02, 1.1), (x + 0.1, 4.22, 1.18 + 0.05 * (k % 3)), rng.choice(("brass", "fabric_teal", "produce", "metal_bare", "bloom")), kind="raw")
            for i, (x, y) in enumerate(((2.9, 5.15), (3.95, 5.15), (3.4, 6.2))):
                hgt = 0.7 + 0.25 * (i % 2)
                box((x - 0.45, y - 0.45, 0.0), (x + 0.45, y + 0.45, hgt), ("fabric_teal", "facade_white", "cargo_teal")[i], kind="hard")
                box((x - 0.46, y - 0.46, hgt * 0.55), (x + 0.46, y + 0.46, hgt * 0.55 + 0.06), "brass", kind="raw")
            cbox((2.4, 4.65, 0.0), (4.45, 6.7, 0.95), tag="furniture")
            spot("trader", (0.4, 2.5, 0.0), (0, 1), note="behind the Exchange market counter, goods shelves at their back")
            spot("traveller", (-1.6, 5.4, 0.0), (0, -1), note="a customer at the market counter")
            note_light("market_counter", (0.0, 2.8, 3.6), colour=(1.0, 0.92, 0.8), lumens=22000, radius=10.0)
        with kit.on_wall((-31.0, R0, TOP), (0, 1)):
            screen_board((0.0, 0.62, 3.25), (0, 1, 0), 5.6, 0.5, rng, rows=2)


def lounge(rng):
    """West side, north end: the lounge bar, its stools, and sofas out on the floor."""
    with section("concourse_bar"):
        with kit.on_wall((-19.3, R0, TOP), (0, 1)):
            shelf_wall(-4.2, 4.2, rng, goods="bottles", levels=(1.15, 1.6, 2.05, 2.5, 2.95), depth=0.4, back="glass_tower_pale")
            box((-4.2, 0.0, 0.0), (4.2, 0.62, 0.95), "wood_dark", kind="hard")
            box((-4.25, 0.0, 0.95), (4.25, 0.66, 1.0), "brass", kind="hard")
            counter(-4.2, 4.2, y0=2.2, depth=0.8, height=1.12, top="wood_dark", body="wood", accent="brass")
            box((-4.3, 0.62, 0.0), (-4.1, 2.2, 1.12), "wood", kind="hard")
            cbox((-4.3, 0.0, 0.0), (-4.1, 2.2, 1.12), tag="counter")
            fascia(-4.4, 4.4, "THE LOUNGE", slot="sign_glow", u=4.25, pixel=0.1)
            for x in (-2.9, 0.4):
                for k in range(3):                               # taps
                    box((x + k * 0.16 - 0.02, 2.5, 1.12), (x + k * 0.16 + 0.02, 2.54, 1.4), "brass", kind="raw")
                    box((x + k * 0.16 - 0.02, 2.5, 1.36), (x + k * 0.16 + 0.02, 2.66, 1.4), "brass", kind="raw")
            for x in (2.0, 2.3, -1.2):
                cyl((x, 2.7, 1.12), (x, 2.7, 1.26), 0.035, "glass_tower_pale", n=6, kind="raw")
            for k in range(6):
                stool((-3.5 + k * 1.4, 3.75, 0.0))
            box((-4.2, 3.0, 0.18), (4.2, 3.06, 0.22), "brass", kind="raw")
            for x in (-4.0, 0.0, 4.0):
                box((x - 0.02, 2.94, 0.0), (x + 0.02, 3.06, 0.22), "brass", kind="raw")
            spot("bartender", (0.3, 1.4, 0.0), (0, 1), note="behind the lounge bar, bottles at their back, facing the room")
            spot("traveller", (-2.1, 3.75, 0.0), (0, -1), pose="sit", note="on a bar stool (seat top 0.76 above the floor), facing the bar")
            spot("traveller", (2.1, 3.75, 0.0), (0, -1), pose="sit", note="on a bar stool (seat top 0.76 above the floor), facing the bar")
            note_light("bar_back", (0.0, 1.4, 3.4), colour=(1.0, 0.8, 0.55), lumens=22000, radius=10.0)
        # Sofas and low tables between the bar and the nave.
        for f in (-21.6, -16.6):
            band(f - 1.9, f + 1.9, -11.0, -5.6, "fabric_teal" if f < -20 else "seat_fabric", thick=0.012)
            sofa((f, -9.9, TOP), 180.0, length=2.6, slot="seat_fabric")
            sofa((f, -6.5, TOP), 0.0, length=2.6, slot="fabric_teal")
            low_table((f, -8.2, TOP), radius=0.55)
        note_spot("traveller", (-21.6, -6.72, TOP), (0, -1), pose="sit", note="on a lounge sofa (seat top 0.45 above the floor), facing the low table")
        note_spot("traveller", (-16.2, -9.68, TOP), (0, 1), pose="sit", note="on a lounge sofa (seat top 0.45 above the floor), facing the low table")
        planter(-14.6, -13.8, -12.0, -5.4, rng, planting="hedge", height=0.6, slot="facade_white")


def port_office(rng):
    """East side, south end: the Port Authority's desk under the pad board."""
    with section("concourse_port_office"):
        with kit.on_wall((-31.0, R1, TOP), (0, -1)):
            box((-4.6, 0.0, 0.0), (4.6, 0.08, 3.8), "interior_dark", kind="raw")
            counter(-3.9, 4.5, y0=3.4, top="floor_polished", body="facade_white", accent="strip_cyan")
            box((4.4, 0.4, 0.0), (4.55, 3.4, 1.06), "facade_white", kind="hard")
            cbox((4.4, 0.0, 0.0), (4.6, 3.4, 1.06), tag="counter")
            fascia(-4.7, 4.7, "PORT AUTHORITY", u=4.25, pixel=0.085)
            for x in (-2.6, 0.6, 3.4):
                terminal(x, 3.55)
            # The pad board: three pad plans and rows of movements.
            box((-4.2, 0.08, 1.3), (4.2, 0.16, 3.6), "facade_dark", kind="hard")
            for i, label in enumerate(("01", "02", "03")):
                x = -3.0 + i * 1.7
                box((x - 0.62, 0.16, 2.1), (x + 0.62, 0.175, 3.4), "decal_dark", kind="raw")
                revolve((x, 0.175, 2.85), (0, 1, 0), [(0.0, 0.42), (0.008, 0.42), (0.008, 0.36), (0.0, 0.36)], "screen", n=16, kind="raw", loop=True)
                box((x - 0.5, 0.175, 2.83), (x + 0.5, 0.183, 2.87), "screen", kind="raw")
                text(label, (x, 0.176, 2.2), (-1, 0, 0), (0, 0, 1), 0.02, "light_green" if i != 1 else "sign_glow", depth=0.008, sink=0.002)
            for row in range(7):
                u = 3.3 - row * 0.2
                x = 1.4
                while x < 4.0:
                    w = rng.uniform(0.15, 0.6)
                    box((x, 0.16, u - 0.03), (min(x + w, 4.05), 0.172, u + 0.03), "screen" if rng.random() < 0.8 else "sign_glow", kind="raw")
                    x += w + rng.uniform(0.08, 0.2)
            for row in range(5):
                box((-4.0, 0.16, 1.5 + row * 0.1), (-4.0 + rng.uniform(1.5, 5.0), 0.172, 1.54 + row * 0.1), "screen", kind="raw")
            # A model of the port on a plinth beside the desk.
            box((2.0, 6.2, 0.0), (4.0, 8.2, 0.85), "facade_white", kind="hard")
            box((1.95, 6.15, 0.85), (4.05, 8.25, 0.9), "brass", kind="hard")
            for mx, my, s in ((3.0, 7.4, 0.5), (2.4, 6.65, 0.28), (3.6, 6.65, 0.28)):
                box((mx - s, my - s * 0.9, 0.9), (mx + s, my + s * 0.9, 0.93), "floor_polished", kind="raw")
                revolve((mx, my, 0.93), Z, [(0.0, s * 0.6), (0.004, s * 0.6), (0.004, s * 0.5), (0.0, s * 0.5)], "strip_cyan", n=14, kind="raw", loop=True)
            box((2.6, 7.85, 0.9), (3.4, 8.1, 1.25), "glass_tower_pale", kind="raw")
            cbox((1.95, 6.15, 0.0), (4.05, 8.25, 0.9), tag="furniture")
            spot("dock_master", (-0.4, 2.3, 0.0), (0, 1), note="behind the Port Authority desk under the pad board, facing the hall")
            spot("traveller", (-1.5, 5.3, 0.0), (0, -1), note="a pilot waiting at the Port Authority desk")
            note_light("port_desk", (0.0, 2.6, 3.6), colour=(0.9, 0.95, 1.0), lumens=22000, radius=10.0)


def shipyard(rng):
    """East side, north end: the Shipyard's desk, parts on the wall, a ship model on a stand."""
    with section("concourse_shipyard"):
        with kit.on_wall((-19.3, R1, TOP), (0, -1)):
            shelf_wall(-4.2, 4.2, rng, goods="parts", levels=(0.6, 1.4, 2.2, 3.0), depth=0.6, back="interior_dark")
            counter(-4.2, 4.2, y0=3.4, top="metal_bare", body="facade_dark", accent="hazard")
            box((-4.35, 0.6, 0.0), (-4.2, 3.4, 1.06), "facade_dark", kind="hard")
            cbox((-4.4, 0.0, 0.0), (-4.2, 3.4, 1.06), tag="counter")
            fascia(-4.4, 4.4, "SHIPYARD", u=4.25, pixel=0.11)
            for x in (-2.4, 1.2):
                terminal(x, 3.55)
            # A drive nozzle on a trolley behind the desk and a model of the courier on a stand in front.
            revolve((2.8, 1.35, 0.75), (0, 1, 0), [(-0.6, 0.32), (-0.3, 0.42), (0.3, 0.36), (0.75, 0.6), (0.75, 0.5), (0.3, 0.28), (-0.6, 0.24)], "metal_bare", n=14, kind="round", loop=True)
            box((2.3, 0.75, 0.2), (3.3, 1.95, 0.32), "hazard", kind="hard")
            cbox((2.3, 0.6, 0.0), (3.3, 2.0, 1.3), tag="furniture")
            for x in (2.4, 3.2):
                for y in (0.85, 1.85):
                    cyl((x, y, 0.0), (x, y, 0.2), 0.07, "rubber", n=6, kind="raw")
            cyl((3.0, 6.2, 0.0), (3.0, 6.2, 0.06), 0.7, "brass", n=16, kind="round")
            cyl((3.0, 6.2, 0.06), (3.0, 6.2, 1.0), 0.09, "facade_white", n=8, kind="round")
            revolve((3.0, 6.2, 1.0), Z, [(0.0, 0.09), (0.12, 0.75), (0.16, 0.75)], "facade_white", n=16, kind="round")
            revolve((3.0, 6.2, 1.17), Z, [(0.0, 0.7), (0.012, 0.7), (0.012, 0.62), (0.0, 0.62)], "strip_cyan", n=16, kind="raw", loop=True)
            with placed((3.0, 6.2, 1.55), forward=(0.8, 0.5, 0.15)):
                hexa([(-0.75, -0.12, -0.08), (-0.75, 0.12, -0.08), (-0.75, 0.12, 0.1), (-0.75, -0.12, 0.1), (0.85, -0.03, -0.03), (0.85, 0.03, -0.03), (0.85, 0.03, 0.03), (0.85, -0.03, 0.03)], "facade_white", kind="hard")
                hexa([(-0.6, -0.55, -0.02), (-0.6, 0.55, -0.02), (-0.6, 0.55, 0.02), (-0.6, -0.55, 0.02), (0.05, -0.12, -0.02), (0.05, 0.12, -0.02), (0.05, 0.12, 0.02), (0.05, -0.12, 0.02)], "facade_grey", kind="hard")
                for side in (-0.42, 0.42):
                    cyl((-0.75, side, 0.0), (-0.3, side, 0.0), 0.08, "metal_bare", n=8, kind="raw")
                box((0.1, -0.06, 0.08), (0.5, 0.06, 0.13), "glass_tower", kind="raw")
            cyl((3.0, 6.2, 1.17), (3.0, 6.2, 1.5), 0.02, "metal_bare", n=4, kind="raw")
            cbox((2.4, 5.6, 0.0), (3.6, 6.8, 1.7), tag="furniture")
            spot("mechanic", (-0.5, 2.6, 0.0), (0, 1), note="behind the Shipyard desk, parts racks at their back")
            note_light("shipyard_desk", (0.0, 2.6, 3.6), colour=(1.0, 0.95, 0.85), lumens=22000, radius=10.0)
        # Between the two desks: a staff door (shut) and a planter.
        with kit.on_wall((-25.2, R1, TOP), (0, -1)):
            box((-0.7, 0.0, 0.0), (0.7, 0.07, 2.3), "facade_grey", kind="hard")
            ring_frame([(-0.8, 0.0, 0.0), (-0.8, 0.0, 2.4), (0.8, 0.0, 2.4), (0.8, 0.0, 0.0)], [(-0.7, 0.0, 0.0), (-0.7, 0.0, 2.3), (0.7, 0.0, 2.3), (0.7, 0.0, 0.0)], (0, 0.1, 0), "brass", kind="trim", closed=False)
            box((0.45, 0.07, 1.0), (0.5, 0.12, 1.15), "metal_bare", kind="raw")
            text("STAFF", (0.0, 0.03, 2.5), (1, 0, 0), (0, 0, 1), 0.03, "strip_cyan", depth=0.012, sink=0.02)


def centre(rng):
    """The middle of the hall: the ringed planter under the Meridian rings, the benches facing the pads, the boards."""
    with section("concourse_centre"):
        c = Vector((-25.5, 0.0, TOP))
        revolve(c, Z, [(0.0, 2.75), (0.5, 2.75), (0.5, 2.45), (0.42, 2.45), (0.42, 0.0)], ["facade_white", "wood", "facade_white", "soil", "soil"], n=24, kind="round")
        revolve(c + Z * 0.04, Z, [(0.0, 2.77), (0.05, 2.77)], "strip_cyan", n=24, kind="raw")
        revolve(c, Z, [(0.42, 2.4), (0.6, 2.2), (0.66, 0.0)], "plant_green", n=16, kind="smooth")
        for k in range(7):                                   # ferns and low palms in the middle
            a = 2 * math.pi * k / 7
            for j in range(3):
                d = Vector((math.cos(a + j * 0.25), math.sin(a + j * 0.25), 0.0))
                hexa([c + d * 0.25 + Z * 0.6 - Z.cross(d) * 0.12, c + d * 0.25 + Z * 0.6 + Z.cross(d) * 0.12, c + d * 0.25 + Z * 0.64 + Z.cross(d) * 0.12, c + d * 0.25 + Z * 0.64 - Z.cross(d) * 0.12,
                      c + d * (1.0 + 0.35 * j) + Z * (1.9 - 0.45 * j) - Z.cross(d) * 0.03, c + d * (1.0 + 0.35 * j) + Z * (1.9 - 0.45 * j) + Z.cross(d) * 0.03,
                      c + d * (1.0 + 0.35 * j) + Z * (1.93 - 0.45 * j) + Z.cross(d) * 0.03, c + d * (1.0 + 0.35 * j) + Z * (1.93 - 0.45 * j) - Z.cross(d) * 0.03], "plant_green" if (k + j) % 2 else "plant_dark", kind="raw")
        for k in range(5):
            a = 2 * math.pi * (k + 0.3) / 5
            ball((c[0] + 1.5 * math.cos(a), c[1] + 1.5 * math.sin(a), TOP + 0.85), 0.5, "bloom" if k % 2 else "plant_dark", n=8, kind="smooth", squash=0.7)
        for points in ([(c[0] - 1.9, c[1] - 1.9), (c[0] + 1.9, c[1] - 1.9), (c[0] + 1.9, c[1] + 1.9), (c[0] - 1.9, c[1] + 1.9)],):
            cbox((points[0][0], points[0][1], 0.0), (points[2][0], points[2][1], 0.55), tag="planter")
        paint_ring((c[0], c[1]), 3.6, 0.08, slot="brass", n=40, top=TOP, thick=0.005)
        paint_ring((c[0], c[1]), 4.6, 0.3, slot="floor_inlay", n=40, top=TOP, thick=0.005)
        # The Meridian rings, hung over the planter: two brass rings crossed, a ring of light, a small globe.
        hub = Vector((c[0], c[1], 6.3))
        for axis, radius in (((0.25, 0.0, 1.0), 2.5), ((1.0, 0.3, 0.2), 2.2), ((0.0, 1.0, 0.25), 1.9)):
            a = Vector(axis).normalized()
            revolve(hub - a * 0.06, a, [(0.0, radius), (0.12, radius), (0.12, radius - 0.14), (0.0, radius - 0.14)], "brass" if radius != 2.2 else "strip_cyan", n=32, kind="raw", loop=True)
        ball(hub, 0.55, "glass_tower_pale", n=12, kind="smooth")
        cyl(hub + Z * 0.5, (hub[0], hub[1], H - 0.6), 0.025, "metal_bare", n=4, kind="raw")
        for dx, dy in ((2.3, 0.0), (-2.3, 0.0)):
            cyl(hub + Vector((dx, dy, 1.0)), (hub[0] + dx * 0.4, hub[1], H - 0.6), 0.012, "metal_bare", n=3, kind="raw")
        note_light("concourse_rings", (hub[0], hub[1], 4.4), colour=(0.6, 0.95, 1.0), lumens=16000, radius=12.0)
        # Benches facing the pads through the south glass, back to back with benches facing the hall.
        for r in (-3.0, 0.0, 3.0):
            bench((F0 + 2.4, r, TOP), -90.0, length=2.6, back=True, slot="facade_white")
            bench((F0 + 3.2, r, TOP), 90.0, length=2.6, back=True, slot="facade_white")
        for r in (-4.9, 4.9):
            planter(F0 + 2.0, F0 + 3.6, r - 0.35, r + 0.35, rng, planting="bushes", height=0.55, slot="facade_white")
        note_spot("traveller", (F0 + 2.4, -3.0, TOP), (-1, 0), pose="sit", note="on a bench facing the pads through the south glass (seat top 0.46 above the floor)")
        note_spot("traveller", (F0 + 3.2, 3.0, TOP), (1, 0), pose="sit", note="on a bench facing the hall (seat top 0.46 above the floor)")
        # The movements board, hung over the nave facing both ways.
        for face in (-1, 1):
            screen_board((-31.6 + face * 0.13, 0.0, 5.0), (face, 0, 0), 7.0, 1.9, rng, rows=7, depth=0.13)
        for r in (-3.2, 3.2):
            cyl((-31.6, r, 6.9), (-31.6, r, H - 0.6), 0.03, "metal_bare", n=4, kind="raw")
        # By the north portal: information kiosks, the watch, bins.
        kiosk((F1 - 2.2, -5.2, TOP), 0.0)
        kiosk((F1 - 2.2, 5.2, TOP), 180.0)
        bin_((F1 - 1.0, -4.2, TOP))
        bin_((F0 + 1.0, -10.6, TOP))
        bin_((F0 + 1.0, 10.6, TOP))
        note_spot("guard", (F1 - 1.4, 4.0, TOP), (-1, -0.3), note="port watch just inside the plaza portal")
        note_spot("traveller", (-29.9, -9.25, TOP), (0.3, 1), pose="lean", note="leaning on a column, watching the movements board")
        note_spot("traveller", (-29.0, 1.8, TOP), (-1, -0.2), note="reading the movements board")
        note_spot("worker", (-27.2, 10.5, TOP), (0.4, 1), note="a porter with a handcart by the Port Authority desk")
        # A porter's cart.
        with yaw_frame((-27.0, 11.6, TOP), 70.0):
            box((-0.5, -0.32, 0.16), (0.5, 0.32, 0.22), "metal_bare", kind="hard")
            box((-0.4, -0.26, 0.22), (0.1, 0.26, 0.62), "facade_white", kind="hard")
            box((0.12, -0.2, 0.22), (0.45, 0.2, 0.45), "fabric_teal", kind="hard")
            pipe([(-0.5, -0.28, 0.2), (-0.62, -0.28, 0.95), (-0.62, 0.28, 0.95), (-0.5, 0.28, 0.2)], 0.015, "metal_bare", n=4, kind="raw")
            for x in (-0.38, 0.38):
                for y in (-0.3, 0.3):
                    cyl((x, y - 0.02, 0.08), (x, y + 0.02, 0.08), 0.08, "rubber", n=6, kind="raw")
            cbox((-0.6, -0.32, 0.0), (0.5, 0.32, 0.9), tag="furniture")


def extras(rng):
    """Pendant rings of light over the aisles, luggage by the benches, vending machines, the big wall maps."""
    with section("concourse_extras"):
        for f, r in ((-32.0, -13.0), (-19.3, -12.2), (-32.0, 13.0), (-19.3, 13.0), (-32.5, 0.0), (-17.5, 0.0)):
            c = Vector((f, r, 7.6))
            revolve(c, Z, [(0.0, 1.7), (0.18, 1.7), (0.18, 1.5), (0.0, 1.5)], "facade_white", n=28, kind="raw", loop=True)
            revolve(c - Z * 0.03, Z, [(0.0, 1.68), (0.03, 1.68), (0.03, 1.52), (0.0, 1.52)], "light_white", n=28, kind="raw", loop=True)
            for k in range(3):
                a = 2.094 * k
                cyl(c + Vector((1.6 * math.cos(a), 1.6 * math.sin(a), 0.18)), (f + 0.5 * math.cos(a), r + 0.5 * math.sin(a), H - 0.7), 0.012, "metal_bare", n=3, kind="raw")
        for (f, r, yaw) in ((F0 + 4.5, -3.4, 20.0), (F0 + 4.6, 1.5, -15.0), (F0 + 4.5, -1.2, 80.0), (-28.6, -2.6, 30.0), (-17.3, 10.4, 10.0), (-28.4, 12.6, 0.0)):
            with yaw_frame((f, r, TOP), yaw):                  # luggage: a case or two, one on its side
                box((-0.14, -0.24, 0.03), (0.14, 0.24, 0.66), rng.choice(("fabric_teal", "facade_grey", "hull_secondary", "brass")), kind="hard")
                box((-0.03, -0.12, 0.66), (0.03, 0.12, 0.92), "metal_bare", kind="raw")
                box((0.3, -0.3, 0.0), (0.75, 0.3, 0.26), rng.choice(("facade_white", "seat_fabric", "cargo_teal")), kind="hard")
        for facing, r_wall in ((1, R0), (-1, R1)):
            with kit.on_wall((-36.75, r_wall, TOP), (0, facing)):
                for k, x in enumerate((-0.48, 0.48)):          # vending machines by the door
                    box((x - 0.42, 0.0, 0.0), (x + 0.42, 0.7, 2.0), "facade_dark", kind="hard")
                    box((x - 0.34, 0.7, 0.75), (x + 0.2, 0.71, 1.85), "window_cool" if (k + facing) % 2 else "window_lit", kind="raw")
                    box((x + 0.24, 0.7, 1.1), (x + 0.36, 0.712, 1.5), "screen", kind="raw")
                    box((x - 0.3, 0.7, 0.25), (x + 0.3, 0.715, 0.5), "decal_dark", kind="raw")
                    for row in range(4):
                        for col in range(4):
                            box((x - 0.3 + col * 0.125, 0.71, 0.85 + row * 0.25), (x - 0.22 + col * 0.125, 0.716, 1.0 + row * 0.25), rng.choice(("brass", "produce", "fabric_teal", "bloom", "facade_white")), kind="raw")
                cbox((-0.9, 0.0, 0.0), (0.9, 0.7, 2.0), tag="furniture")
            with kit.on_wall((-25.2, r_wall, TOP), (0, facing)):   # a map of the system (west) and of the port (east) over the gap between the counters
                box((-2.1, 0.2, 4.95), (2.1, 0.3, 7.25), "facade_dark", kind="hard")
                box((-2.0, 0.3, 5.05), (2.0, 0.31, 7.15), "decal_dark", kind="raw")
                if facing > 0:
                    for radius in (0.3, 0.55, 0.8, 1.0):
                        revolve((-0.6, 0.31, 6.1), (0, 1, 0), [(0.0, radius), (0.006, radius), (0.006, radius - 0.02), (0.0, radius - 0.02)], "screen", n=24, kind="raw", loop=True)
                    for a, radius, slot in ((0.5, 0.3, "sign_glow"), (2.2, 0.55, "light_green"), (4.0, 0.8, "screen"), (5.3, 1.0, "screen")):
                        box((-0.6 + radius * math.cos(a) - 0.05, 0.31, 6.1 + radius * math.sin(a) - 0.05), (-0.6 + radius * math.cos(a) + 0.05, 0.325, 6.1 + radius * math.sin(a) + 0.05), slot, kind="raw")
                    box((-0.66, 0.31, 6.04), (-0.54, 0.325, 6.16), "sign_glow", kind="raw")
                else:
                    for x, w in ((-1.2, 0.5), (-0.1, 0.9), (1.2, 0.5)):
                        box((x - w, 0.31, 5.4), (x + w, 0.318, 5.4 + 2 * w), "screen", kind="raw")
                        box((x - w + 0.04, 0.318, 5.44), (x + w - 0.04, 0.322, 5.36 + 2 * w), "decal_dark", kind="raw")
                        revolve((x, 0.322, 5.4 + w), (0, 1, 0), [(0.0, w * 0.6), (0.004, w * 0.6), (0.004, w * 0.5), (0.0, w * 0.5)], "sign_glow", n=16, kind="raw", loop=True)
                for row in range(5):
                    xx = 0.7 if facing > 0 else -1.9
                    w = rng.uniform(0.5, 1.2)
                    if facing > 0:
                        box((xx, 0.31, 6.9 - row * 0.16), (xx + w, 0.318, 6.96 - row * 0.16), "screen", kind="raw")
        # Benches along the north glass, east of the portal.
        for r in (8.0, 11.2):
            bench((F1 - 1.5, r, TOP), 90.0, length=2.6, back=False, slot="facade_white")


def build_concourse(rng_of):
    shell(rng_of(21))
    with section("concourse_lining"):
        wall_lining(1, R0, rng_of(22))
        wall_lining(-1, R1, rng_of(22))
    market(rng_of(23))
    lounge(rng_of(24))
    port_office(rng_of(25))
    shipyard(rng_of(26))
    centre(rng_of(27))
    extras(rng_of(28))
