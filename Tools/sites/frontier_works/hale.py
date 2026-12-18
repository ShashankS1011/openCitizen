"""Frosthold on Hale. Heat and service lines trace the lift, ore and dormitory runs."""

from __future__ import annotations

from math import pi
import numpy as np

from .edge import foundation, placements, service_cover
from .stock import (
    BOTH,
    arc,
    band,
    bolt,
    boss,
    box,
    box_between,
    flange,
    frame,
    joint,
    knee,
    lip,
    path,
    pipe,
    point,
    shell,
    strip,
)


def shear(p, c):
    """One bank of the lifting frame, four spread feet around the original beam rig."""
    for side in BOTH:
        a = np.array([5.72 * side, 9.65, 0.0])
        foot = p.place(a, yaw=side * -11)
        foot.tile((0.0, 0.0, 0.24), (4.12, 4.4, 0.73), "gun", 0.66, 0.12)
        foot.tile((0.0, 0.0, 0.78), (3.7, 4.0, 0.42), "snow", 0.59, 0.06)
        foot.pot((0.0, 0.0, 0.82), [(0.0, 1.67), (0.48, 1.55), (0.59, 1.14), (0.9, 1.07)], "gun", n=12)
        flange(foot, (0.0, 0.0, 1.37), 1.29, 0.29, 0.13, "orange", n=12)
        for phi in (45, 135, 225, 315):
            k = foot.place(yaw=phi)
            k.tile((1.84, 0.0, 1.0), (0.42, 0.49, 0.73), "inox", 0.074, 0.035, 1)
            bolt(k, (1.84, 0.0, 1.44), 0.17, "orange")
        box(c, a + [0.0, 0.0, 0.76], (3.61, 3.9, 1.57))
        u = a + [0.0, 0.0, 1.33]
        v = np.array([3.47 * side, 2.19, 24.85])
        mid = (u + v) / 2
        length = np.linalg.norm(v - u)
        k = p.place(u, frame(v - u))
        box_between(c, u, v, 1.51, 1.73)
        # Open I spar and replaceable impact armour. Discontinuous shell bands
        # expose the race, through-bolt lands and thin return feed.
        for s in BOTH:
            k.tile((0.0, s * 0.658, length * 0.49), (1.25, 0.29, length), "gun", 0.08, 0.038, 1)
        box(k, (0.0, 0.0, length * 0.5), (0.45, 1.33, length), "ridge")
        pipe(k, (0.0, 0.83, 0.9), (0.0, 0.83, length - 0.19), 0.145, "inox", bands=(0.39, 0.63, 0.88))
        pipe(
            k, (side * 0.78, 0.46, 0.35), (side * 0.78, 0.46, length), 0.118, "orange", bands=(0.4, 0.6, 0.8)
        )
        for i, (h0, h1) in enumerate(
            ((1.0, 3.0), (3.47, 8.7), (9.21, 12.24), (13.42, 17.62), (18.02, 22.32))
        ):
            coat = ("orange", "pearl", "pearl", "orange", "pearl")[i]
            k.tile((side * 0.58, -0.24, (h0 + h1) / 2), (0.58, 1.45, h1 - h0), coat, 0.116, 0.06, 1)
            k.tile((0.0, 0.0, h0 - 0.18), (1.93, 1.93, 0.24), "gun", 0.16, 0.048, 1)
            if i == 2:
                for j in range(4):
                    k.tile(
                        (side * 0.89, -0.21, h0 + 0.65 + j * 0.39),
                        (0.065, 0.98, 0.14),
                        "rubber",
                        0.02,
                        0.008,
                        1,
                    )
        # Rods span every tension bay. The centre remains open to the drill.
        for j, t in enumerate((0.13, 0.37, 0.61, 0.85)):
            m = (1.0 - t) * u + t * v
            p.brace(m, m * [0, 1, 1], 0.28, 0.36, "gun")
            if j < 3:
                t2 = t + 0.24
                b = ((1.0 - t2) * u + t2 * v) * [0.0, 1.0, 1.0]
                p.brace(m, b, 0.22, 0.29, "orange", bevel=0.014)
                if side > 0:
                    p.brace(m * [0.0, 1.0, 1.0], b, 0.18, 0.16, "ridge", bevel=0.0)
        # Counterstay and service umbilical.
        pipe(
            p, a + [side * 0.86, 0.84, 0.96], v + [side * 0.63, 0.32, -0.17], 0.113, "inox", bands=(0.15, 0.8)
        )
        p.tube(
            path(
                a + [side, -0.25, 0.96],
                a + [side * 2.0, -0.4, 5.0],
                mid + [side * 1.1, 0.31, 1.0],
                v + [side * 0.45, 0.24, -0.4],
                n=13,
            ),
            0.083,
            "rubber",
            n=8,
        )
    lip(p, (0.0, 2.62, 23.24), (8.0, 1.03, 1.03), "ridge", "pearl", 0.07)
    box(c, (0.0, 2.61, 23.25), (7.94, 1.0, 0.98))


def sheave(p, x, y, z, r, phase):
    """Double cheek sheave with an open bearing and a real rope groove."""
    k = p.front(x, y, z)
    k.disc((0.0, 0.0, 0.0), 0.23 * r, 1.68, "gun", n=32, b=0.034)
    flange(k, (0.0, 0.0, 0.0), r, 0.114 * r, 0.69, "rubber", n=56)
    for s in BOTH:
        flange(k, (0.0, 0.0, s * 0.354), r * 1.027, r * 0.117, 0.092, "orange", n=48)
        flange(k, (0.0, 0.0, s * 0.278), r * 0.799, r * 0.034, 0.088, "inox", n=40)
        boss(k.place((0.0, 0.0, s * 0.85), roll=90 * (1 - s)), (0.0, 0.0, 0.0), r * 0.199, "orange", bolts=8)
        for j in range(8):
            q = k.place(yaw=j * 45 + phase)
            q.brace(
                (0.17 * r, -0.11 * r, s * 0.26),
                (0.91 * r, 0.023 * r, s * 0.28),
                0.08 * r,
                0.15,
                "pearl",
                bevel=0.036,
            )
    # Leading edge guard clipped back to expose the web.
    flange(k, (0.0, 0.0, 0.0), r + 0.52, 0.155, 1.25, "pearl", n=25, a=29.0, b=147.0)
    for a in (32, 65, 101, 144):
        arm = k.place(yaw=a)
        for s in BOTH:
            arm.brace((0.12 * r, 0.0, 1.1 * s), (r + 0.405, 0.0, 0.57 * s), 0.17, 0.14, "ridge", bevel=0.01)
        box(arm, (r + 0.56, 0.0, 0.0), (0.08, 0.26, 1.23), "orange")


