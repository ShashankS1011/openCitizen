"""Built-in furniture around a through aisle and a shallow occupied worktop."""


def bench(r, height=0.829, depth=0.672, bays=3, *, start=0.803, end=2.865):
    """Fitted to the right-hand workshop wall, viewed from the centre aisle."""
    width = end - start
    p = r.m.moved(1.862 - depth * 0.5, 0.5 * (start + end), yaw=-90.0)
    p.solid(0.0, 0.0, height / 2 + 0.017, width, depth, height - 0.034, cut=0.048)
    p.box(0.0, 0.0, 0.163, width - 0.128, depth - 0.104, 0.249, p.tire, cut=0.032)
    p.box(0.0, 0.0, height * 0.5 + 0.029, width - 0.042, depth - 0.046, height - 0.198, r.frame, cut=0.029)
    p.taper(
        0.0,
        0.0,
        height,
        width,
        depth,
        0.041,
        [(-0.103, 0.013), (-0.083, 0.0), (-0.012, 0.0), (0.0, 0.011)],
        r.top,
    )
    p.box(0.0, -0.5 * depth, height - 0.06, width - 0.181, 0.019, 0.019, r.trim)
    pitch = (width - 0.112) / bays
    for i in range(bays):
        piece = p.elevation(pitch * (i - 0.5 * (bays - 1)), 0.022 - depth * 0.5, height * 0.49 + 0.02)
        piece.plate(pitch - 0.016, height - 0.361, 0.023, r.wall, 0.034)
        piece.box(0.0, height * 0.5 - 0.23, 0.032, pitch - 0.146, 0.026, 0.045, r.trim, cut=0.012)
        for sign in (-1.0, 1.0):
            piece.box(
                (pitch * 0.5 - 0.083) * sign, height * 0.5 - 0.23, 0.029, 0.029, 0.037, 0.047, p.graphite
            )
    return p.moved(z=height)


def shelf(q, w, d, h, mat, inlay):
    """Mount to a local elevation, +X along shelf, +Y upward, +Z towards viewer."""
    top = q.moved(y=h)
    top.box(0.0, -0.037, d * 0.475, w, 0.074, d + 0.02, mat, cut=0.026)
    top.box(0.0, -0.041, d - 0.003, w - 0.047, 0.022, 0.041, inlay)
    for sign in (-1.0, 1.0):
        x = sign * w * 0.404
        top.beam((x, -0.234, -0.029), (x, -0.061, 0.761 * d), 0.037, mat, 0.024)
    return top.moved(z=d * 0.5).pitched(-90.0)


def flank(r, right=True, y=1.783, z=1.791):
    """Wall front pointing into the aisle. Left shelving depth ≤32 cm."""
    q = r.m.moved(1.859 if right else -1.859, y, z, yaw=-90.0 if right else 90.0)
    return q.elevation()


def back(r, x=0.0, z=2.5):
    return r.m.elevation(x, 2.932, z)


def lit_tray(q, w, d, frame, hue, *, height=0.109):
    q.taper(
        0.0,
        0.0,
        0.0,
        w,
        d,
        min(0.111, d * 0.21),
        [
            (-0.007, 0.013),
            (0.024, 0.0),
            (0.043, 0.026),
            (height - 0.026, 0.04),
            (height - 0.019, 0.008),
            (height, 0.011),
        ],
        frame,
    )
    q.box(0.0, -0.5 * d + 0.034, height - 0.035, w - 0.172, 0.019, 0.016, hue)
    return q.moved(z=height)


def rail(q, w, d, frame, hue, h=0.236):
    for s in (-1.0, 1.0):
        q.drum(w * 0.463 * s, -0.41 * d, h * 0.44, 0.031, 0.031, h * 1.13, frame, 10)
    q.beam((-0.465 * w, -0.41 * d, h), (0.465 * w, -0.41 * d, h), 0.036, frame, n=9)
    q.beam((-0.45 * w, -0.41 * d, h - 0.048), (0.45 * w, -0.41 * d, h - 0.048), 0.012, hue, n=7)
