"""Stairs over the two buried flights, and the link from the western forecourt."""

from .carving import AGED, NIGHT, STONE, TILE, VEIN, cap, picket, plate, slab


def handrail(m, x, w, y0, y1, a, b, main):
    # Align the line of the handrail with the nosing rather than the riser.
    count = max(3, round((y1 - y0) / 1.44))
    for i in range(count + 1):
        t = i / count
        y = y0 + (y1 - y0) * t
        h = a + (b - a) * t
        if i in (0, count):
            m.drum(x, y, h + 0.389, 0.115, 0.115, 1.01, m.bronze, 10, True)
            cap(m, x, y, h - 0.106, 0.195, 0.249, m.steel, 10)
            cap(m, x, y, h + 0.705, 0.15, 0.12, m.brass, 10)
            m.drum(x, y, h + 0.812, 0.131, 0.131, 0.083, m.lit, 10)
        else:
            picket(m, x, y, h - 0.19, 1.074, m.bronze, True)
    for z, d, t, slot in (
        (0.85, 0.121, 0.083, m.brass),
        (0.904, 0.114, 0.056, m.timber),
        (0.36, 0.054, 0.058, m.steel),
    ):
        m.beam(
            (x, y0 - 0.153, a + z - 0.043),
            (x, y1 + 0.159, b + z + 0.042),
            d,
            slot,
            t,
            z == 0.85,
            n=8 if z != 0.36 else 4,
        )
    if main:
        m.beam((x, y0 - 0.126, a + 0.777 - 0.038), (x, y1 + 0.126, b + 0.777 + 0.031), 0.052, m.lit, 0.046)


def flight(m, y0, y1, low, high, n, width, *, rails=(), main=False):
    rise = (high - low) / n
    run = (y1 - y0) / n
    if rise < 0.15 or rise > 0.195 or run < 0.348:
        raise ValueError((rise, run))
    for j in range(n):
        y, h = y0 + j * run, low + rise * (j + 1)
        # One solid across the width. Seat each riser down into the previous
        # tread so even a fast, diagonal approach has a continuous surface.
        bottom = low - 0.063 - 0.013 * (j % 3)
        depth = h - bottom
        w = width - 0.028 * j
        m.box(0.0, y + run * 0.5, h - 0.5 * depth, w, run + 0.003, depth, VEIN if j % 5 else STONE, True)
        # The fluted nosing returns into the stone. End-stop lamps are
        # individually built between the brass edge and the shadow line.
        m.box(0.0, y + 0.022, h - 0.029, w - 0.106, 0.066, 0.071, m.bronze)
        m.box(0.0, y + 0.063, h - 0.004, w - 0.146, 0.044, 0.032, m.brass)
        if j % 3 == 0 or j == n - 1:
            for side in (-1.0, 1.0):
                m.box(side * w * 0.39, y - 0.009, h - 0.059, w * 0.146, 0.039, 0.05, m.lit)
        for side in (-1.0, 1.0):
            m.box(side * (w * 0.5 - 0.349), y + 0.52 * run, h + 0.001, 0.058, 0.89 * run, 0.017, TILE)
        if main:
            for side in (-1.0, 1.0):
                for x, ww, slot in ((2.034, 0.069, m.brass), (2.178, 0.168, NIGHT)):
                    m.box(side * x, y + 0.56 * run, h + 0.005, ww, 0.80 * run, 0.017, slot)
                    m.box(side * x, y - 0.01, h - 0.11, ww - 0.009, 0.033, 0.112, slot)
            # Recessed transverse movement joints in the flight's broad stones.
            for k in range(-3, 4):
                x = k * 3.19 + 0.791 * (j % 2)
                slab(m, x, y + 0.536 * run, h + 0.006, 0.027, 0.81 * run, 0.010, TILE)
    for x in rails:
        handrail(m, x, width, y0 + run * 0.16, y1 - run * 0.50, low + 0.69 * rise, high - 0.106 * rise, main)


def foot(m, x, y, z, side):
    q = m.moved(x, y, z, side=side)
    plate(q, 0.0, 0.0, -0.12, 1.151, 1.523, 0.53, AGED, True, 0.068, 0.17)
    plate(q, 0.0, 0.0, 0.367, 1.02, 1.413, 0.154, m.brass, False, 0.041, 0.12)
    plate(q, 0.0, 0.0, 0.482, 0.883, 1.226, 0.712, STONE, True, 0.062, 0.08)
    plate(q, 0.0, 0.0, 1.137, 0.974, 1.358, 0.179, NIGHT, False, 0.038, 0.069)
    for u in (-0.295, 0.295):
        q.box(u, -0.618, 0.856, 0.058, 0.076, 0.623, m.brass)
    q.box(0.0, -0.636, 0.873, 0.242, 0.078, 0.443, m.lit, False, 0.033)
    cap(q, 0.0, 0.0, 1.261, 0.425, 0.189, m.bronze)
    q.drum(0.0, 0.0, 1.585, 0.325, 0.325, 0.338, m.lit, 16)
    cap(q, 0.0, 0.0, 1.732, 0.421, 0.142, m.steel)
    cap(q, 0.0, 0.0, 1.833, 0.317, 0.12, m.brass)


