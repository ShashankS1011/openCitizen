"""Tycho Deep's pressurised shell: the hall's drum and its glazed dome, the ring corridor under its
regolith mound, the four buried spokes, the boarding tubes, the arrivals corridor and its three
octagonal nodes, the spine, the modules off the ring (the mess, the hydroponics bay, the garage
overlook and four shut hab modules), the observation gallery and the surface airlock. Floors, walls,
roofs, doorways and their colliders; what stands in the rooms is in tycho_fitout.py."""

import math

from mathutils import Vector

import tycho_plan as plan
from tycho_kit import *                                         # noqa: F401,F403
from tycho_kit import TOP, Z, FLOORS

C = plan.HALL
HA, HN = plan.HALL_A, plan.HALL_N
RN, RI, RO, RW, RH = plan.RING_N, plan.RING_IN, plan.RING_OUT, plan.RING_WALL, plan.RING_H
DW, DH = plan.DOOR_W, plan.DOOR_H


def gaps_to_arcs(gaps):
    """[(azimuth, half angle)] of doorways -> the stretches of wall between them, as (az0, az1)."""
    gaps = sorted(gaps)
    arcs = []
    for index, (az, half) in enumerate(gaps):
        nxt_az, nxt_half = gaps[(index + 1) % len(gaps)]
        end = nxt_az - nxt_half + (360.0 if index == len(gaps) - 1 else 0.0)
        arcs.append((az + half, end))
    return arcs


def half_angle(half_width, apothem):
    return math.degrees(math.atan(half_width / apothem))


def wave(az, rng_phases, scale=1.0):
    a = math.radians(az)
    return scale * (0.5 * math.sin(3 * a + rng_phases[0]) + 0.3 * math.sin(7 * a + rng_phases[1]) + 0.2 * math.sin(13 * a + rng_phases[2]))


# ----------------------------------------------------------------------------------------------
# The hall: floor, drum, dome.
# ----------------------------------------------------------------------------------------------

def build_hall(rng):
    with section("hall_shell"):
        poly_disc(C, HN, HA, -0.3, TOP, "deck_pale", collide="floor")
        FLOORS.append({"name": "hall", "kind": "disc", "centre": list(C), "apothem": HA, "sides": HN, "top": TOP})
        door = half_angle(DW / 2, HA)
        arcs = gaps_to_arcs([(az, door) for az in (0.0, 90.0, 180.0, 270.0)])
        for az0, az1 in arcs:
            poly_wall(C, HN, HA, HA + plan.HALL_WALL, az0, az1, 0.0, plan.DRUM_H, "hab_white", inner="hab_white", collide="wall")
            poly_wall(C, HN, HA - 0.02, HA, az0, az1, TOP, 0.32, "hab_grey")                       # a skirting
            poly_wall(C, HN, HA - 0.03, HA - 0.02, az0, az1, 0.34, 0.38, "strip_blue")
        for az in (0.0, 90.0, 180.0, 270.0):
            poly_wall(C, HN, HA, HA + plan.HALL_WALL, az - door, az + door, DH, plan.DRUM_H, "hab_white", inner="hab_white", collide="wall")
            p = at(C, az, HA + plan.HALL_WALL / 2)
            portal((p[0], p[1]), tuple(-out_dir(az)), width=DW - 0.08, height=DH - 0.04, depth=plan.HALL_WALL + 0.12, jamb=0.36, collide=False,
                   label={0.0: "HYDROPONICS", 90.0: "MESS", 180.0: "ARRIVALS", 270.0: "ROVER BAY"}[az])
        # The ring beam the dome springs from, with a cove of light inside it.
        top = plan.DRUM_H
        poly_wall(C, HN, HA - 0.35, HA + plan.HALL_WALL + 0.25, 0.0, 360.0, top, top + 0.45, "hab_white", inner="hab_grey")
        poly_wall(C, HN, HA - 0.42, HA - 0.35, 0.0, 360.0, top + 0.06, top + 0.16, "light_white")
        poly_wall(C, HN, HA + plan.HALL_WALL + 0.25, HA + plan.HALL_WALL + 0.27, 0.0, 360.0, top + 0.12, top + 0.33, "concord_blue")
        level, sphere, low = dome(C, HN, HA + 0.2, top + 0.45, plan.DOME_RISE - 0.45, tiers=7, rng=rng)
        # The crown: a solid cap with the beacon, and the collar the grow lamp hangs from.
        a_top, u_top = level(6)
        crown = plan.DRUM_H + plan.DOME_RISE
        revolve((C[0], C[1], u_top - 0.12), Z, [(0.0, a_top + 0.3), (0.2, a_top + 0.3), (crown - u_top + 0.2, 0.9), (crown - u_top + 0.45, 0.0)], "hab_white", n=HN, kind="raw")
        revolve((C[0], C[1], u_top - 0.3), Z, [(0.0, 1.1), (0.18, 1.1)], "hab_grey", n=12, kind="raw")
        cyl((C[0], C[1], crown + 0.2), (C[0], C[1], crown + 2.4), 0.05, "hab_grey", n=6, kind="raw")
        ball((C[0], C[1], crown + 2.5), 0.16, "light_red", n=8, kind="raw")
        # The dome collides as a coarse copy of itself.
        rings = []
        for k in (0, 3, 6):
            a, u = level(k)
            rings.append(poly_ring(C, 8, a + 0.2, u + 0.1))
        cloft(rings, tag="ceiling")
        # Floor inlays: the walk's ring, a ring round the planter, lines to the four doors.
        t = TOP
        paint_ring(C, 9.0, 0.12, slot="concord_blue", n=64, top=t)
        paint_ring(C, 5.6, 0.08, slot="hab_grey", n=48, top=t)
        paint_ring(C, 12.6, 0.06, slot="hab_grey", n=72, top=t)
        for az in (0.0, 90.0, 180.0, 270.0):
            d = out_dir(az)
            side = Vector((-d[1], d[0], 0.0))
            for off in (-1.3, 1.3):
                a, b = at(C, az, 9.2) + side * off, at(C, az, HA - 0.1) + side * off
                paint_line((a[0], a[1]), (b[0], b[1]), 0.08, slot="concord_blue", top=t)
        floor_text("TYCHO DEEP", (C[0] - 10.6, C[1], t), (1, 0), 0.07, "concord_blue")
        for az in range(0, 360, 15):                           # joints
            a, b = at(C, az + 7.5, 5.7), at(C, az + 7.5, 12.5)
            paint_line((a[0], a[1]), (b[0], b[1]), 0.025, slot="hab_grey", top=t, thick=0.002)


# ----------------------------------------------------------------------------------------------
# The ring, the spokes and the mound over them.
# ----------------------------------------------------------------------------------------------

EXITS = {0.0: DW / 2, 90.0: DW / 2, 180.0: plan.TUBE_HALF, 270.0: DW / 2}


