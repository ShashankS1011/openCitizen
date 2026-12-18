"""The Combine's lobby: the one part of the split tower a person can walk into. A glass pavilion
stands in front of the podium under the floating roof (f 64..72) and an atrium is cut out of the
podium behind it (f 72..92: meridian_towers.build_hq leaves the hole), making one room 28 m square
and 10.9 m high, its floor at the paving level.

* The doorway is in the middle of the glass front, 7 m wide and 3.8 m high, with no leaf in it (the
  glass leaves are slid open behind the panes either side).
* A mezzanine one storey up (deck top 4.0 m) runs across the back of the atrium and along its west
  wall; one straight stair, 3.6 m wide, climbs to it up the east wall. The stair collides as a ramp
  laid over its nosings, as every stair here does.
* On the floor: lounges either side of the door in the pavilion, the hanging shards over a ringed
  planter in the middle, the reception desk under the gallery's edge, the Combine's exchange counter
  along the west wall under the side gallery, the lifts and the directory on the back wall.
* On the mezzanine: sofas looking out over the atrium to the plaza, a bench at the end of the side
  gallery over the pavilion, the lifts again, the Combine's mark on the lit wall.

It is built last (make_meridian.build), so the people it adds come after everybody else in the
report: the game's saved people are keyed to the order of the spots.

Fit-out against a wall is built in the wall's own frame (kit.on_wall): x along the wall, y out of
it into the room, z up."""

import math

from mathutils import Vector

import meridian_kit as kit
import meridian_plan as plan
from meridian_concourse import counter, low_table, sofa, spot, terminal
from meridian_kit import (TOP, ball, balustrade, band, bar, box, cbox, cyl, hexa, lerp, note_light, note_spot, paint_ring, prism, revolve,
                          ring_frame, section, stairs, text)
from meridian_parts import Z, bench, bin_, planter, screen_board, tree, yaw_frame
from meridian_towers import ring_mark

LOB = plan.LOBBY
F0, F1 = LOB["f"]                 # the glass front, the back wall
R0, R1 = LOB["r"]
H = LOB["h"]                      # the ceiling
PF = LOB["podium_face"]           # where the pavilion ends and the atrium begins
D0, D1 = LOB["door"]
DOOR_H = LOB["door_h"]
HEAD = DOOR_H + 0.15              # the transom line of the glass front
MZ = LOB["mezzanine_u"]           # the mezzanine's deck top
MF = LOB["mezzanine_f"]           # the south edge of the gallery across the back
GR = LOB["gallery_r"]             # the east edge of the gallery along the west wall
SR0, SR1 = LOB["stair_r"]
TREAD = LOB["stair_tread"]
STAIR_RUN = (LOB["stair_risers"] - 1) * TREAD
STAIR_FOOT = MF - STAIR_RUN       # f of the foot of the stair
DECK = 0.35                       # how thick the mezzanine is
UNDER = MZ - DECK - TOP           # the clear height under it, from the floor
COLUMNS = [(PF, -7.0), (PF, 7.0), (MF + 0.5, -7.0), (MF + 0.5, 7.0)]
CENTRE = (76.0, 0.0)              # the hanging shards and the planter under them
FOOTPRINTS = []


# ----------------------------------------------------------------------------------------------
# The shell: floor, glass front with the doorway, glass sides, ceiling, wall linings.
# ----------------------------------------------------------------------------------------------