def winding(p, c):
    # The hoist sits well above the existing radiation shroud and tripod.
    p.tile((0.0, 0.0, 24.56), (10.36, 5.9, 1.42), "gun", 0.51, 0.094)
    p.tile((0.0, 0.0, 25.25), (10.18, 5.38, 0.34), "pearl", 0.5, 0.074)
    box(c, (0.0, 0.0, 24.61), (10.12, 5.64, 1.55))
    for s in BOTH:
        p.tile((0.0, s * 2.99, 24.71), (6.98, 0.15, 0.57), "orange", 0.055, 0.018)
        for x in np.linspace(-2.9, 2.9, 8):
            box(p, (x, s * 3.07, 24.7), (0.36, 0.025, 0.218), "rubber")
    for x in (-4.6, 4.6):
        p.tile((x, 0.0, 23.78), (0.41, 4.03, 0.44), "gun", 0.065, 0.018)
        p.tile((x, 0.0, 23.54), (0.266, 3.71, 0.056), "spark")
    # The left sheave carries the main axial cable. A smaller tail drum
    # stands beside it with a counterweight receiver over the right leg.
    for x, y, z, r, phase in ((-1.91, -0.41, 31.08, 3.91, 8), (3.2, 0.79, 29.65, 2.44, 30)):
        sheave(p, x, y, z, r, phase)
        p.rod((x, -2.5, z), (x, 2.5, z), r * 0.147, "ridge", n=16)
        for s in BOTH:
            k = p.front(x, s * 2.4, z)
            if s < 0:
                k = k.place(roll=180.0)
            boss(k, (0.0, 0.0, 0.0), r * 0.226, "pearl", bolts=8)
            for dx in BOTH:
                v = (np.clip(x + dx * 1.99, -4.74, 4.74), s * 2.18, 25.03)
                p.brace(v, (x, s * 2.29, z), 0.57, 0.55, "ridge", bevel=0.062)
        proxy = c.front(x, y, z)
        proxy.disc((0.0, 0.0, 0.0), r * 1.02, 1.44, "gun", n=16, b=0.0)
    # Ropes clear the outside of the castings rather than ending in air.
    for x, y, z, u, v, w in (
        (-5.82, -0.41, 31.08, -4.69, -0.41, 22.06),
        (2.0, -0.41, 31.08, 0.0, -0.41, 19.31),
        (5.64, 0.79, 29.65, 6.04, 0.79, 15.84),
    ):
        p.rod((x, y, z), (u, v, w), 0.076, "rubber", n=9)
        joint(p, (u, v, w), (u + 0.08 * (x - u), v, w + 1.04), 0.154)
    for x, y, z in ((-4.69, -0.41, 21.84), (6.04, 0.79, 15.62)):
        p.pot((x, y, z), [(-1.95, 0.52), (-1.85, 0.68), (-0.08, 0.68), (0.45, 0.38)], "orange", n=12)
        for u in (-1.79, -0.33):
            p.disc((x, y, z + u), 0.714, 0.218, "gun", n=12)
    # A small comms blade offset from the pulley, with twin amber lamps.
    p.rod((-4.6, 2.32, 25.0), (-4.6, 2.32, 34.88), 0.097, "inox")
    p.tile((-4.6, 2.32, 33.47), (0.223, 0.64, 2.21), "orange", 0.11, 0.042)
    p.disc((-4.6, 2.32, 34.96), 0.144, 0.21, "spark")


def silo(p, c):
    """Vacuum jackets clamped around the existing hopper mouths."""
    for z in (6.32, 9.94):
        flange(p, (0.0, 0.0, z), 2.46, 0.56, 0.43, "gun", n=24)
    for j in range(6):
        k = p.place(yaw=j * 60.0)
        plate = np.stack(
            [arc(r, z, -27, 27, 7) for r, z in ((2.26, 6.38), (2.72, 7.0), (2.74, 8.12), (2.35, 9.82))]
        )
        strip(k, plate, ("pearl", "orange", "pearl")[j % 3], 0.12, trim="gun")
        for h in (6.87, 9.35):
            k.rod((2.27, -1.1, h), (2.27, 1.1, h), 0.089, "gun")
        pipe(k, (2.04, 1.16, 6.35), (2.04, 1.16, 10.49), 0.117, "inox", bands=(0.23, 0.89))
    p.pot((0.0, 0.0, 0.0), [(11.36, 0.78), (11.86, 0.99), (12.17, 0.96), (12.61, 0.51)], "pearl", n=16)
    flange(p, (0.0, 0.0, 11.99), 1.071, 0.24, 0.167, "orange", n=20)
    pipe(p, (0.0, 0.0, 12.16), (0.0, 0.0, 14.43), 0.343, "gun", bands=(0.29, 0.73), trim="orange")


def gallery(p, c):
    """Collector from the hopper group to the lift. Origin at the first lower tank."""
    a, b = (0.0, 0.0, 13.84), (0.0, 14.0, 13.84)
    pipe(p, a, b, 0.364, "pearl", bands=(0.13, 0.36, 0.64, 0.87), trim="orange")
    pipe(p, (0.0, 0.0, 14.48), (0.0, 14.0, 14.48), 0.133, "inox", bands=(0.13, 0.36, 0.64, 0.87))
    a, b = (0.0, 0.0, 13.84), (18.43, -5.13, 17.27)
    box_between(c, a, b, 0.89, 0.89)
    pipe(p, a, b, 0.393, "gun", bands=(0.1, 0.31, 0.59, 0.91), trim="orange")
    for s in BOTH:
        off = np.array([0.17 * s, 0.57 * s, 0.0])
        u, v = np.asarray(a), np.asarray(b)
        pipe(p, u + off, v + off, 0.193, "pearl", bands=(0.13, 0.52, 0.85), trim="gun")
        u[2] += 0.77
        v[2] += 0.77
        p.brace(u + off, v + off, 0.128, 0.195, "orange", bevel=0.005)
        for j in range(8):
            box_between(
                p, u + off + (v - u) * j / 8, u + off + (v - u) * (j + 1) / 8 - [0.0, 0.0, 0.64], 0.17, 0.16
            )
    knee(p, v + [0.0, 0.0, -0.77], (19.07, -5.49, 16.86), (19.07, -5.49, 12.0), 0.264, "inox")
    # At z=12 metres the inner leg of the -23 degree headframe
    # runs through x=18.8, y=-3.4 in this lower tank's coordinates.
    knee(p, (19.07, -5.49, 12.12), (19.07, -5.49, 11.39), (18.77, -3.16, 11.39), 0.278, "inox")
    joint(p, (19.07, -5.49, 11.96), (19.07, -5.49, 12.64), 0.303)
    p.tile((18.872, -3.56, 11.4), (1.217, 1.019, 1.274), "gun", 0.14, 0.038)
    p.brace((18.662, -3.93, 12.06), (18.334, -5.161, 17.396), 0.322, 0.329, "orange", bevel=0.039)


