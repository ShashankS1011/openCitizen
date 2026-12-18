"""Paired tide beds, axial orchard and the covered benches at the chamber walk."""

from random import Random
from .carving import AGED, CEDAR, NIGHT, SEAL, STONE, TILE, VEIN, arc, cap, plate, point, slab


def ribbon(m, x, y, z, length):
    """A gridded bronze return conceals the downpipes and the irrigation rail."""
    v = m.moved(x, y, z)
    v.box(0.0, 0.01, -0.119, length, 0.241, 0.324, NIGHT, False, 0.067)
    v.box(0.0, -0.008, -0.03, length - 0.227, 0.28, 0.104, m.brass, False, 0.03)
    for i in range(round(length / 1.04)):
        u = (i + 0.5) / round(length / 1.04) - 0.5
        v.box(u * length, -0.087, -0.207, 0.137, 0.144, 0.242, m.bronze)
    for s in (-1, 1):
        u = (length * 0.5 - 0.713) * s
        v.box(u, -0.121, -0.167, 1.053, 0.081, 0.073, m.lit)


def settle(m, x, y, z, length):
    """Flush with a planter. Caps, slats and legs reference the same seat level."""
    v = m.moved(x, y, z)
    for u in (length * -0.435, 0.0, length * 0.435):
        plate(v, u, 0.026, -0.04, 0.245, 0.629, 0.437, m.bronze, False, 0.042, 0.071)
        v.box(u, 0.008, 0.365, 0.406, 0.652, 0.084, NIGHT, False, 0.035)
    # A thin proxy includes the slatted top and the volume under it.
    v.box(0.0, 0.0, 0.216, length, 0.679, 0.477, -1, True)
    for i in range(5):
        v.box(0.0, (i - 2) * 0.139, 0.43, length, 0.123, 0.076, CEDAR, False, 0.031)
    for sign in (-1, 1):
        v.box(sign * (length * 0.5 - 0.202), 0.055, 0.468, 0.055, 0.561, 0.02, m.brass)
        v.box(sign * (length * 0.5 - 0.025), 0.012, 0.414, 0.081, 0.683, 0.139, m.bronze, False, 0.026)
        u = sign * length * 0.319
        v.box(u, -0.296, 0.371, 0.932, 0.043, 0.068, m.lit)


