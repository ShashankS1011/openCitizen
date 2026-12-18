"""Two ladder stations at the breaks between the wet and dry revetments.

Anchor the hose cabinets and flotation rings on the outboard brackets.
Neither ladder blocks the walkway on the landward side of the parapet.
"""

from __future__ import annotations

from . import layout
from .metal import bend, pin, GRATE


SEATS = ((14, 28, 1.567), (17, 15, -14.999))


def positions():
    for tile, number, x in SEATS:
        yield "return", layout.bank(tile, number).pose(x)


def anchor(m):
    m.box(0.0, -0.367, -2.976, 2.864, 0.293, 6.047, m.slate, True)
    m.box(0.0, -0.422, 0.201, 2.872, 0.387, 0.61, m.graphite, True)
    m.box(0.0, -0.501, 0.437, 2.72, 0.381, 0.179, m.steel, cut=0.074)
    m.box(0.0, -0.575, 0.622, 2.263, 0.335, 0.227, m.graphite, cut=0.053)
    m.box(0.0, -0.554, 0.747, 2.206, 0.602, 0.099, GRATE, cut=0.049)
    for sign in (-1.0, 1.0):
        p = m.moved(1.233 * sign, -0.542, -1.0)
        p.box(0.0, 0.0, -1.379, 0.314, 0.526, 5.741, m.graphite, cut=0.089)
        for z in (1.349, 0.204, -1.647, -3.308):
            p.box(0.0, 0.0, z, 0.426, 0.644, 0.138, m.bronze, cut=0.067)
        p.box(0.0, -0.256, -0.438, 0.277, 0.199, 2.71, m.tire, cut=0.077)
        p.box(0.0, -0.342, 0.993, 0.147, 0.132, 0.351, m.slate, cut=0.045)
    # The three cleats are bolted into the original wall below the grating.
    for j in (-1.0, 0.0, 1.0):
        p = m.moved(j * 0.766, -0.366, 0.0)
        p.beam((0.0, 0.0, 0.219), (0.0, -0.439, 0.673), 0.184, m.steel, depth=0.103)
        p.box(0.0, -0.291, 0.467, 0.189, 0.268, 0.098, m.bronze, cut=0.026)


def ladder(m):
    for d in (-0.347, 0.347):
        spine = [
            (d, t, z)
            for t, z in [
                (-0.905, -5.706),
                (-0.905, 1.124),
                (-0.866, 1.343),
                (-0.784, 1.462),
                (-0.622, 1.532),
                (-0.351, 1.535),
                (-0.244, 1.487),
                (-0.187, 1.351),
                (-0.187, 0.704),
            ]
        ]
        bend(m, spine, 0.087, 0.087, m.bronze, sides=8)
        m.box(d, -0.194, 0.873, 0.117, 0.12, 0.139, m.steel, cut=0.027)
        for z in (0.398, -1.482, -3.928, -5.397):
            m.box(d, -0.665, z, 0.125, 0.556, 0.141, m.graphite, cut=0.028)
            m.box(d, -0.911, z, 0.139, 0.138, 0.197, m.steel, cut=0.036)
    for j in range(21):
        z = 0.689 - j * 0.309
        m.beam((-0.339, -0.905, z), (0.339, -0.905, z), 0.057, m.steel, n=6)
    m.box(0.0, -0.794, -2.456, 0.788, 0.311, 6.326, -1, True)
    for d in (-0.347, 0.347):
        m.box(d, -0.55, 1.06, 0.085, 0.679, 0.837, -1, True)


def rescue(m):
    # The upper assembly straddles the parapet. On the city side a hoop
    # sits in a pair of bronze catches. A hose reel faces the lower reach.
    m.box(0.0, -0.713, 0.069, 0.783, 0.407, 1.316, m.slate, cut=0.071)
    m.box(0.0, -0.541, 0.879, 0.727, 0.483, 0.26, m.bronze, cut=0.051)
    m.box(0.0, -0.559, 1.321, 0.838, 0.421, 0.922, m.graphite, True, cut=0.066)
    m.box(0.0, -0.534, 1.77, 0.984, 0.616, 0.112, m.hull, cut=0.049)
    m.box(0.0, -0.278, 1.698, 0.659, 0.127, 0.091, m.lit)
    p = m.moved(yaw=180.0).elevation()
    p.ring(0.0, 1.278, -0.31, 0.351, 0.351, 0.097, 0.148, m.tire, 26)
    p.ring(0.0, 1.278, -0.193, 0.327, 0.327, 0.101, 0.147, m.orange, 28)
    for angle in (45.0, 135.0, 225.0, 315.0):
        q = p.moved(0.0, 1.278, 0.0, yaw=angle)
        q.box(0.0, 0.275, -0.203, 0.104, 0.128, 0.182, m.hull, cut=0.026)
    for x in (-0.219, 0.219):
        p.box(x, 1.034, -0.222, 0.072, 0.083, 0.35, m.bronze, cut=0.02)
        p.box(x, 1.078, -0.058, 0.064, 0.159, 0.081, m.bronze, cut=0.019)
    reel = m.elevation()
    reel.drum(0.0, -0.853, 0.612, 0.297, 0.297, 0.661, m.graphite, n=18)
    reel.drum(0.0, -0.853, 0.692, 0.447, 0.447, 0.094, m.slate, n=18)
    for i in range(3):
        reel.drum(0.0, -0.853, 0.776 + i * 0.081, 0.391, 0.391, 0.074, m.bronze, n=18)
    reel.drum(0.0, -0.853, 1.027, 0.435, 0.435, 0.131, m.slate, n=18)
    reel.ring(0.0, -0.853, 1.091, 0.379, 0.379, 0.042, 0.061, m.brass, 18)
    pin(reel, 0.0, -0.853, 1.102, 0.197)
    m.box(0.0, -0.551, -2.563, 0.636, 0.28, 2.872, m.slate)
    m.box(0.0, -0.698, -2.504, 0.533, 0.172, 2.063, m.graphite)
    for i in range(6):
        m.box(0.0, -0.817, -1.762 - 0.28 * i, 0.427, 0.179, 0.059, GRATE)
    m.box(0.0, -0.862, 0.041, 0.598, 0.165, 0.321, m.graphite)
    for i in (-1, 0, 1):
        m.box(i * 0.15, -0.94, 0.043, 0.113, 0.046, 0.172, m.steel)
    m.box(0.0, -0.843, -0.659, 0.792, 0.481, 1.325, -1, True)


def build(m):
    anchor(m)
    ladder(m.moved(-0.497, 0.0))
    rescue(m.moved(0.498, 0.0))