def build_ring(rng):
    with section("ring"):
        poly_wall(C, RN, RI, RO, 0.0, 360.0, -0.3, TOP, "deck_pale", collide="floor")
        FLOORS.append({"name": "ring", "kind": "annulus", "centre": list(C), "apothems": [RI, RO], "sides": RN, "top": TOP})
        inner_arcs = gaps_to_arcs([(az, half_angle(DW / 2, RI)) for az in (0.0, 90.0, 180.0, 270.0)])
        outer_arcs = gaps_to_arcs([(az, half_angle(half, RO)) for az, half in EXITS.items()])
        for az0, az1 in inner_arcs:
            poly_wall(C, RN, RI - RW, RI, az0, az1, 0.0, RH, "hab_grey", outer="hab_white", collide="wall")
            poly_wall(C, RN, RI, RI + 0.012, az0, az1, 0.08, 0.14, "strip_blue")
            poly_wall(C, RN, RI, RI + 0.015, az0, az1, 0.9, 0.98, "hab_grey")
        for az0, az1 in outer_arcs:
            poly_wall(C, RN, RO, RO + RW, az0, az1, 0.0, RH, "hab_white", inner="hab_white", collide="wall")
            poly_wall(C, RN, RO - 0.012, RO, az0, az1, 1.0, 1.14, "concord_blue")
            poly_wall(C, RN, RO - 0.012, RO, az0, az1, 0.08, 0.14, "strip_blue")
        for az in (0.0, 90.0, 180.0, 270.0):
            h = half_angle(DW / 2, RI)
            poly_wall(C, RN, RI - RW, RI, az - h, az + h, DH, RH, "hab_grey", outer="hab_white", collide="wall")
            p = at(C, az, RI - RW / 2)
            portal((p[0], p[1]), tuple(out_dir(az)), width=DW - 0.08, height=DH - 0.04, depth=RW + 0.12, jamb=0.36, collide=False, label="HALL")
            h = half_angle(EXITS[az], RO)
            poly_wall(C, RN, RO, RO + RW, az - h, az + h, DH, RH, "hab_white", inner="hab_white", collide="wall")
            p = at(C, az, RO + RW / 2)
            portal((p[0], p[1]), tuple(-out_dir(az)), width=2 * EXITS[az] - 0.08, height=DH - 0.04, depth=RW + 0.12, jamb=0.36, collide=False,
                   label={0.0: "HYDROPONICS", 90.0: "MESS", 180.0: "ARRIVALS", 270.0: "ROVER BAY"}[az])
        # The roof: its top shows above the mound, with a skylight hatch and a lamp on every flat.
        poly_wall(C, RN, RI - RW, RO + RW, 0.0, 360.0, RH, RH + 0.3, "hab_white", inner="hab_white", outer="hab_white", top="hab_white", collide="ceiling")
        for k in range(RN):
            az = k * 360.0 / RN
            p = at(C, az, plan.RING_MID)
            with placed((p[0], p[1], 0.0), forward=out_dir(az)):
                ceiling_panel((-0.3, -1.3, RH - 0.05), (0.3, 1.3, RH))
                box((-0.9, -1.5, RH + 0.3), (0.9, 1.5, RH + 0.42), "hab_grey", kind="raw")
                box((-0.6, -1.1, RH + 0.42), (0.6, 1.1, RH + 0.5), "concord_blue" if k % 4 == 2 else "hab_white", kind="raw")
                if k % 2:
                    cyl((0.0, 0.0, RH + 0.5), (0.0, 0.0, RH + 0.75), 0.35, "hab_grey", n=10, kind="raw")
                # pipes and a cable tray along the ceiling's outer corner
                box((1.25, -4.5, RH - 0.2), (1.5, 4.5, RH - 0.14), "hab_grey", kind="raw")
                cyl((1.32, -4.6, RH - 0.09), (1.32, 4.6, RH - 0.09), 0.045, "hull_accent", n=6, kind="raw")
                cyl((1.45, -4.6, RH - 0.08), (1.45, 4.6, RH - 0.08), 0.035, "concord_blue", n=6, kind="raw")
                # the walk's line down the middle of the floor
                box((-0.05, -4.57, TOP - 0.012), (0.05, 4.57, TOP + 0.003), "concord_blue", kind="raw")
                if k in (3, 11):                              # a stores trolley left against the outer wall
                    box((0.85, -1.0, 0.22), (1.5, 1.0, 0.3), "metal_bare", kind="trim")
                    for sy in (-0.8, 0.8):
                        for sx in (0.95, 1.4):
                            cyl((sx, sy, TOP), (sx, sy, 0.22), 0.05, "rubber", n=6, kind="raw")
                    crate((0.9, -0.9, 0.3), (1.45, -0.1, 0.85), slot="hab_white", collide=False)
                    crate((0.9, 0.05, 0.3), (1.45, 0.9, 0.7), slot="hull_accent", band="hab_grey", collide=False)
                    crate((0.95, -0.7, 0.85), (1.4, -0.2, 1.2), slot="hab_grey", collide=False)
                    cbox((0.85, -1.0, 0.0), (1.5, 1.0, 1.2), tag="furniture")
            # a frame at each corner of the corridor: two posts and a beam
            v = at(C, az + 11.25, plan.RING_MID / math.cos(math.radians(11.25)))
            with placed((v[0], v[1], 0.0), forward=out_dir(az + 11.25)):
                hw = (RO - RI) / 2 / math.cos(math.radians(11.25))
                box((hw - 0.1, -0.09, TOP), (hw + 0.03, 0.09, RH), "hab_grey", kind="raw")
                box((-hw - 0.03, -0.09, TOP), (-hw + 0.1, 0.09, RH), "hab_grey", kind="raw")
                box((-hw, -0.09, RH - 0.14), (hw, 0.09, RH + 0.01), "hab_grey", kind="raw")
            if k % 4 == 0:
                continue
            # between the doors: a service panel, a notice screen or a locker bank on the inner wall
            q = at(C, az, RI)
            with on_wall((q[0], q[1], TOP), tuple(out_dir(az))):
                which = k % 4
                if which == 2:
                    continue                                  # (the hab doors are opposite these; keep the wall plain)
                if which == 1:
                    box((-1.1, 0.0, 1.0), (1.1, 0.07, 2.0), "decal_dark", kind="trim")
                    box((-1.0, 0.07, 1.1), (1.0, 0.08, 1.9), "screen", kind="raw")
                    for i in range(5):
                        w = rng.uniform(0.5, 1.5)
                        box((-0.9, 0.08, 1.75 - i * 0.14), (-0.9 + w, 0.084, 1.8 - i * 0.14), "decal_dark", kind="raw")
                else:
                    for i in range(4):
                        x = -1.2 + i * 0.6
                        box((x + 0.02, 0.0, 0.0), (x + 0.58, 0.32, 1.95), "hab_grey", kind="trim")
                        box((x + 0.1, 0.32, 1.5), (x + 0.5, 0.325, 1.62), "concord_blue" if i % 2 else "hull_accent", kind="raw")
                        box((x + 0.48, 0.32, 0.9), (x + 0.52, 0.34, 1.1), "metal_bare", kind="raw")
                    cbox((-1.2, 0.0, 0.0), (1.2, 0.32, 1.95), tag="furniture")
        # The hab modules' doors on the diagonals (shut), each with its name and a status lamp.
        for hab in plan.HABS:
            q = at(C, hab["az"], poly_radius(RO, hab["az"], RN))
            with on_wall((q[0], q[1], TOP), tuple(-out_dir(hab["az"]))):
                box((-0.95, 0.0, 0.0), (0.95, 0.1, 2.3), "hab_grey", kind="hard")
                box((-0.75, 0.1, 0.02), (0.75, 0.14, 2.14), "hab_white", kind="hard")
                box((-0.012, 0.14, 0.02), (0.012, 0.146, 2.14), "decal_dark", kind="raw")
                box((-0.75, 0.14, 1.0), (0.75, 0.146, 1.14), "concord_blue", kind="raw")
                box((-0.5, 0.1, 2.16), (0.5, 0.13, 2.28), "decal_dark", kind="raw")
                box((0.8, 0.1, 1.2), (0.9, 0.125, 1.4), "light_red" if hab["label"] == "MED BAY" else "light_green", kind="raw")
            d = -out_dir(hab["az"])
            sign(hab["label"], (q[0] + d[0] * 0.13, q[1] + d[1] * 0.13, TOP + 2.18), tuple(d), 0.012, "strip_blue", depth=0.008, sink=0.004)
        for az in (45.0, 135.0, 225.0, 315.0):
            p = at(C, az, plan.RING_MID)
            note_light("ring_corridor", (p[0], p[1], RH - 0.4), colour=(1.0, 0.96, 0.9), lumens=26000, radius=14.0)