def orchard(q):
    # Replace only the visible face of a legacy block of turf. The carved
    # maritime relief on its rear half begins at z=5.48, y=-23.8.
    m = q.moved(60.0, -35.901)
    plate(m, 0.0, 0.0, 3.421, 9.901, 22.6, 1.326, AGED, True, 0.103, 0.406, 2)
    m.rim(0.0, 0.0, 4.438, 9.985, 22.72, 0.222, 0.47, 0.23, m.bronze, 3)
    m.rim(0.0, 0.0, 4.596, 10.087, 22.808, 0.56, 0.524, 0.337, STONE, 3)
    m.rim(0.0, 0.0, 4.906, 9.482, 22.203, 0.078, 0.267, 0.058, m.brass, 2)
    plate(m, 0.0, 0.0, 4.715, 9.673, 22.371, 0.15, m.leaf, True, 0.041, 0.392, 2)
    for s in (-1.0, 1.0):
        a = m.moved(x=s * 5.972, y=0.057, yaw=90 * s)
        ribbon(a, 0.0, 0.0, 3.399, 24.78)
        plate(a, 0.0, -0.019, 2.016, 24.844, 0.375, 1.269, SEAL, True, 0.113, 0.156)
        for j in range(7):
            a.box((j - 3.0) * 3.878, -0.206, 2.664, 0.11, 0.092, 1.265, VEIN, False, 0.023)
        for y in (-7.0, 1.0, 8.0):
            cap(m, s * 5.51, y, 3.492, 0.207, 0.332, m.steel, 12)
            m.drum(s * 5.51, y, 3.918, 0.178, 0.178, 0.227, m.lit, 12)
            cap(m, s * 5.51, y, 4.011, 0.204, 0.093, m.bronze, 12)
    r = m.moved(y=-13.051)
    plate(r, 0.0, -0.243, 1.971, 12.375, 1.189, 1.316, STONE, True, 0.139, 0.391, 3)
    r.rim(0.0, -0.199, 3.181, 12.417, 1.341, 0.313, 0.46, 0.298, VEIN, 2)
    ribbon(r, 0.0, -0.839, 3.101, 11.741)
    for s in (-1.0, 1.0):
        settle(r, 2.723 * s, -1.299, 2.0, 4.577)
    plate(r, 0.0, 0.842, 3.236, 10.76, 2.384, 0.521, m.bronze, True, 0.075, 0.299)
    plate(r, 0.0, 0.846, 3.611, 10.495, 2.217, 0.543, STONE, True, 0.082, 0.359)
    r.rim(0.0, 0.834, 4.058, 10.599, 2.412, 0.129, 0.423, 0.157, m.brass, 2)
    slab(r, 0.0, 0.888, 4.171, 10.288, 1.981, 0.092, m.leaf)
    # The ends of the old turf blocks extend into the bases of the two
    # stone reliefs. Close the exposed irrigation trench with a cast shoe.
    plate(q, 60.0, -16.314, 3.538, 10.022, 16.954, 1.287, AGED, True, 0.082, 0.284, 2)
    q.rim(60.0, -16.314, 4.617, 10.146, 16.872, 0.161, 0.32, 0.225, NIGHT, 2)
    plate(q, 60.0, -16.314, 4.793, 10.215, 16.698, 0.273, STONE, True, 0.081, 0.378, 2)
    for s in (-1.0, 1.0):
        t = q.moved(60.0 + s * 5.074, -16.313, 4.176, 90.0 * s)
        t.box(0.0, -0.0, 0.0, 16.493, 0.136, 0.603, TILE)
        for i in range(19):
            t.box((i - 9) * 0.838, -0.078, 0.0, 0.204, 0.119, 0.759, m.bronze)
        t.box(0.0, -0.061, 0.303, 16.416, 0.162, 0.09, m.brass)
    # A stepped backing against the second retaining wall.
    plate(q, 32.351, -16.845, 1.893, 31.96, 1.423, 1.799, AGED, True, 0.135, 0.484, 2)
    ribbon(q, 32.354, -17.521, 3.658, 31.511)
    for i in range(3):
        u = 21.885 + i * 10.563
        plate(q, u, -17.237, 3.654, 10.508, 1.194, 0.454, VEIN, True, 0.05, 0.14)
        settle(q, u, -17.957, 2.0, 6.13)
        for s in (-1, 1):
            q.box(u + 4.68 * s, -17.568, 2.751, 0.083, 0.136, 1.492, m.brass)
    # Narrow flowering palette over this edge and a deeper secondary bed on
    # the next terrace. The service walk between them remains at z=4.
    plate(q, 31.364, -15.959, 3.889, 29.583, 3.657, 0.609, STONE, True, 0.114, 0.971, 3)
    q.rim(31.364, -15.959, 4.209, 29.711, 3.799, 0.144, 1.026, 0.141, m.bronze, 4)
    plate(q, 31.364, -15.968, 4.349, 29.126, 3.316, 0.229, AGED, True, 0.049, 0.901, 3)
    q.rim(31.364, -15.968, 4.53, 29.226, 3.404, 0.236, 0.947, 0.186, VEIN, 3)
    q.rim(31.364, -15.968, 4.694, 29.164, 3.329, 0.069, 0.896, 0.056, m.brass, 3)
    for x in (25.35, 34.42):
        plate(q, x, -7.984, 3.956, 8.73, 3.568, 1.106, STONE, True, 0.147, 1.161, 3)
        plate(q, x, -7.97, 5.006, 8.123, 3.284, 0.437, NIGHT, True, 0.096, 1.151, 3)
        q.rim(x, -7.97, 5.391, 8.319, 3.42, 0.189, 1.25, 0.238, VEIN, 3)
        q.rim(x, -7.97, 5.561, 8.427, 3.532, 0.103, 1.24, 0.095, m.brass, 3)
        plate(q, x, -7.97, 5.294, 7.949, 3.052, 0.246, m.leaf, True, 0.051, 1.048, 3)


