"""Fixed seating, service desks and a visitor-side reader in each chamber."""

from ...crowns.saddle import ALLOY, BRASS, DARK, INK, SLATE, SPAR
from .halls import BANDS, COATS, LAMPS
from .lantern import inset
from .stones import GREEN, INKSTONE, JADE, LEATHER, TILE, WALK, WOOD

SEAT = 1.024
PITCH = 1.59
BANK = 6.89
AISLE = 12.5
STAND = -4.066
EDGE = -5.18
FELT = (GREEN, LEATHER, DARK, GREEN)


def bench(m, program):
    """Three real cushions per frame with a common load-bearing leg."""
    p = m.moved(z=WALK)
    trim = BANDS[program]
    for x in (-1.67, 1.67):
        p.box(x, 0.0, 0.057, 0.849, 1.417, 0.164, trim, True, cut=0.161)
        p.box(x, 0.0, 0.366, 0.501, 0.879, 0.647, SPAR, True, cut=0.141)
    p.box(0.0, 0.0, 0.673, 4.854, 1.304, 0.284, WOOD, True, cut=0.189)
    p.box(0.0, -0.677, 0.672, 4.353, 0.095, 0.099, trim)
    for k in (-1, 0, 1):
        q = p.moved(PITCH * k)
        q.taper(
            0.0,
            -0.033,
            0.767,
            1.513,
            1.269,
            0.177,
            [(0.0, 0.057), (0.093, 0.0), (0.187, 0.019), (SEAT - 0.767, 0.107)],
            FELT[program],
            True,
        )
        # The back inclines behind the registered sitting point.
        b = q.moved(0.0, 0.48, 0.777).pitched(-9.0)
        b.box(0.0, 0.133, 0.791, 1.512, 0.244, 1.669, trim, True, cut=0.09)
        b.box(0.0, -0.099, 0.859, 1.397, 0.293, 1.382, FELT[program], True, cut=0.114, segments=2)
        b.box(0.0, -0.169, 1.382, 0.974, 0.209, 0.117, WOOD, cut=0.052)
        b.box(0.0, -0.278, 1.379, 0.37, 0.056, 0.045, LAMPS[program])
    for i in (-1.5, -0.5, 0.5, 1.5):
        q = p.moved(i * PITCH)
        q.beam((0.0, 0.376, 0.746), (0.0, 0.123, 1.393), 0.121, ALLOY, solid=True)
        q.box(0.0, -0.086, 1.391, 0.161, 0.867, 0.112, WOOD, True, cut=0.063)
    inset(m, 0.0, -0.417, 5.74, 3.572, INKSTONE, 0.018, 0.466)


def reader(p, program):
    """An angled document tray, optical bar and knurled control stack."""
    lamp = LAMPS[program]
    p.box(0.0, 0.0, 0.029, 1.587, 0.912, 0.099, SLATE, cut=0.126)
    p.box(0.0, 0.033, 0.275, 0.438, 0.468, 0.478, ALLOY, True, cut=0.118)
    q = p.moved(0.0, 0.061, 0.568).pitched(-31.0)
    q.box(0.0, 0.0, 0.0, 1.575, 0.911, 0.111, SPAR, True, cut=0.071, segments=2)
    q.box(0.0, 0.0, 0.07, 1.448, 0.827, 0.056, INK, cut=0.058)
    # No lettering or texture signs. The moving parts of the scanner
    # are shown parked together at the rear of the worktop.
    for i in range(3):
        q.box(0.356 * (-1 + i), -0.19, 0.104, 0.237, 0.089, 0.024, JADE if i == 1 else lamp)
    for i in range(2):
        q.box(0.06, 0.092 + 0.145 * i, 0.11, 0.86 - 0.237 * i, 0.044, 0.028, lamp)
    p.box(-1.19, -0.017, 0.056, 0.51, 1.069, 0.131, INK, cut=0.131)
    p.drum(-1.19, 0.22, 0.174, 0.193, 0.193, 0.134, BANDS[program], 10)
    p.drum(-1.19, 0.22, 0.255, 0.146, 0.146, 0.049, lamp, 10)
    for x in (-1.281, -1.107):
        p.box(x, -0.292, 0.141, 0.126, 0.309, 0.064, ALLOY, cut=0.039)