def shell(rng):
    with section("lobby_shell"):
        # (The floor itself, "combine_lobby_floor", is laid with the tower's apron in meridian_towers.build_hq: the groves
        # are planted clear of every slab laid before them, and must find this ground taken as they always have.)
        FOOTPRINTS.append({"name": "combine_lobby", "polygon": [[F0, R0], [F1, R0], [F1, R1], [F0, R1]]})
        for r in (D0 - 0.3, D1 + 0.3):                         # brass lines from the door to the planter's ring
            band(F0 - 0.1, CENTRE[0] - 3.6, r - 0.03, r + 0.03, "brass", thick=0.005)
        band(PF - 0.04, PF + 0.04, R0 + 0.6, R1 - 0.6, "brass", thick=0.005)

        # The front: fins every 4 m, glass between them, the doorway in the middle with a beam over it to carry two fins.
        fins = [lerp(R0, R1, i / 7) for i in range(8)]
        for r in fins:
            over_door = D0 < r < D1
            box((F0 - 0.5, r - 0.14, HEAD + 0.25 if over_door else 0.0), (F0 + 0.3, r + 0.14, H + 0.7), "facade_white", kind="trim")
            if not over_door:
                cbox((F0 - 0.5, r - 0.14, 0.0), (F0 + 0.3, r + 0.14, H + 0.7), tag="wall")
        box((F0 - 0.5, D0 - 0.5, HEAD), (F0 + 0.3, D1 + 0.5, HEAD + 0.25), "facade_white", kind="hard")
        ring_frame([(F0 - 0.16, D0 - 0.14, TOP), (F0 - 0.16, D0 - 0.14, DOOR_H + 0.14), (F0 - 0.16, D1 + 0.14, DOOR_H + 0.14), (F0 - 0.16, D1 + 0.14, TOP)],
                   [(F0 - 0.16, D0, TOP), (F0 - 0.16, D0, DOOR_H), (F0 - 0.16, D1, DOOR_H), (F0 - 0.16, D1, TOP)], (0.32, 0, 0), "brass", kind="trim", closed=False)
        box((F0 - 0.25, D0, TOP - 0.01), (F0 + 0.25, D1, TOP + 0.006), "metal_bare", kind="raw")
        box((F0 - 0.56, D0 + 0.4, HEAD + 0.04), (F0 - 0.5, D1 - 0.4, HEAD + 0.21), "facade_dark", kind="raw")
        for k in range(5):
            r = lerp(D0, D1, (k + 0.5) / 5)
            box((F0 - 0.575, r - 0.3, HEAD + 0.09), (F0 - 0.56, r + 0.3, HEAD + 0.16), "light_green", kind="raw")
        for i in range(7):
            ra, rb = fins[i] + 0.14, fins[i + 1] - 0.14
            pa, pb = max(ra, D1 + 0.14) if ra < D1 < rb else ra, min(rb, D0 - 0.14) if ra < D0 < rb else rb
            if not (D0 <= ra and rb <= D1):                    # the low panes, a dark sill, a brass transom
                box((F0 - 0.02, pa, TOP), (F0 + 0.02, pb, HEAD), "glass", kind="raw")
                box((F0 - 0.06, pa, TOP), (F0 + 0.06, pb, TOP + 0.18), "facade_dark", kind="trim")
                box((F0 - 0.04, max(ra, D1 + 0.5) if ra < D1 < rb else ra, HEAD), (F0 + 0.25, min(rb, D0 - 0.5) if ra < D0 < rb else rb, HEAD + 0.25), "brass", kind="trim")
        box((F0 + 0.05, R0 + 0.05, HEAD + 0.25), (F0 + 0.2, R1 - 0.05, H + 0.1), "glass", kind="raw")
        for u in (6.3, 8.6):
            box((F0 + 0.0, R0 + 0.14, u - 0.04), (F0 + 0.24, R1 - 0.14, u + 0.04), "facade_white", kind="raw")
        for way, edge in ((-1, D0), (1, D1)):                  # the door's glass leaves, slid open behind the panes
            a, b = (edge - 3.45, edge - 0.05) if way < 0 else (edge + 0.05, edge + 3.45)
            box((F0 + 0.34, a, TOP + 0.03), (F0 + 0.38, b, DOOR_H - 0.05), "glass", kind="raw")
            for r in (a, b):
                box((F0 + 0.32, r - 0.03, TOP + 0.02), (F0 + 0.4, r + 0.03, DOOR_H - 0.04), "brass", kind="raw")
            box((F0 + 0.3, a - 0.1, DOOR_H - 0.04), (F0 + 0.42, b + 0.1, DOOR_H + 0.06), "brass", kind="raw")
            cbox((F0 + 0.2, a, 0.0), (F0 + 0.42, b, DOOR_H), tag="wall")
        cbox((F0 - 0.06, R0 - 0.2, 0.0), (F0 + 0.2, D0, H + 0.7), tag="wall")
        cbox((F0 - 0.06, D1, 0.0), (F0 + 0.2, R1 + 0.2, H + 0.7), tag="wall")
        cbox((F0 - 0.06, D0, DOOR_H), (F0 + 0.2, D1, H + 0.7), tag="wall")

        # The pavilion's glass sides and its ceiling.
        for way in (-1, 1):
            r = way * R1
            lo, hi = sorted((r - way * 0.2, r - way * 0.05))
            box((F0 + 0.3, lo + 0.055, TOP), (PF - 0.65, hi - 0.055, HEAD), "glass", kind="raw")
            box((F0 + 0.3, lo, TOP), (PF - 0.65, hi, TOP + 0.18), "facade_dark", kind="trim")
            box((F0 + 0.3, lo - 0.05, HEAD), (PF - 0.65, hi + 0.05, HEAD + 0.25), "brass", kind="trim")
            box((F0 + 0.2, lo, HEAD + 0.25), (PF - 0.65, hi, H + 0.1), "glass", kind="raw")
            box((67.9, lo - 0.08, TOP), (68.1, hi + 0.08, H + 0.1), "facade_white", kind="trim")
            for u in (6.3, 8.6):
                box((F0 + 0.3, lo - 0.04, u - 0.04), (PF - 0.65, hi + 0.04, u + 0.04), "facade_white", kind="raw")
            cbox((F0 - 0.2, min(r, r - way * 0.2), 0.0), (PF, max(r, r - way * 0.2), H + 0.7), tag="wall")
        box((F0 - 0.2, R0 - 0.2, H), (PF, R1 + 0.2, H + 0.3), "interior_panel", kind="raw")
        cbox((F0 - 0.2, R0 - 0.2, H), (PF, R1 + 0.2, H + 1.4), tag="roof")

        # The ceiling: white beams on the fins' lines and across them, a deep one where the podium begins, luminous coffers.
        for r in fins[1:-1]:
            box((F0 + 0.3, r - 0.14, H - 0.4), (F1 - 0.1, r + 0.14, H), "facade_white", kind="raw")
        rows = [F0 + 4.0 * k for k in range(8)]
        for f in rows[1:-1]:
            deep = abs(f - PF) < 0.1
            box((f - (0.4 if deep else 0.12), R0 + 0.05, H - (0.7 if deep else 0.3)), (f + (0.4 if deep else 0.12), R1 - 0.05, H), "facade_white", kind="raw")
        for i in range(7):
            for j in range(7):
                if (i + j) % 2 == 0:
                    # (window_cool, as the concourse's skylights are: light_white is a lamp's face, far too bright for panels this size)
                    box((rows[j] + 0.9, fins[i] + 0.9, H - 0.07), (rows[j + 1] - 0.9, fins[i + 1] - 0.9, H), "window_cool", kind="raw")
                    box((rows[j] + 0.75, fins[i] + 0.75, H - 0.04), (rows[j + 1] - 0.75, fins[i + 1] - 0.75, H), "facade_grey", kind="raw")

        # Four columns: two where the pavilion meets the atrium, two under the gallery's edge. They run from floor to ceiling.
        for f, r in COLUMNS:
            cyl((f, r, TOP), (f, r, 0.5), 0.44, "brass", n=12, kind="round")
            # (rings a little way in from each end keep the Wear's grime to the foot and the head of the shaft)
            revolve((f, r, 0.0), Z, [(0.5, 0.32), (0.85, 0.32), (H - 0.35, 0.32), (H, 0.32)], "facade_white", n=16, kind="round")
            cyl((f, r, 2.9), (f, r, 3.0), 0.335, "strip_cyan", n=12, kind="raw")
            if f > MF:
                cyl((f, r, MZ), (f, r, MZ + 0.4), 0.44, "brass", n=12, kind="round")
            cbox((f - 0.35, r - 0.35, 0.0), (f + 0.35, r + 0.35, H), tag="post")