def petal(m, j):
    """Radial fan over the shaded benches. Four-section folded ivory cells,
    separated by open rain slots. Their rear folds return to the same hub."""
    q = m.moved(yaw=j * 22.5)

    def profile(d, w, z, h):
        return [(d, -w, z), (d, 0.0, z - 0.123), (d, w, z), (d, w, z + h), (d, 0.0, z + h + 0.062), (d, -w, z + h)]

    q.loft(
        [
            profile(*s)
            for s in (
                (0.57, 0.137, 3.763, 0.18),
                (1.988, 0.362, 4.237, 0.19),
                (3.466, 0.631, 4.073, 0.173),
                (4.927, 0.898, 3.748, 0.123),
            )
        ],
        m.hull,
    )
    # Slender rib tucked under each fold.
    for i, (d, z, u, h) in enumerate(
        ((0.409, 3.517, 2.03, 4.11), (1.9, 4.097, 3.506, 3.908), (3.451, 3.927, 4.982, 3.594))
    ):
        q.beam((d, 0.0, z), (u, 0.0, h), 0.141 - 0.013 * i, m.bronze, 0.189)
    q.beam((4.868, -0.859, 3.754), (4.868, 0.859, 3.754), 0.114, m.brass, 0.159)
    q.beam((2.9, 0.0, 3.888), (4.368, 0.0, 3.567), 0.072, m.lit, 0.075)


def overlook(q):
    """Open crescent seats allow unbroken passage from the western stairs."""
    p = q.moved(36.93, 30.813, 6.14)
    cap(p, 0.0, 0.0, -0.114, 1.03, 0.462, SEAL, 24, True, 0.082)
    cap(p, 0.0, 0.0, 0.244, 0.845, 0.289, p.bronze, 24, True)
    p.drum(0.0, 0.0, 1.953, 0.277, 0.277, 3.127, NIGHT, 16, True)
    for i in range(6):
        v = p.moved(yaw=i * 60.0)
        v.box(0.271, 0.0, 1.995, 0.127, 0.115, 3.169, p.brass)
        v.box(0.34, 0.0, 1.597, 0.061, 0.055, 1.319, p.lit)
    cap(p, 0.0, 0.0, 3.013, 0.416, 0.657, p.bronze, 16, True)
    cap(p, 0.0, 0.0, 3.508, 0.695, 0.421, p.bronze, 16)
    cap(p, 0.0, 0.0, 3.851, 0.769, 0.307, p.hull, 16)
    cap(p, 0.0, 0.0, 4.059, 0.494, 0.202, p.brass, 16)
    for j in range(16):
        petal(p, j)
    for a in (-71.0, 109.0):
        arc(p, 0.0, 0.0, 0.144, 2.51, a, a + 136.0, 0.523, 0.351, STONE, True, 19)
        arc(p, 0.0, 0.0, 0.338, 2.51, a - 0.3, a + 136.3, 0.671, 0.149, NIGHT, True, 19)
        for k in range(4):
            arc(p, 0.0, 0.0, 0.435, 2.273 + k * 0.158, a - 0.2, a + 136.2, 0.141, 0.081, CEDAR, False, 19)
        for k in range(12):
            u, v = point(a + 5.4 + 11.3 * k, 2.51)
            p.moved(u, v, 0.209, a + 5.4 + 11.3 * k).box(0.0, 0.0, 0.0, 0.56, 0.041, 0.214, p.brass)
    for x, y, w in ((37.815, 39.489, 23.14), (52.98, 27.194, 6.994)):
        r = q.moved(x, y, 6.098)
        plate(r, 0.0, 0.0, -0.022, w, 5.553, 0.739, SEAL, True, 0.153, 2.117, 4)
        r.rim(0.0, 0.0, 0.486, w + 0.152, 5.713, 0.277, 2.136, 0.131, p.bronze, 3)
        plate(r, 0.0, 0.0, 0.611, w - 0.482, 5.018, 0.273, AGED, True, 0.066, 1.853, 4)
        r.rim(0.0, 0.0, 0.776, w - 0.443, 5.077, 0.226, 1.933, 0.219, VEIN, 4)
        r.rim(0.0, 0.0, 0.95, w - 0.345, 5.164, 0.079, 2.01, 0.089, p.brass, 4)
        if w > 10.0:
            for u in (-6.47, 0.0, 6.47):
                settle(r, u, -3.192, 0.042, 4.405)
        else:
            settle(r, 0.0, 3.164, 0.042, 3.119)
    for i in range(3):
        slab(q, 40.321, 22.533 + i * 0.183, 6.155 + 0.002 * i, 32.821, 0.079, 0.033, p.brass if i == 1 else TILE)
    for i in range(13):
        slab(q, 24.791 + 2.58 * i, 33.179, 6.151, 0.023, 19.647, 0.024, AGED)
    slab(q, 40.416, 34.593, 6.159, 32.792, 0.104, 0.042, p.bronze)
    for x in (29.803, 44.667):
        slab(q, x, 28.635, 6.162, 0.126, 11.597, 0.047, p.brass)


