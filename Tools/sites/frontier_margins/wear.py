"""Mechanical transport traces, confined to the active loader routes and spoil toes."""

from __future__ import annotations
import math
import numpy as np
from .stock import deposit, smooth, tessellate
from .grade import layer


def routes(recovery, pitch):
    # Adjacent fork tracks follow concentric arcs. The smallest inside radius
    # is 3.45 m. Cross the real 8 m gaps in the keyed apron, never through a tie.
    pieces = []

    def arc(x, y, r, phi, end):
        a = np.radians(
            np.linspace(phi, end, max(5, int(math.ceil(abs(end - phi) * math.pi * r / (180 * pitch))) + 1))
        )
        pieces.append(np.column_stack((x + r * np.cos(a), y + r * np.sin(a))))

    def run(x, y, u, v):
        pieces.append(np.linspace((x, y), (u, v), int(math.ceil(math.hypot(u - x, v - y) / pitch)) + 1))

    if recovery:
        run(156.0, -17.5, 141.75, -17.5)
        arc(141.75, -23.1, 5.6, 90.0, 180.0)
        run(136.15, -23.1, 136.15, -27.6)
    else:
        run(131.95, 50.7, 131.95, 41.95)
        arc(126.5, 41.95, 5.45, 0.0, -90.0)
        run(126.5, 36.5, 110.5, 36.5)
        arc(110.5, 29.1, 7.4, 90.0, 180.0)
        run(103.1, 29.1, 103.1, 13.57)
        t = np.linspace(0.0, 1.0, int(15.1 / pitch) + 1)
        # Stop before the office spur and offload through the gantry.
        pieces.append(np.column_stack((103.1 - 1.57 * t * t - 1.36 * t * t * t, 13.57 - 15.1 * t)))
    for first, second in zip(pieces, pieces[1:]):
        if np.linalg.norm(first[-1] - second[0]) > 0.0001:
            raise ValueError("Disconnected wheel pass")
    q = np.vstack([p[:-1] for p in pieces] + [pieces[-1][-1:]])
    t = np.gradient(q, axis=0)
    side = t[:, [1, 0]] * [1.0, -1.0] / np.linalg.norm(t, axis=1)[:, None]
    return q, side, np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]


def asphalt(x, y):
    # The original slab is +60 mm with a 450 mm bevel down by 80 mm.
    d = np.maximum(x - 148.0, abs(y) - 40.0)
    d = np.maximum(d, 96.0 - x)
    return np.clip(0.06 - d * (0.08 / 0.45), 0.0, 0.06)


def tread(p, recovery):
    q, side, along = routes(recovery, 0.163)
    rng = np.random.default_rng(612 if recovery else 816)
    L = along[-1]
    u, s = np.meshgrid(np.linspace(-2.005, 2.005, 25), along)
    u += rng.uniform(-0.031, 0.031, u.shape)
    s += rng.uniform(-0.033, 0.033, s.shape)
    x, y = (q[:, None, :] + u[:, :, None] * side[:, None, :]).transpose(2, 0, 1)
    # Road scan is four by sixteen metres. Use the two actual tyre
    # depressions centred at u=.16 and .63. Distressed breaks reveal the
    # working asphalt right down the middle and on the swept approaches.
    offset = s + (6.51 if recovery else 0.0)
    d = np.abs(u - 0.039 * np.sin(0.77 * s)) - 0.94
    tread = np.exp(-((d / (0.326 + 0.089 * np.sin(0.9 * offset + u))) ** 2))
    smear = (
        0.14 * np.sin(offset * 1.6 + u * 12.1)
        + 0.11 * np.sin(offset * 0.93 - u * 10.7)
        + 0.127 * np.sin(offset * 3.7 - u * 6.1)
    )
    smear += rng.uniform(-0.117, 0.117, s.shape)
    smear += 0.12 * np.sin(0.33 * offset + u * 5.0) + 0.14 * np.cos(0.42 * offset - u * 0.79)
    damp = (
        0.41
        + 0.52 * np.exp(-(((s - 9.7) / 5.2) ** 2))
        + 0.117 * np.cos(offset * 0.29)
        + 0.11 * np.sin(offset * 0.65 + u * 0.4)
    )
    # Bare patches lengthen as ice sheds from the two wheels.
    transfer = (
        0.6
        + 0.44 * smooth(26.0, 14.0, s)
        + 0.16 * np.cos(offset * 1.27)
        + 0.16 * np.sin(offset * 0.47 + u * 1.36)
    )
    taper = smooth(0.2, 7.6, s) * smooth(0.18, 5.8, L - s) * smooth(2.0, 1.33, np.abs(u))
    wear = (0.76 * tread * transfer + smear * 1.45 + 0.64 * damp) * taper
    # Millimetre-scale packed remnants. Bury all edges (including track
    # ends) to avoid an alpha mask, floaters or additional decal passes.
    z = np.clip((wear - 0.737) * 0.043, -0.014, 0.027)
    v, f, lateral, travel = tessellate(x, y, z, waterline=0.001, channels=(u, s))
    uv = np.column_stack((0.392 + lateral / 4.0, -0.067 - travel / 16.0))
    v[:, 2] += asphalt(v[:, 0], v[:, 1])
    deposit(p, v, f, uv, "tracked")


def spall(p):
    # Loosened chips at the asphalt toe, never an all-over noise veil.
    rng = np.random.default_rng(156)
    for x0, x1, y0, y1 in (
        (96.1, 147.91, -39.96, -34.99),
        (96.1, 147.91, 35.03, 39.97),
        (143.0, 147.96, -34.99, 35.03),
        (96.06, 100.9, -34.99, 35.03),
    ):
        x, y = np.meshgrid(np.arange(x0, x1, 0.171), np.arange(y0, y1, 0.178))
        x += rng.uniform(-0.042, 0.042, x.shape)
        y += rng.uniform(-0.044, 0.044, y.shape)
        # Sample a broader footprint than the actual crest for discarded
        # tyre crumbs, with a swept edge determined by push direction.
        u0 = np.clip((x - 122.0) / 24.0, -1.0, 1.0)
        v0 = np.clip(y / 36.0, -1.0, 1.0)
        rim = np.maximum(abs(x - 122.0) - 26.0, abs(y) - 40.0)
        m = layer(x + u0 * 2.24, y + v0 * 1.91, False)
        apron = layer(x, y, False)
        debris = (
            0.22 * np.cos(0.68 * x + 1.35 * y)
            + 0.17 * np.sin(4.71 * x - 1.73 * y)
            + 0.16 * np.cos(2.87 * x + 5.3 * y)
        )
        debris += 0.157 * np.cos(0.82 * x + 0.41 * y) + rng.uniform(-0.175, 0.175, x.shape)
        fade = smooth(-4.9, -1.97, rim)
        # No chips inside the office or striped travel gates.
        use = smooth(16.0, 21.0, abs(y)) + smooth(138.0, 144.0, x)
        b = np.clip(use, 0.0, 1.0) * fade * smooth(-0.071, 0.33, m) * smooth(0.23, 0.056, apron)
        z = np.clip((b * (debris + 0.64) - 0.502) * 0.046, -0.013, 0.026)
        z[[0, -1], :] = -0.013
        z[:, [0, -1]] = -0.013
        v, f = tessellate(x, y, z, waterline=0.001)
        v[:, 2] += 0.06
        deposit(p, v, f, np.column_stack((v[:, 0] * 0.25, -v[:, 1] / 16.0)), "tracked")


def ice_traces(p, c):
    k = p.place((-122.0, 0.0, 0.0))
    tread(k, False)
    tread(k, True)
    spall(k)
