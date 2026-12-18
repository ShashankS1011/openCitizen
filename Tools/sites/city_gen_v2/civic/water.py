"""The orbital fountain and the pair of tide gardens at the foot of the Senate."""

from .carving import AGED, NIGHT, STONE, TILE, VEIN, arc, cap, plate, slab, bind


def basin(m):
    # The original octagon rises from the axis carpet to z=3.2. Keep
    # the cyan sphere suspended between its three moving-room armillae.
    q = m.moved(0.0, -36.0, 2.19)
    q.ring(0.0, 0.0, 0.003, 10.12, 10.12, 0.514, 0.027, TILE, 88)
    q.ring(0.0, 0.0, 0.012, 9.716, 9.716, 0.101, 0.041, m.brass, 88)
    q.ring(0.0, 0.0, 0.008, 10.211, 10.211, 0.069, 0.026, m.brass, 88)
    for j in range(8):
        # The minute scale and four cardinal sights belong to the stonework.
        a = j * 45.0
        v = q.moved(yaw=a)
        arc(q, 0.0, 0.0, 0.004, 10.516, a - 17.0, a + 17.0, 0.088, 0.023, m.bronze, n=10)
        for i in range(-3, 4):
            t = v.moved(yaw=i * 5.0)
            slab(t, 10.583, 0.0, 0.026, 0.711 if i == 0 else 0.317, 0.098 if i == 0 else 0.059, 0.032, m.brass)
        q1 = 1.0 if j % 2 == 0 else 0.72
        v.face(
            [(11.117, -0.425 * q1, 0.01), (11.844, 0.0, 0.01), (11.117, 0.425 * q1, 0.01), (10.922, 0.0, 0.01)],
            m.bronze,
        )
        plate(v, 8.74, 0.0, 0.277, 1.82, 1.058, 0.766, NIGHT, False, 0.102, 0.207, 2)
        plate(v, 8.74, 0.0, 0.989, 1.70, 1.194, 0.131, m.brass, False, 0.043, 0.184, 2)
        cap(v, 8.88, 0.0, 1.092, 0.403, 0.179, m.brass, 12)
        cap(v, 8.88, 0.0, 1.241, 0.308, 0.136, m.lit, 12)
        v = q.moved(yaw=a + 22.5)
        # The curved basin is cast between the flat faces of the octagon.
        v.box(8.706, 0.0, 0.479, 0.446, 5.762, 0.802, m.bronze, False, 0.201)
        v.box(8.931, 0.0, 0.477, 0.134, 5.477, 0.384, NIGHT, False, 0.045)
        for i in range(-5, 6):
            v.box(9.007, 0.496 * i, 0.477, 0.072, 0.179, 0.293, m.brass)
        for k in (-1.0, 1.0):
            v.box(8.974, 1.399 * k, 0.738, 0.147, 2.619, 0.081, m.lit)
    for r, z, h, mat in (
        (4.544, 1.34, 0.182, NIGHT),
        (4.418, 1.48, 0.154, m.brass),
        (3.947, 2.01, 0.347, m.steel),
        (3.743, 2.23, 0.193, m.lit),
        (3.424, 2.963, 0.539, m.bronze),
        (3.217, 3.74, 0.884, m.steel),
    ):
        q.ring(0.0, 0.0, z, r, r, 0.764, h, mat, 24)
    # The lower carriage runs up around the hour ring and leaves the
    # sight through the middle unbroken. A pair of sockets tie each leg
    # to the bronze bed, above the waterline.
    for side in (-1.0, 1.0):
        v = q.moved(yaw=19.0, side=side)
        sections = []
        for x, z, thick, wide in (
            (2.00, 1.19, 1.84, 3.24),
            (3.38, 2.91, 1.42, 2.81),
            (4.52, 4.5, 1.20, 1.96),
            (5.269, 6.41, 0.931, 1.023),
            (5.749, 9.00, 0.44, 0.718),
        ):
            sections.append(
                [
                    (x + dx, dy, z)
                    for dx, dy in (
                        (-0.52 * thick, -0.34 * wide),
                        (-0.32 * thick, -0.5 * wide),
                        (0.23 * thick, -0.5 * wide),
                        (0.55 * thick, -0.15 * wide),
                        (0.55 * thick, 0.15 * wide),
                        (0.23 * thick, 0.5 * wide),
                        (-0.32 * thick, 0.5 * wide),
                        (-0.52 * thick, 0.34 * wide),
                    )
                ]
            )
        bind(v, sections, (m.brass, m.bronze, m.brass, m.cyan, m.brass, m.bronze, m.brass, NIGHT), True)
        u = v.elevation(5.465, -0.254, 8.476)
        cap(u, 0.0, 0.0, -0.508, 0.661, 1.077, NIGHT, 18)
        cap(u, 0.0, 0.0, 0.491, 0.492, 0.136, m.brass, 18)
        cap(u, 0.0, 0.0, 0.591, 0.197, 0.068, m.lit, 14)