def heat_main(p, c):
    """An asymmetric, restrained expansion loop. Feet land on the actual roof curbs."""

    def spline(x, dz=0.0, low=0.0, high=1.0, n=29):
        t = np.linspace(low, high, n)
        return point(
            x + 0 * t, 18.37 * t - 9.185, 5.36 + 3.2 * np.sin(pi * t) + 0.42 * np.sin(2 * pi * t) + dz
        )

    for s in BOTH:
        r = p.place((0.0, s * 9.185, 0.0), yaw=90 * (s + 1))
        r.tile((0.0, 0.0, 4.01), (1.54, 1.29, 0.31), "ridge", 0.19, 0.037)
        r.tile((0.0, 0.0, 4.38), (1.246, 1.052, 0.6), "pearl", 0.116, 0.032)
        r.tile((0.0, 0.22, 4.83), (1.313, 1.287, 0.46), "gun", 0.09, 0.047)
        r.tile((0.0, -0.33, 4.32), (1.286, 0.43, 0.19), "orange", 0.074, 0.023)
        box(c, (0.0, s * 9.19, 4.59), (1.42, 1.32, 1.42))
        for x in (-0.491, 0.491):
            r.brace((x, 0.41, 4.36), (x, 2.78, 5.97 - 0.4 * s), 0.2, 0.245, "orange", bevel=0.021)
        boss(r.place((0.67, 0.13, 4.82), pitch=90), (0.0, 0.0, 0.0), 0.337, "orange", bolts=7)
        band(r, (0.0, 0.0, 4.87), (0.0, 0.0, 5.67), 0.5, "ridge", bevel=0.048)
    # The main and return differ in bore and insulation.
    for x, r, coat in ((0.142, 0.292, "pearl"), (-0.422, 0.151, "orange"), (-0.675, 0.084, "inox")):
        p.tube(spline(x), r, coat, n=16)
    for x in (-0.706, 0.647):
        p.tube(spline(x, 0.37), 0.094, "gun", n=10)
        p.tube(spline(x, -0.41), 0.081, "ridge", n=10)
        for j, t in enumerate(np.linspace(0.035, 0.965, 13)):
            ss, tt = spline(x, 0.0, t - 0.012, t + 0.012, 2)
            h = p.place((ss + tt) / 2, frame(tt - ss))
            h.tile((0.0, 0.0, 0.0), (0.149, 1.04, 0.147), "gun", 0.028, 0.011, 1)
            side = 1 if x > 0.0 else -1
            if j < 12:
                a = ss if not j % 2 else tt
                b = spline(x, 0.0, t + 0.066, t + 0.089, 2)[1]
                p.brace(a + [0.0, 0.0, 0.385], b + [0.0, 0.0, -0.384], 0.078, 0.112, "ridge", bevel=0.0)
            if j in (1, 4, 8, 11):
                h.tile((-x * 0.76, 0.0, 0.0), (0.98, 1.13, 0.4), "gun", 0.12, 0.026)
                h.tile((side * 0.062, 0.0, 0.0), (0.12, 1.13, 0.361), "orange", 0.031, 0.012)
                if x > 0:
                    h.tile((-x, -0.593, 0.0), (0.85, 0.1, 0.17), "spark", 0.027, 0.01, 1)
    for j, (low, high) in enumerate(((0.09, 0.178), (0.35, 0.52), (0.653, 0.81))):
        x = np.linspace(-0.778, 0.714, 6)
        q = np.stack([spline(xj, 0.52 + 0.2 * (1 - (xj / 0.82) ** 2), low, high, 10) for xj in x], axis=1)
        strip(p, q, "pearl", 0.109, trim="gun")
        for edge in (q[:, 0, :], q[:, -1, :]):
            p.tube(edge, 0.05, "orange", n=7)
    # Eccentric overflow bottle above the pipe. Drain hose runs to the heat return.
    p.tile((0.0, -2.45, 9.352), (1.42, 0.87, 0.408), "gun", 0.12, 0.029)
    tube = p.place((0.0, -2.45, 9.57), roll=90.0)
    tube.pot((0.0, 0.0, 0.0), [(-0.91, 0.22), (-0.63, 0.42), (0.68, 0.42), (0.96, 0.16)], "orange")
    for h in (-0.51, 0.51):
        tube.disc((0.0, 0.0, h), 0.444, 0.116, "gun")
    p.tube(
        path((0.0, -3.39, 9.57), (0.0, -4.41, 9.57), (-0.42, -4.77, 8.17), (-0.42, -5.13, 7.63)),
        0.084,
        "inox",
    )
    line = spline(0.0, -0.01, n=7)
    for a, b in zip(line[:-1], line[1:]):
        box_between(c, a, b, 1.28, 0.86)


def trunks(p, c):
    """Two separate insulated pairs, carried on an intermediate roof saddle."""
    # First roof, heat main, small relay, heat main, upper dormitory.
    feet = [
        (9.6, -9.185, 5.23),
        (26.0, -9.185, 5.43),
        (43.14, -9.185, 5.87),
        (59.76, -9.185, 5.43),
        (74.4, -9.185, 5.06),
    ]
    for j in (0, 2, 4):
        x, y, z = feet[j]
        k = p.place((x, y, 0.0))
        k.tile((0.0, 0.0, 3.96), (1.36, 1.01, 0.25), "gun", 0.12, 0.04)
        box(c, (x, y, (z + 3.92) / 2), (0.94, 0.84, z - 3.75))
        k.tile((0.0, 0.0, (z + 3.96) / 2), (0.985, 0.78, z - 3.8), "pearl", 0.122, 0.042)
        k.tile((0.0, 0.0, z), (1.2, 0.91, 0.65), "gun", 0.145, 0.037)
        k.tile((0.0, 0.43, z - 0.19), (0.9, 0.114, 0.137), "spark", 0.042, 0.014)
        k.disc((0.0, 0.0, z + 0.36), 0.335, 0.22, "orange")
        for i in range(4):
            box(k, (0.0, 0.39, 4.197 + i * 0.108), (0.765, 0.07, 0.046))
    for i, (u, v) in enumerate(zip(feet[:-1], feet[1:])):
        for s in BOTH:
            a, b = np.array(u) + [0.0, 0.214 * s, 0.0], np.array(v) + [0.0, 0.214 * s, 0.0]
            line = path(a, (a + b) * 0.5 + [0.0, 0.0, -0.68 if i in (0, 3) else -1.34], b, n=13)
            p.tube(line, 0.138 if s < 0 else 0.088, "orange" if s < 0 else "rubber", n=10)
            for t in (1, 10):
                joint(
                    p, line[t], line[t] * 0.8 + line[t + 1] * 0.2, 0.14 if s < 0 else 0.092, trim="gun", n=10
                )
            if s > 0:
                for t in (3, 6, 9):
                    box(p, line[t] - [0.0, 0.222, 0.0], (0.12, 0.731, 0.315), "ridge")


