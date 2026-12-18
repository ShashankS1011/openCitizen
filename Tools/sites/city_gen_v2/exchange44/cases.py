"""Pressure cases, sampling optics and sculpted seats for the conservatory."""

from __future__ import annotations

from math import cos
from random import Random

from .forms import (
    COOL,
    HONEY,
    SOIL,
    TEAL,
    TILE,
    WET,
    WHITE,
    bend,
    deck,
    loop,
    oval,
    panel,
    plate,
    radial,
    revolved,
    tube,
    turn,
)
from .nursery import clump, mantle, pitcher, sprig, tub


def greenhouse(p, h, dome=False):
    """Walk around one sealed sample on a suspended cantilevered tray."""
    h1 = h - 0.679
    p.drum(0.0, 0.0, 0.184, 0.626, 0.626, 0.307, p.slate, 14, True)
    revolved(p, [(0.264, 0.571), (0.474, 0.439), (0.718, 0.567), (0.869, 0.734), (0.941, 0.735)], WHITE, 18)
    revolved(
        p,
        [(0.298, 0.548), (0.56, 0.451), (0.844, 0.694), (0.987, 0.674), (h1, 0.674), (h - 0.17, 0.411)],
        -1,
        12,
        True,
    )
    loop(p, 0.541, 0.366, 0.117, 0.059, p.steel, 16)
    loop(p, 0.675, 0.769, 0.092, 0.051, TILE, 16)
    p.drum(0.0, 0.0, 0.986, 0.749, 0.749, 0.132, p.blue, 18)
    loop(p, 0.736, 0.989, 0.043, 0.051, TEAL, 18)
    p.drum(0.0, 0.0, 1.012, 0.567, 0.567, 0.119, SOIL, 16)
    glass = [(0.935, 0.691), (h1, 0.677), (h1 + 0.188, 0.621), (h - 0.239, 0.411)]
    p.loft([oval(0.0, 0.0, z, r, r, 24) for z, r in glass], p.glass, caps=False)
    for j in range(5):
        g = radial(p, 0.0, 0.0, 72.0 * j)
        tube(g, [(0.0, -r, z) for z, r in glass], 0.041, p.steel, 7)
        g.box(0.0, -0.69, 1.093, 0.124, 0.123, 0.248, p.slate, False, 0.049)
        g.box(0.0, -0.749, 1.146, 0.05, 0.023, 0.034, TEAL)
    revolved(p, [(h - 0.277, 0.464), (h - 0.184, 0.503), (h - 0.113, 0.451), (h, 0.214)], p.blue, 16)
    loop(p, 0.419, h - 0.258, 0.144, 0.072, p.brass, 18)
    p.drum(0.0, 0.0, h - 0.326, 0.196, 0.196, 0.145, COOL, 14)
    loop(p, 0.671, h1, 0.108, 0.115, p.steel, 22)
    if dome:
        mantle(p.moved(z=1.036), h - 1.588, 0.486, 441)
    else:
        clump(p.moved(z=1.058), 0.537, 0.469, 18, 47)
        pitcher(p.moved(z=1.028), h - 1.681, 0.312, 83)
    panel(p, 0.0, -0.446, 0.526, 0.421, 0.211, 0.164, p.slate, 0.059)
    panel(p, 0.0, -0.521, 0.52, 0.332, 0.076, 0.053, TEAL, 0.021)
    for side in (-1, 1):
        g = radial(p, 0, 0, side * 61.0, 0.584)
        tube(
            g,
            [
                (0.0, 0.0, 0.141),
                (0.0, -0.094, 0.241),
                (0.0, -0.222, 0.612),
                (0.0, -0.096, 0.845),
                (0.0, -0.044, 0.938),
            ],
            0.072,
            p.steel,
            7,
        )
        g.box(0.0, -0.187, 0.549, 0.189, 0.15, 0.219, p.slate, False, 0.034)
        panel(g, 0.0, -0.246, 0.522, 0.113, 0.053, 0.076, HONEY, 0.021)
    for i in range(5):
        g = radial(p, 0.0, 0.0, i * 72.0, 0.342, 1.043)
        sprig(g, 0.163, 0.256, i + 75)


def foam(p, width, count, seed):
    """A shallow bed of tussocks, each with its own fan and age."""
    rng = Random(seed + 8669)
    for j in range(count):
        x = width * ((j + 0.53) / count - 0.5)
        f = rng.uniform(0.287, 0.539)
        clump(p.moved(x, rng.uniform(-0.163, 0.179), 0.0), f, f * 0.814, rng.randint(8, 13), seed + 37 * j)