def build_spokes(rng):
    with section("spokes"):
        for az in (0.0, 90.0, 180.0, 270.0):
            with placed((C[0], C[1], 0.0), forward=out_dir(az)):
                x0, x1 = HA, RI
                box((x0, -DW / 2, -0.3), (x1, DW / 2, TOP), "deck_pale", kind="raw")
                cbox((x0, -DW / 2 - 0.3, -0.3), (x1, DW / 2 + 0.3, TOP), tag="floor")
                a, b = HA + plan.HALL_WALL, RI - RW
                for side in (-1, 1):
                    box((a, side * DW / 2, -0.3), (b, side * (DW / 2 + 0.3), DH + 0.3), "hab_grey", kind="raw", faces={"-r" if side > 0 else "+r": "hab_white"})
                    cbox((a, side * DW / 2, 0.0), (b, side * (DW / 2 + 0.3), DH + 0.3), tag="wall")
                    box((a, side * (DW / 2 - 0.012), 1.0), (b, side * DW / 2, 1.14), "concord_blue", kind="raw")
                    box((a, side * (DW / 2 - 0.012), 0.08), (b, side * DW / 2, 0.14), "strip_blue", kind="raw")
                box((a, -DW / 2 - 0.3, DH), (b, DW / 2 + 0.3, DH + 0.3), "hab_white", kind="raw")
                cbox((a, -DW / 2 - 0.3, DH), (b, DW / 2 + 0.3, DH + 0.3), tag="ceiling")
                ceiling_panel(((a + b) / 2 - 1.2, -0.3, DH - 0.05), ((a + b) / 2 + 1.2, 0.3, DH))
                box((x0, -0.05, TOP - 0.012), (x1, 0.05, TOP + 0.003), "concord_blue", kind="raw")
            FLOORS.append({"name": f"spoke_{int(az)}", "kind": "passage", "azimuth": az, "from_centre": [HA, RI], "half_width": DW / 2, "top": TOP})


def build_mound(rng):
    """The regolith heaped over the ring and against the drum."""
    with section("mound"):
        ph = [rng.uniform(0, 6.28) for _ in range(6)]
        steps = 96
        inner_rings, outer_rings = [], []
        for i in range(steps):
            az = 360.0 * i / steps
            ri = poly_radius(HA + plan.HALL_WALL - 0.06, az, HN)
            ro = poly_radius(RI - RW + 0.06, az, RN)
            n1, n2 = wave(az, ph[:3], 0.22), wave(az, ph[3:], 0.2)
            # (over the four spokes the infill is only a skin above their roofs: its sides would otherwise stand across the doorways)
            over_spoke = min(abs((az - gate + 180.0) % 360.0 - 180.0) for gate in (0.0, 90.0, 180.0, 270.0)) < 7.6
            foot = DH + 0.31 if over_spoke else -0.2
            lift = (lambda h: max(h, DH + 0.38)) if over_spoke else (lambda h: h)
            inner_rings.append([at(C, az, ri, foot), at(C, az, ri, lift(2.95 + n1 * 0.5)), at(C, az, (ri + ro) / 2, lift(3.0 + n1 + n2 * 0.5)), at(C, az, ro, lift(2.82 + n2 * 0.4)), at(C, az, ro, foot)])
            # the outer bank is left out where the spine comes in from the south and where the three wings leave the ring
            w = 1.0
            for gate, clear, full in ((180.0, 6.5, 14.5), (0.0, 9.5, 16.0), (90.0, 9.5, 16.0), (270.0, 9.5, 16.0)):
                off = abs((az - gate + 180.0) % 360.0 - 180.0)
                w = min(w, max(0.0, (off - clear) / (full - clear)))
            w = w * w * (3 - 2 * w)
            r0 = poly_radius(RO + RW - 0.06, az, RN)
            reach = (6.4 + 2.0 * n1) * (0.25 + 0.75 * w)
            outer_rings.append([at(C, az, r0, -0.25), at(C, az, r0, -0.2 + (2.72 + n2 * 0.3) * w), at(C, az, r0 + 1.3 * w, -0.2 + (2.6 + n1 * 0.6) * w),
                                at(C, az, r0 + reach * 0.5, -0.2 + (1.3 + n2) * w), at(C, az, r0 + reach, -0.12), at(C, az, r0 + reach, -0.25)])
        ring_loft(inner_rings, "regolith", kind="smooth")
        ring_loft(outer_rings, "regolith", kind="smooth")
        # Colliders: the infill between the spokes, the bank outside the ring in 16 wedges.
        for k in range(4):
            azs = poly_breaks(k * 90.0 + 8.5, k * 90.0 + 81.5, RN)
            for a, b in zip(azs, azs[1:]):
                chexa([at(C, a, HA + plan.HALL_WALL, 0.0), at(C, a, poly_radius(RI - RW, a, RN), 0.0), at(C, a, poly_radius(RI - RW, a, RN), 2.85), at(C, a, HA + plan.HALL_WALL, 2.85),
                       at(C, b, HA + plan.HALL_WALL, 0.0), at(C, b, poly_radius(RI - RW, b, RN), 0.0), at(C, b, poly_radius(RI - RW, b, RN), 2.85), at(C, b, HA + plan.HALL_WALL, 2.85)], tag="berm")
        for k in range(RN):
            a, b = k * 22.5 - 11.25, k * 22.5 + 11.25
            if k % 4 == 0:
                continue                                      # (the spine and the wings are here)
            r0 = (RO + RW) / math.cos(math.radians(11.25))
            chexa([at(C, a, r0, -0.1), at(C, a, r0 + 6.0, -0.1), at(C, a, r0 + 1.2, 2.5), at(C, a, r0, 2.5),
                   at(C, b, r0, -0.1), at(C, b, r0 + 6.0, -0.1), at(C, b, r0 + 1.2, 2.5), at(C, b, r0, 2.5)], tag="berm")
        # Stones thrown up on the bank.
        for _ in range(26):
            az = rng.uniform(0, 360)
            if min(abs((az - gate + 180.0) % 360.0 - 180.0) for gate in (0.0, 90.0, 180.0, 270.0)) < 17.0:
                continue
            boulder(at(C, az, rng.uniform(27.5, 32.5))[:2], rng.uniform(0.25, 0.7), rng)