def canopy(p, c, kind):
    """Low snow shrouds made from pressed alloy, on an exterior hinge above the jambs."""
    depth = (2.392, 1.853, 2.275)[kind]
    coat = ("pearl", "orange", "pearl")[kind]
    front = ("orange", "gun", "ridge")[kind]
    p.tile((0.0, 0.396, 3.342), (3.52, 0.477, 0.276), "gun", 0.078, 0.032, 1)
    box(c, (0.0, 0.4 + depth / 2, 3.108), (3.56, depth, 0.2))
    for t in BOTH:
        x = t * 1.573
        p.tile((x, 0.33, 2.947), (0.295, 0.49, 1.164), "gun", 0.067, 0.023)
        p.tile((x, 0.593, 2.976), (0.236, 0.068, 0.832), "orange", 0.029, 0.013)
        # Hinge and two-component damper stay outside the doorway.
        a = (x, 0.554, 2.492)
        b = (x, 0.632 + depth * 0.7, 3.007)
        k = p.place(a, pitch=t * 90.0)
        boss(k, (0.0, 0.0, 0.155), 0.126, "inox", bolts=5, n=14)
        p.rod(a, b, 0.054, "inox", n=12)
        band(p, a, np.asarray(a) * 0.46 + np.asarray(b) * 0.54, 0.087, "ridge", n=12)
        joint(
            p, np.asarray(a) * 0.52 + np.asarray(b) * 0.48, np.asarray(a) * 0.39 + np.asarray(b) * 0.61, 0.072
        )
        p.brace((x, 0.501, 3.0), (x, 0.441 + depth, 3.0), 0.165, 0.121, "gun", bevel=0.019)

    # Individually pressed spans. Each eave drains beyond the frame.
    def edge(u, v):
        x = (1.691 + 0.183 * v - 0.067 * v**5) * u
        z = 3.208 + 0.18 * (1.0 - u**4) + (0.22 if kind == 1 else 0.105) * np.sin(pi * v) - 0.184 * v
        return point(x, 0.507 + depth * v - 0.313 * v**3 * u**6, z)

    v = np.linspace(0.0, 1.0, 10)
    for i in range(3):
        a, b = -1.0 + 2 * i / 3, -1.0 + 2 * (i + 1) / 3
        strip(
            p,
            edge(np.linspace(a + 0.006, b - 0.006, 7)[None, :], v[:, None]),
            coat if i == 1 or kind != 1 else "pearl",
            0.081,
            trim="gun",
        )
        if i:
            p.tube(edge(a, v), 0.061, "ridge", n=8)
    for t in BOTH:
        p.tube(edge(float(t), v), 0.062, "gun", n=9)
    q = edge(np.linspace(-1.0, 1.0, 23), 1.0)
    shell(p, (q + [0.0, 0.0, 0.064], q - [0.0, 0.0, 0.163]), 0.089, front)
    for i in range(3):
        v0 = 0.819 - i * 0.182
        p.brace(
            edge(-0.879, v0) - [0.0, 0.0, 0.096],
            edge(0.879, v0) - [0.0, 0.0, 0.096],
            0.124,
            0.071,
            "ridge",
            bevel=0.018,
        )
    # Recessed bars light the threshold from the inside of the hood.
    lip(p, (0.0, 0.348 + depth, 3.021), (2.827, 0.203, 0.109), "gun")
    box(p, (0.0, 0.35 + depth, 2.96), (2.18, 0.117, 0.019), "spark")
    for i in range(4 if kind == 2 else 2):
        x = 0.403 * i - 0.645 if kind == 2 else 2.274 * i - 1.137
        p.place((x, 0.482 + depth, 3.025), roll=-19.0).tile(
            (0.0, 0.0, 0.0), (0.191, 0.074, 0.155), "pearl" if kind != 2 else "orange", 0.018, 0.008, 1
        )


def louvre(p, c):
    """A radiator skin on solid technology panels only. The laths reveal the backing."""
    lip(p, (0.0, 0.613, 1.891), (3.35, 0.265, 2.534), "ridge", "gun", 0.106)
    q = p.front(0.0, 0.744, 1.89).place(axes=np.diag([1.0, 1.0, 0.64]))
    q.tile((0.0, 0.0, 0.0), (3.143, 2.334, 0.11), "rubber", 0.141, 0.027)
    for side in BOTH:
        x = side * 1.31
        boss(q, (x, -0.746, 0.046), 0.207, "orange", bolts=5)
        q.tile((x, 0.285, 0.11), (0.287, 1.377, 0.11), "pearl", 0.093, 0.031)
        box(q, (x, 0.427, 0.177), (0.146, 0.713, 0.041), "gun")
    for j in range(9):
        y = -0.91 + j * 0.22
        q.place((0.0, y, 0.124), roll=-24.0).tile(
            (0.0, 0.0, 0.0), (2.164, 0.135, 0.189), "pearl" if j < 7 else "orange", 0.033, 0.015, 1
        )
    q.tile((-0.413, 0.0, 0.277), (0.075, 2.307, 0.089), "ridge", 0.017, 0.007, 1)
    for x in (-1.47, 1.47):
        q.rod((x, -0.671, 0.143), (x, 0.821, 0.143), 0.027, "inox")
    box(c, (0.0, 0.59, 1.8), (3.261, 0.669, 2.409))


def stillage(p, c):
    box(c, (0.0, 0.0, 0.325), (2.073, 0.899, 0.65))
    lip(p, (0.0, 0.0, 0.112), (2.076, 0.893, 0.23), "gun", "ridge", 0.064)
    lip(p, (0.0, 0.0, 0.336), (1.987, 0.797, 0.297), "orange", "gun", 0.071)
    lip(p, (0.0, 0.0, 0.492), (2.031, 0.842, 0.078), "ridge", "inox", 0.031)
    for s in BOTH:
        p.tile((s * 0.74, 0.0, 0.132), (0.139, 0.93, 0.271), "gun", 0.031, 0.014, 1)
        for y in (-0.416, 0.416):
            p.tile((s * 0.59, y, 0.331), (0.495, 0.066, 0.11), "rubber", 0.026, 0.01, 1)
            p.tile((s * 0.59, y * 1.084, 0.336), (0.348, 0.021, 0.052), "ridge", 0.009, 0.004, 1)
    for j in range(6):
        box(p, (-0.154 + 0.061 * j, 0.4, 0.324), (0.027, 0.027, 0.141), "gun")


