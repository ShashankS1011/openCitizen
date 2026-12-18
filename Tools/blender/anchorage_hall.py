"""The Anchorage's concourse: one big iron shed between the landing deck and the yard. People come
in from the pads through two airlocks in the front wall; the bar (the Slag Pot) is an island in
the middle between four columns, the market's stalls run down the left wall, the port office is a
glazed booth in the front right-hand corner and the shipyard's desk is on the right wall. The back
third of the room is the viewing gallery, raised 0.9 m and reached by two ramps, with a wall of
windows on to the yard, the quarried rock and the smelter."""

from anchorage_kit import *
from anchorage_plan import *
import station_deck as sdeck
import station_props as props

WIN_SILL, WIN_HEAD = GAL_U + 0.14, 6.6           # the gallery's windows: glass from a kerb at the floor to the head, at the wall's outer face
BACK_WIN = (HALL_R0 + 1.2, HALL_R1 - 1.2)        # their span along the back wall
SIDE_WIN = (HALL_F0 + 1.0, GAL_F - 0.6)          # and along the right wall at the gallery
SLITS = (-11.4, -8.2, -5.0, 11.5, 15.0, 17.6)     # the front wall's slit windows (centres, R)
SLIT_HALF, SLIT_SILL, SLIT_HEAD = 0.5, 1.2, 4.4
STALLS = ((11.5, "GUILD STORES", "stores"), (4.0, "ASSAY - ORE", "assay"), (-3.5, "PROVISIONS", "provisions"))
STALL_W = 6.6
OFFICE_F, OFFICE_R = 13.0, 13.5                  # the port office's two inner walls


# ----------------------------------------------------------------------------------------------
# Helpers.
# ----------------------------------------------------------------------------------------------

def pierced_wall(fixed0, fixed1, a0, a1, along, u0, u1, openings, slot="iron_dark", tag="wall"):
    """A wall spanning a0..a1 along axis `along` (0 = F, 1 = R) and fixed0..fixed1 through its thickness,
    with openings (a, b, sill, head, passable) left in it."""
    def corners(a, b, lo, hi):
        if along == 0:
            return (a, fixed0, lo), (b, fixed1, hi)
        return (fixed0, a, lo), (fixed1, b, hi)

    cursor = a0
    for a, b, sill, head, passable in sorted(openings):
        if a > cursor + 1e-6:
            box(*corners(cursor, a, u0, u1), slot, kind="mass")
            cbox(*corners(cursor, a, min(u0, 0.0), u1), tag)
        if sill > u0 + 1e-6:
            box(*corners(a, b, u0, sill), slot, kind="mass")
        if head < u1 - 1e-6:
            box(*corners(a, b, head, u1), slot, kind="mass")
        if passable:
            cbox(*corners(a, b, head, u1), tag)
        else:
            cbox(*corners(a, b, min(u0, 0.0), u1), tag)
        cursor = b
    if cursor < a1 - 1e-6:
        box(*corners(cursor, a1, u0, u1), slot, kind="mass")
        cbox(*corners(cursor, a1, min(u0, 0.0), u1), tag)


def lining(a, b, facing, u0, u1, rng, dado=1.0, ribs=4.4, band=True, hard_to=3.4):
    """Iron lining on a wall face that runs from (f, r) point a to b and looks along `facing`:
    a dark dado, the Guild's orange band, riveted plates above, and stiffening ribs."""
    out = Vector((facing[0], facing[1], 0.0))
    length = math.hypot(b[0] - a[0], b[1] - a[1])
    if length < 0.3:
        return
    low = u0
    if dado and u0 < dado - 0.2:
        bar(V(a[0], a[1], u0 + 0.06) + out * 0.03, V(b[0], b[1], u0 + 0.06) + out * 0.03, 0.06, 0.12, "metal_dark", kind="raw")
        clad([V(a[0], a[1], u0 + 0.13), V(b[0], b[1], u0 + 0.13), V(b[0], b[1], dado), V(a[0], a[1], dado)], out, rng, slot="iron_dark", alt=(("rust", 0.08),),
             grid=(max(1, int(round(length / 1.8))), 1), height=0.04, gap=0.014, sink=0.02, kind="hard", vary=0.0)
        low = dado
        if band:
            bar(V(a[0], a[1], dado + 0.125) + out * 0.02, V(b[0], b[1], dado + 0.125) + out * 0.02, 0.07, 0.25, "guild_orange", kind="raw")
            low = dado + 0.25
    top = min(u1, hard_to)
    if top > low + 0.2:
        clad([V(a[0], a[1], low), V(b[0], b[1], low), V(b[0], b[1], top), V(a[0], a[1], top)], out, rng, slot="iron_plate", alt=(("iron_dark", 0.10), ("rust", 0.05)),
             max_size=2.4, min_size=1.0, height=0.028, gap=0.014, sink=0.02, kind="hard", vary=0.3)
    if u1 > top + 0.2:
        clad([V(a[0], a[1], max(top, low)), V(b[0], b[1], max(top, low)), V(b[0], b[1], u1), V(a[0], a[1], u1)], out, rng, slot="iron_plate", alt=(("iron_dark", 0.14), ("rust", 0.06)),
             max_size=3.6, min_size=1.6, height=0.03, gap=0.03, sink=0.02, kind="raw", vary=0.3)
    if ribs:
        count = max(1, int(round(length / ribs)))
        along = Vector((b[0] - a[0], b[1] - a[1], 0.0)) / length
        for k in range(count + 1):
            p = V(a[0], a[1], 0.0) + along * (length * k / count) + along * (0.09 if k == 0 else (-0.09 if k == count else 0.0))
            bar(p + out * 0.09 + V(0, 0, u0), p + out * 0.09 + V(0, 0, u1), 0.16, 0.18, "iron_dark", kind="trim", up=out)
            bar(p + out * 0.19 + V(0, 0, u0), p + out * 0.19 + V(0, 0, u1), 0.30, 0.03, "iron_dark", kind="raw", up=out)


def tile(f0, f1, r0, r1, slot="floor_tile", u=0.0):
    box((f0 + FLOOR_GAP, r0 + FLOOR_GAP, u - 0.04), (f1 - FLOOR_GAP, r1 - FLOOR_GAP, u), slot, kind="floor")


def emblem(size, slot="guild_orange", ring="pad_paint", thick=0.03):
    """The Ringers' Guild's mark on a wall (local F along the wall, U up, facing local +R; origin at its
    middle): a world inside a broad tilted ring, struck through by a pick's shaft."""
    n = 20
    disc = [V(math.cos(2 * math.pi * k / n) * size * 0.30, 0.0, math.sin(2 * math.pi * k / n) * size * 0.30) for k in range(n)]
    prism(disc, (0, thick, 0), slot, kind="raw")
    tilt = math.radians(-22.0)

    def ellipse(a, b):
        points = []
        for k in range(n):
            x, z = math.cos(2 * math.pi * k / n) * a, math.sin(2 * math.pi * k / n) * b
            points.append(V(x * math.cos(tilt) - z * math.sin(tilt), 0.0, x * math.sin(tilt) + z * math.cos(tilt)))
        return points

    ring_frame(ellipse(size * 0.5, size * 0.19), ellipse(size * 0.41, size * 0.12), (0, thick * 1.5, 0), ring, kind="raw")
    bar(V(-size * 0.36, thick * 2.2, -size * 0.44), V(size * 0.30, thick * 2.2, size * 0.42), 0.02, size * 0.05, "iron_dark", kind="raw", up=(0, 1, 0))
    bar(V(size * 0.14, thick * 2.2, size * 0.54), V(size * 0.46, thick * 2.2, size * 0.28), 0.02, size * 0.05, "iron_dark", kind="raw", up=(0, 1, 0))