# ----------------------------------------------------------------------------------------------
# The arrivals nodes, the tubes, the boarding mouths.
# ----------------------------------------------------------------------------------------------

def glazed_flat(c, n, a_in, a_out, az0, az1, top, sill=1.0, head=2.3, slot="hab_white", post=0.0):
    """One flat of a many-sided drum as a window wall: a solid sill and head with glass between."""
    poly_wall(c, n, a_in, a_out, az0, az1, 0.0, sill, slot, inner="hab_white")
    poly_wall(c, n, a_in, a_out, az0, az1, head, top, slot, inner="hab_white")
    poly_wall(c, n, a_in - 0.05, a_out + 0.06, az0, az1, sill, sill + 0.06, "hab_grey")
    m = 2.2
    poly_wall(c, n, a_in, a_out, az0, az0 + m, sill, head, slot)
    poly_wall(c, n, a_in, a_out, az1 - m, az1, sill, head, slot)
    poly_wall(c, n, a_in + 0.12, a_in + 0.16, az0 + m, az1 - m, sill + 0.06, head, "glass")
    azs = [az0, az1]
    chexa([at(c, azs[0], poly_radius(a_in, azs[0], n), 0.0), at(c, azs[0], poly_radius(a_out, azs[0], n), 0.0), at(c, azs[0], poly_radius(a_out, azs[0], n), top), at(c, azs[0], poly_radius(a_in, azs[0], n), top),
           at(c, azs[1], poly_radius(a_in, azs[1], n), 0.0), at(c, azs[1], poly_radius(a_out, azs[1], n), 0.0), at(c, azs[1], poly_radius(a_out, azs[1], n), top), at(c, azs[1], poly_radius(a_in, azs[1], n), top)], tag="wall")


def build_node(name, c, doors, rng, labels):
    """An octagonal junction: `doors` are the azimuths of its open flats; the other flats are window walls."""
    a, h = plan.NODE_A, plan.NODE_H
    with section("nodes"):
        poly_disc(c, 8, a, -0.3, TOP, "deck_pale", collide="floor")
        FLOORS.append({"name": f"node_{name}", "kind": "disc", "centre": list(c), "apothem": a, "sides": 8, "top": TOP})
        for k in range(8):
            az = k * 45.0
            if az in doors:
                poly_wall(c, 8, a, a + 0.3, az - 22.5, az + 22.5, DH, h, "hab_white", inner="hab_white", collide="wall")
                p = at(c, az, a + 0.15)
                portal((p[0], p[1]), tuple(-out_dir(az)), width=2.9, height=DH - 0.04, depth=0.42, jamb=0.3, collide=False, label=labels.get(az))
            else:
                glazed_flat(c, 8, a, a + 0.3, az - 22.5, az + 22.5, h)
        poly_disc(c, 8, a + 0.38, h, h + 0.3, "hab_white", bottom="hab_white", collide="ceiling")
        revolve((c[0], c[1], h + 0.3), Z, [(0.0, 3.3), (0.22, 3.0), (0.5, 2.0), (0.62, 0.0)], "hab_white", n=16, kind="raw")
        poly_wall(c, 8, a + 0.38, a + 0.4, 0.0, 360.0, h + 0.06, h + 0.24, "concord_blue")
        cyl((c[0], c[1], h + 0.9), (c[0], c[1], h + 2.2), 0.04, "hab_grey", n=6, kind="raw")
        ball((c[0], c[1], h + 2.3), 0.13, "light_amber", n=8, kind="raw")
        # inside: a ring of light, a ring on the floor, the node's name
        revolve((c[0], c[1], h - 0.06), Z, [(0.0, 2.3), (0.06, 2.3), (0.06, 2.0), (0.0, 2.0)], "light_white", n=24, kind="raw", loop=True)
        paint_ring(c, 2.6, 0.1, slot="concord_blue", n=32, top=TOP)
        note_light(f"node_{name}", (c[0], c[1], h - 0.5), colour=(1.0, 0.96, 0.9), lumens=22000, radius=12.0)


def boarding_mouth(pad, rng):
    """The open end of a boarding tube, at the foot of a landed ship's ramp: a docking collar in safety
    orange with a short bellows hood, a grated threshold out to the ramp foot, the pad's number over it."""
    mouth = plan.tube_mouth(pad)
    with section("tubes"), placed((mouth[0], mouth[1], 0.0), forward=(1, 0, 0)):
        tube_rib(0.16, "hull_accent", half=0.2)
        hood_out = [(y * 1.03, z + (0.06 if z > 1.5 else 0.0)) for y, z in RIB_OUT]
        shell_run([(-0.5, y, z) for y, z in hood_out], [(-0.5, y, z) for y, z in RIB_IN], [(-0.04, y, z) for y, z in RIB_OUT], [(-0.04, y, z) for y, z in RIB_IN], "rubber", kind="raw")
        for side in (-1, 1):
            box((-0.5, side * 1.5, 0.0), (0.0, side * 1.86, 1.0), "rubber", kind="raw")
            box((-0.04, side * 1.46, 0.0), (0.36, side * 2.0, 1.02), "hull_accent", kind="raw")
            for k in range(4):
                box((-0.052, side * (1.5 + k * 0.125), 0.1 + (k % 2) * 0.22), (-0.04, side * (1.5 + (k + 1) * 0.125), 0.9), "hazard" if k % 2 == 0 else "decal_dark", kind="raw")
            box((0.37, side * 1.93, 1.5), (0.4, side * 2.0, 1.9), "light_green", kind="raw")
            cbox((-0.5, side * 1.5, 0.0), (0.0, side * 1.86, 3.0), tag="wall")
        # the threshold: a grating from the collar out past the ramp foot
        box((-plan.MOUTH_GAP - 1.0, -1.7, TOP - 0.03), (0.0, 1.7, TOP + 0.006), "floor_grate", kind="raw")
        for side in (-1, 1):
            box((-plan.MOUTH_GAP - 1.0, side * 1.6, TOP - 0.03), (0.0, side * 1.7, TOP + 0.009), "hazard", kind="raw")
        # the number board over the mouth
        box((0.0, -1.2, 3.0), (0.3, 1.2, 3.55), "hab_grey", kind="raw")
        box((-0.01, -1.1, 3.06), (0.0, 1.1, 3.49), "decal_dark", kind="raw")
    sign("PAD " + pad["label"], (mouth[0] - 0.012, mouth[1], 3.14), (-1, 0, 0), 0.04, "strip_blue", depth=0.02, sink=0.005)
    note_light("boarding_mouth", (mouth[0] + 0.6, mouth[1], 2.4), colour=(1.0, 0.96, 0.9), lumens=18000, radius=12.0)