def stone_wall(x0, x1, z0, z1, joints=(1.3, 2.5)):
    """A wall lined in white stone (in a wall's frame): a dark plinth, fine joints."""
    box((x0, 0.0, z0), (x1, 0.08, z1), "facade_white", kind="raw")
    box((x0, 0.08, z0), (x1, 0.1, z0 + 0.12), "facade_dark", kind="raw")
    for z in joints:
        if z0 + 0.2 < z0 + z < z1 - 0.2:
            box((x0, 0.08, z0 + z - 0.012), (x1, 0.086, z0 + z + 0.012), "facade_grey", kind="raw")
    count = max(1, int(round((x1 - x0) / 2.0)))
    for i in range(1, count):
        x = lerp(x0, x1, i / count)
        box((x - 0.01, 0.08, z0 + 0.12), (x + 0.01, 0.086, z1), "facade_grey", kind="raw")


def slat_wall(x0, x1, z0, z1, pitch=0.8):
    """A wall lined in upright timber slats on a dark ground, with lines of light between some (in a wall's frame)."""
    box((x0, 0.0, z0), (x1, 0.06, z1), "interior_dark", kind="raw")
    count = max(1, int(round((x1 - x0) / pitch)))
    for i in range(count):
        x = lerp(x0, x1, (i + 0.5) / count)
        box((x - 0.09, 0.06, z0 + 0.25), (x + 0.09, 0.18, z1), "wood", kind="raw")
        if i % 4 == 2:
            box((x + 0.36, 0.06, z0 + 0.25), (x + 0.44, 0.085, z1), "strip_cyan", kind="raw")
    box((x0, 0.0, z0), (x1, 0.22, z0 + 0.25), "facade_white", kind="raw")
    box((x0, 0.0, z1), (x1, 0.25, z1 + 0.12), "brass", kind="raw")


def lift(cx, z0, z1, going=None):
    """A pair of shut lift doors in a brass frame, with the floor indicator over them (in the back wall's frame)."""
    for a, b in ((cx - 0.85, cx - 0.008), (cx + 0.008, cx + 0.85)):
        box((a, 0.1, z0), (b, 0.135, z0 + 2.45), "metal_bare", kind="raw")
        box((a + 0.08, 0.135, z0 + 0.3), (b - 0.08, 0.14, z0 + 0.34), "brass", kind="raw")
    ring_frame([(cx - 0.95, 0.1, z0), (cx - 0.95, 0.1, z0 + 2.55), (cx + 0.95, 0.1, z0 + 2.55), (cx + 0.95, 0.1, z0)],
               [(cx - 0.85, 0.1, z0), (cx - 0.85, 0.1, z0 + 2.45), (cx + 0.85, 0.1, z0 + 2.45), (cx + 0.85, 0.1, z0)], (0, 0.1, 0), "brass", kind="trim", closed=False)
    box((cx - 0.95, 0.1, z0 + 2.55), (cx + 0.95, 0.16, z1), "facade_white", kind="raw")
    box((cx - 0.3, 0.16, z0 + 2.72), (cx + 0.3, 0.172, z0 + 2.88), "decal_dark", kind="raw")
    box((cx - 0.24, 0.172, z0 + 2.76), (cx + 0.05, 0.178, z0 + 2.84), "screen", kind="raw")
    box((cx + 0.12, 0.172, z0 + 2.76), (cx + 0.22, 0.178, z0 + 2.84), {None: "screen", "up": "light_green", "down": "sign_glow"}[going], kind="raw")


def walls(rng):
    with section("lobby_walls"):
        # West wall: stone below the side gallery (the exchange counter stands against part of it), slats above.
        with kit.on_wall((82.0, R0, 0.0), (0, 1)):
            stone_wall(-10.0, 10.0, 0.0, MZ - DECK)
            slat_wall(-10.0, 10.0, MZ, 10.5)
        # East wall: stone up to the mezzanine's level beside the stair, slats above; a brass rail up the stair.
        with kit.on_wall((82.0, R1, 0.0), (0, -1)):
            stone_wall(-10.0, 10.0, 0.0, MZ, joints=())
            slat_wall(-10.0, 10.0, MZ, 10.5)
        bar((STAIR_FOOT, R1 - 0.2, TOP + 0.95), (MF, R1 - 0.2, MZ + 0.95), 0.06, 0.05, "brass", kind="raw")
        bar((MF, R1 - 0.2, MZ + 0.95), (MF + 0.6, R1 - 0.2, MZ + 0.95), 0.06, 0.05, "brass", kind="raw")
        for k in range(5):
            f = lerp(STAIR_FOOT + 0.3, MF + 0.3, k / 4)
            u = lerp(TOP, MZ, min(1.0, (f - STAIR_FOOT) / STAIR_RUN)) + 0.93
            box((f - 0.02, R1 - 0.2, u - 0.03), (f + 0.02, R1 - 0.08, u + 0.01), "brass", kind="raw")
        for f in (76.6, 80.4):                                 # two of the Combine's banners on the east wall, over the stair
            box((f - 0.9, R1 - 0.26, 5.6), (f + 0.9, R1 - 0.235, 10.0), "fabric_teal", kind="raw")
            box((f - 0.98, R1 - 0.3, 10.0), (f + 0.98, R1 - 0.2, 10.08), "brass", kind="raw")
            box((f - 0.98, R1 - 0.3, 5.52), (f + 0.98, R1 - 0.2, 5.6), "brass", kind="raw")
            ring_mark((f, R1 - 0.26, 8.0), (0, -1, 0), 0.62, "facade_white", thick=0.03)
        # A board of prices high on the west wall, over the gallery.
        screen_board((79.5, R0 + 0.36, 5.9), (0, 1, 0), 9.0, 2.6, rng, rows=8, depth=0.14)
        for f in (76.0, 83.0):
            box((f - 0.05, R0 + 0.18, 6.6), (f + 0.05, R0 + 0.24, 7.8), "metal_dark", kind="raw")
        # The back wall: lifts in pairs either side on both floors, the directory between them below, the Combine's
        # mark between lit panels above.
        with kit.on_wall((F1, 0.0, 0.0), (-1, 0)):
            box((-14.0, 0.0, 0.0), (14.0, 0.1, H), "interior_dark", kind="raw")
            for z0, z1 in ((0.0, MZ - DECK), (MZ, 7.05)):
                for xa, xb in ((-14.0, -9.95), (-8.05, -6.95), (6.95, 8.05), (9.95, 14.0)):
                    box((xa, 0.1, z0), (xb, 0.16, z1), "facade_white", kind="raw")
                    box((xa, 0.16, z0), (xb, 0.175, z0 + 0.12), "facade_dark", kind="raw")
                for k, cx in enumerate((-9.0, -6.0, 6.0, 9.0)):
                    lift(cx, z0, z1, going=(None, "up", "down", None)[(k + (1 if z0 else 0)) % 4])
                for mid in (-7.5, 7.5):                        # the call plate between each pair
                    box((mid - 0.07, 0.16, z0 + 1.0), (mid + 0.07, 0.175, z0 + 1.32), "metal_bare", kind="raw")
                    box((mid - 0.03, 0.175, z0 + 1.2), (mid + 0.03, 0.18, z0 + 1.26), "strip_cyan", kind="raw")
            box((-5.05, 0.1, 0.0), (5.05, 0.16, MZ - DECK), "wood", kind="raw")
            box((-5.05, 0.16, 0.0), (5.05, 0.175, 0.18), "facade_dark", kind="raw")
            text("DIRECTORY", (0.0, 0.16, 3.36), (1, 0, 0), (0, 0, 1), 0.028, "brass", depth=0.012, sink=0.01)
            for mid in (-7.5, 7.5):
                text("LIFTS", (mid, 0.16, 3.18), (1, 0, 0), (0, 0, 1), 0.03, "strip_cyan", depth=0.012, sink=0.01)
            # Above the mezzanine: a brass rail over the lifts, tall panels over it, and the mark in the middle.
            for xa, xb in ((-14.0, -5.0), (5.0, 14.0)):
                box((xa, 0.1, 7.05), (xb, 0.24, 7.17), "brass", kind="raw")
            for k, x in enumerate((-12.4, -9.4, -6.4, 6.4, 9.4, 12.4)):
                box((x - 1.2, 0.1, 7.35), (x + 1.2, 0.2, 10.4), "wood" if k in (1, 4) else "window_lit", kind="raw")
            for x in (-4.1, 4.1):
                box((x - 0.7, 0.1, MZ + 0.4), (x + 0.7, 0.2, 10.4), "window_lit", kind="raw")
            box((-3.2, 0.1, MZ), (3.2, 0.14, 10.5), "wood_dark", kind="raw")
            box((-14.0, 0.1, 10.5), (14.0, 0.3, 10.62), "brass", kind="raw")
        ring_mark((F1 - 0.14, 0.0, 7.35), (-1, 0, 0), 2.3, "brass", thick=0.16)
        screen_board((F1 - 0.26, 0.0, 1.15), (-1, 0, 0), 6.4, 2.1, rng, rows=7, depth=0.1)