def counter(length, height=1.0, depth=0.6, top="metal_bare", body="iron_dark", stripe="guild_orange", foot_rail=False, collide=True):
    """A length of counter along local F from 0; customers stand on its local +R side. Its body is R = -depth/2 .. depth/2."""
    h = depth / 2
    box((0.0, -h + 0.04, 0.0), (length, h - 0.04, height - 0.04), body, kind="hard")
    box((-0.03, -h - 0.06, height - 0.04), (length + 0.03, h + 0.10, height), top, kind="hard")
    box((0.04, h - 0.04, 0.0), (length - 0.04, h - 0.01, 0.1), "metal_dark", kind="raw")
    count = max(1, int(round(length / 1.2)))
    for k in range(count):
        a, b = lerp(0.0, length, k / count) + 0.03, lerp(0.0, length, (k + 1) / count) - 0.03
        box((a, h - 0.045, 0.14), (b, h - 0.01, height - 0.2), "iron_plate", kind="trim")
    if stripe:
        box((0.02, h - 0.05, height - 0.17), (length - 0.02, h, height - 0.08), stripe, kind="raw")
    if foot_rail:
        pipe([V(0.1, h + 0.16, 0.2), V(length - 0.1, h + 0.16, 0.2)], 0.022, "metal_bare", n=8, kind="raw")
        for f in spread(0.3, length - 0.3, max(2, count // 2)):
            pipe([V(f, h - 0.04, 0.2), V(f, h + 0.16, 0.2)], 0.014, "metal_bare", n=6, kind="raw")
    if collide:
        cbox((0.0, -h - 0.06, 0.0), (length, h + 0.10, height), "prop")


def terminal(point, facing):
    """A small counter-top terminal whose screen faces `facing` (local frame)."""
    with on_wall(point, facing):
        box((-0.08, -0.08, 0.0), (0.08, 0.08, 0.02), "metal_dark", kind="raw")
        cyl((0, 0, 0.02), (0, 0, 0.16), 0.018, "metal_dark", n=6, kind="raw")
        hexa([V(-0.2, -0.02, 0.14), V(0.2, -0.02, 0.14), V(0.2, 0.0, 0.14), V(-0.2, 0.0, 0.14),
              V(-0.2, -0.08, 0.42), V(0.2, -0.08, 0.42), V(0.2, -0.06, 0.42), V(-0.2, -0.06, 0.42)], "metal_dark", kind="trim")
        hexa([V(-0.18, 0.0, 0.155), V(0.18, 0.0, 0.155), V(0.18, 0.004, 0.155), V(-0.18, 0.004, 0.155),
              V(-0.18, -0.058, 0.405), V(0.18, -0.058, 0.405), V(0.18, -0.054, 0.405), V(-0.18, -0.054, 0.405)], "screen", kind="raw")


def bottle(point, rng, slots=("glass", "guild_orange", "pipe_green", "counter_top", "glass", "metal_bare", "cargo_rust")):
    h, radius = rng.uniform(0.22, 0.34), rng.uniform(0.035, 0.05)
    revolve(point, (0, 0, 1), [(0.0, radius), (h * 0.6, radius), (h * 0.75, radius * 0.4), (h, radius * 0.4)], rng.choice(slots), n=6, kind="raw")
    return radius


def shelves(length, rng, levels=(1.0, 1.5, 2.0), depth=0.4, goods=("box",), back=None):
    """Shelving against a wall: along local F from 0, standing out to local R = depth, stocked."""
    if back:
        box((0.0, 0.0, levels[0] - 0.1), (length, 0.03, levels[-1] + 0.55), back, kind="raw")
    for f in (0.0, length):
        box((f - 0.025, 0.0, 0.0), (f + 0.025, depth, levels[-1] + 0.6), "iron_dark", kind="trim")
    for u in levels:
        box((0.0, 0.0, u - 0.03), (length, depth, u), "iron_dark", kind="trim")
        f = 0.12
        while f < length - 0.15:
            kind = rng.choice(goods)
            if kind == "bottle":
                f += 2 * bottle((f, depth * rng.uniform(0.45, 0.7), u), rng) + rng.uniform(0.02, 0.09)
            elif kind == "box":
                w, h = rng.uniform(0.2, 0.45), rng.uniform(0.15, 0.36)
                if f + w > length - 0.1:
                    break
                box((f, 0.06, u), (f + w, depth - rng.uniform(0.03, 0.1), u + h), rng.choice(("iron_plate", "pipe_green", "guild_orange", "cargo_rust", "hull_secondary", "hazard")), kind="trim")
                f += w + rng.uniform(0.03, 0.15)
            elif kind == "ingot":
                w = rng.uniform(0.3, 0.5)
                if f + w > length - 0.1:
                    break
                for k in range(rng.randint(1, 3)):
                    prism([V(f, 0.08, u + k * 0.07), V(f + w, 0.08, u + k * 0.07), V(f + w - 0.03, 0.08, u + 0.06 + k * 0.07), V(f + 0.03, 0.08, u + 0.06 + k * 0.07)], (0, depth - 0.14, 0),
                          rng.choice(("metal_bare", "metal_bare", "counter_top", "foil_gold")), kind="raw")
                f += w + rng.uniform(0.05, 0.15)
            else:
                w = rng.uniform(0.3, 0.5)
                if f + w > length - 0.1:
                    break
                box((f, 0.05, u), (f + w, depth - 0.04, u + 0.12), "metal_dark", kind="trim")
                for i in range(3):
                    for j in range(2):
                        ball((f + w * (i + 0.5) / 3, 0.12 + j * 0.13, u + 0.14), 0.06 if (i + j) % 2 else 0.045, rng.choice(("ore", "ore", "rust", "plant_green", "guild_orange") if kind == "ore" else ("plant_green", "guild_orange", "hazard", "cargo_rust")), n=5, kind="raw")
                f += w + rng.uniform(0.05, 0.15)
    cbox((0.0, 0.0, 0.0), (length, depth, levels[-1] + 0.6), "prop")


def hang_board(centre, facing, width, height, rng, rows=5, drop_from=CEIL, slot="screen"):
    """A display board hung on two rods: `centre` is the middle of its bottom edge."""
    with on_wall(centre, facing):
        props.wall_screen(width, height, slot=slot, frame="iron_dark", rows=rows, rng=rng)
        box((-width / 2 - 0.05, -0.06, -0.05), (width / 2 + 0.05, 0.0, height + 0.05), "iron_dark", kind="raw")
        for f in (-width * 0.4, width * 0.4):
            cyl((f, 0.0, height + 0.05), (f, 0.0, drop_from - centre[2]), 0.025, "metal_dark", n=5, kind="raw")


# ----------------------------------------------------------------------------------------------
# The shell.
# ----------------------------------------------------------------------------------------------

def shell(rng):
    top = SUBFLOOR
    a_r, a_half, a_h = DOOR_A
    b_r, b_half, b_h = DOOR_B
    s_f, s_half, s_h = DOOR_S
    # Floor slab, the gallery's platform on it, the two ramps.
    box((BACK_F, LEFT_R, -1.2), (FACADE_F, RIGHT_R, top), "iron_dark", kind="mass")
    cbox((GAL_F, LEFT_R, -1.2), (FACADE_F, RIGHT_R, 0.0), "floor")
    box((BACK_F, HALL_R0, top), (GAL_F, HALL_R1, GAL_U + top), "iron_dark", kind="raw")
    cbox((BACK_F, LEFT_R, -1.2), (GAL_F, RIGHT_R, GAL_U), "floor")
    SLABS.append({"name": "concourse", "f": [GAL_F, HALL_F1], "r": [HALL_R0, HALL_R1], "top": 0.0})
    SLABS.append({"name": "gallery", "f": [HALL_F0, GAL_F], "r": [HALL_R0, HALL_R1], "top": GAL_U})
    for ra, rb in RAMPS:
        outline = [V(RAMP_FOOT, ra, -0.04), V(GAL_F, ra, -0.04), V(GAL_F, ra, GAL_U), V(RAMP_FOOT, ra, 0.0)]
        prism(outline, (0, rb - ra, 0), "deck_plate", kind="raw")
        cprism([V(RAMP_FOOT, ra, -0.04), V(GAL_F, ra, -0.04), V(GAL_F, ra, GAL_U), V(RAMP_FOOT, ra, 0.0)], (0, rb - ra, 0), "floor")
    # Walls.
    pierced_wall(LEFT_R, HALL_R0, BACK_F, FACADE_F, 0, top, ROOF_U, [])
    pierced_wall(HALL_R1, RIGHT_R, BACK_F, FACADE_F, 0, top, ROOF_U,
                 [(SIDE_WIN[0], SIDE_WIN[1], GAL_U + top, WIN_HEAD, True), (s_f - s_half, s_f + s_half, top, s_h, True)])
    pierced_wall(BACK_F, HALL_F0, HALL_R0, HALL_R1, 1, top, ROOF_U, [(BACK_WIN[0], BACK_WIN[1], GAL_U + top, WIN_HEAD, True)])
    # (The gallery's floor runs on into the two window recesses; the glass itself is the wall there.)
    cbox((BACK_F, BACK_WIN[0], GAL_U), (BACK_F + 0.3, BACK_WIN[1], WIN_HEAD), "wall")
    cbox((SIDE_WIN[0], RIGHT_R - 0.3, GAL_U), (SIDE_WIN[1], RIGHT_R, WIN_HEAD), "wall")
    openings = [(a_r - a_half, a_r + a_half, top, a_h, True), (b_r - b_half, b_r + b_half, top, b_h, True)]
    openings += [(c - SLIT_HALF, c + SLIT_HALF, SLIT_SILL, SLIT_HEAD, False) for c in SLITS]
    pierced_wall(HALL_F1, FACADE_F, HALL_R0, HALL_R1, 1, top, ROOF_U, openings)
    # Roof.
    box((BACK_F, LEFT_R, CEIL), (FACADE_F, RIGHT_R, ROOF_U), "iron_dark", kind="mass")
    cbox((BACK_F, LEFT_R, CEIL), (FACADE_F, RIGHT_R, ROOF_U), "ceiling")


def windows(rng):
    """The gallery's wall of windows (back wall and the right wall's aft end) and the front wall's slits."""
    # Back wall: glass from floor to head at the wall's outer face, mullions every 2.2 m, two transoms.
    a, b = BACK_WIN
    count = int(round((b - a) / 2.2))
    box((BACK_F + 0.08, a, WIN_SILL), (BACK_F + 0.12, b, WIN_HEAD), "glass", kind="raw")
    box((BACK_F, a, GAL_U - 0.02), (BACK_F + 0.3, b, WIN_SILL), "iron_dark", kind="hard")
    for k in range(count + 1):
        r = lerp(a, b, k / count)
        box((BACK_F - 0.06, r - 0.1, WIN_SILL), (BACK_F + 0.3, r + 0.1, WIN_HEAD), "iron_dark", kind="hard")
        if k < count:
            tile(BACK_F + 0.3, HALL_F0, r, lerp(a, b, (k + 1) / count), "floor_grate", u=GAL_U)
    for u in (3.3, 5.0, WIN_HEAD - 0.07):
        box((BACK_F - 0.03, a, u - 0.07), (BACK_F + 0.24, b, u + 0.07), "iron_dark", kind="trim")
    # Right wall at the gallery, the same.
    a, b = SIDE_WIN
    count = int(round((b - a) / 2.1))
    box((a, RIGHT_R - 0.12, WIN_SILL), (b, RIGHT_R - 0.08, WIN_HEAD), "glass", kind="raw")
    box((a, RIGHT_R - 0.3, GAL_U - 0.02), (b, RIGHT_R, WIN_SILL), "iron_dark", kind="hard")
    for k in range(count + 1):
        f = lerp(a, b, k / count)
        box((f - 0.1, RIGHT_R - 0.3, WIN_SILL), (f + 0.1, RIGHT_R + 0.06, WIN_HEAD), "iron_dark", kind="hard")
        if k < count:
            tile(f, lerp(a, b, (k + 1) / count), HALL_R1, RIGHT_R - 0.3, "floor_grate", u=GAL_U)
    for u in (3.3, 5.0, WIN_HEAD - 0.07):
        box((a, RIGHT_R - 0.24, u - 0.07), (b, RIGHT_R + 0.03, u + 0.07), "iron_dark", kind="trim")
    # Slits in the front wall: deep reveals, a pane, a bar across.
    mid_f = (HALL_F1 + FACADE_F) / 2
    for c in SLITS:
        box((mid_f - 0.02, c - SLIT_HALF, SLIT_SILL), (mid_f + 0.02, c + SLIT_HALF, SLIT_HEAD), "glass", kind="raw")
        outer = [V(HALL_F1 - 0.05, c - SLIT_HALF - 0.14, SLIT_SILL - 0.14), V(HALL_F1 - 0.05, c + SLIT_HALF + 0.14, SLIT_SILL - 0.14),
                 V(HALL_F1 - 0.05, c + SLIT_HALF + 0.14, SLIT_HEAD + 0.14), V(HALL_F1 - 0.05, c - SLIT_HALF - 0.14, SLIT_HEAD + 0.14)]
        inner = [V(HALL_F1 - 0.05, c - SLIT_HALF, SLIT_SILL), V(HALL_F1 - 0.05, c + SLIT_HALF, SLIT_SILL), V(HALL_F1 - 0.05, c + SLIT_HALF, SLIT_HEAD), V(HALL_F1 - 0.05, c - SLIT_HALF, SLIT_HEAD)]
        ring_frame(outer, inner, (FACADE_F - HALL_F1 + 0.15, 0, 0), "iron_dark", kind="trim")
        for u in (2.25, 3.3):
            box((mid_f - 0.05, c - SLIT_HALF, u - 0.04), (mid_f + 0.05, c + SLIT_HALF, u + 0.04), "iron_dark", kind="raw")


def floors(rng):
    a_r, a_half, _ = DOOR_A
    b_r, b_half, _ = DOOR_B
    s_f, s_half, _ = DOOR_S

    f_lines = spread(GAL_F, HALL_F1, 17)
    r_lines = spread(HALL_R0, HALL_R1, 22)
    spans = [(max(r for r in r_lines if r <= ra + 1e-6), min(r for r in r_lines if r >= rb - 1e-6)) for ra, rb in RAMPS]

    def by_ramp(f0, r):
        return f0 < RAMP_FOOT - 0.01 and any(lo < r < hi for lo, hi in spans)

    # The main floor: 2 m tiles in the Guild's two irons, a darker border strip, the bar's island in plate.
    for i in range(len(f_lines) - 1):
        for j in range(len(r_lines) - 1):
            f0, f1, r0, r1 = f_lines[i], f_lines[i + 1], r_lines[j], r_lines[j + 1]
            fm, rm = (f0 + f1) / 2, (r0 + r1) / 2
            if by_ramp(f0, rm):
                continue
            edge = i == len(f_lines) - 2 or j in (0, len(r_lines) - 2)
            island = BAR[0] - 0.8 < fm < BAR[1] + 0.8 and BAR[2] - 1.2 < rm < BAR[3] + 1.2
            lane = abs(rm - a_r) < 2.0 and fm > BAR[1] + 1.0
            slot = "interior_dark" if edge else ("deck_plate" if island or lane else ("floor_tile" if (i + j) % 7 else "iron_plate"))
            tile(f0, f1, r0, r1, slot)
    # Beside and ahead of the ramps the tiles are cut to fit.
    for (ra, rb), (lo, hi) in zip(RAMPS, spans):
        for i in range(len(f_lines) - 1):
            f0, f1 = f_lines[i], f_lines[i + 1]
            if f0 >= RAMP_FOOT - 0.01:
                continue
            behind = min(f1, RAMP_FOOT)
            if ra - lo > 0.05:
                tile(f0, behind, lo, ra - 0.12, "floor_tile")
            if hi - rb > 0.05:
                tile(f0, behind, rb + 0.12, hi, "floor_tile")
            if f1 > RAMP_FOOT:
                tile(RAMP_FOOT, f1, lo, hi, "floor_tile")
        slope = Vector((GAL_F - RAMP_FOOT, 0.0, GAL_U)).normalized()
        normal = Vector((GAL_U, 0.0, RAMP_FOOT - GAL_F)).normalized()
        # Anti-slip bars up the ramp and warning stripes at its foot and head.
        slope = Vector((GAL_F - RAMP_FOOT, 0.0, GAL_U)).normalized()
        normal = Vector((GAL_U, 0.0, RAMP_FOOT - GAL_F)).normalized()
        with placed((RAMP_FOOT, ra, 0.0), forward=slope, up=normal):
            length = math.hypot(GAL_F - RAMP_FOOT, GAL_U)
            for k in range(1, int(length / 0.45)):
                box((k * 0.45, -(rb - ra) + 0.25, 0.0), (k * 0.45 + 0.06, -0.25, 0.006), "metal_dark", kind="raw")
        with placed((RAMP_FOOT + 0.45, ra, 0.0), forward=(0, 1, 0)):
            stripes(rb - ra, 0.4, pitch=0.4)
        with placed((GAL_F - 0.1, ra, GAL_U), forward=(0, 1, 0)):
            stripes(rb - ra, 0.35, pitch=0.4)
    # The gallery's floor.
    f_lines = spread(HALL_F0, GAL_F, 5)
    for i in range(len(f_lines) - 1):
        for j in range(len(r_lines) - 1):
            slot = "floor_grate" if i == 0 else ("interior_dark" if i == len(f_lines) - 2 else ("floor_tile" if (i + j) % 5 else "iron_plate"))
            tile(f_lines[i], f_lines[i + 1], r_lines[j], r_lines[j + 1], slot, u=GAL_U)
    # Thresholds: grating through the walls at the three doors, with warning stripes inside.
    for c, half in ((a_r, a_half), (b_r, b_half)):
        for k in range(2):
            a, b = lerp(c - half, c + half, k / 2), lerp(c - half, c + half, (k + 1) / 2)
            tile(HALL_F1, FACADE_F, a, b, "floor_grate")
        with placed((HALL_F1 - 0.45, c - half, 0.0), forward=(0, 1, 0)):
            stripes(2 * half, 0.3, pitch=0.4)
        with placed((FACADE_F + 0.08, c - half, 0.0), forward=(0, 1, 0)):
            stripes(2 * half, 0.4, pitch=0.4)
    tile(s_f - s_half, s_f + s_half, HALL_R1, RIGHT_R, "floor_grate")
    with placed((s_f - s_half, HALL_R1 - 0.45, 0.0)):
        stripes(2 * s_half, 0.3, pitch=0.4)
    # The Guild's mark let into the floor inside the main airlock, and way-finding lettering.
    paint_ring((HALL_F1 - 5.2, a_r), 2.3, 0.18, "guild_orange", n=40)
    cyl((HALL_F1 - 5.2, a_r, -0.01), (HALL_F1 - 5.2, a_r, 0.003), 1.25, "iron_plate", n=24, kind="raw")
    floor_text("ANCHORAGE", (HALL_F1 - 8.4, a_r), (-1, 0), 0.09, "guild_orange")
    for ra, rb in RAMPS:
        floor_text("GALLERY ^", (RAMP_FOOT + 1.3, (ra + rb) / 2), (-1, 0), 0.055, "pad_paint")


def gallery_edge(rng):
    """The gallery's front: the retaining wall, its balustrade, the ramps' cheeks and handrails."""
    edges = [(HALL_R0, RAMPS[0][0]), (RAMPS[0][1], RAMPS[1][0]), (RAMPS[1][1], HALL_R1)]
    for a, b in edges:
        clad([V(GAL_F, a, 0.02), V(GAL_F, b, 0.02), V(GAL_F, b, GAL_U - 0.02), V(GAL_F, a, GAL_U - 0.02)], (1, 0, 0), rng, slot="iron_dark", alt=(("rust", 0.1),),
             grid=(max(1, int((b - a) / 1.9)), 1), height=0.05, gap=0.014, sink=0.02, kind="hard", vary=0.0)
        box((GAL_F - 0.02, a, GAL_U - 0.14), (GAL_F + 0.09, b, GAL_U), "guild_orange", kind="trim")
        # A plated balustrade: posts, a solid lower panel, an orange top rail.
        rail_run(V(GAL_F - 0.14, a + 0.06, GAL_U), V(GAL_F - 0.14, b - 0.06, GAL_U), height=1.1, post_gap=1.9, kick=False, mid=False)
        box((GAL_F - 0.16, a + 0.1, GAL_U + 0.08), (GAL_F - 0.12, b - 0.1, GAL_U + 0.78), "iron_plate", kind="raw")
    for ra, rb in RAMPS:
        for r, out in ((ra, -1), (rb, 1)):
            # the cheek: a low kerb that climbs with the ramp, and the handrail on it
            lo, hi = (r - 0.12, r) if out < 0 else (r, r + 0.12)
            prism([V(RAMP_FOOT + 0.3, lo, 0.0), V(GAL_F, lo, 0.0), V(GAL_F, lo, GAL_U + 0.12), V(RAMP_FOOT, lo, 0.14), V(RAMP_FOOT + 0.3, lo, 0.14)], (0, hi - lo, 0), "iron_dark", kind="trim")
            mid = (lo + hi) / 2
            rail_run(V(RAMP_FOOT + 0.2, mid, 0.14), V(GAL_F + 0.05, mid, GAL_U + 0.12), height=0.98, post_gap=1.8, kick=False, collide=False)
            cprism([V(RAMP_FOOT + 0.3, lo - 0.02, 0.0), V(GAL_F, lo - 0.02, 0.0), V(GAL_F, lo - 0.02, GAL_U + 1.1), V(RAMP_FOOT + 0.3, lo - 0.02, 1.1)], (0, hi - lo + 0.04, 0), "railing")


def structure(rng):
    """Roof trusses, purlins, the four columns round the bar, the ceiling, ducts and pipes."""
    for r in TRUSS_R:
        flat_truss(V(HALL_F0, r, TRUSS_U + 0.15), V(HALL_F1, r, TRUSS_U + 0.15), CEIL - TRUSS_U - 0.3, 11, chord_w=0.3, chord_h=0.3, web=0.13, slot="guild_orange", kind="trim")
        # brackets where the truss meets the front wall, and a pilaster under them
        for f, sgn in ((HALL_F1, -1),):
            prism([V(f, r - 0.12, TRUSS_U - 1.5), V(f, r - 0.12, TRUSS_U), V(f + sgn * 1.5, r - 0.12, TRUSS_U)], (0, 0.24, 0), "iron_dark", kind="trim")
    for f in spread(HALL_F0 + 2.0, HALL_F1 - 2.0, 10):
        ibeam(V(f, HALL_R0, CEIL - 0.13), V(f, HALL_R1, CEIL - 0.13), 0.16, 0.26, "iron_dark", kind="raw")
    clad([V(HALL_F0, HALL_R0, CEIL), V(HALL_F1, HALL_R0, CEIL), V(HALL_F1, HALL_R1, CEIL), V(HALL_F0, HALL_R1, CEIL)], (0, 0, -1), rng, slot="iron_dark", alt=(("iron_plate", 0.16), ("rust", 0.05)),
         grid=(11, 11), height=0.03, gap=0.05, sink=0.02, kind="raw", vary=0.0)
    for f, r in COLUMNS:
        box((f - 0.24, r - 0.24, 0.0), (f + 0.24, r + 0.24, TRUSS_U), "iron_plate", kind="hard")
        for df, dr in ((-0.26, 0), (0.26, 0), (0, -0.26), (0, 0.26)):
            box((f + df - (0.03 if df else 0.3), r + dr - (0.03 if dr else 0.3), 0.0), (f + df + (0.03 if df else 0.3), r + dr + (0.03 if dr else 0.3), TRUSS_U), "iron_dark", kind="trim")
        box((f - 0.42, r - 0.42, 0.0), (f + 0.42, r + 0.42, 0.22), "iron_dark", kind="hard")
        box((f - 0.31, r - 0.31, 1.0), (f + 0.31, r + 0.31, 1.25), "guild_orange", kind="trim")
        box((f - 0.4, r - 0.4, TRUSS_U - 0.3), (f + 0.4, r + 0.4, TRUSS_U), "iron_dark", kind="hard")
        for k in range(8):
            u = 0.5 + k * 0.75
            for df, dr in ((-0.31, -0.17), (-0.31, 0.17), (0.31, -0.17), (0.31, 0.17)):
                cyl((f + df, r + dr, u), (f + df + (0.03 if df > 0 else -0.03), r + dr, u), 0.03, "metal_dark", n=6, kind="raw")
        cbox((f - 0.3, r - 0.3, 0.0), (f + 0.3, r + 0.3, TRUSS_U), "prop")
    # Two big ducts between the trusses, with drops; pipes and a cable tray high on the walls.
    for r in (-10.0, 6.0):
        cyl(V(HALL_F0 + 0.4, r, 6.95), V(HALL_F1 - 0.4, r, 6.95), 0.5, "iron_plate", n=12, kind="raw")
        for f in spread(HALL_F0 + 2.4, HALL_F1 - 2.4, 9):
            revolve(V(f - 0.07, r, 6.95), (1, 0, 0), [(0.0, 0.54), (0.14, 0.54), (0.14, 0.46), (0.0, 0.46)], "iron_dark", n=12, kind="raw", loop=True)
            box((f - 0.03, r - 0.03, 7.4), (f + 0.03, r + 0.03, CEIL), "metal_dark", kind="raw")
        for f in (-8.0, 4.0, 14.0):
            cyl(V(f, r, 6.5), V(f, r, 6.2), 0.36, "iron_dark", n=10, kind="raw", radius1=0.5)
            box((f - 0.4, r - 0.4, 6.14), (f + 0.4, r + 0.4, 6.2), "metal_dark", kind="raw")
    for u, radius, slot in ((6.7, 0.14, "iron_plate"), (7.0, 0.09, "pipe_green"), (7.25, 0.07, "guild_orange")):
        k = (u - 6.7) * 1.2
        pipe_run([V(HALL_F0 + 1.0 + k, HALL_R0 + 0.3, CEIL), V(HALL_F0 + 1.0 + k, HALL_R0 + 0.3, u), V(HALL_F1 - 1.0 - k, HALL_R0 + 0.3, u), V(HALL_F1 - 1.0 - k, HALL_R0 + 0.3, CEIL)],
                 radius, slot, n=8, flanges=5.5)
    box((GAL_F, HALL_R1 - 0.45, 5.6), (OFFICE_F, HALL_R1 - 0.05, 5.68), "metal_dark", kind="raw")
    for k in range(4):
        pipe([V(GAL_F, HALL_R1 - 0.4 + k * 0.09, 5.72), V(OFFICE_F, HALL_R1 - 0.4 + k * 0.09, 5.72)], 0.025, ("rubber", "hazard", "rubber", "pipe_green")[k], n=5, kind="raw")


def linings(rng):
    a_r, a_half, a_h = DOOR_A
    b_r, b_half, b_h = DOOR_B
    s_f, s_half, s_h = DOOR_S
    # Left wall: the market hides its lower part; the gallery's end and the corner by the second airlock show.
    lining((GAL_F, HALL_R0), (HALL_F1, HALL_R0), (0, 1), 0.0, 3.4, rng, ribs=0)
    lining((GAL_F, HALL_R0), (HALL_F1, HALL_R0), (0, 1), 3.4, CEIL, rng, dado=0)
    lining((HALL_F0, HALL_R0), (GAL_F, HALL_R0), (0, 1), GAL_U, CEIL, rng, dado=GAL_U + 1.0)
    # Right wall, in stretches between the gallery's windows and the side door.
    lining((GAL_F - 0.6, HALL_R1), (s_f - s_half - 0.4, HALL_R1), (0, -1), 0.0, 3.4, rng, ribs=0)
    lining((GAL_F - 0.6, HALL_R1), (s_f - s_half - 0.4, HALL_R1), (0, -1), 3.4, CEIL, rng, dado=0, ribs=4.2)
    lining((s_f + s_half + 0.4, HALL_R1), (HALL_F1, HALL_R1), (0, -1), 0.0, 3.4, rng, ribs=0)
    lining((s_f + s_half + 0.4, HALL_R1), (HALL_F1, HALL_R1), (0, -1), 3.4, CEIL, rng, dado=0, ribs=4.8)
    lining((s_f - s_half - 0.4, HALL_R1), (s_f + s_half + 0.4, HALL_R1), (0, -1), s_h + 1.3, CEIL, rng, dado=0, ribs=0)
    lining((SIDE_WIN[0], HALL_R1), (SIDE_WIN[1], HALL_R1), (0, -1), WIN_HEAD, CEIL, rng, dado=0, ribs=0)
    # Back wall under and over the windows.
    lining((HALL_F0, BACK_WIN[0]), (HALL_F0, BACK_WIN[1]), (1, 0), WIN_HEAD, CEIL, rng, dado=0, ribs=0)
    for a, b in ((HALL_R0, BACK_WIN[0]), (BACK_WIN[1], HALL_R1)):
        lining((HALL_F0, a), (HALL_F0, b), (1, 0), GAL_U, CEIL, rng, dado=0, ribs=0)
    lining((HALL_F0, HALL_R1), (SIDE_WIN[0], HALL_R1), (0, -1), GAL_U, CEIL, rng, dado=0, ribs=0)
    # Front wall between the openings.
    cuts = sorted([(a_r - a_half - 0.45, a_r + a_half + 0.45), (b_r - b_half - 0.4, b_r + b_half + 0.4)] + [(c - SLIT_HALF - 0.14, c + SLIT_HALF + 0.14) for c in SLITS])
    cursor = HALL_R0
    for a, b in cuts + [(HALL_R1, HALL_R1)]:
        if a - cursor > 0.3:
            lining((HALL_F1, cursor), (HALL_F1, a), (-1, 0), 0.0, CEIL, rng, ribs=0)
        cursor = b
    for c in SLITS:
        lining((HALL_F1, c - SLIT_HALF - 0.14), (HALL_F1, c + SLIT_HALF + 0.14), (-1, 0), 0.0, SLIT_SILL - 0.14, rng, ribs=0)
        lining((HALL_F1, c - SLIT_HALF - 0.14), (HALL_F1, c + SLIT_HALF + 0.14), (-1, 0), SLIT_HEAD + 0.14, CEIL, rng, dado=0, ribs=0)
    # The door surrounds, inside: a heavy frame with striped jambs, a lamp and a name over it.
    for c, half, h, name in ((a_r, a_half, a_h, "AIRLOCK 1 - PADS"), (b_r, b_half, b_h, "AIRLOCK 2")):
        outer = [V(HALL_F1, c - half - 0.45, 0.0), V(HALL_F1, c - half - 0.45, h + 0.45), V(HALL_F1, c + half + 0.45, h + 0.45), V(HALL_F1, c + half + 0.45, 0.0)]
        inner = [V(HALL_F1, c - half, 0.0), V(HALL_F1, c - half, h), V(HALL_F1, c + half, h), V(HALL_F1, c + half, 0.0)]
        ring_frame(outer, inner, (-0.22, 0, 0), "iron_dark", kind="hard", closed=False)
        for side in (-1, 1):
            with placed((HALL_F1 - 0.225, c + side * (half + 0.4) - (0.0 if side < 0 else 0.35), 0.0), forward=(0, 0, 1), up=(-1, 0, 0)):
                stripes(h, 0.35, thick=0.008, pitch=0.4, sink=0.0)
        box((HALL_F1 - 0.3, c - half + 0.3, h + 0.5), (HALL_F1 - 0.05, c + half - 0.3, h + 0.62), "iron_dark", kind="trim")
        box((HALL_F1 - 0.28, c - half + 0.4, h + 0.46), (HALL_F1 - 0.08, c + half - 0.4, h + 0.5), "light_sodium", kind="raw")
        board_sign(name, (HALL_F1 - 0.02, c, h + 0.95), (-1, 0, 0), 0.05, slot="sign_glow", margin=0.14)
        lining((HALL_F1, c - half - 0.45), (HALL_F1, c + half + 0.45), (-1, 0), h + 1.6, CEIL, rng, dado=0, ribs=0)
        # the field emitter round the inside of the opening
        mid = (HALL_F1 + FACADE_F) / 2
        for r in (c - half + 0.02, c + half - 0.06):
            box((mid - 0.1, r, 0.1), (mid + 0.1, r + 0.04, h - 0.1), "field_glow", kind="raw")
        box((mid - 0.1, c - half + 0.1, h - 0.06), (mid + 0.1, c + half - 0.1, h - 0.02), "field_glow", kind="raw")
    note_light("airlock", (HALL_F1 - 1.0, a_r, a_h + 0.2), (1.0, 0.8, 0.5), 30000, 12.0)
    # The side door's surround.
    outer = [V(s_f - s_half - 0.4, HALL_R1, 0.0), V(s_f - s_half - 0.4, HALL_R1, s_h + 0.4), V(s_f + s_half + 0.4, HALL_R1, s_h + 0.4), V(s_f + s_half + 0.4, HALL_R1, 0.0)]
    inner = [V(s_f - s_half, HALL_R1, 0.0), V(s_f - s_half, HALL_R1, s_h), V(s_f + s_half, HALL_R1, s_h), V(s_f + s_half, HALL_R1, 0.0)]
    ring_frame(outer, inner, (0, -0.2, 0), "iron_dark", kind="hard", closed=False)
    board_sign("WORKS DECK", (s_f, HALL_R1 - 0.02, s_h + 0.75), (0, -1, 0), 0.05, slot="sign_glow", margin=0.14)
    mid = (HALL_R1 + RIGHT_R) / 2
    for f in (s_f - s_half + 0.02, s_f + s_half - 0.06):
        box((f, mid - 0.1, 0.1), (f + 0.04, mid + 0.1, s_h - 0.1), "field_glow", kind="raw")


def lamps(rng):
    """Works lamps hung from the trusses; strips over the gallery."""
    for i, r in enumerate(TRUSS_R):
        for j, f in enumerate((-7.0, 4.0, 15.0)):
            if (f, r) in ((4.0, -6.0), (4.0, 2.0)):
                continue                                    # the bar's canopy hangs here
            pendant(V(f, r, TRUSS_U), 1.5)
            if (i + j) % 2 == 0:
                note_light("hall_pendant", (f, r, TRUSS_U - 1.9), (1.0, 0.80, 0.52), 70000, 20.0)
    for r in (-18.0, -2.0, 14.0):
        strip_lamp((-18.5, r - 1.6, 0.0), (-18.2, r + 1.6, CEIL - 0.3), slot="light_sodium")
        box((-18.37, r - 0.02, CEIL - 0.3), (-18.33, r + 0.02, CEIL), "metal_dark", kind="raw")
    note_light("gallery_strip", (-17.0, -10.0, 5.6), (1.0, 0.80, 0.52), 45000, 16.0)
    note_light("gallery_strip", (-17.0, 8.0, 5.6), (1.0, 0.80, 0.52), 45000, 16.0)


# ----------------------------------------------------------------------------------------------
# The Slag Pot: the island bar.
# ----------------------------------------------------------------------------------------------

def slag_pot(rng):
    f0, f1, r0, r1 = BAR
    d = 0.65
    # Four runs of counter round the island; the way in for staff is a gap at the aft right-hand corner.
    gap = 0.95
    # forward run: local F = -R, so local R = U x F = +F: customers ahead
    with placed((f1 - d / 2, r1, 0.0), forward=(0, -1, 0)):
        counter(r1 - r0, height=1.1, depth=d, top="counter_top", stripe=None, foot_rail=True)
    # right-hand run: local F = +F gives local R = +R
    with placed((f0, r1 - d / 2, 0.0), forward=(1, 0, 0)):
        counter(f1 - f0 - d, height=1.1, depth=d, top="counter_top", stripe=None, foot_rail=True)
    # left-hand run: local F = -F gives local R = -R
    with placed((f1 - d, r0 + d / 2, 0.0), forward=(-1, 0, 0)):
        counter(f1 - f0 - d, height=1.1, depth=d, top="counter_top", stripe=None, foot_rail=True)
    # aft run: local F = +R gives local R = -F
    with placed((f0 + d / 2, r0 + d, 0.0), forward=(0, 1, 0)):
        counter(r1 - r0 - 2 * d - gap, height=1.1, depth=d, top="counter_top", stripe=None, foot_rail=True)
    # A glowing line under the counter's lip all round.
    box((f1 + 0.02, r0 + 0.1, 0.98), (f1 + 0.05, r1 - 0.1, 1.02), "slag_glow", kind="raw")
    box((f0 + 0.1, r1 + 0.02, 0.98), (f1 - 0.1, r1 + 0.05, 1.02), "slag_glow", kind="raw")
    box((f0 + 0.1, r0 - 0.05, 0.98), (f1 - 0.1, r0 - 0.02, 1.02), "slag_glow", kind="raw")
    # The still in the middle: a copper pot on a firebox, bottles racked round it.
    cf, cr = (f0 + f1) / 2, (r0 + r1) / 2
    box((cf - 0.8, cr - 0.8, 0.0), (cf + 0.8, cr + 0.8, 1.0), "iron_dark", kind="hard")
    box((cf - 0.86, cr - 0.86, 1.0), (cf + 0.86, cr + 0.86, 1.06), "counter_top", kind="hard")
    for a in range(4):
        ang = a * math.pi / 2
        with placed((cf + math.cos(ang) * 0.8, cr + math.sin(ang) * 0.8, 0.0), forward=(-math.sin(ang), math.cos(ang), 0)):
            # local R points back into the plinth here; build on its outer face (R < 0)
            box((-0.3, -0.03, 0.25), (0.3, 0.0, 0.7), "furnace_glow", kind="raw")
            for k in range(5):
                box((-0.3 + k * 0.14, -0.05, 0.25), (-0.27 + k * 0.14, 0.0, 0.7), "iron_dark", kind="raw")
            box((-0.75, -0.22, 1.06), (0.75, 0.0, 1.09), "iron_dark", kind="raw")
            f = -0.66
            while f < 0.66:
                f += 2 * bottle((f, -0.11, 1.09), rng) + 0.03
    revolve((cf, cr, 1.06), (0, 0, 1), [(0.0, 0.3), (0.1, 0.52), (0.45, 0.62), (0.8, 0.52), (1.05, 0.26), (1.5, 0.15), (2.0, 0.12), (2.0, 0.0)], "counter_top", n=16, kind="round")
    revolve((cf, cr, 1.5), (0, 0, 1), [(0.0, 0.64), (0.06, 0.64), (0.06, 0.6), (0.0, 0.6)], "metal_dark", n=16, kind="raw", loop=True)
    pipe([V(cf, cr, 3.06), V(cf, cr, 3.6), V(f1 - d + 0.15, cr, 3.6), V(f1 - d + 0.15, cr, 3.15)], 0.06, "counter_top", n=8, kind="raw")
    cbox((cf - 0.86, cr - 0.86, 0.0), (cf + 0.86, cr + 0.86, 2.9), "prop")
    # Taps and a till on the counters.
    for (f, r, facing) in ((f1 - 0.35, cr - 1.6, (-1, 0, 0)), (f1 - 0.35, cr + 1.7, (-1, 0, 0)), (cf + 1.2, r1 - 0.35, (0, -1, 0)), (cf - 1.4, r0 + 0.35, (0, 1, 0))):
        with on_wall((f, r, 1.1), facing):
            box((-0.2, -0.08, 0.0), (0.2, 0.08, 0.06), "metal_dark", kind="trim")
            for k in range(3):
                x = -0.13 + k * 0.13
                pipe([V(x, 0.0, 0.06), V(x, 0.0, 0.32), V(x, -0.1, 0.32), V(x, -0.1, 0.26)], 0.014, "metal_bare", n=6, kind="raw")
                box((x - 0.012, -0.02, 0.32), (x + 0.012, 0.02, 0.42), ("guild_orange", "pipe_green", "metal_dark")[k], kind="raw")
    terminal((f1 - 0.4, cr + 0.3, 1.1), (-1, 0, 0))
    for (f, r) in ((f1 - 0.3, r0 + 1.1), (f1 - 0.25, r1 - 1.2), (cf - 0.5, r1 - 0.3), (cf + 2.0, r0 + 0.3), (f0 + 0.3, cr - 0.6)):
        for k in range(rng.randint(2, 4)):
            cyl((f + (k % 2) * 0.09, r + k * 0.08, 1.1), (f + (k % 2) * 0.09, r + k * 0.08, 1.22), 0.035, "glass", n=6, kind="raw")
    # The canopy: a ring of soffit hung between the four columns, with the bar's name on its faces.
    c0f, c1f, c0r, c1r = COLUMNS[0][0], COLUMNS[1][0], COLUMNS[0][1], COLUMNS[2][1]
    outer = [V(c0f - 0.3, c0r - 0.3, 2.75), V(c1f + 0.3, c0r - 0.3, 2.75), V(c1f + 0.3, c1r + 0.3, 2.75), V(c0f - 0.3, c1r + 0.3, 2.75)]
    inner = [V(f0 + d + 0.1, r0 + d + 0.1, 2.75), V(f1 - d - 0.1, r0 + d + 0.1, 2.75), V(f1 - d - 0.1, r1 - d - 0.1, 2.75), V(f0 + d + 0.1, r1 - d - 0.1, 2.75)]
    ring_frame(outer, inner, (0, 0, 0.4), "iron_dark", kind="hard")
    box((c0f - 0.34, c0r - 0.34, 3.0), (c1f + 0.34, c0r - 0.3, 3.15), "guild_orange", kind="raw")
    box((c0f - 0.34, c1r + 0.3, 3.0), (c1f + 0.34, c1r + 0.34, 3.15), "guild_orange", kind="raw")
    box((c1f + 0.3, c0r - 0.34, 3.0), (c1f + 0.34, c1r + 0.34, 3.15), "guild_orange", kind="raw")
    box((c0f - 0.34, c0r - 0.34, 3.0), (c0f - 0.3, c1r + 0.34, 3.15), "guild_orange", kind="raw")
    sign("THE SLAG POT", (c1f + 0.3, (c0r + c1r) / 2, 2.83), (1, 0, 0), 0.036, "slag_glow", depth=0.03)
    sign("THE SLAG POT", (c0f - 0.3, (c0r + c1r) / 2, 2.83), (-1, 0, 0), 0.036, "slag_glow", depth=0.03)
    sign("BAR", ((c0f + c1f) / 2, c1r + 0.3, 2.83), (0, 1, 0), 0.036, "slag_glow", depth=0.03)
    sign("BAR", ((c0f + c1f) / 2, c0r - 0.3, 2.83), (0, -1, 0), 0.036, "slag_glow", depth=0.03)
    # Lamps and a glass rack under the soffit, over the counters.
    for f in spread(f0 + 1.0, f1 - 1.0, 4):
        for r in (r0 + 0.2, r1 - 0.2):
            box((f - 0.25, r - 0.07, 2.71), (f + 0.25, r + 0.07, 2.75), "light_sodium", kind="raw")
    for r in spread(r0 + 1.2, r1 - 1.2, 3):
        for f in (f0 + 0.2, f1 - 0.2):
            box((f - 0.07, r - 0.25, 2.71), (f + 0.07, r + 0.25, 2.75), "light_sodium", kind="raw")
    for r in spread(r0 + 1.0, r1 - 1.0, 9):
        cyl((f1 - d - 0.3, r, 2.5), (f1 - d - 0.3, r, 2.64), 0.035, "glass", n=6, kind="raw")
    box((f1 - d - 0.36, r0 + 0.8, 2.64), (f1 - d - 0.24, r1 - 0.8, 2.67), "metal_dark", kind="raw")
    for f in (f1 - d - 0.3,):
        for r in (r0 + 0.8, r1 - 0.8):
            cyl((f, r, 2.67), (f, r, 2.75), 0.012, "metal_dark", n=5, kind="raw")
    note_light("bar", (cf + 1.8, cr, 2.5), (1.0, 0.72, 0.42), 30000, 11.0)
    # Stools on three sides.
    for r in spread(r0 + 0.6, r1 - 0.6, 4):
        props.stool((f1 + 0.48, r, 0.0))
    side_f = spread(f0 + 1.0, f1 - 0.9, 4)
    for k, f in enumerate(side_f):
        if k != 2:
            props.stool((f, r1 + 0.48, 0.0))            # the gap is where somebody leans
        props.stool((f, r0 - 0.48, 0.0))
    note_spot("bartender", (f1 - d - 0.75, cr + 0.2, 0.0), (1, 0, 0), "stand", "behind the Slag Pot's counter, in the island bar, facing the airlocks")
    stool_r = spread(r0 + 0.6, r1 - 0.6, 4)[1]
    note_spot("traveller", (f1 + 0.48, stool_r, 0.0), (-1, 0, 0), "sit", "on a bar stool at the Slag Pot (seat top 0.74 above the floor), facing the bar")
    note_spot("traveller", (side_f[2], r1 + 0.55, 0.0), (0, -1, 0), "lean", "leaning on the Slag Pot's counter, right-hand side")


# ----------------------------------------------------------------------------------------------
# The market along the left wall.
# ----------------------------------------------------------------------------------------------

def stall(name, theme, rng):
    """One market stall, built against the wall in the wall's frame: local F along the wall (centred),
    local R out into the room. Staff stand between the shelves and the counter; their way in is at the low-F end."""
    w = STALL_W / 2
    counter_r = 2.5
    for f in (-w, w):
        box((f - 0.05, 0.0, 0.0), (f + 0.05, counter_r + 0.4, 2.5), "iron_plate", kind="hard")
        box((f - 0.07, 0.0, 2.42), (f + 0.07, counter_r + 0.45, 2.52), "iron_dark", kind="trim")
        box((f - 0.062, 0.04, 1.0), (f + 0.062, counter_r + 0.36, 1.25), "guild_orange", kind="raw")
        box((f - 0.062, 0.04, 0.0), (f + 0.062, counter_r + 0.36, 0.14), "metal_dark", kind="raw")
        cbox((f - 0.05, 0.0, 0.0), (f + 0.05, counter_r + 0.4, 2.5), "wall")
    body, top = {"stores": ("iron_dark", "metal_bare"), "assay": ("iron_plate", "counter_top"), "provisions": ("cargo_rust", "counter_top")}[theme]
    with placed((-w + 1.0, counter_r, 0.0)):
        counter(2 * w - 1.05, height=0.95, depth=0.6, top=top, body=body, stripe="guild_orange" if theme != "provisions" else None)
    goods = {"stores": ("box", "box", "box"), "assay": ("ore", "ingot", "ingot", "box"), "provisions": ("tray", "bottle", "tray", "bottle")}[theme]
    with placed((-w + 0.15, 0.0, 0.0)):
        shelves(2 * w - 0.3, rng, goods=goods, depth=0.42)
    # Goods on the counter.
    f = -w + 1.3
    while f < w - 0.7:
        kind = rng.choice(goods)
        if kind in ("tray", "ore"):
            box((f, counter_r - 0.26, 0.95), (f + 0.5, counter_r + 0.26, 1.03), "metal_dark", kind="trim")
            for i in range(3):
                for j in range(2):
                    ball((f + 0.09 + i * 0.16, counter_r - 0.1 + j * 0.2, 1.06), 0.075,
                         rng.choice(("ore", "ore", "rust", "rock_cut") if kind == "ore" else ("plant_green", "guild_orange", "hazard", "cargo_rust", "plant_green")), n=5, kind="raw")
            f += 0.66
        elif kind == "bottle":
            for i in range(rng.randint(2, 4)):
                bottle((f + i * 0.12, counter_r + rng.uniform(-0.15, 0.1), 0.95), rng)
            f += 0.62
        elif kind == "ingot":
            for k in range(rng.randint(2, 4)):
                prism([V(f, counter_r - 0.2, 0.95 + k * 0.07), V(f + 0.42, counter_r - 0.2, 0.95 + k * 0.07), V(f + 0.39, counter_r - 0.2, 1.01 + k * 0.07), V(f + 0.03, counter_r - 0.2, 1.01 + k * 0.07)],
                      (0, 0.24, 0), rng.choice(("metal_bare", "counter_top", "foil_gold")), kind="raw")
            f += 0.6
        else:
            wd = rng.uniform(0.35, 0.55)
            props.crate((f, counter_r - 0.22, 0.95), (f + wd, counter_r + 0.2, 0.95 + rng.uniform(0.2, 0.34)), rng.choice(("iron_plate", "pipe_green", "cargo_rust", "guild_orange")), collide=False, label=False)
            f += wd + 0.15
    terminal((w - 0.4, counter_r - 0.1, 0.95), (0, -1, 0))
    if theme == "assay":
        # a balance and a ticker of the day's prices
        cyl((0.2, counter_r, 0.95), (0.2, counter_r, 1.45), 0.02, "counter_top", n=6, kind="raw")
        box((-0.15, counter_r - 0.012, 1.42), (0.55, counter_r + 0.012, 1.45), "counter_top", kind="raw")
        for x in (-0.12, 0.52):
            cyl((x, counter_r, 1.2), (x, counter_r, 1.22), 0.12, "counter_top", n=10, kind="raw")
            cyl((x, counter_r, 1.22), (x, counter_r, 1.42), 0.006, "metal_dark", n=4, kind="raw")
    # The fascia over the counter with the stall's name, and a roof of ribbed sheet (or canvas) back to the wall.
    box((-w - 0.07, counter_r + 0.25, 2.5), (w + 0.07, counter_r + 0.45, 3.05), "iron_dark", kind="hard")
    box((-w, counter_r + 0.45, 2.52), (w, counter_r + 0.47, 2.6), "guild_orange", kind="raw")
    sign(name, (0.0, counter_r + 0.45, 2.68), (0, 1, 0), 0.042, "sign_glow", depth=0.03)
    roof = "fabric_awning" if theme == "provisions" else "rust"
    hexa([V(-w, 0.0, 3.5), V(w, 0.0, 3.5), V(w, counter_r + 0.3, 3.02), V(-w, counter_r + 0.3, 3.02),
          V(-w, 0.0, 3.54), V(w, 0.0, 3.54), V(w, counter_r + 0.3, 3.06), V(-w, counter_r + 0.3, 3.06)], roof, kind="trim")
    if theme != "provisions":
        for k in range(16):
            x = lerp(-w + 0.2, w - 0.2, k / 15)
            hexa([V(x - 0.05, 0.0, 3.54), V(x + 0.05, 0.0, 3.54), V(x + 0.05, counter_r + 0.3, 3.06), V(x - 0.05, counter_r + 0.3, 3.06),
                  V(x - 0.05, 0.0, 3.58), V(x + 0.05, 0.0, 3.58), V(x + 0.05, counter_r + 0.3, 3.10), V(x - 0.05, counter_r + 0.3, 3.10)], roof, kind="raw")
    box((-1.2, counter_r - 0.5, 2.42), (1.2, counter_r - 0.3, 2.5), "iron_dark", kind="raw")
    box((-1.1, counter_r - 0.48, 2.38), (1.1, counter_r - 0.32, 2.42), "light_sodium", kind="raw")


def market(rng):
    for index, (f, name, theme) in enumerate(STALLS):
        with on_wall((f, HALL_R0, 0.0), (0, 1, 0)):
            stall(name, theme, random.Random(80 + index))
        note_spot("trader", (f + 0.4, HALL_R0 + 1.35, 0.0), (0, 1, 0), "stand",
                  {"stores": "behind the Guild Stores' counter in the market", "assay": "the assayer, behind the ore exchange's counter in the market",
                   "provisions": "behind the provisions stall's counter in the market"}[theme])
    note_light("market", (4.0, HALL_R0 + 4.4, 3.4), (1.0, 0.80, 0.52), 55000, 18.0)
    # The stores corner aft of the last stall, under the gallery's edge: crates, drums, a hand truck.
    f0 = STALLS[-1][0] - STALL_W / 2 - 0.4
    props.crate((GAL_F + 0.3, HALL_R0 + 0.3, 0.0), (GAL_F + 1.6, HALL_R0 + 1.5, 1.0), "iron_plate")
    props.crate((GAL_F + 0.4, HALL_R0 + 0.4, 1.0), (GAL_F + 1.4, HALL_R0 + 1.4, 1.8), "guild_orange", collide=False)
    props.crate((GAL_F + 1.9, HALL_R0 + 0.3, 0.0), (GAL_F + 3.1, HALL_R0 + 1.6, 0.8), "cargo_rust")
    cbox((GAL_F + 0.3, HALL_R0 + 0.3, 1.0), (GAL_F + 1.6, HALL_R0 + 1.5, 1.8), "prop")
    for f, r, slot in ((GAL_F + 0.6, HALL_R0 + 2.2, "guild_orange"), (GAL_F + 1.3, HALL_R0 + 2.4, "pipe_green"), (f0 - 0.5, HALL_R0 + 0.6, "rust")):
        props.drum((f, r, 0.0), slot=slot)
    with placed((GAL_F + 2.6, HALL_R0 + 3.6, 0.0), forward=(1, 0.25, 0)):
        for r in (-0.3, 0.3):
            cyl((0.0, r - 0.04, 0.12), (0.0, r + 0.04, 0.12), 0.12, "rubber", n=8, kind="raw")
            pipe([V(0.0, r, 0.12), V(0.1, r, 0.2), V(0.55, r, 1.3)], 0.02, "guild_orange", n=5, kind="raw")
        box((-0.28, -0.32, 0.03), (0.06, 0.32, 0.06), "metal_dark", kind="trim")
        props.crate((-0.26, -0.28, 0.06), (0.1, 0.28, 0.66), "iron_plate", collide=False, label=False)
        cbox((-0.3, -0.34, 0.0), (0.6, 0.34, 1.3), "prop")
    note_spot("worker", (GAL_F + 3.6, HALL_R0 + 3.6, 0.0), (-1, -0.3, 0), "stand", "a porter with a hand truck by the stores corner, under the gallery")


# ----------------------------------------------------------------------------------------------
# The port office and the shipyard's desk.
# ----------------------------------------------------------------------------------------------

def port_office(rng):
    f0, r0 = OFFICE_F, OFFICE_R
    f1, r1 = HALL_F1, HALL_R1
    top = 3.0
    door = 1.15                                   # the staff door, at the right wall
    # The counter wall along R = r0: a counter with glass over it and an open hatch in the middle.
    with placed((f1 - 0.2, r0, 0.0), forward=(-1, 0, 0)):          # local R = -R: customers out in the concourse
        counter(f1 - f0 - 0.2, height=1.05, depth=0.7, top="metal_bare", body="iron_dark", stripe="guild_orange")
    hatch = (16.6, 18.6)
    for a, b in ((f0, hatch[0]), (hatch[1], f1)):
        box((a, r0 - 0.02, 1.05), (b, r0 + 0.02, 2.5), "glass", kind="raw")
    for f in (f0 + 0.06, hatch[0], hatch[1], f1 - 0.06):
        box((f - 0.06, r0 - 0.07, 1.05), (f + 0.06, r0 + 0.07, 2.5), "iron_dark", kind="trim")
    box((f0, r0 - 0.2, 2.5), (f1, r0 + 0.2, top), "iron_dark", kind="hard")
    box((f0, r0 - 0.22, 2.52), (f1, r0 - 0.2, 2.6), "guild_orange", kind="raw")
    sign("PORT OFFICE", ((f0 + f1) / 2, r0 - 0.2, 2.67), (0, -1, 0), 0.036, "sign_glow", depth=0.03)
    cbox((f0, r0 - 0.4, 0.0), (f1, r0 + 0.4, top), "wall")
    sign("BERTHS - CUSTOMS - DUES", ((f0 + f1) / 2, r0 - 0.36, 0.45), (0, -1, 0), 0.03, "pad_paint", depth=0.006)
    # The end wall along F = f0, with the staff door at the right wall.
    box((f0 - 0.07, r0, 0.0), (f0 + 0.07, r1 - door, 1.05), "iron_plate", kind="hard")
    box((f0 - 0.02, r0, 1.05), (f0 + 0.02, r1 - door, 2.5), "glass", kind="raw")
    for r in (r0, (r0 + r1 - door) / 2, r1 - door):
        box((f0 - 0.07, r - 0.06, 0.0 if r > r0 else 1.05), (f0 + 0.07, r + 0.06, 2.5), "iron_dark", kind="trim")
    box((f0 - 0.2, r0 - 0.2, 2.5), (f0 + 0.2, r1, top), "iron_dark", kind="hard")
    cbox((f0 - 0.1, r0, 0.0), (f0 + 0.1, r1 - door, top), "wall")
    cbox((f0 - 0.1, r1 - door, 2.5), (f0 + 0.1, r1, top), "wall")
    board_sign("STAFF", (f0 - 0.2, r1 - door / 2, 2.62), (-1, 0, 0), 0.03, slot="pad_paint", margin=0.08, thick=0.02)
    # A lid over the booth with a lamp trough, and what is inside: desks, screens, a berth board, lockers, a chair.
    box((f0 - 0.2, r0 - 0.2, top), (f1, r1, top + 0.12), "iron_plate", kind="hard")
    for f in (15.0, 19.5):
        strip_lamp((f - 0.9, r0 + 2.9, 0.0), (f + 0.9, r0 + 3.2, top), slot="light_white")
    note_light("port_office", (17.5, r0 + 2.5, 2.6), (1.0, 0.92, 0.8), 30000, 10.0)
    for f in (15.0, 17.6, 20.2):
        terminal((f, r0 + 0.12, 1.05), (0, 1, 0))
    box((18.8, r0 + 0.02, 1.05), (19.5, r0 + 0.3, 1.09), "pad_paint", kind="raw")
    for f in (15.6, 18.6):
        with on_wall((f, r1 - 0.03, 1.5), (0, -1, 0)):
            props.wall_screen(2.4, 1.3, rows=6, rng=rng)
    with on_wall((21.0, r1 - 0.03, 1.2), (0, -1, 0)):
        box((-0.7, 0.0, 0.0), (0.7, 0.05, 1.7), "decal_dark", kind="raw")
        for k in range(6):
            box((-0.6, 0.05, 0.12 + k * 0.26), (0.6, 0.06, 0.3 + k * 0.26), "screen" if k % 3 == 0 else ("light_green" if k % 3 == 1 else "light_amber"), kind="raw")
    box((f0 + 0.3, r1 - 0.55, 0.0), (f0 + 2.6, r1 - 0.03, 1.1), "iron_plate", kind="hard")
    for k in range(4):
        box((f0 + 0.34 + k * 0.57, r1 - 0.57, 0.08), (f0 + 0.86 + k * 0.57, r1 - 0.55, 1.04), "iron_dark", kind="trim")
    cbox((f0 + 0.3, r1 - 0.57, 0.0), (f0 + 2.6, r1, 1.1), "prop")
    props.chair((19.4, r0 + 1.9, 0.0), (-0.3, -1, 0))
    note_spot("dock_master", (17.6, r0 + 1.15, 0.0), (0, -1, 0), "stand", "behind the port office's counter, at its open hatch, in the front right-hand corner of the concourse")


def nozzle_stand():
    """A thruster bell on a work stand: origin under its middle."""
    for f in (-0.7, 0.7):
        for r in (-0.5, 0.5):
            box((f - 0.04, r - 0.04, 0.0), (f + 0.04, r + 0.04, 0.9), "hazard", kind="trim")
    box((-0.8, -0.6, 0.86), (0.8, 0.6, 0.92), "iron_dark", kind="trim")
    revolve((-0.75, 0.0, 1.5), (1, 0, 0), [(0.0, 0.2), (0.3, 0.26), (0.5, 0.22), (0.8, 0.3), (1.5, 0.55), (1.5, 0.5), (0.8, 0.25), (0.5, 0.17), (0.5, 0.0)], "rust", n=14, kind="round")
    revolve((-0.3, 0.0, 1.5), (1, 0, 0), [(0.0, 0.3), (0.08, 0.3), (0.08, 0.24), (0.0, 0.24)], "metal_bare", n=14, kind="raw", loop=True)
    for f in (-0.45, 0.35):
        box((f - 0.04, -0.4, 0.92), (f + 0.04, 0.4, 1.28), "iron_dark", kind="raw")
    cbox((-0.8, -0.6, 0.0), (0.8, 0.6, 2.0), "prop")


def yard_desk(rng):
    """The shipyard's desk on the right wall, aft of the side door: wall frame, local F runs aft, local R out into the room."""
    w = 5.0
    counter_r = 3.5
    for f in (-w, w):
        box((f - 0.05, 0.0, 0.0), (f + 0.05, counter_r + 0.4, 2.5), "iron_plate", kind="hard")
        box((f - 0.07, 0.0, 2.42), (f + 0.07, counter_r + 0.45, 2.52), "iron_dark", kind="trim")
        box((f - 0.062, 0.04, 1.0), (f + 0.062, counter_r + 0.36, 1.25), "guild_orange", kind="raw")
        box((f - 0.062, 0.04, 0.0), (f + 0.062, counter_r + 0.36, 0.14), "metal_dark", kind="raw")
        cbox((f - 0.05, 0.0, 0.0), (f + 0.05, counter_r + 0.4, 2.5), "wall")
    with placed((-w + 1.0, counter_r, 0.0)):
        counter(2 * w - 1.05, height=1.0, depth=0.65, top="metal_bare", body="iron_dark", stripe="hazard")
    text("STAFF ONLY", (-w - 0.05, 1.9, 1.5), (0, 1, 0), (0, 0, 1), 0.035, "pad_paint", depth=0.008, sink=0.004)
    sign("SHIPYARD", (0.0, counter_r + 0.33, 0.42), (0, 1, 0), 0.035, "pad_paint", depth=0.006)
    # The back wall: a tool board, parts racks, a ship's plan on a screen.
    box((-4.6, 0.02, 1.0), (-1.4, 0.06, 2.3), "iron_dark", kind="raw")
    for k in range(9):
        box((-4.4 + k * 0.34, 0.06, 1.35 + (k % 3) * 0.15), (-4.3 + k * 0.34, 0.09, 2.05), "metal_bare", kind="raw")
    for k in range(4):
        revolve((-4.3 + k * 0.7, 0.09, 1.2), (0, 1, 0), [(0.0, 0.11), (0.02, 0.11), (0.02, 0.07), (0.0, 0.07)], "guild_orange", n=8, kind="raw", loop=True)
    with placed((-1.1, 0.0, 0.0)):
        shelves(3.2, rng, levels=(0.5, 1.1, 1.7, 2.2), depth=0.5, goods=("box", "box", "ingot"))
    with on_wall((3.6, 0.03, 1.2), (0, 1, 0)):
        props.wall_screen(1.9, 1.3, rows=5, rng=rng)
    with placed((-4.4, 0.6, 0.0)):
        sdeck.tool_chest(1.2)
    with placed((2.4, 1.5, 0.0), forward=(1, 0.2, 0)):
        nozzle_stand()
    for f in (-1.5, 1.0, 3.2):
        terminal((f, counter_r - 0.1, 1.0), (0, -1, 0))
    box((-0.4, counter_r - 0.25, 1.0), (0.4, counter_r + 0.2, 1.03), "rubber", kind="raw")
    cyl((-0.1, counter_r - 0.05, 1.03), (0.2, counter_r + 0.05, 1.03 + 0.06), 0.03, "metal_bare", n=6, kind="raw")
    # The fascia, the name in lights, a chain hoist on a beam over the yard's floor.
    box((-w - 0.07, counter_r + 0.25, 2.5), (w + 0.07, counter_r + 0.45, 3.2), "iron_dark", kind="hard")
    with placed((-w, counter_r + 0.46, 2.5), forward=(1, 0, 0), up=(0, 1, 0)):
        stripes(2 * w, 0.14, thick=0.006, pitch=0.3, sink=0.0)
    sign("SHIPYARD", (0.0, counter_r + 0.45, 2.74), (0, 1, 0), 0.05, "sign_glow", depth=0.03)
    ibeam(V(2.4, 0.0, 3.6), V(2.4, counter_r + 0.3, 3.6), 0.16, 0.24, "guild_orange", kind="trim")
    box((2.25, 1.3, 3.3), (2.55, 1.7, 3.48), "iron_dark", kind="trim")
    cyl((2.4, 1.5, 3.3), (2.4, 1.5, 2.25), 0.012, "metal_dark", n=4, kind="raw")
    box((2.36, 1.46, 2.15), (2.44, 1.54, 2.25), "hazard", kind="raw")
    box((-1.6, counter_r - 0.7, 2.6), (1.6, counter_r - 0.5, 2.68), "iron_dark", kind="raw")
    box((-1.5, counter_r - 0.68, 2.56), (1.5, counter_r - 0.52, 2.6), "light_sodium", kind="raw")
    box((-w, counter_r - 0.9, 2.62), (w, counter_r - 0.8, 2.7), "iron_dark", kind="raw")
    for f in (-w + 0.1, w - 0.1):
        box((f - 0.04, counter_r - 0.9, 2.62), (f + 0.04, counter_r + 0.3, 2.7), "iron_dark", kind="raw")


def services(rng):
    port_office(rng)
    s_f, s_half, _ = DOOR_S
    centre_f = -5.2
    with on_wall((centre_f, HALL_R1, 0.0), (0, -1, 0)):
        yard_desk(rng)
    note_spot("mechanic", (centre_f - 0.3, HALL_R1 - 2.35, 0.0), (0, -1, 0), "stand", "behind the shipyard's desk on the concourse's right wall")
    note_light("shipyard", (centre_f, HALL_R1 - 2.6, 2.3), (1.0, 0.80, 0.52), 30000, 11.0)
    # Lockers on the right wall between the side door and the port office.
    f0 = s_f + s_half + 0.9
    count = int((OFFICE_F - 0.5 - f0) / 0.55)
    for k in range(count):
        a = f0 + k * 0.55
        box((a + 0.01, HALL_R1 - 0.5, 0.0), (a + 0.54, HALL_R1 - 0.03, 1.95), "iron_plate" if k % 4 else "guild_orange", kind="hard")
        box((a + 0.38, HALL_R1 - 0.52, 0.9), (a + 0.46, HALL_R1 - 0.5, 1.1), "metal_bare", kind="raw")
        box((a + 0.1, HALL_R1 - 0.515, 1.55), (a + 0.44, HALL_R1 - 0.5, 1.75), "iron_dark", kind="raw")
    cbox((f0, HALL_R1 - 0.52, 0.0), (f0 + count * 0.55, HALL_R1, 1.95), "prop")


# ----------------------------------------------------------------------------------------------
# Seats, boards, banners and the rest.
# ----------------------------------------------------------------------------------------------

def vending(slot="guild_orange"):
    """A vending machine against a wall: wall frame, centred on local F."""
    box((-0.5, 0.0, 0.0), (0.5, 0.7, 1.95), slot, kind="hard")
    box((-0.42, 0.7, 0.75), (0.2, 0.715, 1.8), "glass", kind="raw")
    box((-0.42, 0.68, 0.75), (0.2, 0.7, 1.8), "window_lit", kind="raw")
    box((0.26, 0.7, 1.2), (0.44, 0.715, 1.6), "screen", kind="raw")
    box((-0.4, 0.7, 0.25), (0.2, 0.72, 0.5), "decal_dark", kind="raw")
    cbox((-0.5, 0.0, 0.0), (0.5, 0.72, 1.95), "prop")


def viewer():
    """A coin telescope on a post: it looks along local F. Origin at the foot of the post."""
    cyl((0, 0, 0), (0, 0, 1.25), 0.05, "iron_dark", n=8, kind="raw")
    revolve((0, 0, 0), (0, 0, 1), [(0.0, 0.2), (0.04, 0.2), (0.07, 0.06)], "iron_dark", n=10, kind="raw")
    box((-0.12, -0.1, 1.25), (0.12, 0.1, 1.33), "guild_orange", kind="trim")
    for r in (-0.07, 0.07):
        cyl((-0.22, r, 1.42), (0.3, r, 1.46), 0.055, "iron_plate", n=8, kind="raw")
        cyl((0.3, r, 1.46), (0.34, r, 1.463), 0.06, "glass", n=8, kind="raw")
    cbox((-0.2, -0.2, 0.0), (0.3, 0.2, 1.5), "prop")


def furnishings(rng):
    a_r, a_half, _ = DOOR_A
    b_r, b_half, _ = DOOR_B
    # Benches under the front wall's slits, facing into the room.
    for r0 in (-12.7, -6.5):
        with placed((HALL_F1 - 0.42, r0, 0.0), forward=(0, 1, 0)):
            props.bench(2.6)
    note_spot("traveller", (HALL_F1 - 0.42, -11.4, 0.0), (-1, 0, 0), "sit", "on a bench under the front wall's windows, facing into the concourse (seat top 0.47 above the floor)")
    note_spot("traveller", (HALL_F1 - 0.42, -5.2, 0.0), (-1, 0, 0), "sit", "on a bench under the front wall's windows, between the two airlocks (seat top 0.47 above the floor)")
    # Benches against the gallery's retaining wall, between the ramps, facing forward.
    for r0 in (-6.2, 5.2):
        with placed((GAL_F + 0.42, r0, 0.0), forward=(0, -1, 0)):
            props.bench(2.6)
    note_spot("traveller", (GAL_F + 0.42, -7.5, 0.0), (1, 0, 0), "sit", "on a bench below the gallery's balustrade, facing the bar (seat top 0.47 above the floor)")
    # The arrivals board hung from the roof inside the main airlock, and the watch under it.
    hang_board((14.6, a_r + 2.0, 3.7), (1, 0, 0), 6.4, 1.5, rng, rows=6)
    sign("BERTHS - ARRIVALS", (14.6 + 0.08, a_r + 2.0, 5.32), (1, 0, 0), 0.05, "sign_glow", depth=0.03)
    box((14.5, a_r - 1.3, 5.22), (14.6, a_r + 5.3, 5.82), "decal_dark", kind="raw")
    note_spot("traveller", (18.2, a_r + 4.6, 0.0), (-1, 0, 0), "stand", "reading the arrivals board inside the main airlock")
    note_spot("guard", (HALL_F1 - 2.3, b_r + b_half + 1.4, 0.0), (-1, 0.3, 0), "stand", "the watch inside the second airlock")
    # Vending machines and a water point in the front left-hand corner; a fire point by each airlock.
    for f, slot in ((17.0, "guild_orange"), (18.3, "pipe_green"), (19.6, "iron_plate")):
        with on_wall((f, HALL_R0 + 0.03, 0.0), (0, 1, 0)):
            vending(slot)
    for r in (a_r - a_half - 1.3, b_r + b_half + 1.2):
        with on_wall((HALL_F1 - 0.03, r, 0.0), (-1, 0, 0)):
            box((-0.3, 0.0, 0.7), (0.3, 0.2, 1.7), "guild_orange", kind="hard")
            box((-0.24, 0.2, 0.78), (0.24, 0.21, 1.62), "glass", kind="raw")
            cyl((0.0, 0.1, 0.82), (0.0, 0.1, 1.5), 0.08, "light_red", n=8, kind="raw")
            cbox((-0.3, 0.0, 0.0), (0.3, 0.2, 1.7), "prop")
    # Banners in the Guild's orange hung between the trusses down the middle of the room.
    for f, r in ((13.0, -2.0), (-9.0, -2.0), (13.0, -10.0), (-9.0, 6.0)):
        box((f - 0.04, r - 1.0, 6.35), (f + 0.04, r + 1.0, 6.43), "iron_dark", kind="raw")
        box((f - 0.012, r - 0.9, 3.6), (f + 0.012, r + 0.9, 6.35), "fabric_awning", kind="raw")
        box((f - 0.02, r - 0.95, 3.52), (f + 0.02, r + 0.95, 3.6), "iron_dark", kind="raw")
        for cable_r in (r - 0.9, r + 0.9):
            cyl((f, cable_r, 6.43), (f, cable_r, CEIL), 0.012, "metal_dark", n=4, kind="raw")
        for facing in ((1, 0, 0), (-1, 0, 0)):
            with on_wall((f + facing[0] * 0.013, r, 5.2), facing):
                emblem(1.3, slot="pad_paint", ring="iron_dark", thick=0.008)
    # The Guild's mark, big, on the left wall over the market; a clock of the watch over the port office.
    with on_wall((4.0, HALL_R0 + 0.24, 5.55), (0, 1, 0)):
        disc = [V(math.cos(2 * math.pi * k / 24) * 1.55, -0.04, math.sin(2 * math.pi * k / 24) * 1.55) for k in range(24)]
        prism(disc, (0, 0.04, 0), "decal_dark", kind="raw")
        emblem(2.6, thick=0.04)
    board_sign("RINGERS GUILD", (4.0, HALL_R0 + 0.2, 3.72), (0, 1, 0), 0.06, slot="guild_orange", margin=0.1, thick=0.05)
    # Crates and drums stood about.
    props.crate_stack((15.1, HALL_R0 + 0.4, 0.0), rng, cols=1, rows=2, levels=2, size=(1.0, 0.9, 0.8), slots=("iron_plate", "guild_orange", "rust"))
    props.crate_stack((OFFICE_F - 2.6, OFFICE_R + 1.0, 0.0), rng, cols=2, rows=1, levels=2, size=(1.0, 0.9, 0.7), slots=("iron_plate", "pipe_green", "rust"))
    for f, r in ((GAL_F + 0.5, HALL_R1 - 0.6), (GAL_F + 1.2, HALL_R1 - 0.5)):
        props.drum((f, r, 0.0), slot="rust")


def gallery(rng):
    u = GAL_U
    # A lean rail along the windows, on stanchions.
    f = BACK_F + 0.75
    rail_run(V(f, BACK_WIN[0] + 0.3, u), V(f, BACK_WIN[1] - 0.3, u), height=1.08, post_gap=2.2, kick=False, mid=False)
    # Benches facing the view, viewers at the rail.
    for r0 in (-17.5, -3.3, 11.0):
        with placed((-18.3, r0, u), forward=(0, 1, 0)):
            props.bench(2.6, back=False)             # backless: people come to them from behind
    note_spot("traveller", (-18.3, -16.2, u), (-1, 0, 0), "sit", "on a gallery bench, facing the quarry through the windows (seat top 0.47 above the gallery's floor)")
    note_spot("traveller", (-18.3, 12.3, u), (-1, 0, 0), "sit", "on a gallery bench, facing the smelter through the windows (seat top 0.47 above the gallery's floor)")
    for r, turn in ((-9.0, (-1, -0.25, 0)), (6.5, (-1, 0.5, 0))):
        with placed((f + 0.5, r, u), forward=turn):
            viewer()
    note_spot("traveller", (f + 0.45, 3.0, u), (-1, 0, 0), "lean", "leaning on the rail at the gallery's windows, watching the smelter")
    note_spot("traveller", (GAL_F - 0.6, -19.5, u), (1, 0, 0), "lean", "leaning on the gallery's balustrade, looking down the concourse")
    note_spot("guard", (-14.2, 17.6, u), (0.7, -0.7, 0), "stand", "the gallery watch, in its right-hand corner")
    # A diagram of the works on the left wall, with a plinth of ore samples under it.
    with on_wall((-17.0, HALL_R0 + 0.03, u + 1.3), (0, 1, 0)):
        box((-2.3, 0.0, -0.1), (2.3, 0.05, 2.5), "decal_dark", kind="raw")
        box((-2.4, 0.0, -0.2), (2.4, 0.03, 2.6), "iron_dark", kind="raw")
        # the stack, the hoppers, the rock: a picture made of blocks
        box((-1.9, 0.05, 0.2), (-0.6, 0.07, 1.4), "rock_cut", kind="raw")
        box((-0.4, 0.05, 0.2), (0.1, 0.07, 0.9), "guild_orange", kind="raw")
        box((0.3, 0.05, 0.2), (0.8, 0.07, 1.7), "rust", kind="raw")
        box((0.42, 0.05, 1.7), (0.68, 0.07, 2.3), "iron_plate", kind="raw")
        box((0.47, 0.07, 2.2), (0.63, 0.08, 2.3), "slag_glow", kind="raw")
        box((1.0, 0.05, 0.2), (2.0, 0.07, 0.5), "pipe_green", kind="raw")
        box((-1.9, 0.05, 0.05), (2.0, 0.07, 0.12), "screen", kind="raw")
    sign("THE WORKS", (-17.0, HALL_R0 + 0.09, u + 4.0), (0, 1, 0), 0.05, "sign_glow", depth=0.03)
    box((-18.2, HALL_R0 + 0.3, u), (-15.8, HALL_R0 + 1.1, u + 0.9), "iron_dark", kind="hard")
    box((-18.25, HALL_R0 + 0.25, u + 0.9), (-15.75, HALL_R0 + 1.15, u + 0.94), "counter_top", kind="hard")
    for k in range(5):
        boulder_f = -17.9 + k * 0.48
        ball((boulder_f, HALL_R0 + 0.7, u + 1.06), 0.13 + 0.03 * (k % 2), ("ore", "rock_cut", "rust", "ore", "metal_bare")[k], n=6, kind="raw")
    cbox((-18.25, HALL_R0 + 0.25, u), (-15.75, HALL_R0 + 1.15, u + 1.2), "prop")
    # A vending machine and a planter of something hardy at the right-hand end.
    with on_wall((-13.3, HALL_R0 + 0.03, u), (0, 1, 0)):
        vending("iron_plate")
    props.planter((GAL_F - 1.1, 0.0, u), (GAL_F - 0.5, 2.6, u + 0.5), rng, plants=3, tall=0.8, slot="iron_dark")
    props.planter((GAL_F - 1.1, -9.6, u), (GAL_F - 0.5, -7.0, u + 0.5), rng, plants=3, tall=0.9, slot="iron_dark")


# ----------------------------------------------------------------------------------------------
# Outside.
# ----------------------------------------------------------------------------------------------

def outside(rng):
    a_r, a_half, a_h = DOOR_A
    b_r, b_half, b_h = DOOR_B
    s_f, s_half, s_h = DOOR_S
    front = FACADE_F
    # The front wall: plates between the openings, an orange band, the name.
    cuts = sorted([(a_r - a_half - 0.7, a_r + a_half + 0.7), (b_r - b_half - 0.6, b_r + b_half + 0.6)] + [(c - SLIT_HALF - 0.14, c + SLIT_HALF + 0.14) for c in SLITS])
    cursor = LEFT_R
    for a, b in cuts + [(RIGHT_R, RIGHT_R)]:
        if a - cursor > 0.3:
            clad([V(front, cursor, 0.03), V(front, a, 0.03), V(front, a, 4.9), V(front, cursor, 4.9)], (1, 0, 0), rng, slot="iron_plate", alt=(("iron_dark", 0.14), ("rust", 0.07)),
                 max_size=2.6, min_size=1.2, height=0.05, gap=0.03, sink=0.03, kind="plate")
        cursor = b
    for c in SLITS:
        for u0, u1 in ((0.03, SLIT_SILL - 0.14), (SLIT_HEAD + 0.14, 4.9)):
            clad([V(front, c - SLIT_HALF - 0.14, u0), V(front, c + SLIT_HALF + 0.14, u0), V(front, c + SLIT_HALF + 0.14, u1), V(front, c - SLIT_HALF - 0.14, u1)], (1, 0, 0), rng,
                 slot="iron_plate", alt=(), grid=(1, 1), height=0.05, gap=0.03, sink=0.03, kind="plate")
    clad([V(front, LEFT_R, 4.9), V(front, RIGHT_R, 4.9), V(front, RIGHT_R, 5.7), V(front, LEFT_R, 5.7)], (1, 0, 0), rng, slot="guild_orange", alt=(), grid=(12, 1), height=0.07, gap=0.03, sink=0.03, kind="plate", vary=0.0)
    plate_face([V(front, LEFT_R, 5.7), V(front, RIGHT_R, 5.7), V(front, RIGHT_R, ROOF_U), V(front, LEFT_R, ROOF_U)], (1, 0, 0), rng, max_size=4.5, min_size=2.0, height=0.06, gap=0.04)
    sign("RINGERS GUILD REFINERY", (front + 0.07, -5.5, 6.6), (1, 0, 0), 0.17, "pad_paint", depth=0.06)
    with on_wall((front + 0.07, 12.5, 7.3), (1, 0, 0)):
        emblem(2.8, thick=0.05)
    # The airlocks from outside: a deep portal, the blast door's leaves run back each side, a canopy with lamps.
    for c, half, h, name in ((a_r, a_half, a_h, "AIRLOCK 1"), (b_r, b_half, b_h, "AIRLOCK 2")):
        grow = 0.7 if half > 2 else 0.6
        outer = [V(front, c - half - grow, 0.0), V(front, c - half - grow, h + grow), V(front, c + half + grow, h + grow), V(front, c + half + grow, 0.0)]
        inner = [V(front, c - half, 0.0), V(front, c - half, h), V(front, c + half, h), V(front, c + half, 0.0)]
        ring_frame(outer, inner, (0.5, 0, 0), "iron_dark", kind="hard", closed=False)
        for side in (-1, 1):
            cbox((front, c + side * (half + grow / 2) - grow / 2, 0.0), (front + 0.5, c + side * (half + grow / 2) + grow / 2, h + grow), "wall")
            with on_wall((front + 0.5, c + side * (half + grow / 2), 0.0), (1, 0, 0)):
                for k in range(int(h / 0.5)):
                    if k % 2 == 0:
                        box((-grow / 2 + 0.04, 0.0, k * 0.5 + 0.05), (grow / 2 - 0.04, 0.012, k * 0.5 + 0.5), "hazard", kind="raw")
            # the leaf, slid open along the wall
            leaf0 = c + side * (half + grow) + (0.1 if side > 0 else -0.1 - half)
            box((front + 0.02, leaf0, 0.05), (front + 0.2, leaf0 + half, h), "guild_orange", kind="plate")
            for k in range(3):
                u = 0.4 + k * (h - 0.8) / 2
                box((front + 0.2, leaf0 + 0.1, u - 0.08), (front + 0.24, leaf0 + half - 0.1, u + 0.08), "iron_dark", kind="raw")
        cbox((front, c - half - grow, h), (front + 0.5, c + half + grow, h + grow), "wall")
        box((front, c - half - grow - 0.3, h + grow), (front + 2.2, c + half + grow + 0.3, h + grow + 0.25), "iron_dark", kind="hard")
        for r in (c - half - grow, c + half + grow):
            bar(V(front + 2.1, r, h + grow + 0.12), V(front + 0.1, r, h + grow + 1.8), 0.08, 0.08, "iron_dark", kind="raw")
        box((front + 0.5, c - half, h + grow - 0.05), (front + 2.0, c + half, h + grow), "light_sodium", kind="raw")
        board_sign(name, (front + 2.2, c, h + grow + 0.02), (1, 0, 0), 0.045, slot="sign_glow", margin=0.06, thick=0.03)
        note_light("airlock_canopy", (front + 1.6, c, h + grow - 0.5), (1.0, 0.80, 0.52), 45000, 16.0)
    # The right-hand wall, seen from the works deck: plates, the band, the side door's portal, lamps.
    for a, b, u0, u1 in ((BACK_F, SIDE_WIN[0] - 0.2, 0.03, 4.9), (SIDE_WIN[0] - 0.2, SIDE_WIN[1] + 0.2, 0.03, WIN_SILL - 0.1), (SIDE_WIN[1] + 0.2, s_f - s_half - 0.5, 0.03, 4.9),
                         (s_f - s_half - 0.5, s_f + s_half + 0.5, s_h + 1.4, 4.9), (s_f + s_half + 0.5, FACADE_F, 0.03, 4.9)):
        clad([V(a, RIGHT_R, u0), V(b, RIGHT_R, u0), V(b, RIGHT_R, u1), V(a, RIGHT_R, u1)], (0, 1, 0), rng, slot="iron_plate", alt=(("iron_dark", 0.14), ("rust", 0.07)),
             max_size=2.6, min_size=1.2, height=0.05, gap=0.03, sink=0.03, kind="plate")
    clad([V(BACK_F, RIGHT_R, 4.9), V(FACADE_F, RIGHT_R, 4.9), V(FACADE_F, RIGHT_R, 5.7), V(BACK_F, RIGHT_R, 5.7)], (0, 1, 0), rng, slot="guild_orange", alt=(), grid=(12, 1), height=0.07, gap=0.03, sink=0.03, kind="plate", vary=0.0)
    plate_face([V(BACK_F, RIGHT_R, 5.7), V(FACADE_F, RIGHT_R, 5.7), V(FACADE_F, RIGHT_R, ROOF_U), V(BACK_F, RIGHT_R, ROOF_U)], (0, 1, 0), rng, max_size=4.5, min_size=2.0, height=0.06, gap=0.04)
    outer = [V(s_f - s_half - 0.5, RIGHT_R, 0.0), V(s_f - s_half - 0.5, RIGHT_R, s_h + 0.5), V(s_f + s_half + 0.5, RIGHT_R, s_h + 0.5), V(s_f + s_half + 0.5, RIGHT_R, 0.0)]
    inner = [V(s_f - s_half, RIGHT_R, 0.0), V(s_f - s_half, RIGHT_R, s_h), V(s_f + s_half, RIGHT_R, s_h), V(s_f + s_half, RIGHT_R, 0.0)]
    ring_frame(outer, inner, (0, 0.3, 0), "iron_dark", kind="hard", closed=False)
    board_sign("CONCOURSE", (s_f, RIGHT_R + 0.3, s_h + 0.62), (0, 1, 0), 0.045, slot="sign_glow", margin=0.08, thick=0.03)
    for f in (s_f - s_half - 1.2, s_f + s_half + 1.2, 16.0, -26.0 + 2.0):
        bulkhead_lamp((f, RIGHT_R, 3.3), (0, 1, 0))
    # Left and back walls (from afar), the sill band under the gallery's windows.
    plate_face([V(BACK_F, LEFT_R, -1.2), V(FACADE_F, LEFT_R, -1.2), V(FACADE_F, LEFT_R, ROOF_U), V(BACK_F, LEFT_R, ROOF_U)], (0, -1, 0), rng, max_size=5.0, min_size=2.2, height=0.07)
    box((BACK_F + 0.5, LEFT_R - 0.1, 4.9), (FACADE_F - 0.5, LEFT_R, 5.7), "guild_orange", kind="raw")
    for u0, u1 in ((-1.2, WIN_SILL), (WIN_HEAD, ROOF_U)):
        plate_face([V(BACK_F, LEFT_R, u0), V(BACK_F, RIGHT_R, u0), V(BACK_F, RIGHT_R, u1), V(BACK_F, LEFT_R, u1)], (-1, 0, 0), rng, max_size=4.0, min_size=1.8, height=0.06)
    box((BACK_F - 0.1, LEFT_R + 0.5, 7.2), (BACK_F, RIGHT_R - 0.5, 8.0), "guild_orange", kind="raw")
    # The roof: plates, a parapet, plant, the station's name in lights along the front, an aerial mast.
    plate_face([V(BACK_F, LEFT_R, ROOF_U), V(FACADE_F, LEFT_R, ROOF_U), V(FACADE_F, RIGHT_R, ROOF_U), V(BACK_F, RIGHT_R, ROOF_U)], (0, 0, 1), rng, max_size=6.0, min_size=2.5, height=0.07)
    for lo, hi in (((BACK_F, LEFT_R, ROOF_U), (FACADE_F, LEFT_R + 0.4, ROOF_U + 0.8)), ((BACK_F, RIGHT_R - 0.4, ROOF_U), (FACADE_F, RIGHT_R, ROOF_U + 0.8)),
                   ((BACK_F, LEFT_R, ROOF_U), (BACK_F + 0.4, RIGHT_R, ROOF_U + 0.8)), ((FACADE_F - 0.4, LEFT_R, ROOF_U), (FACADE_F, RIGHT_R, ROOF_U + 0.8))):
        box(lo, hi, "iron_dark", kind="mass")
    for f, r, w, d, h in ((-16.0, -18.0, 7.0, 5.0, 2.6), (-2.0, 8.0, 6.0, 7.0, 2.0), (10.0, -16.0, 5.0, 6.0, 3.2)):
        box((f, r, ROOF_U), (f + w, r + d, ROOF_U + h), "iron_plate", kind="mass")
        grille((f + 0.4, r - 0.1, ROOF_U + 0.4), (f + w - 0.4, r, ROOF_U + h - 0.4), 2, slot="iron_dark", pitch=0.3)
        box((f + 0.4, r + 0.4, ROOF_U + h), (f + w - 0.4, r + d - 0.4, ROOF_U + h + 0.25), "iron_dark", kind="raw")
    for f, r in ((-8.0, -8.0), (-4.5, -8.0), (4.0, -6.0)):
        cyl((f, r, ROOF_U), (f, r, ROOF_U + 3.6), 0.9, "rust", n=12, kind="raw", radius1=0.7)
        revolve((f, r, ROOF_U + 3.6), (0, 0, 1), [(0.0, 0.95), (0.3, 0.95), (0.3, 0.6), (0.0, 0.6)], "iron_dark", n=12, kind="raw", loop=True)
    pipe_run([V(-12.0, 14.0, ROOF_U + 0.7), V(16.0, 14.0, ROOF_U + 0.7), V(16.0, RIGHT_R - 1.0, ROOF_U + 0.7)], 0.45, "iron_plate", n=8, flanges=6.0)
    cbox((BACK_F, LEFT_R, ROOF_U), (FACADE_F, RIGHT_R, ROOF_U + 0.8), "exterior")
    # The name: letters four metres high on a frame along the roof's front edge.
    pixel = 0.56
    width = text_width("ANCHORAGE", pixel)
    mid_r = (LEFT_R + RIGHT_R) / 2
    base = ROOF_U + 1.6
    for r in spread(mid_r - width / 2, mid_r + width / 2, 8):
        box((front - 1.4, r - 0.12, ROOF_U + 0.8), (front - 1.16, r + 0.12, base + 7 * pixel + 0.4), "iron_dark", kind="raw")
        bar(V(front - 1.3, r, base + 5 * pixel), V(front - 5.5, r, ROOF_U + 0.2), 0.16, 0.16, "iron_dark", kind="raw")
    for u in (base - 0.3, base + 3.5 * pixel, base + 7 * pixel + 0.3):
        box((front - 1.34, mid_r - width / 2 - 0.6, u - 0.1), (front - 1.22, mid_r + width / 2 + 0.6, u + 0.1), "iron_dark", kind="raw")
    text("ANCHORAGE", (front - 1.16, mid_r, base), (0, -1, 0), (0, 0, 1), pixel, "sign_glow", depth=0.18, sink=0.04)
    cbox((front - 1.5, mid_r - width / 2 - 0.6, ROOF_U), (front - 1.0, mid_r + width / 2 + 0.6, base + 7 * pixel + 0.4), "exterior")
    note_light("roof_sign", (front + 2.0, mid_r, base + 2.0), (1.0, 0.6, 0.15), 120000, 40.0)
    mast = V(BACK_F + 3.0, LEFT_R + 3.0, ROOF_U)
    lattice_mast(mast, 22.0, half=0.7)
    cyl(mast + V(0, 0, 22.0), mast + V(0, 0, 29.0), 0.08, "iron_dark", n=6, kind="raw")
    ball(mast + V(0, 0, 29.2), 0.3, "light_red", n=8, kind="raw")
    for u, radius in ((14.0, 1.6), (19.0, 1.1)):
        with placed(mast + V(-0.9, -0.6, u), forward=(0, 0, 1), up=(-0.7, -0.6, 0.3)):
            revolve((0, 0, 0), (0, 0, 1), [(0.0, 0.0), (radius * 0.08, radius * 0.5), (radius * 0.3, radius), (radius * 0.26, radius), (radius * 0.04, radius * 0.5), (-0.05, 0.0)], "iron_plate", n=14, kind="raw")
    kit.LIGHTS.append({"kind": "beacon_mast", "point": [round(mast[0], 2), round(mast[1], 2), ROOF_U + 29.4], "colour": [1.0, 0.1, 0.05], "lumens_suggested": 60000, "radius_m": 120.0})
    cbox((mast[0] - 0.7, mast[1] - 0.7, ROOF_U), (mast[0] + 0.7, mast[1] + 0.7, ROOF_U + 22.0), "exterior")


def build_hall(rng_of):
    with section("hall_shell"):
        shell(rng_of(71))
        windows(rng_of(72))
    with section("hall_floor"):
        floors(rng_of(73))
        gallery_edge(rng_of(74))
    with section("hall_structure"):
        structure(rng_of(75))
        lamps(rng_of(76))
    with section("hall_lining"):
        linings(rng_of(77))
    with section("bar"):
        slag_pot(rng_of(78))
    with section("market"):
        market(rng_of(79))
    with section("services"):
        services(rng_of(84))
    with section("furnishings"):
        furnishings(rng_of(85))
        gallery(rng_of(86))
    with section("hall_outside"):
        outside(rng_of(87))
    return {}