def scope(p):
    """A lens on a pantograph above an illuminated nursery plate."""
    deck(p, 0.0, 0.0, -0.034, 0.803, 0.573, 0.096, TILE, 0.176)
    p.drum(0.0, -0.04, 0.088, 0.176, 0.176, 0.064, p.steel, 16)
    p.drum(0.0, -0.04, 0.137, 0.116, 0.116, 0.046, TEAL, 16)
    p.drum(0.0, -0.04, 0.162, 0.08, 0.08, 0.033, WET, 14)
    x = 0.313
    bend(
        p,
        [
            (x, 0.081, 0.028),
            (x, 0.081, 0.224),
            (x, 0.041, 0.507),
            (0.259, -0.038, 0.564),
            (0.0, -0.038, 0.564),
        ],
        0.078,
        0.119,
        WHITE,
        along=(0.0, 1.0, 0.0),
    )
    for z in (0.149, 0.497):
        g = p.elevation(x, 0.021, z)
        g.drum(0.0, 0.0, 0.0, 0.088, 0.088, 0.072, p.slate, 10)
        g.drum(0.0, 0.0, 0.037, 0.058, 0.058, 0.071, p.brass, 10)
    p.drum(0.0, -0.038, 0.552, 0.111, 0.111, 0.217, p.slate, 12)
    p.drum(0.0, -0.038, 0.433, 0.093, 0.093, 0.084, p.brass, 10)
    g = turn(p, 0.0, -0.038, 0.557, 29.0)
    g.drum(0.0, 0.0, 0.114, 0.077, 0.077, 0.337, p.steel, 12)
    g.drum(0.0, 0.0, 0.271, 0.102, 0.102, 0.078, TILE, 10)
    g.drum(0.0, 0.0, 0.314, 0.073, 0.073, 0.034, WET, 10)


def seat(p, w):
    """The class leans on spring-loaded timber seats and ceramic side plates."""
    for x in (-0.5 * w + 0.218, 0.5 * w - 0.218):
        g = p.section(x)
        plate(g, [(-0.287, 0.421), (-0.123, 0.031), (0.268, 0.031), (0.307, 0.481)], -0.101, 0.101, TILE)
        g.drum(0.0, 0.267, 0, 0.101, 0.101, 0.236, p.brass, 12)
        g.drum(0.0, 0.267, 0, 0.056, 0.056, 0.273, p.slate, 8)
    p.box(0.0, 0.117, 0.278, w - 0.197, 0.145, 0.123, p.steel)
    p.box(0.0, 0.0, 0.274, w - 0.045, 0.561, 0.457, -1, True, 0.081)
    for i in range(4):
        deck(p, 0.0, (i - 1.5) * 0.142, 0.413, w, 0.134, 0.101, p.timber, 0.042, 0.016)
    for k in (-1.0, 1.0):
        x = (0.5 * w - 0.107) * k
        bend(
            p,
            [(x, 0.261, 0.471), (x, 0.197, 0.666), (x, 0.117, 0.721), (x, -0.14, 0.72), (x, -0.213, 0.468)],
            0.067,
            0.069,
            p.steel,
        )


def sample_table(p):
    p.drum(0.0, 0.0, 0.149, 0.553, 0.553, 0.262, p.slate, 16)
    revolved(p, [(0.249, 0.446), (0.374, 0.291), (0.829, 0.266), (0.914, 0.643)], p.steel, 16)
    loop(p, 0.327, 0.379, 0.09, 0.065, p.brass, 16)
    deck(p, 0.0, 0.0, 0.875, 1.372, 1.116, 0.127, WHITE, 0.416, 0.034, 3)
    p.drum(0.0, 0.0, 0.494, 0.596, 0.596, 0.988, -1, 10, True)
    scope(p.moved(0.119, -0.096, 1.0))
    for j in range(3):
        g = p.moved(-0.285 - 0.124 * j, 0.327 - 0.145 * j, 0.986)
        tub(g, 0.168, 0.164, 0.118, p.blue, n=12)
        sprig(g.moved(z=0.102), 0.111, 0.198 + 0.056 * j, 712 + j)


def trellis(p, x0, x1, y, h0, h1):
    """A shelter open to the avenue, with slats to break the side wind."""
    for j in range(2):
        x, h = (x0, h0) if not j else (x1, h1)
        p.box(x, y, h * 0.5, 0.194, 0.233, h, WHITE, True, 0.066)
        p.drum(x, y, 0.362, 0.208, 0.208, 0.643, TILE, 12)
        p.drum(x, y, h, 0.21, 0.21, 0.152, p.steel, 12)
    p.beam((x0, y, h0), (x1, y, h1), 0.201, p.slate, 0.175)
    p.beam((x0, y, 0.55), (x1, y, 0.55), 0.199, p.timber, 0.172)
    # A continuous envelope prevents walking into the trellis from the street.
    # Retain the gap below its foot rail and follow the sloped head.
    plate(
        p.elevation(y=y),
        [(x0, 0.464), (x1, 0.464), (x1, h1 + 0.085), (x0, h0 + 0.085)],
        -0.098,
        0.098,
        -1,
        True,
    )
    for j in range(12):
        t = (j + 0.5) / 12.0
        x = x0 + (x1 - x0) * t
        z = h0 * (1 - t) + h1 * t
        g = p.moved(x, y, yaw=29.0 * cos(j * 0.347))
        profile = [(0.0, 0.01, 0.526), (0.0, 0.093, z * 0.36), (0.0, -0.035, z * 0.721), (0.0, 0.0, z)]
        bend(g, profile, 0.154, 0.071, p.timber)
        if j % 4 == 1:
            g.drum(0.0, 0.0, z - 0.153, 0.112, 0.112, 0.264, p.blue, 8)