# ----------------------------------------------------------------------------------------------
# The mezzanine and the stair.
# ----------------------------------------------------------------------------------------------

def mezzanine(rng):
    with section("lobby_mezzanine"):
        # The deck: a gallery across the back and one along the west wall, polished on top, panelled underneath.
        for (fa, fb, ra, rb), name in (((MF, F1, R0, R1), "combine_lobby_gallery"), ((PF, MF, R0, GR), "combine_lobby_side_gallery")):
            box((fa, ra, MZ - DECK), (fb, rb, MZ), "facade_white", kind="raw", faces={"+u": "floor_polished", "-u": "interior_panel"})
            cbox((fa, ra, MZ - DECK), (fb, rb, MZ), tag="floor")
            kit.SLABS.append({"name": name, "f": [fa, fb], "r": [ra, rb], "top": MZ})
        for f in (86.0, 89.0):
            box((f - 0.015, R0 + 0.3, MZ - 0.012), (f + 0.015, R1 - 0.3, MZ + 0.004), "floor_inlay", kind="raw")
        box((MF + 0.3, GR - 0.3, MZ - 0.012), (MF + 0.36, SR0, MZ + 0.004), "brass", kind="raw")
        box((PF + 0.3, GR - 0.36, MZ - 0.012), (MF + 0.36, GR - 0.3, MZ + 0.004), "brass", kind="raw")
        # Its edge: a brass band, a line of light under it.
        box((MF - 0.02, GR, MZ - 0.12), (MF + 0.02, SR0, MZ + 0.005), "brass", kind="raw")
        box((MF - 0.03, GR, MZ - DECK), (MF + 0.02, SR0, MZ - DECK + 0.07), "strip_cyan", kind="raw")
        box((PF, GR - 0.02, MZ - 0.12), (MF, GR + 0.02, MZ + 0.005), "brass", kind="raw")
        box((PF, GR - 0.02, MZ - DECK), (MF, GR + 0.03, MZ - DECK + 0.07), "strip_cyan", kind="raw")
        box((PF - 0.02, R0 + 0.2, MZ - 0.12), (PF + 0.02, GR, MZ + 0.005), "brass", kind="raw")
        # Beams under the gallery on the ceiling's lines, brackets under the side gallery.
        for r in (-10.0, -6.0, -2.0, 2.0, 6.0, 10.0):
            box((MF + 0.3, r - 0.14, MZ - DECK - 0.22), (F1 - 0.2, r + 0.14, MZ - DECK), "facade_white", kind="raw")
        box((MF + 0.02, GR, MZ - DECK - 0.22), (MF + 0.3, SR0, MZ - DECK), "facade_white", kind="raw")
        for f in (72.9, 75.2, 77.6, 80.0, 82.4):
            box((f - 0.1, R0 + 0.1, MZ - DECK - 0.22), (f + 0.1, GR - 0.2, MZ - DECK), "facade_white", kind="raw")
        # Downlights in its soffit.
        for f in (85.0, 88.0, 90.6):
            for r in (-12.0, -8.0, -4.0, 0.0, 4.0, 8.0, 12.0):
                box((f - 0.3, r - 0.3, MZ - DECK - 0.025), (f + 0.3, r + 0.3, MZ - DECK), "light_white", kind="raw")
        for f in (74.0, 76.4, 78.8, 81.2):
            box((f - 0.3, -12.4, MZ - DECK - 0.025), (f + 0.3, -11.8, MZ - DECK), "light_white", kind="raw")
        # Glass balustrades: along the gallery's edge, along the side gallery and across its end.
        balustrade((MF + 0.06, GR - 0.06, MZ), (MF + 0.06, SR0 + 0.02, MZ))
        balustrade((PF + 0.06, GR - 0.06, MZ), (MF + 0.06, GR - 0.06, MZ), ends=False)
        balustrade((PF + 0.06, R0 + 0.22, MZ), (PF + 0.06, GR - 0.06, MZ))
    with section("lobby_stair"):
        # One straight flight up the east wall: pale stone, brass nosings, a white string with the glass balustrade on it.
        stairs((MF, (SR0 + SR1) / 2, MZ), (-1.0, 0.0), SR1 - SR0, MZ - TOP, tread=TREAD, slot="floor_inlay", nosing="brass", base=0.0)
        prism([(STAIR_FOOT, SR0 - 0.07, 0.0), (MF, SR0 - 0.07, 0.0), (MF, SR0 - 0.07, MZ), (STAIR_FOOT, SR0 - 0.07, TOP)], (0, 0.08, 0), "facade_white", kind="raw")
        bar((STAIR_FOOT, SR0 - 0.075, TOP + 0.02), (MF, SR0 - 0.075, MZ + 0.02), 0.012, 0.1, "strip_cyan", kind="raw")
        balustrade((STAIR_FOOT, SR0 - 0.03, TOP), (MF + 0.06, SR0 - 0.03, MZ + (MZ - TOP) * 0.06 / STAIR_RUN))
        box((STAIR_FOOT - 0.1, SR0 - 0.11, TOP), (STAIR_FOOT + 0.06, SR0 + 0.05, TOP + 1.2), "brass", kind="trim")
        # The stair's back, under the gallery: a store door.
        with kit.on_wall((MF, (SR0 + SR1) / 2, 0.0), (1, 0)):
            box((-1.8, 0.0, 0.0), (1.8, 0.05, MZ - DECK), "facade_white", kind="raw")
            box((-0.6, 0.05, 0.0), (0.6, 0.09, 2.26), "facade_grey", kind="hard")
            ring_frame([(-0.7, 0.05, 0.0), (-0.7, 0.05, 2.36), (0.7, 0.05, 2.36), (0.7, 0.05, 0.0)], [(-0.6, 0.05, 0.0), (-0.6, 0.05, 2.26), (0.6, 0.05, 2.26), (0.6, 0.05, 0.0)],
                       (0, 0.07, 0), "brass", kind="trim", closed=False)
            box((0.42, 0.09, 1.06), (0.47, 0.14, 1.21), "metal_bare", kind="raw")