def build(m):
    for s in (-1.0, 1.0):
        q = m.moved(side=s)
        orchard(q)
        overlook(q)


def plants():
    """Runs avoid canopy overlap at the ends closest to the reliefs."""
    rng = Random(81302)
    for s in (-1.0, 1.0):
        rows = (
            ((60.51, -43.61, 1.19), (59.12, -36.15, 1.025), (61.83, -29.64, 0.875))
            if s < 0
            else ((58.865, -42.79, 1.232), (61.639, -35.092, 1.046), (62.989, -28.521, 0.881))
        )
        for x, y, k in rows:
            yield "linden", s * x, y, 4.859, rng.uniform(-178.0, 178.0), k
        for x, y, k in ((31.856, 39.589, 1.178), (43.662, 39.375, 0.994), (52.726, 27.4, 1.127)):
            yield "linden", s * x, y, 6.975, rng.uniform(-177.0, 177.0), k * rng.uniform(0.926, 1.064)
        yield "linden", s * (25.22 if s > 0 else 33.075), -15.664, 4.572, 63.0 * s, 1.014 if s > 0 else 0.979

        def row(x, y, dx, dy, n, h, k=0.981, bias=0.0, types=("iris", "bay", "iris", "rush")):
            for i in range(n):
                u = x + dx * i + rng.uniform(-0.169, 0.169)
                v = y + dy * i + rng.uniform(-0.155, 0.155)
                if any((u - a) ** 2 + (v - b) ** 2 < 1.448 for a, b, _ in rows):
                    continue
                yield (
                    rng.choice(types),
                    s * u,
                    v,
                    h,
                    rng.uniform(-180.0, 180.0),
                    k * rng.uniform(0.858, 1.193) + bias,
                )

        yield from row(55.947, -45.88, 0.154, 1.793, 12, 4.861, 1.087)
        yield from row(63.461, -45.191, -0.044, 1.997, 10, 4.86, 1.328, types=("bay", "bay", "rush", "iris"))
        yield from row(57.834, -45.283, 1.564, 0.137, 4, 4.86, 1.127)
        yield from row(58.893, -40.085, 0.179, 2.278, 7, 4.86, 1.34, types=("rush", "bay"))
        yield from row(55.528, -48.199, 1.232, 0.0, 8, 4.163, 0.881, types=("iris", "iris", "bay"))
        yield from row(18.264, -16.196, 1.614, 0.021, 17, 4.573, 1.134)
        for x, step, n in ((22.461, 1.382, 5), (31.678, 1.541, 4)):
            yield from row(x, -8.54, step, 0.0, n, 5.535, 1.115, types=("bay", "rush", "rush", "iris"))
        yield from row(27.975, 38.458, 1.645, 0.041, 12, 6.98, 0.959)
        yield from row(50.782, 26.947, 1.166, 0.122, 4, 6.98, 0.919)
        for i in range(6):
            yield (
                "cascade",
                s * (19.263 + i * 4.817 + rng.uniform(-0.356, 0.356)),
                -17.609,
                4.747,
                -90.0,
                rng.uniform(0.936, 1.227),
            )
        for i in range(5):
            yield (
                "cascade",
                s * 64.997,
                -45.1 + i * 4.579,
                4.963,
                (0.0 if s > 0 else 180.0),
                rng.uniform(0.851, 1.183),
            )