def build_tubes(rng):
    nw, nm, ne = plan.NODES["west"], plan.NODES["mid"], plan.NODES["east"]
    a = plan.NODE_A
    build_node("west", nw, (180.0, 90.0, 270.0), rng, {180.0: "PAD 01", 90.0: "HALL", 270.0: "GALLERY"})
    build_node("mid", nm, (0.0, 90.0, 270.0), rng, {0.0: "HALL", 90.0: "PAD 02", 270.0: "PAD 01"})
    build_node("east", ne, (180.0, 90.0, 270.0), rng, {180.0: "PAD 02", 90.0: "AIRLOCK", 270.0: "HALL"})
    with section("tubes"):
        p1, p2 = plan.PADS
        m1, m2 = plan.tube_mouth(p1), plan.tube_mouth(p2)
        glazed_tube(m1, (nw[0] - a, nw[1]), rng, "boarding_tube_1", start_rib=False)
        glazed_tube(m2, (ne[0] - a, ne[1]), rng, "boarding_tube_2", start_rib=False)
        glazed_tube((nw[0], nw[1] + a), (nm[0], nm[1] - a), rng, "arrivals_west")
        glazed_tube((nm[0], nm[1] + a), (ne[0], ne[1] - a), rng, "arrivals_east")
        glazed_tube((nm[0] + a, nm[1]), (C[0] - RO, 0.0), rng, "spine")
        for name, a0, b0 in (("tube_1", m1, (nw[0] - a, nw[1])), ("tube_2", m2, (ne[0] - a, ne[1])), ("arrivals_w", (nw[0], nw[1] + a), (nm[0], nm[1] - a)),
                             ("arrivals_e", (nm[0], nm[1] + a), (ne[0], ne[1] - a)), ("spine", (nm[0] + a, 0.0), (C[0] - RO, 0.0))):
            mid = ((a0[0] + b0[0]) / 2, (a0[1] + b0[1]) / 2)
            if name in ("tube_1", "arrivals_w", "arrivals_e", "spine"):
                note_light(name, (mid[0], mid[1], 2.4), colour=(1.0, 0.96, 0.9), lumens=20000, radius=16.0)
    for pad in plan.PADS:
        boarding_mouth(pad, rng)


# ----------------------------------------------------------------------------------------------
# The modules off the ring.
# ----------------------------------------------------------------------------------------------

def module_frame(az):
    return placed((C[0], C[1], 0.0), forward=out_dir(az))


def build_module(name, spec, rng, end_window=None, bands=("concord_blue", "hull_accent"), label=None, cove="light_white"):
    """A barrel-vaulted room lying radially off the ring, reached through a short neck. Returns nothing;
    the room is x = MOD_START .. MOD_START + length, y = -half .. half in module_frame(spec['az'])."""
    half, wall_h, crown, length = spec["half"], spec["wall_h"], spec["crown"], spec["length"]
    x0, x1 = plan.MOD_START, plan.MOD_START + length
    inner, outer = arch(half, wall_h, crown), arch(half, wall_h, crown, grow=0.3)
    with section(name), module_frame(spec["az"]):
        # the neck
        a, b = RO, x0
        box((a, -DW / 2, -0.3), (b, DW / 2, TOP), "deck_pale", kind="raw")
        cbox((a, -DW / 2 - 0.3, -0.3), (b, DW / 2 + 0.3, TOP), tag="floor")
        for side in (-1, 1):
            box((a + RW, side * DW / 2, -0.3), (b - 0.3, side * (DW / 2 + 0.3), DH + 0.3), "hab_white", kind="raw", faces={"-r" if side > 0 else "+r": "hab_white"})
            cbox((a + RW, side * DW / 2, 0.0), (b - 0.3, side * (DW / 2 + 0.3), DH + 0.3), tag="wall")
            box((a + RW, side * (DW / 2 - 0.012), 0.08), (b - 0.3, side * DW / 2, 0.14), "strip_blue", kind="raw")
        box((a + RW, -DW / 2 - 0.3, DH), (b - 0.3, DW / 2 + 0.3, DH + 0.3), "hab_white", kind="raw", faces={"+u": "hab_white"})
        cbox((a + RW, -DW / 2 - 0.3, DH), (b - 0.3, DW / 2 + 0.3, DH + 0.3), tag="ceiling")
        ceiling_panel(((a + b) / 2 - 0.5, -0.3, DH - 0.05), ((a + b) / 2 + 0.5, 0.3, DH))
        # the room
        box((x0, -half, -0.3), (x1, half, TOP), "deck_pale", kind="raw")
        cbox((x0 - 0.3, -half - 0.3, -0.3), (x1 + 0.3, half + 0.3, TOP), tag="floor")
        shell_run([(x0, y, z) for y, z in outer], [(x0, y, z) for y, z in inner], [(x1, y, z) for y, z in outer], [(x1, y, z) for y, z in inner], "hab_white", "hab_white", kind="raw")
        arch_wall(x0 - 0.3, 0.3, outer, openings=[(-DW / 2, DW / 2, 0.0, DH)], slot="hab_white", far="hab_white")
        arch_wall(x1, 0.3, outer, openings=[end_window] if end_window else (), slot="hab_white", near="hab_white")
        if end_window:
            y0, y1, z0, z1 = end_window
            box((x1 + 0.12, y0, z0), (x1 + 0.16, y1, z1), "glass", kind="raw")
            ring_frame([(x1 - 0.04, y0 - 0.1, z0 - 0.1), (x1 - 0.04, y0 - 0.1, z1 + 0.1), (x1 - 0.04, y1 + 0.1, z1 + 0.1), (x1 - 0.04, y1 + 0.1, z0 - 0.1)],
                       [(x1 - 0.04, y0, z0), (x1 - 0.04, y0, z1), (x1 - 0.04, y1, z1), (x1 - 0.04, y1, z0)], (0.38, 0, 0), "hab_grey", kind="trim")
            for k in range(1, 3):
                y = lerp(y0, y1, k / 3)
                box((x1 + 0.08, y - 0.03, z0), (x1 + 0.2, y + 0.03, z1), "hab_grey", kind="raw")
        portal((x0 - 0.15, 0.0), (1, 0, 0), width=DW - 0.08, height=DH - 0.04, depth=0.42, jamb=0.36, collide=False, label=label)
        for side in (-1, 1):
            cbox((x0, side * half, 0.0), (x1, side * (half + 0.4), crown + 0.3), tag="wall")
            cbox((x0 - 0.3, side * DW / 2, 0.0), (x0, side * (half + 0.4), crown + 0.3), tag="wall")
        cbox((x0 - 0.3, -DW / 2, DH), (x0, DW / 2, crown + 0.3), tag="wall")
        cbox((x1, -half - 0.4, 0.0), (x1 + 0.3, half + 0.4, crown + 0.3), tag="wall")
        cbox((x0 - 0.3, -half - 0.4, crown), (x1 + 0.3, half + 0.4, crown + 0.3), tag="ceiling")
        # inside: ribs at the panel joints, a grey dado under the Concord's stripe, a cove of light along each haunch
        count = max(2, int(round(length / 3.0)))
        rib_out, rib_in = arch(half, wall_h, crown, grow=0.01), arch(half, wall_h, crown, grow=-0.09)
        for k in range(1, count):
            x = lerp(x0, x1, k / count)
            shell_run([(x - 0.06, y, z) for y, z in rib_out], [(x - 0.06, y, z) for y, z in rib_in], [(x + 0.06, y, z) for y, z in rib_out], [(x + 0.06, y, z) for y, z in rib_in], "hab_grey", kind="raw")
        for side in (-1, 1):
            box((x0, side * (half - 0.025), TOP), (x1, side * half, 0.98), "hab_grey", kind="raw")
            box((x0, side * (half - 0.03), 0.98), (x1, side * half, 1.08), "concord_blue", kind="raw")
            box((x0, side * (half - 0.035), TOP + 0.02), (x1, side * half, TOP + 0.08), "strip_blue", kind="raw")
            if cove:
                y = side * half * 0.74
                z = arch_height(half, wall_h, crown, y)
                box((x0 + 0.4, y - 0.09, z - 0.1), (x1 - 0.4, y + 0.09, z - 0.02), "hab_grey", kind="raw")
                box((x0 + 0.5, y - 0.06, z - 0.125), (x1 - 0.5, y + 0.06, z - 0.1), cove, kind="raw")
        # outside: hoops at the panel joints, coloured bands, a spine of roof plant
        hoop_in, hoop_out = arch(half, wall_h, crown, grow=0.29), arch(half, wall_h, crown, grow=0.42)
        for k in range(count + 1):
            x = lerp(x0, x1, k / count)
            slot = bands[0] if k in (1, count - 1) else ("hab_grey" if k not in (0, count) else bands[1])
            shell_run([(x - 0.09, y, z) for y, z in hoop_out], [(x - 0.09, y, z) for y, z in hoop_in], [(x + 0.09, y, z) for y, z in hoop_out], [(x + 0.09, y, z) for y, z in hoop_in], slot, kind="raw")
        box((x0 + 1.0, -0.5, crown + 0.25), (x1 - 1.0, 0.5, crown + 0.5), "hab_grey", kind="raw")
        for k in range(count):
            x = lerp(x0, x1, (k + 0.5) / count)
            if k % 2 == 0:
                cyl((x, 0.0, crown + 0.5), (x, 0.0, crown + 0.85), 0.3, "hab_grey", n=10, kind="raw")
            else:
                box((x - 0.6, -0.4, crown + 0.5), (x + 0.6, 0.4, crown + 0.62), "hab_white", kind="raw")
    # berms along both flanks (in world space)
    d = out_dir(spec["az"])
    side = Vector((-d[1], d[0], 0.0))
    origin = Vector((C[0], C[1], 0.0))
    for way in (-1, 1):
        a_pt = origin + d * (x0 - 1.0) + side * way * (half + 0.2)
        b_pt = origin + d * (x1 - 0.6) + side * way * (half + 0.2)
        berm([a_pt[:2], b_pt[:2]] if way < 0 else [b_pt[:2], a_pt[:2]], rng, crest=wall_h + 0.5, reach=3.4, lip=0.6, taper=(way > 0, way < 0))
        with placed(origin + d * x0 + side * way * (half + 0.4), forward=d):
            sgn = 1.0 if way > 0 else -1.0
            chexa([(0, 0, -0.1), (0, sgn * 3.2, -0.1), (0, sgn * 0.6, wall_h + 0.4), (0, 0, wall_h + 0.4),
                   (length, 0, -0.1), (length, sgn * 3.2, -0.1), (length, sgn * 0.6, wall_h + 0.4), (length, 0, wall_h + 0.4)], tag="berm")
    FLOORS.append({"name": name, "kind": "module", "azimuth": spec["az"], "from_centre": [RO, x1], "half_width": half, "top": TOP})