# ----------------------------------------------------------------------------------------------
# Fit-out.
# ----------------------------------------------------------------------------------------------

def seat_colliders(p, yaw_deg, length, back=0.85, back_y=(0.2, 0.45), depth=(-0.42, 0.45)):
    """A seat collides as a low block (lower than the knee, so a person getting up from it is not shut in) and its back."""
    with yaw_frame(p, yaw_deg):
        h = length / 2
        cbox((-h, depth[0], 0.0), (h, depth[1], 0.36), tag="furniture")
        cbox((-h, back_y[0], 0.36), (h, back_y[1], back), tag="furniture")


def potted_tree(p, rng, height=4.5):
    """A clipped tree in a white tub with a brass rim."""
    f, r, u = p
    revolve((f, r, u), Z, [(0.0, 0.4), (0.16, 0.426), (0.46, 0.474), (0.62, 0.5)], "facade_white", n=12, kind="round")
    cyl((f, r, u + 0.6), (f, r, u + 0.65), 0.52, "brass", n=12, kind="raw")
    cyl((f, r, u + 0.6), (f, r, u + 0.67), 0.43, "soil", n=10, kind="raw")
    tree((f, r, u + 0.66), rng, kind="column", height=height)
    cbox((f - 0.45, r - 0.45, u), (f + 0.45, r + 0.45, u + 0.66), tag="planter")


def lit_panel(x, z0=0.95, z1=2.95, half=0.62):
    """A glowing panel in a brass frame on a wall (in the wall's frame)."""
    box((x - half, 0.08, z0), (x + half, 0.115, z1), "window_lit", kind="raw")
    ring_frame([(x - half - 0.07, 0.08, z0 - 0.07), (x - half - 0.07, 0.08, z1 + 0.07), (x + half + 0.07, 0.08, z1 + 0.07), (x + half + 0.07, 0.08, z0 - 0.07)],
               [(x - half, 0.08, z0), (x - half, 0.08, z1), (x + half, 0.08, z1), (x + half, 0.08, z0)], (0, 0.06, 0), "brass", kind="raw")


def reception(rng):
    """The reception desk, facing the doors from under the gallery's edge; it is open behind."""
    with section("lobby_reception"):
        with kit.on_wall((81.6, 0.0, TOP), (-1, 0)):
            counter(-3.6, 3.6, y0=1.0, depth=0.9, height=1.1, top="floor_polished", body="facade_white", accent="brass")
            for side in (-1, 1):
                a, b = sorted((side * 3.45, side * 3.6))
                box((a, 0.0, 0.0), (b, 1.0, 1.05), "facade_white", kind="hard")
                box((a - 0.05, -0.03, 1.05), (b + 0.05, 0.94, 1.1), "floor_polished", kind="hard")
                cbox((a - 0.05, -0.03, 0.0), (b + 0.05, 1.0, 1.1), tag="counter")
            box((-1.3, 1.84, 0.26), (1.3, 1.862, 0.64), "interior_dark", kind="raw")
            text("RECEPTION", (0.0, 1.862, 0.31), (1, 0, 0), (0, 0, 1), 0.04, "strip_cyan", depth=0.014, sink=0.005)
            for x in (-2.0, 2.0):
                terminal(x, 1.2)
            box((-0.5, 1.25, 1.1), (0.5, 1.6, 1.13), "brass", kind="raw")      # the visitors' book
            box((-0.42, 1.29, 1.13), (0.42, 1.56, 1.15), "facade_white", kind="raw")
            # Three pendants over it.
            for x in (-2.4, 0.0, 2.4):
                revolve((x, 1.4, 2.95), Z, [(0.0, 0.42), (0.22, 0.1), (0.3, 0.1)], "brass", n=12, kind="raw")
                cyl((x, 1.4, 2.93), (x, 1.4, 2.95), 0.36, "light_white", n=12, kind="raw")
                box((x - 0.006, 1.394, 3.25), (x + 0.006, 1.406, H - TOP - 0.02), "metal_bare", kind="raw")
            spot("worker", (0.0, 0.3, 0.0), (0, 1), note="the clerk behind the reception desk in the Combine's lobby, facing the doors")
            spot("guard", (4.9, 1.5, 0.0), (0.15, 1), note="Combine watch standing at the end of the reception desk")
            note_light("combine_reception", (0.0, 1.4, 2.7), colour=(1.0, 0.92, 0.8), lumens=16000, radius=9.0)


