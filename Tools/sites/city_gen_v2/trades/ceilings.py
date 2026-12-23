"""Branching rails, curved ribs and ceiling islands hung over each counter."""

from .details import fans, sweep


def luminaire(r):
    f = r.m
    y = r.reach - 0.164
    z = 3.057 + (r.i % 4) * 0.117
    p = f.moved(r.x + 0.14, y, z)
    span = 1.04 + 0.06 * (r.i % 3)
    p.box(0.0, 0.0, 3.89 - z, 1.457, 0.221, 0.151, r.frame, cut=0.033)
    for sign in (-1.0, 1.0):
        x = sign * 0.452
        p.beam((x, 0.0, 0.016), (x, 0.0, 3.91 - z), 0.036, r.trim, n=8)
        p.drum(x, 0.0, 0.088, 0.042, 0.042, 0.143, r.frame, 9)
    p.box(0.0, 0.0, 0.012, span + 0.159, 0.321, 0.131, r.frame, cut=0.089, segments=3)
    p.box(0.0, -0.151, 0.007, span - 0.141, 0.022, 0.046, r.trim)
    p.box(0.0, 0.0, -0.053, span + 0.044, 0.274, 0.029, f.graphite, cut=0.087)
    p.box(0.0, 0.0, -0.068, span, 0.227, 0.032, r.lens, cut=0.074, segments=3)
    p.fixture("task", (0.0, 0.0, -0.112), (0.0, 0.018, -1.0), (span - 0.08, 0.174), 1273, 4.09, r.p.task)
    return p


def crown(r, p, h):
    n = 15 if r.name == "orrery" else 9
    q = p.moved(0.0, 0.0, h)
    for x, y, a in fans(0.791, n):
        g = q.moved(x, y, yaw=a)
        g.box(0.031, 0.0, 0.0, 0.471, 0.084, 0.067, r.trim, cut=0.017)
        g.box(0.17, 0.0, -0.037, 0.131, 0.059, 0.024, r.tube if n == 9 else r.lens)
        g.drum(0.193, 0.0, 0.216, 0.02, 0.02, 0.417, g.steel, 8)
    q.ring(0.0, 0.0, 0.0, 0.84, 0.84, 0.063, 0.118, r.frame, 36)
    q.ring(0.0, 0.0, -0.047, 0.842, 0.842, 0.016, 0.038, r.tube, 36)
    q.ring(0.0, 0.0, 0.0, 0.599, 0.599, 0.033, 0.088, r.trim, 36)
    q.ring(0.0, 0.0, 0.105, 0.726, 0.726, 0.041, 0.058, r.frame, 36)
    for i in range(3):
        f = q.moved(yaw=i * 120.0)
        f.beam((0.0, 0.56, 0.026), (0.0, 0.73, 0.131), 0.029, r.trim, n=7)


def vault(r):
    # Each curved timber or fired rib springs from a side-wall stanchion.
    for i in range(5):
        p = r.m.elevation(0.0, 0.544 + 0.492 * i, 2.956)
        sag = 0.811 if r.name == "luthier" else 0.602 + 0.041 * i
        for side in (-1.0, 1.0):
            q = p.moved(side=side)
            sweep(q, ((1.828, 0.0), (1.48, 0.52), (0.69, sag), (0.0, sag)), 0.094, r.top, steps=9)
            q.box(1.793, 0.032, 0.0, 0.17, 0.197, 0.154, r.trim, cut=0.046)
            q.box(0.897, sag + 0.036, 0.0, 0.053, 0.702, 0.052, r.frame)
        p.box(0.0, sag, 0.0, 0.189, 0.128, 0.136, r.trim, cut=0.037)
        if i % 2:
            p.drum(0.0, sag, 0.061, 0.042, 0.042, 0.053, r.tube, 12)


def gantry(r):
    q = r.m
    for sign in (-1.0, 1.0):
        x = sign * 1.453
        q.box(x, 1.52, 3.774, 0.201, 2.566, 0.286, q.graphite, cut=0.039)
        q.box(x, 1.528, 3.651, 0.284, 2.598, 0.061, r.trim)
        for i in range(8):
            q.box(x, 0.511 + i * 0.279, 3.623, 0.196, 0.144, 0.029, q.tire)
        for j in range(2):
            u = x - sign * (0.31 + 0.104 * j)
            z = 3.737 - 0.101 * j
            q.beam((u, 0.252, z), (u, 2.953, z), 0.093, r.frame if j else q.steel, n=9)
            for y in (0.639, 1.487, 2.351):
                q.beam((u, y - 0.036, z), (u, y + 0.036, z), 0.126, r.trim, n=9)
                q.box(u, y, 3.824, 0.058, 0.049, 0.237 + j * 0.125, q.steel)
    for i in range(3):
        f = q.moved(0.0, 0.717 + 0.82 * i, 3.751)
        f.box(0.0, 0.0, 0.0, 3.246, 0.125, 0.155, r.frame, cut=0.019)
        f.box(0.0, 0.0, -0.08, 2.874, 0.096, 0.018, q.tire)


def pleats(r):
    q = r.m
    # Alternating ceramic coffers taper across the room. The two seams
    # framing each lamp continue down the pilasters of the tall cabinet.
    for i in range(13):
        x = 0.261 * (i - 6)
        h = (i - 6) ** 2 * 0.0095 + 0.202
        f = q.moved(x, 1.533, 3.941)
        f.box(0.0, 0.0, -h * 0.412, 0.226, 2.571, h, r.top if i % 2 else r.wall, cut=0.025)
        f.box(0.0, 0.0, -h * 0.912, 0.105, 2.494, 0.032, r.trim if i % 4 else r.tube)
        for sign in (-1.0, 1.0):
            f.box(0.0, 1.164 * sign, -h * 0.871 - 0.012, 0.257, 0.161, 0.068, q.graphite)


def build(r):
    if r.p.form in ("truss", "fork", "airlock", "cradle"):
        gantry(r)
    elif r.p.form in ("lyre", "petal", "spring"):
        vault(r)
    elif r.p.form in ("fold", "theatre", "lantern"):
        pleats(r)
    p = luminaire(r)
    if r.p.form in ("orbit", "coil"):
        # Hang from the true deck, even where the lens is higher or lower.
        crown(r, p, 3.63 - p.pt(0.0, 0.0, 0.0)[2])