def bottles(p, c):
    stillage(p, c)
    box(c, (0.0, 0.0, 0.927), (1.78, 0.704, 0.749))
    for j, (x, r, h) in enumerate(((-0.63, 0.293, 1.37), (-0.007, 0.27, 1.186), (0.536, 0.234, 1.102))):
        q = p.place((x, 0.0, 0.0))
        q.pot(
            (0.0, 0.0, 0.0),
            [
                (0.51, 0.81 * r),
                (0.6, r),
                (h - 0.15, r),
                (h - 0.067, 0.85 * r),
                (h - 0.02, r * 0.53),
                (h, r * 0.395),
            ],
            "pearl" if not j else ("verm" if j == 1 else "ridge"),
            n=16,
        )
        for z in (0.632, h - 0.218):
            q.disc((0.0, 0.0, z), 1.049 * r, 0.073, "gun", n=16, b=0.004)
        joint(q, (0.0, 0.0, h - 0.033), (0.0, 0.0, h + 0.121), 0.069, "inox", "orange", n=12)
        q.rod((0.0, 0.0, h + 0.11), (0.0, 0.0, h + 0.17), 0.032, "gun")
        q.disc((0.0, 0.0, h + 0.193), 0.088, 0.039, "verm", n=9)
        q.tube(
            path(
                (0.0, 0.0, h + 0.124),
                (0.19, -0.01, h + 0.197),
                (0.337, -0.148, h + 0.101),
                (0.299, -0.299, 0.579),
            ),
            0.023,
            "rubber",
            n=8,
        )
        if not j:
            boss(q.front(0.0, 0.271, h - 0.241), (0.0, 0.0, 0.016), 0.106, "gun", bolts=5, n=16)
    for x in (-0.94, 0.849):
        p.tube(
            [
                (x, 0.326, 0.536),
                (x, 0.304, 1.09),
                (x, 0.245, 1.175),
                (x, -0.233, 1.175),
                (x, -0.308, 1.089),
                (x, -0.32, 0.51),
            ],
            0.037,
            "ridge",
        )
    for s in BOTH:
        box(p, (-0.035, 0.31 * s, 0.716), (1.81, 0.086, 0.083), "ridge")


def reel(p, c):
    stillage(p, c)
    box(c, (-0.164, 0.0, 0.903), (1.21, 0.805, 0.725))
    k = p.place((-0.154, 0.0, 0.954), pitch=90.0)
    k.disc((0.0, 0.0, 0.0), 0.201, 1.61, "gun")
    for h in np.linspace(-0.444, 0.444, 12):
        k.tube(arc(0.297, h, 0.0, 360.0, n=22), 0.042, "rubber" if h < 0.2 else "orange", n=6, loop=True)
    for s in BOTH:
        x = -0.154 + 0.548 * s
        k.disc((0.0, 0.0, 0.526 * s), 0.411, 0.073, "pearl", n=24, b=0.012)
        flange(k, (0.0, 0.0, 0.569 * s), 0.377, 0.049, 0.026, "orange", n=24)
        p.front(x, 0.0, 0.0).polygon(
            [(-0.149, 0.498), (0.149, 0.498), (0.1, 1.054), (-0.09, 1.054)], -0.115, 0.115, "ridge"
        )
        p.rod((x, -0.27, 0.52), (x, -0.021, 0.965), 0.076, "gun")
        p.rod((x, 0.27, 0.52), (x, 0.021, 0.965), 0.076, "gun")
        boss(p.place((x + 0.191 * s, 0.0, 0.954), pitch=s * 90.0), (0.0, 0.0, 0.0), 0.147, "orange", bolts=6)
    p.tube(
        path((0.074, 0.231, 0.822), (0.051, 0.513, 0.786), (0.249, 0.459, 0.562), (0.526, 0.368, 0.574)),
        0.042,
        "orange",
    )
    lip(p, (0.74, 0.0, 0.71), (0.367, 0.598, 0.395), "gun", "pearl", 0.036)
    joint(p, (0.736, 0.269, 0.698), (0.736, 0.391, 0.698), 0.092)
    p.tube(path((0.53, 0.368, 0.574), (0.748, 0.56, 0.622), (0.736, 0.402, 0.698)), 0.042, "rubber")


def deicer(p, c, variant):
    """Two expansion seals set into a sweeping mat, with a recessed return grille."""

    def channel(t, side):
        return point(
            7.972 * (t - 0.5), (0.41 if variant else 0.0) * np.sin(pi * t) ** 4 + side, 0.005 + 0.0 * t
        )

    t = np.linspace(0.0, 1.0, 20)
    for a, b, coat, z in (
        (-0.283, 0.268, "ridge", 0.0),
        (-0.225, -0.148, "orange" if variant else "inox", 0.006),
        (-0.128, 0.159, "gun", 0.008),
        (0.223, 0.247, "inox", 0.005),
    ):
        shell(p, [channel(t, a) + [0.0, 0.0, z], channel(t, b) + [0.0, 0.0, z]], 0.012, coat)
    for j in range(26):
        u = (j + 0.5) / 26.0
        a = channel(u - 0.003, -0.119)
        b = channel(u + 0.003, 0.145)
        p.brace(a + [0.0, 0.0, 0.013], b + [0.0, 0.0, 0.013], 0.052, 0.012, "ridge", bevel=0.0)
    if not variant:
        return
    lip(p, (0.0, 0.421, 0.017), (1.23, 0.779, 0.021), "gun", "ridge", 0.106)
    for s in BOTH:
        box(p, (s * 0.481, 0.416, 0.031), (0.137, 0.351, 0.011), "ridge")
        box(p, (s * 0.481, 0.416, 0.039), (0.033, 0.271, 0.005), "inox")
    for j in range(7):
        box(p, (-0.296 + j * 0.098, 0.411, 0.033), (0.047, 0.482, 0.015), "inox")


def pressure_leaf(p, c):
    """Segmented vacuum cradle on the shoulder of a street-facing bay."""
    for s in BOTH:
        x = s * 1.441
        k = p.place((x, 0.0, 0.0))
        k.tile((0.0, -0.432, 0.344), (0.414, 1.336, 0.437), "gun", 0.08, 0.029)
        k.tile((0.0, -0.798, 0.764), (0.275, 0.211, 0.754), "orange", 0.048, 0.027)
        k.brace((0.0, -0.819, 1.091), (0.0, 2.164, 0.457), 0.134, 0.155, "ridge", bevel=0.017)
        boss(k.place((0.151 * s, -0.817, 1.081), pitch=90 * s), (0.0, 0.0, 0.0), 0.154, "pearl", bolts=5)
        k.rod((0.0, -0.024, 0.723), (0.0, 1.008, 1.166), 0.057, "inox", n=8)
        k.brace((0.0, 0.18, -0.512), (0.0, 1.91, 0.401), 0.109, 0.147, "gun", bevel=0.018)
    v = np.linspace(0.0, 1.0, 12)

    def profile(x, v):
        return point(
            x,
            -0.798 + v * 3.179 - 0.237 * v**5 * (x / 1.88) ** 6,
            1.237 + 0.206 * np.sin(pi * v) - 1.116 * v**2 - 0.107 * (x / 1.88) ** 2,
        )

    for j in range(6):
        a, b = -1.866 + 0.622 * j, -1.866 + 0.622 * (j + 1)
        q = profile(np.linspace(a + 0.022, b - 0.022, 4)[None, :], v[:, None])
        strip(p, q, ("pearl", "pearl", "ridge", "pearl", "orange", "pearl")[j], 0.117, trim="gun")
        if j:
            p.tube(profile(a, v), 0.043, "gun", n=8)
    for s in BOTH:
        p.tube(profile(s * 1.873, v), 0.067, "gun", n=8)
    for t in (0.06, 0.49, 0.86, 1.0):
        p.tube(profile(np.linspace(-1.884, 1.884, 13), t) - [0.0, 0.0, 0.067], 0.083, "ridge", n=8)
    lip(p, (0.0, 1.994, 0.161), (2.871, 0.17, 0.193), "gun")
    box(p, (0.0, 1.992, 0.053), (1.276, 0.127, 0.036), "spark")
    # Top-side shape and handrail seen from low flight.
    for j in range(7):
        x = -1.32 + 0.44 * j
        p.brace((x, -0.445, 1.387), (x, 0.723, 1.263), 0.083, 0.069, "ridge", bevel=0.008)
    for a, b in ((-0.631, 0.371), (0.371, 1.437), (1.437, 2.225)):
        z1, z2 = [profile(0.0, (t + 0.798) / 3.179)[2] - 0.05 for t in (a, b)]
        box_between(c, (0.0, a, z1), (0.0, b, z2), 3.54, 0.195)