def brokerage(rng):
    """The Combine's exchange counter along the west wall, under the side gallery, the board of prices behind it."""
    with section("lobby_brokerage"):
        with kit.on_wall((77.5, R0, TOP), (0, 1)):
            box((-4.4, 0.08, 0.0), (4.4, 0.16, UNDER), "interior_dark", kind="raw")
            box((-4.0, 0.16, 1.3), (4.0, 0.24, 3.45), "facade_dark", kind="raw")
            box((-3.9, 0.24, 1.4), (3.9, 0.25, 3.35), "decal_dark", kind="raw")
            for row in range(8):
                u = 3.2 - row * 0.235
                x = -3.75
                box((x, 0.25, u - 0.04), (x + 0.5, 0.258, u + 0.04), "sign_glow" if row == 0 else "screen", kind="raw")
                x += 0.75
                while x < 3.5:
                    w = rng.uniform(0.25, 0.7)
                    if x + w > 3.75:
                        break
                    slot = "screen" if row == 0 else rng.choice(("screen", "screen", "screen", "light_green", "sign_glow"))
                    box((x, 0.25, u - 0.035), (x + w, 0.258, u + 0.035), slot, kind="raw")
                    x += w + rng.uniform(0.12, 0.3)
            box((-4.2, 0.16, 0.0), (4.2, 0.62, 0.95), "wood_dark", kind="hard")
            box((-4.25, 0.16, 0.95), (4.25, 0.66, 1.0), "brass", kind="hard")
            cbox((-4.25, 0.0, 0.0), (4.25, 0.66, 1.0), tag="counter")
            counter(-4.0, 4.0, y0=2.6, depth=0.85, height=1.06, top="floor_polished", body="wood_dark", accent="brass")
            box((-4.15, 0.62, 0.0), (-4.0, 2.6, 1.06), "wood_dark", kind="hard")
            cbox((-4.2, 0.62, 0.0), (-4.0, 2.6, 1.06), tag="counter")
            for x in (-1.95, 0.65, 3.25):
                terminal(x, 2.75)
            for x in (-1.3, 1.3):                              # glass screens between the three positions
                box((x - 0.015, 2.7, 1.06), (x + 0.015, 3.42, 1.72), "glass", kind="raw")
                box((x - 0.03, 2.68, 1.72), (x + 0.03, 3.44, 1.76), "brass", kind="raw")
            # Its name, hung from the gallery's edge.
            box((-4.2, 3.84, 2.9), (4.2, 3.98, UNDER), "facade_dark", kind="raw")
            box((-4.2, 3.98, 2.9), (4.2, 3.995, 2.96), "brass", kind="raw")
            text("COMBINE EXCHANGE", (0.0, 3.98, 3.1), (1, 0, 0), (0, 0, 1), 0.055, "strip_cyan", depth=0.025, sink=0.02)
            spot("trader", (0.0, 1.6, 0.0), (0, 1), note="a Combine broker behind the exchange counter in the tower's lobby, the board of prices at their back")
            note_light("combine_brokerage", (0.0, 2.2, 3.1), colour=(1.0, 0.92, 0.8), lumens=18000, radius=9.0)


def lounge(rng):
    """The pavilion either side of the door: sofas and low tables by the glass, hedges along it."""
    with section("lobby_lounge"):
        for side in (-1, 1):
            out, inn = side * 11.9, side * 7.9
            band(65.7, 69.9, min(out, inn) - 0.3, max(out, inn) + 0.3, "fabric_teal" if side < 0 else "seat_fabric", thick=0.01)
            sofa((67.8, out, TOP), 180.0 if side < 0 else 0.0, length=2.6, slot="seat_fabric" if side < 0 else "fabric_teal", collide=False)
            seat_colliders((67.8, out, TOP), 180.0 if side < 0 else 0.0, 2.6)
            sofa((67.8, inn, TOP), 0.0 if side < 0 else 180.0, length=2.6, slot="fabric_teal" if side < 0 else "seat_fabric", collide=False)
            seat_colliders((67.8, inn, TOP), 0.0 if side < 0 else 180.0, 2.6)
            low_table((67.8, side * 9.9, TOP), radius=0.55)
            a, b = sorted((side * 13.7, side * 13.0))
            planter(65.0, 70.8, a, b, rng, planting="hedge", height=0.6, slot="facade_white")
            planter(F0 + 0.55, F0 + 1.25, min(side * 6.6, side * 9.4), max(side * 6.6, side * 9.4), rng, planting="bushes", height=0.55, slot="facade_white")
        bin_((F0 + 0.9, 5.6, TOP))
        note_spot("traveller", (67.8, -11.68, TOP), (0, 1), pose="sit", note="on a lobby sofa by the west glass in the Combine's tower (seat top 0.45 above the floor), facing the low table")
        note_spot("traveller", (67.8, 11.68, TOP), (0, -1), pose="sit", note="on a lobby sofa by the east glass in the Combine's tower (seat top 0.45 above the floor), facing the low table")
        note_spot("guard", (65.7, 4.6, TOP), (-0.9, -0.45), note="Combine watch just inside the lobby's doorway")
        # Someone leaning on the column nearest the stair, looking at the shards.
        cf, cr = COLUMNS[1]
        d = Vector((CENTRE[0] - cf, CENTRE[1] - cr, 0.0)).normalized()
        note_spot("traveller", (cf + d[0] * 0.62, cr + d[1] * 0.62, TOP), (d[0], d[1]), pose="lean", note="leaning on a lobby column, looking up at the hanging shards")


