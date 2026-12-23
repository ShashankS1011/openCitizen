"""Rear joinery in front of a closed wall, out of the slim working well."""

from .details import toggle, vent


def safe(r, p):
    p.plate(0.553, 1.864, 0.299, r.frame, 0.052)
    for i in (0, 1):
        f = p.moved(0.0, -0.423 + 0.842 * i, 0.292)
        f.plate(0.454, 0.806, 0.031, f.graphite, 0.053)
        if r.p.counter == "vault":
            f.box(-0.126, 0.086, 0.041, 0.042, 0.397, 0.064, r.trim, cut=0.013)
            vent(f.moved(0.037, -0.273, 0.027), 0.286, 0.167, 3, r.trim, f.steel)
            toggle(f.moved(0.075, 0.138, 0.028), 0.047, f.steel, r.tube)
        else:
            f.box(0.0, 0.099, 0.037, 0.386, 0.471, 0.033, r.top, cut=0.033)
            for j in range(3):
                f.box(0.0, -0.192 - j * 0.064, 0.052, 0.298, 0.018, 0.052, r.trim)
            toggle(f.moved(0.0, 0.126, 0.047), 0.07, r.trim, r.wall)


def locker(r, p):
    p.plate(0.553, 1.797, 0.163, r.wall, 0.071)
    for i in range(6):
        f = p.moved(0.0, (i - 2.5) * 0.276, 0.155)
        f.plate(0.49, 0.257, 0.083, r.top, 0.028, n=1)
        for sign in (-1.0, 1.0):
            f.box(0.113 * sign, 0.042, 0.101, 0.031, 0.031, 0.073, r.trim)
        f.box(0.0, 0.04, 0.131, 0.245, 0.029, 0.022, r.trim, cut=0.009)
        f.box(0.0, -0.061, 0.083, 0.276, 0.047, 0.015, f.graphite, cut=0.006)
        f.box(-0.065, -0.059, 0.091, 0.096, 0.017, 0.007, r.lens if i == 3 else f.steel)


def build(r):
    q = r.m.elevation(0.0, 2.93, 1.113)
    p = q.moved(-1.523)
    if r.p.counter in ("vault", "stereo"):
        safe(r, p)
    else:
        locker(r, p)
    q.box(-1.518, -0.969, 0.117, 0.603, 0.204, 0.271, q.graphite, cut=0.024)
    for side in (-1.0, 1.0):
        q.box(-1.523 + side * 0.297, 0.008, 0.071, 0.028, 1.854, 0.149, r.trim)
    r.m.solid(-1.523, 2.776, 1.063, 0.602, 0.316, 2.046, cut=0.042)
    # At the deepest right-handed till the worker stands 39.8 cm from
    # the wall. Thickness of every low inlay is limited to 3 cm.
    q.box(-0.067, -0.608, 0.005, 2.244, 0.656, 0.025, r.frame)
    for i in range(4):
        q.box(-0.877 + i * 0.533, -0.608, 0.017, 0.511, 0.592, 0.009, r.top if i % 3 else r.wall)
    q.box(-0.026, -0.241, 0.012, 2.232, 0.042, 0.033, r.trim)
    q.box(-0.026, -0.191, 0.012, 2.232, 0.059, 0.024, q.tire)
    p = q.moved(-0.137, 0.424)
    from . import wallwork

    wallwork.build(r, p)
