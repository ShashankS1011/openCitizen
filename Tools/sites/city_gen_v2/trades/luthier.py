"""Civic instrument builder. Curved resonators, bridle wires and a tuning bench."""

from .details import arc, bolts, disc, loop, sweep
from .racks import back, bench, flank, lit_tray


def lyre(p, trim, sound, thread, *, full=False):
    # Sight line through the strings. Each one meets an individual winding peg.
    p.box(0.009, 0.0, 0.058, 0.573, 0.274, 0.138, sound, cut=0.072, segments=3)
    p.drum(0.019, 0.0, 0.131, 0.289, 0.139, 0.057, trim, 19)
    q = p.elevation(0.0, 0.0, 0.126)
    sweep(q, ((-0.197, 0.0), (-0.571, 0.338), (-0.327, 0.89), (-0.415, 1.333)), 0.162, sound, steps=15)
    sweep(q, ((-0.212, 0.009), (-0.569, 0.338), (-0.322, 0.89), (-0.409, 1.331)), 0.028, trim, 0.077, 15)
    sweep(q, ((0.214, 0.04), (0.413, 0.244), (0.592, 0.631), (0.406, 1.129)), 0.076, trim, steps=13)
    sweep(q, ((-0.432, 1.347), (0.118, 1.213), (0.189, 1.011), (0.47, 1.094)), 0.149, sound, steps=14)
    sweep(q, ((-0.438, 1.366), (0.118, 1.232), (0.198, 1.03), (0.47, 1.113)), 0.021, trim, 0.068, 14)
    q.box(0.036, 0.257, 0.0, 0.746, 0.094, 0.142, trim, cut=0.026)
    for i in range(13):
        t = i / 12
        x = -0.272 + t * 0.619
        h = 0.996 + 0.232 * (1.0 - t) ** 1.64
        q.beam(
            (x * 0.89, 0.277, 0.0),
            (x, h + 0.059, 0.016),
            0.008 if i % 4 else 0.012,
            thread if i % 4 == 0 else trim,
            n=5,
        )
        q.drum(x, h + 0.05, 0.081, 0.017, 0.017, 0.061, trim, 7)
        q.drum(x * 0.89, 0.255, 0.071, 0.016, 0.016, 0.024, sound, 7)
    for x, y in ((-0.413, 1.339), (0.417, 1.078)):
        part = q.moved(x, y, 0.061)
        disc(part, 0.094, 0.022, trim)
        disc(part.moved(z=0.016), 0.068, 0.029, sound)
        if full:
            loop(part.moved(z=0.044), 0.048, 0.013, 0.017, thread, 16)
        bolts(part.moved(z=0.02), 0.078, 6, 0.007)
    if full:
        for i in range(6):
            q.box((i - 2.5) * 0.048, 0.126, 0.013, 0.026, 0.194, 0.062, trim, cut=0.009)
    p.solid(0.0, 0.0, 0.748, 0.819, 0.144, 1.508, cut=0.024)


def fit(r):
    p = r.case
    z = lit_tray(p, 1.377, 0.619, r.frame, r.tube)
    lyre(z.moved(0.004, 0.0, -0.001, yaw=8.0), r.trim, r.frame, r.tube, full=True)
    # Cutaway of an octave pipe in the maker's mark.
    q = r.mark
    for i in range(7):
        x = (i - 3) * 0.041
        y = 0.061 + 0.056 * (i % 4)
        q.box(x, 0.0, 0.029, 0.021, y, 0.071, r.tube if i % 2 else r.trim, cut=0.008)
    # Resonator bench facing the open side of the till. Pitched strings
    # and fret clamps replace the large concert frame of the street case.
    b = bench(r, 0.918, 0.783)
    work = lit_tray(b.moved(x=-0.362), 1.019, 0.558, r.top, r.tube)
    from ..tenants50.shop import compact

    lyre(compact(work.moved(yaw=14.0), 0.727), r.trim, b.cobalt, r.tube)
    for i in range(4):
        f = b.moved(0.271 + i * 0.163, 0.089, yaw=-13.0 + i * 6)
        f.drum(0.0, 0.0, 0.048, 0.064, 0.064, 0.103, b.tire, 13)
        f.drum(0.0, 0.0, 0.218, 0.052, 0.052, 0.306, r.trim, 11)
        for k in range(7):
            u = 0.095 + 0.033 * k
            f.ring(0.0, 0.0, u, 0.061, 0.061, 0.012, 0.015, b.bronze, 12)
        f.drum(0.0, 0.0, 0.386, 0.041, 0.041, 0.058, b.steel, 10)
    q = flank(r, True, z=2.333)
    q.plate(1.977, 2.233, 0.063, r.wall, 0.163)
    for i in range(13):
        f = q.moved((i - 6) * 0.139, -0.831, 0.122)
        h = 1.76 - abs(i - 6) * 0.124
        f.beam((0.0, 0.0, 0.0), (0.0, h, 0.0), 0.101, r.trim if i % 3 else b.steel, n=10)
        f.box(0.0, h - 0.107, 0.021, 0.107, 0.101, 0.138, r.frame)
        f.box(0.0, h - 0.113, 0.094, 0.057, 0.031, 0.016, r.tube)
    for y in (-0.619, 0.058):
        q.box(0.0, y, 0.119, 1.923, 0.046, 0.184, r.frame)
    # Deep bass framing on the back wall is above the service pocket.
    q = back(r, z=2.898)
    q.plate(3.496, 1.292, 0.089, r.frame, 0.122)
    for i in range(11):
        x = 0.285 * (i - 5)
        f = q.moved(x, 0.0, 0.078)
        f.box(0.0, 0.0, 0.034, 0.138, 0.493 + 0.403 * (1.0 - abs(i - 5) / 5), 0.104, r.top, cut=0.047)
        f.box(0.0, 0.0, 0.09, 0.016, 0.301 + 0.374 * (1.0 - abs(i - 5) / 5), 0.028, r.tube)
    q = flank(r, False, z=1.755)
    for i in range(3):
        f = q.moved(0.644 * (i - 1), 0.281 - 0.1 * i)
        disc(f, 0.313, 0.097, b.graphite, 26)
        loop(f.moved(z=0.091), 0.289, 0.023, 0.034, r.trim)
        disc(f.moved(z=0.077), 0.228, 0.046, r.top, 23)
        arc(f, 0.176, r.tube, 0.012, 39, 314, 19, z=0.121)
        bolts(f.moved(z=0.121), 0.277, 9, 0.009)
    a = r.bar
    for i in (-1, 0, 1):
        f = a.moved(i * 0.093, 0.0, 0.0)
        f.lathe(
            [(-0.002, 0.042), (0.012, 0.045), (0.023, 0.029), (0.102, 0.029), (0.111, 0.039), (0.124, 0.039)],
            r.trim,
            10,
        )
    # Behind the occupied till, a shallow engraved soundboard spreads
    # over the walnut panel without consuming working depth.
    p = r.inlay
    for i in range(32):
        h = 0.151 + 0.646 * (1.0 - abs(i - 19) * 0.048) ** 2
        p.box((i - 15.5) * 0.054, 0.0, 0.004, 0.021, h, 0.012, r.trim if i % 3 else b.cobalt, cut=0.009)
    for sign in (-1.0, 1.0):
        sweep(
            p,
            ((-0.844, 0.0), (-0.107, 0.441 * sign), (0.524, 0.464 * sign), (0.838, 0.0)),
            0.012,
            r.tube,
            0.012,
            19,
        )
