"""Local sampler for the catalyst line.

The casting has a low apron set down from the raised public promenade.
Bolted triangular channels carry the instruments out to the walk. The tall
control cabinet stays on the original inclined service batter.
"""

from __future__ import annotations

from math import asin, degrees

from ..foundry_walls.plant import handle
from . import inspection
from .joints import sheathed

LEAN = 82411  # sine of the surveyed wall inclination in parts per million
SETBACK = 2.795
PULLBACK = 0.442


def _bearers(q):
    for sign in (-1.0, 1.0):
        a = q.moved(x=0.469 * sign, side=sign)
        a.box(0.0, 0.545, 0.376, 0.273, 0.703, 0.425, q.cobalt, True, cut=0.052)
        a.beam((0.0, 0.381, 0.377), (0.0, 0.381, 1.989), 0.157, q.graphite, depth=0.186, solid=True)
        a.beam((0.0, 0.796, 0.378), (0.0, 0.422, 1.824), 0.116, q.weathered, depth=0.141, solid=True)
        a.beam((0.081, 0.793, 0.422), (0.081, 0.431, 1.761), 0.031, q.bronze, n=8)
        # Each web closes precisely at the centreline of the inclined chord.
        for d in (0.723, 0.961, 1.199):
            top = 0.796 - (d - 0.378) * (0.796 - 0.422) / (1.824 - 0.378)
            a.box(0.0, 0.5 * (top + 0.381), d, 0.091, top - 0.381, 0.075, q.steel)
        a.box(0.08, 0.386, 1.169, 0.065, 0.062, 1.051, q.oxide)
        a.box(0.11, 0.385, 1.048, 0.021, 0.023, 0.652, q.amber)
    q.box(0.0, 0.358, 1.12, 0.691, 0.217, 1.339, q.tire, True, cut=0.069)
    for i in range(3):
        x = (i - 1) * 0.208
        sheathed(
            q,
            [
                (x, 0.517, 0.53),
                (x, 0.515, 0.78),
                (x, 0.557, 0.91),
                (x, 0.587, 1.446),
                (x, 0.484, 1.559),
                (x, 0.481, 1.783),
            ],
            0.081,
            q.graphite if i else q.brass,
        )


def _readout(q, warm):
    # Tilting instrument plane, with paired analogue traces and segmented arcs.
    b = q.moved(0.0, 0.888, 1.879).pitched(-48.0)
    b.taper(
        0.0, 0.0, 0.0, 1.061, 0.457, 0.062, [(-0.119, 0.0), (0.028, 0.0), (0.051, 0.022)], q.slate, True
    )
    b.box(0.0, 0.0, 0.051, 0.976, 0.371, 0.023, q.black, cut=0.031)
    if warm:
        # The pressure sampler shows storage levels for three extraction stages.
        for i, amount in enumerate((6, 8, 4)):
            x = -0.336 + 0.317 * i
            for j in range(8):
                b.box(
                    x,
                    -0.136 + j * 0.036,
                    0.064,
                    0.168,
                    0.02,
                    0.012,
                    (q.amber if j < 5 else q.orange) if j < amount else q.slate,
                )
            b.box(x + 0.113, 0.01, 0.066, 0.012, 0.244, 0.014, q.steel)
        return
    display = b.moved(-0.263, 0.0, 0.067)
    for j in range(14):
        t = display.moved(yaw=123.0 - j * 18.0)
        t.box(0.0, 0.121, 0.0, 0.016, 0.036, 0.018, q.amber if j < 3 else q.cyan if j < 9 else q.slate)
    display.drum(0.0, 0.0, 0.004, 0.067, 0.067, 0.036, q.graphite, 12)
    display.moved(yaw=-22.0).box(0.0, 0.081, 0.019, 0.012, 0.077, 0.011, q.amber)
    for i in range(18):
        x = -0.048 + i * 0.025
        b.box(x, -0.108, 0.067, 0.015, 0.048, 0.019, q.slate)
        h = 0.028 + (0.028, 0.042, 0.011, 0.055, 0.072, 0.044, 0.018, 0.029)[i % 8]
        b.box(x, 0.01 + h * 0.5, 0.067, 0.014, h, 0.019, q.cyan if i < 12 else q.slate)
    b.box(0.154, -0.021, 0.066, 0.447, 0.009, 0.019, q.bronze)


