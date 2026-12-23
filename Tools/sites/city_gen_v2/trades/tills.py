"""Working counter fascias. Keep the service faces and hand positions fixed."""

from .details import disc, loop, bolts, sweep


def lockers(r, f, w):
    f.plate(w - 0.132, 0.594, 0.018, f.graphite, 0.056)
    for i in (-1.0, 0.0, 1.0):
        part = f.moved(x=i * w * 0.273, z=0.014)
        for j in range(3):
            form = part.moved(y=(j - 1) * 0.181)
            form.plate(w * 0.251, 0.158, 0.019, r.top, 0.019, n=1)
            form.box(-0.036, 0.023, 0.019, 0.14, 0.019, 0.012, r.trim)
            form.drum(0.11, -0.021, 0.019, 0.018, 0.018, 0.011, r.tube if j == 1 else f.tire, 8)


def fluted(r, f, w):
    for i in range(15):
        x = (i - 7) * w * 0.057
        f.box(x, 0.0, 0.008, 0.045, 0.642, 0.024, r.top if i % 4 else r.trim, cut=0.009)
    f.moved(z=0.019).banding(w - 0.094, 0.572, 0.014, 0.012, r.trim, 0.086, 4)


def amplifier(r, f, w):
    for sign in (-1.0, 1.0):
        p = f.moved(sign * 0.249)
        disc(p, 0.202, 0.017, f.tire, 24)
        loop(p.moved(z=0.014), 0.192, 0.023, 0.019, r.trim)
        loop(p.moved(z=0.014), 0.162, 0.013, 0.017, r.tube)
        disc(p.moved(z=0.011), 0.119, 0.017, r.frame)
        bolts(p.moved(z=0.027), 0.085, 5)
    f.box(0.0, -0.257, 0.011, w - 0.173, 0.038, 0.026, r.trim)


def collector(r, f, w):
    f.plate(w - 0.107, 0.606, 0.016, r.top, 0.132)
    for i in range(8):
        g = f.moved((i - 3.5) * 0.095, y=-0.021, z=0.018)
        g.box(0.0, 0.0, 0.001, 0.032, 0.378, 0.019, r.trim, cut=0.008)
    f.moved(z=0.013).banding(w - 0.132, 0.561, 0.017, 0.014, r.trim, 0.098, 4)


def arcwork(r, f, w):
    f.plate(w - 0.158, 0.603, 0.016, f.enamel, 0.119, n=4)
    for i in (-1.0, 0.0, 1.0):
        p = f.moved(y=i * 0.121, z=0.01)
        sweep(
            p, ((-0.354, -0.019), (-0.109, 0.22), (0.117, -0.193), (0.35, 0.049)), 0.027, r.frame, 0.009, 15
        )
        for x, y in ((-0.35, -0.018), (0.354, 0.05)):
            p.drum(x, y, 0.012, 0.028, 0.028, 0.022, r.trim, 8)


def astrolabe(r, f, w):
    f.plate(w - 0.155, 0.609, 0.011, r.wall, 0.097, n=3)
    for side in (-1.0, 1.0):
        g = f.moved(side=side)
        g.box(0.298, -0.018, 0.016, 0.172, 0.506, 0.019, r.top, cut=0.037)
        for y in (0.084, 0.127, 0.169, 0.212):
            g.box(0.28, y, 0.022, 0.173, 0.028, 0.019, r.trim, cut=0.009)
    disc(f.moved(z=0.008), 0.243, 0.012, r.trim, 24)
    disc(f.moved(z=0.019), 0.216, 0.009, f.indigo, 24)
    for i in range(15):
        p = f.moved(yaw=24.0 * i)
        p.box(0.163, 0.0, 0.026, 0.064, 0.011, 0.007, r.trim)
    p = f.moved(yaw=36.0)
    p.box(0.043, 0.0, 0.031, 0.283, 0.019, 0.009, r.trim)
    p.drum(0.0, 0.0, 0.033, 0.032, 0.032, 0.015, r.tube, 9)


def niches(r, f, w):
    for i in (-1.0, 0.0, 1.0):
        p = f.moved(i * 0.334, -0.004, 0.002)
        p.plate(0.311, 0.561, 0.018, r.top, 0.127, n=4)
        p.moved(z=0.013).banding(0.287, 0.529, 0.024, 0.012, r.trim, 0.119, n=4)
        for j in range(6):
            g = p.moved(yaw=j * 60.0)
            g.drum(0.053, 0.0, 0.021, 0.048, 0.022, 0.022, r.frame, 7)
        disc(p.moved(z=0.027), 0.029, 0.011, r.trim, 9)