def build_hab(hab, rng, index):
    """A shut hab module: a solid barrel lying radially off the ring's diagonal, a lit window in its end."""
    az = hab["az"]
    half, wall_h, crown = plan.HAB_HALF, 1.3, 3.0
    x0, x1 = plan.MOD_START, plan.MOD_START + plan.HAB_LENGTH
    r_out = poly_radius(RO + RW, az, RN)
    outer = arch(half, wall_h, crown, grow=0.3)
    with section("habs"), module_frame(az):
        box((r_out - 0.2, -1.2, -0.3), (x0 + 0.1, 1.2, 2.7), "hab_white", kind="raw")
        box((r_out - 0.1, -1.24, 1.0), (x0, 1.24, 1.16), "concord_blue", kind="raw")
        cbox((r_out - 0.2, -1.2, -0.3), (x0 + 0.1, 1.2, 2.7), tag="exterior")
        prism([(x0, y, z) for y, z in outer], (x1 - x0, 0, 0), "hab_white", kind="raw")
        cbox((x0, -half - 0.3, -0.2), (x1, half + 0.3, crown + 0.3), tag="exterior")
        hoop_in, hoop_out = arch(half, wall_h, crown, grow=0.29), arch(half, wall_h, crown, grow=0.42)
        for k in range(6):
            x = lerp(x0, x1, k / 5)
            slot = "hull_accent" if k in (0, 5) else ("concord_blue" if k == 1 else "hab_grey")
            shell_run([(x - 0.09, y, z) for y, z in hoop_out], [(x - 0.09, y, z) for y, z in hoop_in], [(x + 0.09, y, z) for y, z in hoop_out], [(x + 0.09, y, z) for y, z in hoop_in], slot, kind="raw")
        # the end: a round lit window, the module's number
        revolve((x1, 0.0, 1.75), (1, 0, 0), [(0.0, 0.95), (0.1, 0.95), (0.1, 0.78), (0.0, 0.78)], "hab_grey", n=16, kind="raw", loop=True)
        revolve((x1, 0.0, 1.75), (1, 0, 0), [(0.0, 0.78), (0.04, 0.78)], "window_lit" if index != 2 else "decal_dark", n=16, kind="raw")
        box((x1, -half * 0.8, 0.5), (x1 + 0.03, half * 0.8, 0.66), "concord_blue", kind="raw")
        # roof plant
        box((x0 + 2.0, -0.4, crown + 0.25), (x1 - 2.0, 0.4, crown + 0.45), "hab_grey", kind="raw")
        cyl((x0 + 4.0, 0.0, crown + 0.45), (x0 + 4.0, 0.0, crown + 0.9), 0.28, "hab_grey", n=8, kind="raw")
        box((x1 - 5.0, -0.9, crown + 0.2), (x1 - 3.4, 0.9, crown + 0.34), "solar_cell", kind="raw")
    d = out_dir(az)
    side = Vector((-d[1], d[0], 0.0))
    origin = Vector((C[0], C[1], 0.0))
    for way in (-1, 1):
        a_pt = origin + d * (x0 - 1.0) + side * way * (half + 0.2)
        b_pt = origin + d * (x1 - 0.8) + side * way * (half + 0.2)
        berm([a_pt[:2], b_pt[:2]] if way < 0 else [b_pt[:2], a_pt[:2]], rng, crest=wall_h + 0.5, reach=3.0, lip=0.5, taper=(way > 0, way < 0))


def build_modules(rng):
    build_module("mess", plan.MESS, rng, end_window=(-2.2, 2.2, 1.0, 2.4))
    build_module("hydroponics", plan.HYDRO, rng, bands=("concord_blue", "plant_green"), cove=None)
    build_module("overlook", plan.WEST, rng, end_window=(-2.8, 2.8, 0.95, 2.55))
    for index, hab in enumerate(plan.HABS):
        build_hab(hab, rng, index)


# ----------------------------------------------------------------------------------------------
# The observation gallery.
# ----------------------------------------------------------------------------------------------