def processional(m):
    """The arrival level is 2.19 m, middle slab 4.00 m and lobby 6.14 m."""
    # Measured against the legacy shell. Its front slab crosses and buries
    # the lower eight risers, then the upper slab overtakes the last three.
    flight(m, -23.67, -16.64, 2.19, 4.051, 11, 25.17, rails=(-8.47, 8.47), main=True)
    slab(m, 0.0, -15.537, 4.043, 24.872, 2.239, 0.381, STONE, True)
    for side in (-1.0, 1.0):
        q = m.moved(side=side)
        # Stone cheek with a bronze drip and a low lamp on the actual plinth.
        for h, w, slot in ((0.02, 0.871, STONE), (0.493, 0.998, VEIN), (0.583, 0.886, m.brass)):
            q.beam(
                (12.714, -23.37, 2.27 + h),
                (12.714, -16.98, 4.06 + h),
                w,
                slot,
                0.926 if h < 0.1 else 0.119,
                h < 0.1,
            )
        foot(m, side * 12.751, -23.52, 2.19, side)
        # Existing 4.6 m walls behind these two cheeks carry a pair of end
        # pilasters, set into each face, leaving every existing joint intact.
        plate(q, 14.2, -17.83, 2.052, 2.718, 1.323, 3.97, STONE, True, 0.186, 0.379, 2)
        q.box(14.2, -18.494, 4.35, 1.871, 0.171, 3.29, NIGHT, False, 0.076)
        for x in (-0.544, 0.0, 0.544):
            q.box(14.2 + x, -18.536, 4.34, 0.116, 0.199, 3.454, m.brass)
        for y in (-17.52, -12.48):
            plate(q, 14.2, y, 6.488, 2.61, 2.644, 0.703, VEIN, False, 0.153, 0.394, 2)
            cap(q, 14.2, y, 7.124, 1.06, 0.28, NIGHT)
            q.drum(14.2, y, 7.714, 0.69, 0.69, 0.731, m.lit, 16)
            cap(q, 14.2, y, 8.036, 0.821, 0.206, m.brass)
        for x in (2.034, 2.178):
            slab(q, x, -15.502, 4.054, 0.073 if x < 2.1 else 0.16, 2.117, 0.025, m.brass if x < 2.1 else NIGHT)
    flight(m, -14.424, -7.43, 4.046, 6.185, 12, 25.92, rails=(-8.94, 8.94), main=True)
    slab(m, 0.0, -5.115, 6.174, 25.743, 4.637, 2.221, VEIN, True)
    for s in (-1.0, 1.0):
        for x, w, mat in ((2.034, 0.076, m.brass), (2.178, 0.163, NIGHT)):
            slab(m, s * x, -5.095, 6.184, w, 4.6, 0.017, mat)
            slab(m, s * x, 0.545, 6.151, w, 6.62, 0.023, mat)
    for x in (-21.0, 21.0):
        cap(m, x, -5.5, 3.816, 2.187, 2.431, STONE, 16, True, 0.185)
        m.ring(x, -5.5, 5.823, 2.234, 2.234, 0.264, 0.337, m.bronze, 16)


def western(m):
    # The strip to the west is paved to z=.14. A 2.8 m path on top of
    # the outer wall turns north around the existing garden bed.
    q = m.moved(-69.0, -36.2, 0.0, -90.0)
    flight(q, -6.94, 0.384, 0.141, 2.036, 11, 13.91, rails=(-5.74, 5.74))
    for s in (-1.0, 1.0):
        foot(q, s * 7.113, -6.602, 0.154, s)
        q.beam((s * 7.024, -6.53, 0.468), (s * 7.024, 0.12, 2.324), 0.717, STONE, 0.767, True)
        q.beam((s * 7.024, -6.49, 0.873), (s * 7.024, 0.12, 2.727), 0.783, m.brass, 0.106)
        q.beam((s * 7.024, -6.47, 0.77), (s * 7.024, 0.12, 2.628), 0.795, m.lit, 0.063)
    # Rear stair is set above the unoccupied western plaza. The coffee
    # terrace and Atlas balcony retain their separate landing and bridge.
    q = m.moved(-65.0, 29.3, 0.0, -90.0)
    plate(q, 0.0, -4.893, 0.081, 12.637, 2.88, 1.946, STONE, True, 0.154, 0.193, 2)
    flight(q, -4.308, 0.238, 2.026, 4.051, 11, 11.717, rails=(-4.68, 4.68))
    flight(q, 1.227, 6.333, 4.0, 6.033, 11, 11.292, rails=(-4.54, 4.54))


def build(m):
    processional(m)
    western(m)