def recuperator(p, c):
    """Two-stage surface exchanger, with a guarded fan and insulated return."""
    box(c, (0.0, 0.561, 1.784), (3.332, 0.757, 2.603))
    q = p.front(0.0, 0.635, 1.846).place(axes=np.diag([1.0, 1.0, 0.94]))
    q.tile((0.0, 0.0, 0.0), (3.34, 2.58, 0.208), "ridge", 0.263, 0.047)
    q.tile((0.0, 0.0, 0.125), (3.183, 2.391, 0.105), "gun", 0.183, 0.038)
    fan = q.place((-0.356, 0.048, 0.178))
    fan.disc((0.0, 0.0, 0.016), 0.886, 0.054, "rubber", n=32, b=0.004)
    flange(fan, (0.0, 0.0, 0.056), 0.911, 0.054, 0.126, "pearl", n=36)
    flange(fan, (0.0, 0.0, 0.107), 0.879, 0.022, 0.059, "orange", n=36)
    for j in range(11):
        blade = fan.place(yaw=j * 360 / 11)
        xy = np.array(
            [
                [0.107, -0.03],
                [0.38, -0.167],
                [0.756, -0.146],
                [0.824, -0.083],
                [0.787, 0.125],
                [0.56, 0.194],
                [0.168, 0.053],
            ]
        )
        blade.polygon(xy, 0.051, 0.074, "inox", chamfer=0.048)
    boss(fan, (0.0, 0.0, 0.065), 0.209, "orange", bolts=7)
    for r in (0.365, 0.599, 0.744):
        fan.tube(arc(r, 0.107, n=32), 0.013, "ridge", n=6, loop=True)
    for j in range(6):
        k = fan.place(yaw=60 * j + 21)
        box(k, (0.522, 0.0, 0.123), (0.686, 0.028, 0.027), "gun")
    lip(q, (1.03, 0.11, 0.208), (0.85, 1.882, 0.119), "pearl", "ridge", 0.097)
    for i in range(12):
        q.place((1.031, -0.567 + 0.116 * i, 0.281), roll=26).tile(
            (0.0, 0.0, 0.0), (0.664, 0.061, 0.068), "gun", 0.009, 0.004, 1
        )
    joint(q, (-1.412, -0.718, 0.239), (-1.412, -0.511, 0.239), 0.053, "inox", "orange")
    q.tube(
        [
            (-1.412, 0.681, 0.227),
            (-1.412, -0.731, 0.227),
            (-1.342, -0.891, 0.227),
            (-1.204, -0.993, 0.227),
            (0.729, -0.993, 0.227),
            (0.866, -0.874, 0.227),
            (0.866, -0.719, 0.227),
        ],
        0.044,
        "orange",
    )
    for x in (-1.104, -0.734, 0.208, 0.607):
        box(q, (x, -0.991, 0.247), (0.056, 0.139, 0.085), "ridge")


def keel(p, c):
    """Replaceable insulated insert on a solid structural rib. No threshold change."""
    box(c, (0.0, 0.606, 1.69), (0.425, 0.612, 3.342))
    lip(p, (0.0, 0.618, 1.742), (0.401, 0.413, 3.31), "gun", "ridge", 0.056)
    lip(p, (0.0, 0.809, 1.463), (0.346, 0.133, 1.869), "pearl", "inox", 0.047)
    lip(p, (0.0, 0.791, 0.321), (0.525, 0.279, 0.54), "ridge", "gun", 0.063)
    for x in (-0.197, 0.197):
        pipe(p, (x, 0.72, 0.481), (x, 0.72, 2.711), 0.035, "orange", bands=(0.13, 0.53, 0.89), n=7)
    k = p.front(0.0, 0.883, 1.474)
    box(k, (0.0, 0.19, 0.0), (0.15, 1.221, 0.041), "gun")
    for j in range(7):
        box(k, (0.0, -0.313 + 0.126 * j, 0.03), (0.127, 0.063, 0.019), "ridge")
    k.tile((0.0, 0.686, 0.03), (0.076, 0.173, 0.022), "spark", 0.011, 0.004, 1)
    for j in range(3):
        p.place((0.0, 0.809, 2.531 + 0.164 * j), pitch=-13).tile(
            (0.0, 0.0, 0.0), (0.416, 0.227, 0.115), "orange", 0.033, 0.011, 1
        )
    p.brace((0.0, 0.721, 2.946), (0.0, 0.138, 3.675), 0.315, 0.229, "pearl", bevel=0.037)


def pressure_bench(p, c):
    """Heating bridge over the mine service bay, wide enough for the charging pallets."""
    # The upper sensors and faces are set toward the outside of the paired bar jamb.
    p.tile((0.0, 0.184, 3.416), (3.49, 0.323, 0.287), "gun", 0.043, 0.014, 1)
    box(c, (0.0, 0.656, 3.439), (3.458, 0.947, 0.477))
    for t in BOTH:
        k = p.place((1.437 * t, 0.449, 3.375))
        k.brace((0.0, -0.277, -0.484), (0.0, 0.685, 0.112), 0.15, 0.129, "gun", bevel=0.026)
        boss(k.place((0.079 * t, 0.205, -0.21), pitch=t * 90.0), (0.0, 0.0, 0.0), 0.087, "orange", bolts=5)
    k = p.front(0.0, 0.966, 3.435)
    k.tile((0.0, 0.0, -0.461), (3.362, 0.579, 0.846), "ridge", 0.122, 0.034)
    k.tile((0.0, 0.0, 0.015), (3.155, 0.419, 0.194), "pearl", 0.177, 0.037)
    k.tile((0.0, 0.0, 0.116), (2.571, 0.293, 0.052), "gun", 0.124, 0.016)
    for x in np.linspace(-1.118, 1.118, 12):
        k.place((x, 0.0, 0.143), yaw=-22.0).tile(
            (0.0, 0.0, 0.0), (0.094, 0.213, 0.052), "orange", 0.012, 0.004, 1
        )
    box(p, (0.0, 0.764, 3.121), (2.053, 0.191, 0.061), "spark")