def build_gallery(rng):
    (f0, f1), (r0, r1) = plan.GAL["f"], plan.GAL["r"]
    gu, gh = plan.GAL_U, plan.GAL_H
    rf0, rf1 = plan.GAL_RAMP["f"]
    rr0, rr1 = plan.GAL_RAMP["r"]            # the ramp's top (west) and foot (east)
    dr = plan.GAL_DECK_R
    nw = plan.NODES["west"]
    wall = 0.4
    with section("gallery"):
        # the threshold from the west node, and the entry landing
        box((nw[0] - 1.5, r1, -0.3), (nw[0] + 1.5, nw[1] - plan.NODE_A, TOP), "deck_pale", kind="raw")
        cbox((nw[0] - 1.9, r1, -0.3), (nw[0] + 1.9, nw[1] - plan.NODE_A, TOP), tag="floor")
        box((f0, dr, -0.3), (f1, r1, TOP), "deck_pale", kind="raw")
        cbox((f0 - wall, dr - 0.05, -0.3), (f1 + wall, r1 + wall, TOP), tag="floor")
        # the deck (a solid plinth) and the ramp up to it along the north wall
        box((f0, r0, -0.3), (rf0, dr, gu), "hab_grey", kind="raw", faces={"+u": "deck_pale", "+r": "hab_white"})
        cbox((f0 - wall, r0 - wall, -0.3), (rf0, dr, gu), tag="floor")
        box((rf0, r0, -0.3), (f1, rr0, gu), "hab_grey", kind="raw", faces={"+u": "deck_pale", "+r": "hab_white"})
        cbox((rf0, r0 - wall, -0.3), (f1 + wall, rr0 + 0.05, gu), tag="floor")
        ramp_pts = [(rf0, rr0, -0.3), (f1, rr0, -0.3), (f1, rr0, gu), (rf0, rr0, gu), (rf0, rr1, -0.3), (f1, rr1, -0.3), (f1, rr1, TOP), (rf0, rr1, TOP)]
        emit("raw", [Vector(p) for p in ramp_pts], [(0, 1, 2, 3), (7, 6, 5, 4), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)],
             ["hab_grey", "hab_grey", "hab_grey", "hab_grey", "deck_pale", "hab_white"])
        chexa([(rf0, rr0, -0.3), (f1 + wall, rr0, -0.3), (f1 + wall, rr0, gu), (rf0, rr0, gu), (rf0, rr1, -0.3), (f1 + wall, rr1, -0.3), (f1 + wall, rr1, TOP), (rf0, rr1, TOP)], tag="ramp")
        count = 10
        for k in range(1, count):                           # anti-slip bars across the ramp
            t = k / count
            r = lerp(rr0, rr1, t)
            z = lerp(gu, TOP, t)
            box((rf0 + 0.2, r - 0.03, z - 0.02), (f1 - 0.2, r + 0.03, z + 0.004), "hab_grey", kind="raw")
        FLOORS.append({"name": "gallery_landing", "kind": "rect", "f": [f0, f1], "r": [dr, r1], "top": TOP})
        FLOORS.append({"name": "gallery_deck", "kind": "rect", "f": [f0, rf0], "r": [r0, dr], "top": gu})
        FLOORS.append({"name": "gallery_upper_landing", "kind": "rect", "f": [rf0, f1], "r": [r0, rr0], "top": gu})
        FLOORS.append({"name": "gallery_ramp", "kind": "ramp", "f": [rf0, f1], "r": [rr0, rr1], "top": [gu, TOP]})
        # balustrades: along the deck's edge beside the ramp, and across its east end over the landing
        rail((rf0, rr0, gu), (rf0, dr, gu), glass=True)
        rail((f0 + 0.05, dr, gu), (rf0, dr, gu), glass=True)
        # walls: north, west and east solid; south is the window
        for (a, b), slot_in in ((((f1, r0 - wall), (f1 + wall, r1 + wall)), "-f"), (((f0 - wall, r0 - wall), (f1 + wall, r0)), "+r")):
            box((a[0], a[1], -0.3), (b[0], b[1], gh), "hab_white", kind="raw", faces={slot_in: "hab_white"})
            cbox((a[0], a[1], 0.0), (b[0], b[1], gh), tag="wall")
        door0, door1 = nw[0] - 1.5, nw[0] + 1.5
        for a, b in ((f0 - wall, door0), (door1, f1 + wall)):
            box((a, r1, -0.3), (b, r1 + wall, gh), "hab_white", kind="raw", faces={"-r": "hab_white"})
            cbox((a, r1, 0.0), (b, r1 + wall, gh), tag="wall")
        box((door0, r1, DH), (door1, r1 + wall, gh), "hab_white", kind="raw", faces={"-r": "hab_white"})
        cbox((door0, r1, DH), (door1, r1 + wall, gh), tag="wall")
        portal((nw[0], r1 + wall / 2), (0, 1, 0), width=2.86, height=DH - 0.04, depth=wall + 0.12, jamb=0.3, collide=False)
        # the south wall: a sill, a long window in bays, a head
        sill_deck, sill_low, head = gu + 0.95, 1.0, 4.5
        box((f0 - wall, r0 - wall, -0.3), (f0, dr, sill_deck), "hab_white", kind="raw", faces={"+f": "hab_white"})
        box((f0 - wall, dr, -0.3), (f0, r1 + wall, sill_low), "hab_white", kind="raw", faces={"+f": "hab_white"})
        box((f0 - wall, r0 - wall, head), (f0, r1 + wall, gh), "hab_white", kind="raw", faces={"+f": "hab_white"})
        cbox((f0 - wall, r0 - wall, 0.0), (f0, r1 + wall, gh), tag="wall")
        bays = 7
        for k in range(bays + 1):
            r = lerp(r0, dr, k / bays)
            box((f0 - wall - 0.05, r - 0.11, sill_deck if k < bays else sill_low), (f0 + 0.05, r + 0.11, head), "hab_white", kind="trim")
        box((f0 - wall - 0.05, r1 - 0.05, sill_low), (f0 + 0.05, r1 + wall, head), "hab_white", kind="raw")
        box((f0 - wall / 2 - 0.02, r0, sill_deck), (f0 - wall / 2 + 0.02, dr, head), "glass", kind="raw")
        box((f0 - wall / 2 - 0.02, dr + 0.11, sill_low), (f0 - wall / 2 + 0.02, r1, head), "glass", kind="raw")
        box((f0 - wall - 0.04, r0, 3.2), (f0 + 0.04, dr, 3.28), "hab_white", kind="raw")
        # the sill is a ledge to lean on
        box((f0 - 0.02, r0, sill_deck), (f0 + 0.3, dr, sill_deck + 0.06), "hab_grey", kind="trim")
        box((f0, r0, gu), (f0 + 0.2, dr, sill_deck), "hab_white", kind="raw")
        cbox((f0, r0, gu), (f0 + 0.3, dr, sill_deck + 0.06), tag="rail")
        box((f0, r0 + 0.1, sill_deck - 0.2), (f0 + 0.205, dr - 0.1, sill_deck - 0.14), "strip_blue", kind="raw")
        # the roof, with three skylights and lamps
        box((f0 - wall - 0.3, r0 - wall - 0.3, gh), (f1 + wall + 0.3, r1 + wall + 0.3, gh + 0.4), "hab_white", kind="raw", faces={"-u": "hab_white"})
        cbox((f0 - wall, r0 - wall, gh), (f1 + wall, r1 + wall, gh + 0.4), tag="ceiling")
        for k in range(3):
            r = lerp(r0, dr, (k + 0.5) / 3)
            ceiling_panel((f0 + 3.0, r - 1.6, gh - 0.05), (f0 + 5.0, r + 1.6, gh))
            box((f0 + 2.6, r - 2.0, gh + 0.4), (f0 + 5.4, r + 2.0, gh + 0.56), "hab_grey", kind="raw")
        ceiling_panel((rf0 + 1.0, lerp(rr0, rr1, 0.3), gh - 0.05), (rf0 + 2.2, lerp(rr0, rr1, 0.7), gh))
        note_light("gallery", (f0 + 5.0, (r0 + dr) / 2 + 2.0, gh - 0.8), colour=(1.0, 0.95, 0.88), lumens=46000, radius=20.0)
        # outside: a plinth, a blue band, the base's name over the window, roof plant
        for a, b in (((f0 - wall - 0.12, r0 - wall - 0.12), (f0 - wall, r1 + wall - 0.02)), ((f1 + wall, r0 - wall - 0.12), (f1 + wall + 0.12, r1 + wall - 0.02)),
                     ((f0 - wall, r0 - wall - 0.12), (f1 + wall, r0 - wall))):
            box((a[0], a[1], -0.3), (b[0], b[1], 0.45), "hab_grey", kind="raw")
        box((f0 - wall - 0.02, r0 - wall - 0.02, 1.15), (f0 - wall, r1 + wall, 1.4), "concord_blue", kind="raw")
        box((f0 - wall - 0.32, r0 - wall - 0.32, gh + 0.12), (f0 - wall - 0.3, r1 + wall + 0.32, gh + 0.3), "concord_blue", kind="raw")
        box((f0 - wall - 0.06, r0 + 2.0, head + 0.02), (f0 - wall, dr - 2.0, gh - 0.04), "decal_dark", kind="raw")
        box((f0 + 7.0, r0 + 2.0, gh + 0.4), (f0 + 10.0, r0 + 6.0, gh + 1.5), "hab_grey", kind="raw")
        box((f0 + 7.6, r0 + 8.0, gh + 0.4), (f0 + 9.6, r0 + 11.0, gh + 1.0), "hab_grey", kind="raw")
        dish((f0 + 8.5, r1 - 3.0, gh + 2.3), (-0.5, -0.5, 0.7), 2.2)
        cyl((f0 + 8.9, r1 - 2.6, gh + 0.4), (f0 + 8.9, r1 - 2.6, gh + 2.0), 0.08, "hab_grey", n=6, kind="raw")
    sign("TYCHO DEEP", (f0 - wall - 0.06, (r0 + dr) / 2, head + 0.14), (-1, 0, 0), 0.06, "strip_blue", depth=0.03, sink=0.01)
    berm([(f1 + wall + 0.1, r0 - 0.5), (f1 + wall + 0.1, r1 - 3.0)], rng, crest=2.6, reach=4.0, lip=0.8)
    berm([(f0 + 1.0, r0 - wall - 0.1), (f1 + wall, r0 - wall - 0.1)], rng, crest=2.4, reach=3.6, lip=0.8)