def _keys(q, warm):
    # Physical controls on the reachable edge, protected by two raised cheeks.
    a = q.moved(0.0, 0.805, 2.115).pitched(-90.0)
    a.taper(
        0.0,
        0.0,
        0.0,
        1.123,
        0.193,
        0.038,
        [(-0.023, 0.0), (0.016, 0.0), (0.022, 0.005)],
        q.graphite,
        True,
    )
    for sign in (-1.0, 1.0):
        a.box(0.526 * sign, 0.0, 0.032, 0.036, 0.182, 0.063, q.bronze, True, cut=0.017)
    a.drum(-0.397, 0.0, 0.029, 0.071, 0.071, 0.026, q.black, 12)
    a.drum(-0.397, 0.0, 0.047, 0.053, 0.053, 0.026, q.red, 12)
    for j in range(5):
        x = -0.214 + j * 0.087
        a.box(x, 0.0, 0.026, 0.068, 0.123, 0.019, q.tire, cut=0.014)
        a.box(x, 0.004, 0.04, 0.055, 0.078, 0.022, q.slate, cut=0.012)
        a.box(x, 0.017, 0.052, 0.027, 0.008, 0.005, q.amber if (warm or j == 3) else q.blue)
    for j in range(2):
        dial = a.moved(0.304 + 0.129 * j, 0.0)
        dial.lathe(
            [(0.019, 0.054), (0.039, 0.054), (0.043, 0.044), (0.072, 0.044)],
            q.bronze if warm else q.steel,
            12,
        )
        dial.moved(yaw=j * 76.0 - 47.0).box(0.0, 0.019, 0.073, 0.009, 0.031, 0.007, q.black)
    q.box(0.0, 0.794, 2.23, 0.843, 0.023, 0.048, q.bronze, cut=0.007)


def _table(p, warm):
    q = p.pitched(degrees(asin(LEAN * 1.0e-6)))
    _bearers(q)
    q.taper(
        0.0,
        0.509,
        0.0,
        1.472,
        0.588,
        0.109,
        [(1.622, 0.057), (1.712, 0.0), (2.171, 0.0), (2.237, 0.044)],
        q.oxide if warm else q.cobalt,
        True,
        3,
    )
    q.box(0.0, 0.49, 2.232, 1.264, 0.391, 0.032, q.graphite, True, cut=0.071)
    q.box(0.0, 0.587, 2.247, 0.947, 0.079, 0.018, q.black, cut=0.03)
    q.box(-0.168, 0.589, 2.259, 0.393, 0.017, 0.011, q.warm)
    for j in range(6):
        q.box(0.111 + 0.048 * j, 0.588, 2.257, 0.028, 0.024, 0.012, q.slate if j > 1 else q.cyan)
    for side in (-1.0, 1.0):
        a = q.moved(x=side * 0.651, side=side)
        a.box(0.0, 0.559, 1.986, 0.168, 0.407, 0.525, q.weathered, True, cut=0.044)
        a.box(0.0, 0.701, 2.249, 0.114, 0.083, 0.031, q.tire, cut=0.018)
        a.box(0.0, 0.699, 2.267, 0.063, 0.036, 0.013, q.amber)
        handle(a.moved(-0.028, 0.75, 1.939).pitched(90.0), 0.332, q.brass)
        a.drum(-0.099, 0.442, 2.252, 0.048, 0.048, 0.024, q.bronze, 10)
        # The service door pivots outboard, clear of the operator.
        hinge = a.along((0.081, 0.519, 1.92), (0.25, 0.519, 1.92))
        hinge.drum(0.0, 0.0, 0.009, 0.13, 0.13, 0.024, q.tire, 16)
        hinge.ring(0.0, 0.0, 0.024, 0.114, 0.114, 0.022, 0.017, q.bronze, 16)
        hinge.drum(0.0, 0.0, 0.023, 0.064, 0.064, 0.027, q.steel, 8)
        hinge.moved(yaw=33.0).box(0.0, 0.0, 0.037, 0.019, 0.088, 0.008, q.graphite)
        for z in (2.089, 2.125, 2.161):
            a.box(0.09, 0.518, z, 0.02, 0.159, 0.018, q.tire)
    _keys(q, warm)
    _readout(q, warm)


def sampler(p):
    inspection.feed(p)
    _table(p, True)


def transmitter(p):
    inspection.controls(p)
    _table(p, False)