def approach(p, c):
    """Anti-skid mat and flush clamp inserts just inside the pad's old portal."""
    for s in BOTH:
        k = p.place((0.0, 1.407 * s, 0.0), mirror=s < 0)
        k.polygon(
            [
                (-1.36, -1.34),
                (1.18, -1.34),
                (1.53, -0.989),
                (1.53, 0.875),
                (1.04, 1.35),
                (-1.294, 1.35),
                (-1.61, 0.72),
                (-1.61, -1.0),
            ],
            -0.018,
            0.009,
            "gun",
        )
        k.polygon(
            [
                (-0.715, -1.237),
                (0.939, -1.237),
                (1.379, -0.741),
                (1.379, 0.812),
                (0.907, 1.182),
                (-0.769, 1.182),
            ],
            0.006,
            0.017,
            "deck",
        )
        for z in range(11):
            u = -0.901 + 0.18 * z
            box(k, (-0.143, u, 0.021), (1.056, 0.062, 0.011), "gun")
            box(k, (0.818, u, 0.021), (0.472, 0.061, 0.011), "ridge")
        for j, x in enumerate((-1.284, -0.946)):
            k.tile((x, 0.0, 0.013), (0.19, 2.056, 0.018), "orange" if j else "inox", 0.047, 0.005, 1)
        for t in BOTH:
            box(k, (-0.122, 1.119 * t, 0.02), (1.343, 0.072, 0.012), "ridge")


def drill_apron(p, c):
    """One-sixth bay of the bonded machine deck, inboard of the headframe feet."""
    for j, (r0, r1, coat) in enumerate(((2.261, 5.83, "gun"), (5.892, 7.991, "ridge"), (8.02, 9.174, "gun"))):
        flange(p, (0.0, 0.0, 0.003), r1, r1 - r0, 0.031, coat, n=12, a=-29.813, b=29.813)
    for r0, r1, col in (
        (2.372, 2.574, "orange"),
        (4.88, 4.931, "inox"),
        (5.391, 5.62, "ridge"),
        (7.571, 7.731, "gun"),
        (8.247, 8.476, "orange"),
    ):
        flange(p, (0.0, 0.0, 0.022), r1, r1 - r0, 0.013, col, n=12, a=-29.56, b=29.56)
    for j in range(8):
        k = p.place(yaw=-26.25 + 7.5 * j)
        box(k, (6.72, 0.0, 0.021), (1.135, 0.41, 0.019), "gun")
        for t in range(4):
            box(k, (6.32 + 0.267 * t, 0.0, 0.032), (0.087, 0.386, 0.015), "ridge")
        if j % 2:
            for r in (3.1, 3.5, 3.9):
                box(k, (r, -0.049, 0.022), (0.247, 0.219, 0.021), "deck")


def rack(p, c, loaded):
    """Open cooling pallet for the spare drill liners, already clear of the lift track."""
    # The lower runners carry four pressure-banded saddles. Two sizes of
    # removable liner nest on the loaded pallet. A single one waits on the return.
    deck_length = 11.46
    p.tile((0.0, 0.0, 0.194), (deck_length, 4.22, 0.423), "ridge", 0.328, 0.056)
    box(c, (0.0, 0.0, 0.212), (11.16, 4.097, 0.462))
    for s in BOTH:
        y = s * 1.913
        p.brace((-5.711, y, 0.337), (5.691, y, 0.337), 0.234, 0.34, "gun", bevel=0.043)
        q = p.place((5.115 * s, 0.0, 0.0))
        q.tile((0.0, 0.0, 0.446), (0.726, 4.37, 0.393), "snow", 0.101, 0.037)
        box(q, (0.0, 0.0, 0.562), (0.23, 4.484, 0.174), "orange")
        for j in range(6):
            box(q, (0.0, -1.752 + 0.699 * j, 0.656), (0.489, 0.117, 0.046), "ridge")
    for i, x in enumerate((-4.296, -1.537, 1.317, 4.393)):
        q = p.place((x, 0.0, 0.0))
        q.tile((0.0, 0.0, 0.667), (0.664, 4.629, 0.784), "gun", 0.13, 0.089)
        h = 3.012 if loaded and i in (0, 3) else 1.993
        for side in BOTH:
            t = q.place((0.0, side * 2.011, 0.0))
            lip(t, (0.0, 0.0, h * 0.5 + 0.234), (0.485, 0.398, h - 0.356), "ridge", "inox", 0.083)
            t.tile((0.0, 0.0, h - 0.012), (0.563, 0.44, 0.328), "orange", 0.14, 0.051)
            bolt(t, (0.0, 0.0, h + 0.173), 0.123)
            t.brace((0.0, -side * 0.792, 0.579), (0.0, 0.0, 1.396), 0.23, 0.33, "ridge", bevel=0.012)
        if loaded:
            q.brace((0.0, 0.0, 0.823), (0.0, 0.0, 1.754), 0.284, 0.384, "orange", bevel=0.038)
        box(c, (x, 0.0, 0.681), (0.57, 4.438, 0.644))
        for s in BOTH:
            box(c, (x, s * 2.011, 0.524 + h * 0.5), (0.412, 0.368, h - 0.49))
    lanes = (
        ((-0.936, 1.671, 0.868), (0.936, 1.671, 0.868), (0.0, 3.124, 0.847))
        if loaded
        else ((0.0, 1.641, 0.935),)
    )
    if not loaded:
        for x in (-4.3, 4.4):
            for side in BOTH:
                p.brace(
                    (x, side * 1.111, 0.769), (x, side * 0.822, 1.635), 0.274, 0.411, "ridge", bevel=0.046
                )
    for row, (y, z, r) in enumerate(lanes):
        # Every section is hollow all the way through. Coarser physical
        # hulls bridge only the inside of the large industrial fittings.
        k = p.place((0.0, y, z), pitch=90.0)
        k2 = c.place((0.0, y, z), pitch=90.0)
        body = "pearl" if row == 0 else ("ridge" if row == 1 else "orange")
        ring = "gun" if row != 1 else "orange"
        flange(k, (0.0, 0.0, 0.0), r, 0.167, 10.938, body, n=22)
        flange(k, (0.0, 0.0, 0.07), r - 0.147, 0.042, 10.673, "rubber", n=22)
        k2.disc((0.0, 0.0, 0.0), r, 11.39, "gun", n=9, b=0.0)
        for side in BOTH:
            flange(k, (0.0, 0.0, side * 5.511), r + 0.012, 0.198, 0.473, "gun", n=22)
            flange(k, (0.0, 0.0, side * 5.721), r + 0.042, 0.277, 0.212, ring, n=22)
            flange(k, (0.0, 0.0, side * 5.839), r - 0.1, 0.116, 0.061, "inox", n=22)
            for j in range(10):
                q = k.place(yaw=36.0 * j)
                bolt(q, (r - 0.049, 0.0, side * 5.837), 0.069, "inox")
        for d in (-4.321, 2.869, 4.245):
            flange(k, (0.0, 0.0, d), r + 0.038, 0.083, 0.251, "gun", n=22)
        for phase in (45.0, 167.0, 265.0):
            k.place(yaw=phase).tile((r - 0.009, 0.0, -0.767), (0.072, 0.156, 5.9), "ridge", 0.031, 0.012, 1)
    for x in (-4.3, 4.41):
        if loaded:
            line = path((x, -2.014, 2.97), (x, -1.217, 4.371), (x, 1.217, 4.371), (x, 2.014, 2.97), n=17)
            shell(p, (line - [0.127, 0.0, 0.0], line + [0.127, 0.0, 0.0]), 0.074, "rubber", trim="orange")
        for s in BOTH:
            lip(p, (x, 2.18 * s, 0.508), (0.496, 0.336, 0.576), "gun", "orange", 0.071)
    # Cast-iron hold-down tracks and small locator inserts extend under the feet.
    for x in (-4.31, 4.39):
        lip(p, (x, 0.0, 0.007), (0.749, 7.877, 0.012), "gun", "inox", 0.074)
        for s in BOTH:
            box(p, (x, 3.029 * s, 0.018), (0.466, 1.229, 0.017), "ridge")
            for j in range(3):
                q = p.place((x, s * (2.688 + j * 0.325), 0.03), yaw=-15.0 * s)
                box(q, (0.0, 0.0, 0.0), (0.561, 0.12, 0.014), "orange")