# ----------------------------------------------------------------------------------------------
# The surface airlock.
# ----------------------------------------------------------------------------------------------

def build_airlock(rng):
    (f0, f1), (r0, r1) = plan.LOCK["f"], plan.LOCK["r"]
    h = 2.7
    with section("airlock"):
        box((f0, r0, -0.3), (f1, r1, TOP), "floor_grate", kind="raw")
        cbox((f0 - 0.4, r0, -0.3), (f1 + 0.4, r1, TOP), tag="floor")
        FLOORS.append({"name": "airlock", "kind": "rect", "f": [f0, f1], "r": [r0, r1], "top": TOP})
        for side, face in ((-1, "+f"), (1, "-f")):
            a = f0 - 0.4 if side < 0 else f1
            box((a, r0 + 0.3, -0.3), (a + 0.4, r1, h + 0.3), "hab_grey", kind="raw", faces={face: "interior_dark"})
            cbox((a, r0, 0.0), (a + 0.4, r1, h + 0.3), tag="wall")
            box((a + (0.4 if side < 0 else -0.012), r0 + 0.5, 0.95), (a + (0.412 if side < 0 else 0.0), r1 - 0.3, 1.15), "hazard", kind="raw")
        box((f0 - 0.4, r0 + 0.3, h), (f1 + 0.4, r1, h + 0.3), "interior_dark", kind="raw", faces={"+u": "hab_grey"})
        cbox((f0 - 0.4, r0 + 0.3, h), (f1 + 0.4, r1, h + 0.3), tag="ceiling")
        ceiling_panel((f0 + 0.9, (r0 + r1) / 2 - 0.9, h - 0.05), (f1 - 0.9, (r0 + r1) / 2 + 0.9, h), slot="light_amber")
        # two heavy door frames, the leaves run back into the walls; the outer one faces the apron
        for r, label in ((r0 + 0.75, None), (r1 - 0.3, "SURFACE")):
            portal(((f0 + f1) / 2, r), (0, -1, 0), width=2.5, height=2.3, depth=0.5, jamb=0.25, slot="hull_accent", accent="hazard", collide=False, label=label)
            for side in (-1, 1):
                cbox(((f0 + f1) / 2 + side * 1.25, r - 0.25, 0.0), ((f0 + f1) / 2 + side * 1.5, r + 0.25, h), tag="wall")
            cbox((f0, r - 0.25, 2.3), (f1, r + 0.25, h), tag="wall")
        # outside: the hood over the outer door, lamps, the apron
        box((f0 - 0.6, r1 - 0.1, h + 0.3), (f1 + 0.6, r1 + 1.2, h + 0.45), "hab_grey", kind="raw")
        box((f0 + 0.3, r1 + 0.5, h + 0.24), (f1 - 0.3, r1 + 0.9, h + 0.3), "light_white", kind="raw")
        for side in (-1, 1):
            box(((f0 + f1) / 2 + side * 1.9 - 0.06, r1 + 0.02, 1.6), ((f0 + f1) / 2 + side * 1.9 + 0.06, r1 + 0.06, 2.0), "light_amber", kind="raw")
        box((f0 - 0.42, r0 + 0.3, 1.0), (f0 - 0.4, r1, 1.25), "hull_accent", kind="raw")
        box((f1 + 0.4, r0 + 0.3, 1.0), (f1 + 0.42, r1, 1.25), "hull_accent", kind="raw")
        note_light("airlock", ((f0 + f1) / 2, (r0 + r1) / 2, 2.2), colour=(1.0, 0.7, 0.25), lumens=14000, radius=9.0)
    (af0, af1), (ar0, ar1) = plan.APRON["f"], plan.APRON["r"]
    with section("apron"):
        pave("airlock_apron", af0, af1, ar0, ar1, chamfer="nse", slot="sintered", joint="regolith_dark", pitch=3.5, record=False)
        FLOORS.append({"name": "airlock_apron", "kind": "rect", "f": [af0, af1], "r": [ar0, ar1], "top": TOP, "outdoors": True})
        with placed((f0 - 1.0, ar0 + 0.3, TOP), forward=(1, 0, 0)):
            stripes(5.0, 0.6, thick=0.004, pitch=0.5)


def build_base(rng_of):
    build_hall(rng_of(11))
    build_ring(rng_of(12))
    build_spokes(rng_of(13))
    build_mound(rng_of(14))
    build_tubes(rng_of(15))
    build_modules(rng_of(16))
    build_gallery(rng_of(17))
    build_airlock(rng_of(18))