def sculpture(rng):
    """The middle of the atrium: the split tower in little, hung in a spiral of lights over a ringed planter."""
    with section("lobby_sculpture"):
        c = Vector((CENTRE[0], CENTRE[1], TOP))
        revolve(c, Z, [(0.0, 1.7), (0.5, 1.7), (0.5, 1.42), (0.42, 1.42), (0.42, 0.0)], ["facade_white", "wood", "facade_white", "soil", "soil"], n=20, kind="round")
        revolve(c + Z * 0.04, Z, [(0.0, 1.72), (0.05, 1.72)], "strip_cyan", n=20, kind="raw")
        revolve(c, Z, [(0.42, 1.38), (0.58, 1.2), (0.64, 0.0)], "plant_green", n=12, kind="smooth")
        for k in range(6):
            a = 2 * math.pi * k / 6
            for j in range(2):
                d = Vector((math.cos(a + j * 0.4), math.sin(a + j * 0.4), 0.0))
                s = Z.cross(d)
                hexa([c + d * 0.2 + Z * 0.58 - s * 0.1, c + d * 0.2 + Z * 0.58 + s * 0.1, c + d * 0.2 + Z * 0.62 + s * 0.1, c + d * 0.2 + Z * 0.62 - s * 0.1,
                      c + d * (0.8 + 0.3 * j) + Z * (1.5 - 0.4 * j) - s * 0.025, c + d * (0.8 + 0.3 * j) + Z * (1.5 - 0.4 * j) + s * 0.025,
                      c + d * (0.8 + 0.3 * j) + Z * (1.53 - 0.4 * j) + s * 0.025, c + d * (0.8 + 0.3 * j) + Z * (1.53 - 0.4 * j) - s * 0.025], "plant_green" if (k + j) % 2 else "plant_dark", kind="raw")
        for k in range(4):
            a = 2 * math.pi * (k + 0.4) / 4
            ball((c[0] + 0.95 * math.cos(a), c[1] + 0.95 * math.sin(a), TOP + 0.78), 0.36, "bloom" if k % 2 else "plant_dark", n=8, kind="smooth", squash=0.7)
        kit.cprism(kit.ngon(1.7, 0.0, n=8, centre=CENTRE), (0, 0, 0.56), tag="planter")
        paint_ring(CENTRE, 2.6, 0.08, slot="brass", n=32, top=TOP, thick=0.005)
        paint_ring(CENTRE, 3.45, 0.25, slot="floor_inlay", n=32, top=TOP, thick=0.005)
        # The shards: the taller to the west, a slot between them with a line of light down each inner face.
        cf = CENTRE[0]
        hexa([(cf - 0.5, -1.0, 4.9), (cf + 0.5, -1.0, 4.9), (cf + 0.5, -0.16, 4.9), (cf - 0.5, -0.16, 4.9),
              (cf - 0.22, -0.52, 8.75), (cf + 0.22, -0.52, 8.75), (cf + 0.22, -0.16, 9.45), (cf - 0.22, -0.16, 9.45)], "glass_tower_pale", kind="hard")
        hexa([(cf - 0.44, 0.16, 5.4), (cf + 0.44, 0.16, 5.4), (cf + 0.44, 0.88, 5.4), (cf - 0.44, 0.88, 5.4),
              (cf - 0.2, 0.16, 8.5), (cf + 0.2, 0.16, 8.5), (cf + 0.2, 0.46, 7.95), (cf - 0.2, 0.46, 7.95)], "glass_tower_pale", kind="hard")
        box((cf - 0.05, -0.165, 5.2), (cf + 0.05, -0.135, 9.2), "strip_cyan", kind="raw")
        box((cf - 0.05, 0.135, 5.7), (cf + 0.05, 0.165, 8.3), "strip_cyan", kind="raw")
        box((cf - 0.54, -1.04, 4.84), (cf + 0.54, -0.12, 4.9), "brass", kind="raw")
        box((cf - 0.48, 0.12, 5.34), (cf + 0.48, 0.92, 5.4), "brass", kind="raw")
        for f, r, u in ((cf - 0.2, -0.45, 8.9), (cf + 0.2, -0.45, 8.9), (cf - 0.18, 0.3, 8.2), (cf + 0.18, 0.3, 8.2)):
            box((f - 0.006, r - 0.006, u), (f + 0.006, r + 0.006, H - 0.05), "metal_bare", kind="raw")
        # The spiral: rods of light and brass, each on its own wire, winding down round the shards.
        count = 42
        for k in range(count):
            t = k / (count - 1)
            a = k * 0.68
            radius = 1.35 + 1.25 * t
            u = 9.7 - 4.0 * t
            f, r = cf + radius * math.cos(a), radius * math.sin(a)
            long = 0.7 + 0.5 * ((k * 7) % 5) / 4
            box((f - 0.03, r - 0.03, u - long), (f + 0.03, r + 0.03, u), ("light_white", "strip_cyan", "brass")[k % 3], kind="raw")
            box((f - 0.004, r - 0.004, u), (f + 0.004, r + 0.004, H - 0.05), "metal_bare", kind="raw")
        revolve((cf, 0.0, H - 0.52), Z, [(0.0, 2.9), (0.07, 2.9), (0.07, 2.72), (0.0, 2.72)], "brass", n=24, kind="raw", loop=True)
        note_light("combine_lobby_shards", (cf, 0.0, 4.5), colour=(0.6, 0.95, 1.0), lumens=16000, radius=12.0)