def desk(m, program):
    """Public counter. The central leading edge is exposed at hand height."""
    q = m.moved(0.0, EDGE - 1.121, WALK)
    coat, trim, lamp = COATS[program], BANDS[program], LAMPS[program]
    q.box(0.0, -0.116, 0.215, 9.896, 1.87, 0.51, DARK, True, cut=0.46)
    q.taper(
        0.0,
        0.0,
        0.355,
        10.836,
        2.242,
        0.844,
        [(0.0, 0.267), (0.39, 0.026), (1.553, 0.0)],
        coat,
        True,
        n=3,
    )
    q.box(0.0, 0.0, 1.856, 11.041, 2.458, 0.179, trim, True, cut=0.72, segments=3)
    q.box(0.0, 0.0, 2.083, 11.248, 2.571, 0.295, INKSTONE, True, cut=0.938, segments=3)
    q.box(0.0, 0.0, 2.226, 11.034, 2.39, 0.046, WOOD, cut=0.886)
    q.box(0.0, 1.18, 1.027, 8.393, 0.148, 0.618, SPAR, True, cut=0.053)
    q.box(0.0, 1.262, 1.034, 7.78, 0.044, 0.117, lamp)
    for x in (-4.192, 4.192):
        q.box(x, 1.118, 1.212, 0.35, 0.277, 1.26, trim, True, cut=0.043)
        q.box(x, 1.255, 1.18, 0.114, 0.065, 0.872, ALLOY)
    reader(q.moved(0.31, 0.29, 2.235), program)
    for i in range(3):
        q.box(
            -3.317,
            -0.012,
            2.303 + 0.153 * i,
            1.879,
            1.302,
            0.137,
            ALLOY if i != 1 else coat,
            cut=0.074,
        )
        q.box(-3.271, 0.618, 2.304 + 0.153 * i, 0.651, 0.081, 0.057, trim)
    # A work lamp stands against the outer corner. Keep the address
    # scanner clear of the visitor's measured approach.
    q.drum(4.08, -0.067, 2.315, 0.55, 0.55, 0.169, SPAR, 12, True)
    q.drum(4.08, -0.067, 3.166, 0.103, 0.103, 1.772, trim, 8, True)
    q.box(3.557, -0.068, 4.052, 1.73, 0.317, 0.178, ALLOY, True, cut=0.081)
    q.box(3.371, -0.068, 3.957, 1.177, 0.169, 0.091, lamp)
    inset(m, 0.0, EDGE - 1.17, 14.6, 5.554, INKSTONE, 0.016, 1.77)
    inset(m, 0.0, EDGE + 1.677, 3.24, 0.157, trim, 0.025)


def lounges(q, m, program):
    bench(q.moved(28.5, -66.978), program)
    for side in (-1.0, 1.0):
        bench(m.moved(AISLE * side, BANK), program)
    desk(m, program)
    # A different floor in each room, returned over metal thresholds.
    inset(m, 0.0, 0.0, 46.39, 18.739, INKSTONE, 0.006, 1.78)
    for i in range(-5, 6):
        inset(m, 4.191 * i, 0.0, 4.04, 4.414, TILE, 0.017, 0.281)
    for u in (-1.0, 1.0):
        inset(m, 0.0, 2.643 * u, 46.74, 0.227, BANDS[program], 0.013)
    for x in (-24.69, 24.69):
        m.box(x, 0.0, WALK + 0.007, 0.617, 11.419, 0.022, ALLOY)
        m.box(x, 0.0, WALK + 0.02, 0.143, 10.16, 0.016, BRASS)