def binding(r, f, w):
    f.plate(w - 0.131, 0.551, 0.013, f.indigo, 0.042)
    for i in range(10):
        g = f.moved(0.092 * (i - 4.5), z=0.017)
        g.box(0.0, 0.0, 0.0, 0.084, 0.493, 0.021, f.wine if i % 2 else f.red, cut=0.037)
    for i in range(4):
        p = f.moved((i - 1.5) * 0.186, 0.0, 0.017)
        for sign in (-1.0, 1.0):
            g = p.moved(yaw=sign * 28.0)
            g.box(0.0, 0.0, 0.01, 0.014, 0.431, 0.013, r.trim)
        p.drum(0.0, 0.0, 0.016, 0.024, 0.024, 0.011, r.trim, 8)


def terminal(r, f, w):
    f.plate(w - 0.063, 0.697, 0.011, f.graphite, 0.057)
    for sign in (-1.0, 1.0):
        g = f.moved(side=sign)
        g.box(0.454, 0.0, 0.011, 0.183, 0.607, 0.014, r.top, cut=0.037)
        for j in range(5):
            g.box(0.455, 0.105 * (j - 2), 0.024, 0.127, 0.049, 0.016, r.trim if j < 2 else r.frame)
    for i in range(6):
        g = f.moved(y=(i - 2.5) * 0.088, z=0.009)
        g.box(-0.182, 0.0, 0.009, 0.267, 0.073, 0.016, r.frame, cut=0.017)
        g.box(0.185, 0.0, 0.009, 0.268, 0.073, 0.016, r.frame, cut=0.017)
        g.box(0.0, 0.0, 0.014, 0.305, 0.032, 0.031, f.steel, cut=0.009)
        for side in (-1.0, 1.0):
            g.box(0.14 * side, 0.0, 0.018, 0.061, 0.061, 0.03, r.trim, cut=0.011)


def instrument(r, f, w):
    f.plate(w - 0.08, 0.647, 0.009, r.top, 0.077)
    for sign in (-1.0, 1.0):
        g = f.moved(sign * 0.42)
        for i in range(5):
            g.box(0.0, 0.094 * (i - 2), 0.012, 0.104, 0.024, 0.011, r.trim)
    for i in range(6):
        g = f.moved(x=(i - 2.5) * 0.104)
        g.box(0.0, 0.0, 0.012, 0.086, 0.552, 0.013, f.tire, cut=0.032)
        g.box(0.0, 0.0, 0.021, 0.02, 0.475, 0.012, f.steel)
        g.box(
            0.0,
            -0.179 + 0.047 * ((i * 3) % 8),
            0.026,
            0.073,
            0.074,
            0.022,
            r.tube if i % 3 == 2 else r.trim,
            cut=0.013,
        )


def scanner(r, f, w):
    f.plate(w - 0.091, 0.569, 0.017, f.tire, 0.031)
    for i in range(12):
        for y in (0.228, -0.228):
            f.box((i - 5.5) * 0.073, y, 0.019, 0.047, 0.034, 0.013, r.trim)
    for i in (-1.0, 0.0, 1.0):
        g = f.moved(x=i * 0.288)
        g.box(0.0, 0.0, 0.021, 0.269, 0.336, 0.012, f.indigo)
        disc(g.moved(0.039 * i, 0.079 * i, 0.023), 0.052 - 0.008 * i, 0.009, r.tube if not i else r.trim, 12)
        g.box(-0.016, -0.147, 0.026, 0.148, 0.009, 0.014, f.steel)


def build(r, face, p, width):
    if r.p.counter == "drum":
        for sign in (-1.0, 1.0):
            p.drum(sign * (width * 0.5 - 0.091), 0.0, 0.548, 0.087, 0.103, 0.789, r.trim, 14)
    method = {
        "courier": lockers,
        "luthier": fluted,
        "pulse": amplifier,
        "steam": collector,
        "relic": niches,
        "orrery": astrolabe,
        "kelp": arcwork,
        "brocade": binding,
        "armature": terminal,
        "relay": instrument,
        "pressure": instrument,
        "camera": scanner,
    }[r.name]
    method(r, face, width)