def under_gallery(rng):
    """Under the gallery at the back: planters in the corners, a cleaner with a cart by the lifts."""
    with section("lobby_extras"):
        for side in (-1, 1):
            a, b = sorted((side * 13.6, side * 11.2))
            planter(F1 - 1.5, F1 - 0.5, a, b, rng, planting="bushes", height=0.55, slot="facade_white")
        band(88.9, 90.6, -10.6, 10.6, "fabric_teal", thick=0.01)                  # a runner in front of the lifts
        for facing, wall_r in ((1, R0), (-1, R1)):             # glowing panels on the side walls, a bench under the west ones
            with kit.on_wall((82.0, wall_r, 0.0), (0, facing)):
                for x in (3.4, 5.4, 7.4):
                    lit_panel(x * facing)
        bench((87.4, R0 + 0.45, TOP), 0.0, length=2.4, back=False, collide=False, slot="facade_white")
        cbox((86.2, R0 + 0.1, 0.0), (88.6, R0 + 0.75, 0.36), tag="furniture")
        for r in (-7.0, 7.0):                                  # a tree either side of the reception desk, in line with the columns
            potted_tree((78.6, r, TOP), rng, height=3.5)
        bench((F1 - 0.75, -3.0, TOP), 90.0, length=2.4, back=False, collide=False, slot="facade_white")
        bench((F1 - 0.75, 3.0, TOP), 90.0, length=2.4, back=False, collide=False, slot="facade_white")
        for r in (-3.0, 3.0):
            cbox((F1 - 1.05, r - 1.2, 0.0), (F1 - 0.45, r + 1.2, 0.36), tag="furniture")
        bin_((F1 - 0.75, 0.0, TOP))
        with yaw_frame((89.2, 12.4, TOP), 110.0):              # the cleaner's cart
            box((-0.45, -0.3, 0.14), (0.45, 0.3, 0.2), "metal_bare", kind="hard")
            box((-0.4, -0.26, 0.2), (0.05, 0.26, 0.8), "fabric_teal", kind="hard")
            box((0.1, -0.2, 0.2), (0.4, 0.2, 0.5), "facade_white", kind="hard")
            box((-0.43, -0.02, 0.8), (-0.39, 0.02, 1.45), "metal_bare", kind="raw")
            box((-0.47, -0.16, 0.2), (-0.41, 0.16, 0.26), "facade_grey", kind="raw")
            kit.pipe([(0.45, -0.26, 0.2), (0.58, -0.26, 0.98), (0.58, 0.26, 0.98), (0.45, 0.26, 0.2)], 0.014, "metal_bare", n=4, kind="raw")
            for x in (-0.34, 0.34):
                for y in (-0.28, 0.28):
                    cyl((x, y - 0.02, 0.07), (x, y + 0.02, 0.07), 0.07, "rubber", n=6, kind="raw")
            cbox((-0.5, -0.32, 0.0), (0.6, 0.32, 0.98), tag="furniture")
        note_spot("worker", (88.2, 11.3, TOP), (-0.5, -0.87), note="a cleaner with a cart by the lifts under the lobby's gallery")


def gallery(rng):
    """The mezzanine: sofas looking out over the atrium, a bench at the end of the side gallery, planters."""
    with section("lobby_gallery"):
        for k, r in enumerate((-9.4, -4.2, 4.2, 9.4)):
            band(85.3, 88.3, r - 1.7, r + 1.7, "fabric_teal" if k % 2 else "seat_fabric", top=MZ, thick=0.01)
            sofa((87.6, r, MZ), -90.0, length=2.6, slot="seat_fabric" if k % 2 else "fabric_teal", collide=False)
            seat_colliders((87.6, r, MZ), -90.0, 2.6)
            low_table((85.9, r, MZ), radius=0.5)
        for r in (-6.8, 0.0, 6.8):
            planter(87.15, 88.05, r - 0.55, r + 0.55, rng, planting="bushes", height=0.5, top=MZ, slot="facade_white")
        band(88.9, 90.6, -10.6, 10.6, "fabric_teal", top=MZ, thick=0.01)          # a runner in front of the lifts
        for r in (-1.6, 1.6):                                  # benches under the Combine's mark, a tree either side
            bench((F1 - 0.5, r, MZ), 90.0, length=2.4, back=False, collide=False, slot="facade_white")
            cbox((F1 - 0.8, r - 1.2, MZ), (F1 - 0.2, r + 1.2, MZ + 0.36), tag="furniture")
        for r in (-4.1, 4.1):
            potted_tree((F1 - 0.85, r, MZ), rng, height=4.4)
        for side in (-1, 1):
            a, b = sorted((side * 13.6, side * 11.4))
            planter(F1 - 1.5, F1 - 0.5, a, b, rng, planting="bushes", height=0.5, top=MZ, slot="facade_white")
        bench((74.2, -12.0, MZ), -90.0, length=2.0, back=False, collide=False, slot="facade_white")
        with yaw_frame((74.2, -12.0, MZ), -90.0):
            cbox((-1.0, -0.3, 0.0), (1.0, 0.3, 0.36), tag="furniture")
        note_spot("traveller", (87.38, -4.2, MZ), (-1, 0), pose="sit", note="on a sofa on the lobby's mezzanine (seat top 0.45 above the deck), looking out over the atrium to the plaza")
        note_spot("traveller", (74.2, -12.0, MZ), (-1, 0), pose="sit", note="on the bench at the end of the side gallery, looking out through the pavilion's glass (seat top 0.46 above the deck)")
        note_spot("traveller", (F1 - 0.5, -7.5, MZ), (-1, 0), pose="lean", note="leaning on the wall between the lift doors on the mezzanine, waiting")


def lamps():
    """The room's lamps (the fixtures glow by themselves: these are the lights the game hangs)."""
    for r in (-7.0, 7.0):
        note_light("hq_lobby", (PF - 4.0, r, 8.0), colour=(1.0, 0.92, 0.8), lumens=40000, radius=18.0)
    for r in (-7.5, 7.5):
        note_light("combine_lobby_atrium", (78.0, r, 9.6), colour=(1.0, 0.95, 0.88), lumens=40000, radius=18.0)
        note_light("combine_lobby_gallery", (87.6, r, 9.2), colour=(1.0, 0.92, 0.8), lumens=30000, radius=16.0)
        note_light("combine_lobby_under_gallery", (87.6, r, 3.1), colour=(1.0, 0.9, 0.75), lumens=14000, radius=9.0)


def build_lobby(rng_of):
    shell(rng_of(61))
    walls(rng_of(62))
    mezzanine(rng_of(63))
    reception(rng_of(64))
    brokerage(rng_of(65))
    lounge(rng_of(66))
    sculpture(rng_of(67))
    under_gallery(rng_of(68))
    gallery(rng_of(69))
    lamps()