def pylon(p, c):
    """An insulated jacket and curved snow hood around the existing bent post and light."""
    # The arrival greeter leans on the original shank at 10,-5.
    # Put the heat tape above everyone's shoulder at every pole.
    cap = p.place((0.0, 0.192, 2.311), roll=-4.71)
    cap.disc((0.0, 0.0, 0.0), 0.172, 0.151, "orange", n=10, b=0.018)
    cap.tile((0.0, 0.0, 0.811), (0.264, 0.29, 1.767), "gun", 0.063, 0.033)
    for side in BOTH:
        q = cap.place((side * 0.119, 0.0, 0.857), pitch=side * 90.0)
        lip(q, (0.0, 0.0, 0.013), (1.31, 0.249, 0.078), "pearl", "gun", 0.043)
        for j in range(4):
            box(q, (0.364 + j * 0.062, 0.0, 0.058), (0.028, 0.169, 0.019), "ridge")
        box(q, (-0.211, 0.0, 0.057), (0.616, 0.089, 0.024), "orange")
    joint(cap, (0.0, 0.0, 1.617), (0.0, 0.0, 1.871), 0.11, "gun", "orange", n=12)
    cap.rod((0.0, -0.083, 1.787), (0.0, -0.083, 3.529), 0.043, "orange", n=7)
    for h in (2.081, 2.681, 3.211):
        cap.tile((0.0, -0.021, h), (0.182, 0.231, 0.127), "ridge", 0.029, 0.014)
    q = p.place((0.0, 0.486, 5.867))
    lip(q, (0.0, 0.0, -0.103), (0.374, 0.539, 0.558), "gun", "orange", 0.087)
    q.brace((0.0, -0.079, -0.529), (0.0, 0.752, -0.105), 0.115, 0.117, "orange", bevel=0.016)
    u = np.linspace(-1.0, 1.0, 7)[None, :]
    v = np.linspace(0.0, 1.0, 9)[:, None]
    guard = point(u * (0.201 + 0.053 * v), -0.137 + 1.189 * v, 0.177 - 0.111 * u * u - 0.173 * v * v)
    strip(q, guard, "pearl", 0.073, trim="ridge")
    for s in BOTH:
        q.tube(guard[:, 0 if s < 0 else -1], 0.033, "orange", n=6)
        boss(
            q.place((0.191 * s, 0.0, -0.066), pitch=s * 90.0), (0.0, 0.0, 0.0), 0.127, "orange", bolts=3, n=10
        )


def place(site):
    # The two pallets stand in the unused service quarter east of the
    # silos. Staggered bays leave a wide loading aisle through the yard.
    site.put("liners", (127.83, 21.545, 0.06), -11.0, rack, True)
    site.put("saddle", (134.51, 30.42, 0.06), 169.0, rack, False)
    for f, r, u, a in site.rows("light_pylon"):
        site.put("cowl", (f, r, u), a, pylon)
    x, y, z, _ = site.rows("beam_rig")[0]
    for yaw in (0.0, 180.0):
        site.put("shear", (x, y, z), yaw - 23.0, shear)
    site.put("winding", (x, y, z), -23.0, winding)
    for f, r, u, a in site.rows("hopper_silo"):
        site.put("jacket", (f, r, u), a, silo)
    site.put("gallery", site.rows("hopper_silo")[0][:3], 0.0, gallery)
    for f, a in ((26.0, 0.0), (59.76, 180.0)):
        site.put("siphon", (f, 0.0, 0.0), a, heat_main)
    site.put("trunks", (0.0, 0.0, 0.0), 0.0, trunks)
    for i, (f, r, u, a) in enumerate(site.exchange("hab_canopy")):
        variant = (0, 1, 1, 2, 0, 2)[i]
        site.put(("shield", "hood", "head")[variant], (f, r, u), a, canopy, variant)
    for typ in ("hab_wall_tech", "hab_wall_vent", "hab_wall"):
        for f, r, u, a in site.rows(typ):
            if abs(r) == 8 and u < 0.1 and a == (180 if r > 0 else 0):
                if typ == "hab_wall_tech":
                    site.put("fan", (f, r, u), a, recuperator)
                else:
                    site.put("louvre", (f, r, u), a, louvre)
    for f, r, u, a in site.rows("hab_rib"):
        if abs(r) == 8 and u < 0.1 and a == (180 if r > 0 else 0):
            site.put("keel", (f, r, u), a, keel)
    for f, r, u, a in site.rows("hab_cap"):
        if (f, r) in ((6.0, -8.0), (14.0, -8.0), (22.0, -8.0), (54.0, 8.0), (66.0, -8.0), (70.0, 8.0)):
            site.put("leaf", (f, r, u), a, pressure_leaf)
    for f, r, u, a in site.rows("hab_wall_door"):
        if (f, r) in ((46.0, -8.0), (58.0, 8.0), (78.0, -8.0), (74.0, 8.0)):
            site.put("register", (f, r, u), a, pressure_bench)
    for a in range(0, 360, 60):
        site.put("drill", (x, y, z), a, drill_apron)
    site.put("approach", (2.0, 0.0, 0.06), 0.0, approach)
    for j, (f, r, u, a) in enumerate(site.exchange("planter")):
        if j % 2:
            site.put("reel", (f, r, u), a, reel)
        else:
            site.put("bottles", (f, r, u), a, bottles)
    for j, (f, r, u, a) in enumerate(placements(site)):
        if j % 7 != 2:
            site.put("permafrost", (f, r, u), a, foundation, "permafrost")
    for j, f in enumerate(np.arange(-2.0, 90.0, 8.0)):
        for s in BOTH:
            variant = j in (0, 3, 6, 10)
            site.put("deicer" if variant else "heating", (f, s * 3.153, 0.06), 90 + 90 * s, deicer, variant)
        if j in (0, 3, 6, 10):
            site.put("access", (f, 0.0, 0.06), j * 45.0, service_cover, "orange")