def sills(m):
    # Outside the marked stair routes. The two existing water planes are
    # left exposed inside new raised, stepped stone copings and a fine weir.
    q = m.moved(36.0, -36.0, 0.0)
    for z, w, d, t, b, h, mat in (
        (2.624, 34.662, 22.617, 1.623, 0.431, 0.182, STONE),
        (2.782, 34.451, 22.411, 0.208, 0.353, 0.107, m.bronze),
        (2.793, 33.949, 21.944, 0.136, 0.183, 0.049, TILE),
        (2.778, 32.918, 20.892, 0.319, 0.438, 0.065, TILE),
        (2.694, 31.772, 19.813, 0.589, 0.861, 0.228, VEIN),
        (2.746, 30.913, 18.937, 0.141, 1.011, 0.184, m.brass),
        (2.708, 30.622, 18.651, 0.341, 1.208, 0.078, NIGHT),
    ):
        q.rim(0.0, 0.0, z, w, d, t, b, h, mat, 4)
    # A narrow, continuous collision curb follows the outside of the water.
    for s in (-1.0, 1.0):
        m.box(36.0, -36.0 + s * 10.187, 2.723, 34.28, 1.982, 0.255, -1, True)
        m.box(36.0 + s * 16.197, -36.0, 2.723, 2.031, 18.656, 0.255, -1, True)
        for x, y, turn, length, n in (
            (36.0, -36.0 + s * 10.333, 0.0, 31.62, 19),
            (36.0 + s * 16.291, -36.0, 90.0, 17.51, 11),
        ):
            v = m.moved(x, y, 2.808, turn)
            for k in range(n):
                u = length * ((k + 0.5) / n - 0.5)
                v.box(u, 0.0, -0.003, 0.039, 1.177, 0.025, m.bronze)
            for sign in (-1.0, 1.0):
                u = (length * 0.5 - 1.7) * sign
                v.box(u, 0.0, 0.01, 2.263, 0.203, 0.046, NIGHT, False, 0.041)
                for i in range(-5, 6):
                    v.box(u + 0.196 * i, 0.0, 0.033, 0.056, 0.215, 0.018, m.brass)
        # Divided inlet combs. A small copper bridge spans the water-side
        # grate at the head of each pool and lights the inner edge.
        v = m.moved(36.0 + s * 9.55, -26.25, 2.745)
        plate(v, 0.0, -0.29, -0.103, 5.812, 1.427, 0.222, m.bronze, True, 0.066, 0.357, 2)
        plate(v, 0.0, -0.401, 0.104, 4.985, 0.917, 0.107, NIGHT)
        for j in range(-10, 11):
            v.box(j * 0.212, -0.489, 0.221, 0.091, 0.715, 0.048, m.brass)
        for a in (-1.0, 1.0):
            plate(v, 2.533 * a, -0.357, 0.035, 0.783, 1.009, 0.65, STONE, True, 0.091, 0.175)
        v.box(0.0, -0.332, 0.724, 5.762, 0.761, 0.253, VEIN, True, 0.091)
        v.box(0.0, -0.706, 0.569, 4.421, 0.101, 0.142, m.lit)
    # The field of stone changes across these joints. They mark the
    # active shoreline without painting a stripe along the street.
    for y in (-48.213, -23.78):
        slab(m, 36.0, y, 2.018, 34.71, 0.147, 0.037, m.bronze)
        slab(m, 36.0, y + 0.231, 2.011, 34.707, 0.064, 0.028, m.steel)
    # Slot drains under the coping pick up runoff from the paved walk.
    for y in (-47.419, -24.564):
        u = m.moved(36.0, y)
        slab(u, 0.0, 0.0, 2.012, 33.618, 0.321, 0.035, NIGHT)
        for i in range(73):
            slab(u, (i - 36) * 0.451, 0.0, 2.024, 0.074, 0.286, 0.041, m.steel)
    for x in (16.409, 17.735, 53.336):
        slab(m, x, -36.0, 2.019, 0.112, 23.671, 0.044, m.brass)
    for y in (-47.98, -43.12, -38.26, -33.4, -28.54, -23.68):
        slab(m, 16.363, y, 2.012, 4.651, 0.048, 0.021, TILE)


def paving(m):
    # Different joint pitches signal the change to non-slip waterfront stone.
    for x in (22.0, 42.2):
        slab(m, x, -51.274, 2.013, 0.103, 8.823, 0.037, m.brass)
    for y in (-55.323, -54.983, -50.119, -49.776):
        slab(m, 41.0, y, 2.0115, 53.941, 0.051, 0.031, TILE)
    for x in range(15, 69, 3):
        slab(m, x, -51.144, 2.005, 0.021, 9.169, 0.021, AGED)
    for x in (13.69, 13.359):
        slab(m, x, -35.62, 2.203, 0.11, 40.549, 0.036, m.brass)
    for y in (-53.84, -52.023, -49.316, -23.926):
        slab(m, 6.5, y, 2.199, 12.68, 0.027, 0.018, TILE)


def build(m):
    basin(m)
    for sign in (-1.0, 1.0):
        q = m.moved(side=sign)
        sills(q)
        paving(q)
