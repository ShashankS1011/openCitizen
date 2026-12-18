"""The flood kerb, service spine and returns of the alley units.

A .04 m installed floor, .18 m overhang limit and 4.32 m floor-to-floor
allow the fabric screens and the second storeys to fit any matching unit.
"""

from __future__ import annotations


from .catalogue import CURB, ROOF, SKIRT, UNITS
from .metal import cubic, louvres, strip
from . import plant

SIDE = 0.235
BACK = 0.42


def sole(m, w, d, *, style):
    # A continuous flood plinth with a separate, inset pavement top.
    m.box(0.0, 0.5 * d, -0.228, w - 0.044, d - 0.028, 0.502, m.graphite, cut=0.067, segments=2)
    m.box(0.0, 0.5 * d, 0.024, w - 0.027, d - 0.015, 0.032, m.deck, cut=0.024)
    m.solid(0.0, 0.5 * d, (SKIRT + CURB) * 0.5, w - 0.025, d, CURB - SKIRT)
    for y in (0.0, d):
        q = m.moved(y=y, yaw=180.0 if y else 0.0)
        q.box(0.0, 0.027, -0.056, w - 0.088, 0.048, 0.108, m.tire, cut=0.009)
        q.box(0.0, 0.026, 0.008, w - 0.121, 0.044, 0.039, m.steel, cut=0.009)
    # Shallow trapezoidal returns on the street side and a rolled sill.
    m.box(0.0, -0.012, -0.016, w - 0.124, 0.063, 0.038, m.graphite, cut=0.01)
    m.box(0.0, -0.008, 0.019, w - 0.116, 0.049, 0.034, m.steel, cut=0.011)
    if d < 2.0:
        return
    phase = 0.112 * (style % 3)
    # A metal drainage break catches the light at either end.
    for side in (-1.0, 1.0):
        x = side * (w / 2.0 - 0.413)
        m.box(x, d * 0.5, 0.039, 0.087, d - 0.199, 0.008, m.tire)
        for i in range(int((d - 0.22) / 0.19)):
            m.box(x, 0.189 + i * 0.19, 0.043, 0.049, 0.026, 0.004, m.steel)
    for y in (0.422, 1.196 + phase, d - 1.233):
        m.box(0.0, y, 0.039, w - 0.889, 0.013, 0.006, m.tire)


def roof(m, w, d, level, *, host=True):
    # Slightly recessed roof plates. The side rails and support pads have
    # exactly the same datum for the optional stack of upper units.
    low = level - 0.317
    front = -0.094 if host else 0.0
    m.box(0.0, (d + front) * 0.5, level - 0.18, w - 0.054, d - front - 0.044, 0.274, m.tire, cut=0.061)
    m.solid(0.0, (d + front) * 0.5, (low + level) * 0.5, w - 0.026, d - front - 0.04, level - low)
    count = max(2, int(w / 1.34))
    pitch = (w - 0.205) / count
    for j in range(count):
        x = (j + 0.5 - count * 0.5) * pitch
        m.box(x, d * 0.496, level - 0.028, pitch - 0.013, d - 0.199, 0.052, m.deck, cut=0.041)
        if not j % 2:
            m.box(
                x, d * 0.674, level - 0.007, 0.7 * pitch, min(d * 0.34, 0.812), 0.014, m.graphite, cut=0.074
            )
            m.rim(
                x, d * 0.674, level - 0.009, 0.6 * pitch, min(d * 0.285, 0.729), 0.022, 0.042, 0.008, m.steel
            )
    for sign in (-1.0, 1.0):
        x = sign * (w * 0.5 - 0.103)
        m.box(x, d * 0.5, level - 0.033, 0.15, d - 0.079, 0.066, m.graphite, cut=0.034)
        m.box(x, d * 0.5, level - 0.003, 0.044, d - 0.146, 0.006, m.steel)
    for y in (0.052, d - 0.052):
        m.box(0.0, y, level - 0.05, w - 0.237, 0.091, 0.098, m.steel, cut=0.016)


def sidewall(m, sign, w, d, z0, top, skin, mode):
    # Undercut the side rails to leave room for raised straps while allowing
    # adjoining units to sit on the exact nominal grid without overlap.
    h = top - z0
    side = m.moved(x=sign * (w * 0.5 - 0.129), y=d * 0.5, z=z0, yaw=sign * 90.0)
    side.box(0.0, 0.053, 0.5 * h, d - 0.078, 0.106, h, m.graphite)
    side.solid(0.0, 0.010, 0.5 * h, d - 0.052, 0.211, h)
    q = side.elevation()
    n = max(1, round((d - 0.39) / 1.115))
    pitch = (d - 0.419) / n
    for i in range(n):
        x = (i + 0.5 - n * 0.5) * pitch
        pane = q.moved(x, h * 0.457)
        pane.plate(pitch - 0.022, h * 0.738, 0.039, skin if (i + mode) % 4 else q.graphite, 0.065, n=1)
        # Service returns at dead ends are seen lengthwise along a cut.
        # Keep the fittings inside the original 129 mm cladding recess.
        if pitch > 0.54 and (mode + i) % 3 == 2:
            louvres(
                pane.moved(y=0.171 * h, z=0.033),
                pitch - 0.129,
                0.221 * h,
                q.graphite,
                depth=0.053,
                count=7,
                vertical=mode % 2 == 0,
            )
            plant.lock(pane.moved(y=-0.169 * h, z=0.034), pitch - 0.181, h * 0.313, skin, tag=q.steel)
        else:
            for u in (-0.28, 0.28):
                pane.box(pitch * u, 0.0, 0.046, 0.029, h * 0.646, 0.037, q.graphite)
            pane.box(0.0, -0.112 * h, 0.045, pitch - 0.057, 0.083, 0.02, q.steel)
            if mode % 2 == 1:
                pane.beam(
                    (-0.25 * pitch, -0.303 * h, 0.057), (0.25 * pitch, -0.132 * h, 0.057), 0.07, q.graphite
                )
            # Retrofit hardware on the cap strips, not a duplicate
            # powered panel in every bay. Exposed screws catch raking light.
            if (i + mode) % 3 == 1:
                plate = pane.moved(0.018, 0.164 * h, 0.032)
                width = min(0.559, 0.49 * pitch)
                plate.plate(width, 0.672, 0.043, q.tire, 0.038, 0.006, n=1)
                plant.ribs(
                    plate.moved(y=0.037, z=0.038),
                    width - 0.036,
                    0.314,
                    q.steel,
                    steps=5,
                    thick=0.027,
                    offset=0.022,
                )
                plate.box(0.0, -0.212, 0.049, width - 0.076, 0.047, 0.031, skin, cut=0.014)
                plate.moved(z=0.042).studs(width - 0.077, 0.602, 0.021)
            else:
                r = min(0.201, 0.202 * pitch)
                b = pane.moved(0.0, 0.153 * h, 0.032)
                b.drum(0.0, 0.0, 0.038, r, r, 0.072, q.graphite, 14)
                b.ring(0.0, 0.0, 0.066, r, r, 0.018, 0.024, q.steel, 14)
                for spoke in range(6):
                    b.moved(yaw=60.0 * spoke).box(0.53 * r, 0.0, 0.074, 0.744 * r, 0.021, 0.027, q.tire)
                b.drum(0.0, 0.0, 0.067, 0.214 * r, 0.214 * r, 0.046, q.bronze, 9)
    for z, bar in ((0.081, 0.159), (0.856 * h, 0.122), (0.906 * h, 0.053), (0.952 * h, 0.077)):
        q.box(0.0, z, 0.032, d - 0.154, bar, 0.09, q.graphite if z < 0.87 * h else q.steel, cut=0.019)
    for u in (-1.0, 1.0):
        plant.downspout(q.moved(u * (0.5 * d - 0.177), 0.026), h - 0.052, 0.067, q.bronze)


def panel(q, width, h, slot, style):
    # Back-of-house exchanges. The heat outlets, line reels and fold-down
    # commutators fill different parts of the bay in each trade.
    q.plate(width, h, 0.044, slot, 0.079, n=1)
    q = q.moved(z=0.041)
    q.banding(width - 0.095, h - 0.091, 0.022, 0.029, q.graphite, 0.063, 1)
    usable = width - 0.225
    if style == 0:
        plant.cooler(
            q.moved(y=h * 0.228),
            min(usable, 1.34),
            min(0.76, h * 0.339),
            q.steel,
            pair=usable >= 1.25,
            tell=q.warm,
        )
        plant.ribs(q.moved(y=-h * 0.219), usable, h * 0.358, q.steel, steps=8, thick=0.042, offset=0.075)
    elif style == 1:
        plant.lock(q.moved(y=h * 0.132), usable, 0.54 * h, slot, vents=True, tag=q.steel)
        for i in (-0.21, 0.21):
            start = q.moved(usable * i, -0.412 * h)
            plant.downspout(start, 0.316 * h, 0.087, q.bronze)
    elif style == 2:
        for i in (-1.0, 1.0):
            plant.downspout(
                q.moved(0.283 * usable * i, -0.409 * h), 0.82 * h, 0.095, q.steel, kick=-0.123 * i
            )
        plant.lock(
            q.moved(0.0, h * 0.183, 0.001), min(usable * 0.41, 0.41), h * 0.279, q.graphite, tag=q.warm
        )
        q.box(0.0, -0.198 * h, 0.013, usable, 0.121, 0.045, q.graphite)
    else:
        louvres(q.moved(y=-h * 0.156), usable, h * 0.49, q.graphite, depth=0.085, count=12)
        q.box(0.0, 0.293 * h, 0.014, usable, h * 0.22, 0.039, q.tire)
        for i in (-1.0, 0.0, 1.0):
            q.box(i * usable * 0.223, 0.293 * h, 0.038, 0.068, h * 0.176, 0.031, q.steel)


def battery(q, w, h, skin, seed):
    """Vertical drawing at the *back* of one closed portion of a unit."""
    q.box(0.0, h * 0.5, -0.05, w, 0.99 * h, 0.104, q.graphite)
    q.solid(0.0, h * 0.5, 0.101, w, h, 0.397)
    n = max(1, round((w - 0.46) / 1.473))
    pitch = (w - 0.446) / n
    for i in range(n):
        x = (i + 0.5 - n * 0.5) * pitch
        face = (q.graphite, skin, q.tire, skin)[(seed + 2 * i + i // 2) % 4]
        panel(q.moved(x, h * 0.447, 0.0), pitch - 0.037, 0.704 * h, face, (seed + i) % 4)
        # Paired screw heads on removable corners and a narrow raised
        # sill catch light even in the raking view along the block.
        for s in (-1.0, 1.0):
            for j in (1, -1):
                q.moved(x + s * (pitch * 0.5 - 0.109), h * (0.448 + j * 0.313), 0.043).studs(
                    0.043, 0.023, 0.015
                )
        q.box(x, 0.113 * h, 0.061, pitch - 0.209, 0.041, 0.049, q.graphite, cut=0.012)
    for side in (-1.0, 1.0):
        plant.downspout(q.moved(side * (0.5 * w - 0.172), 0.124), h - 0.16, 0.109, q.graphite)
    for i in range(3):
        y = h * (0.811 + 0.068 * i)
        mat = (q.steel, q.graphite, q.bronze)[i]
        q.beam((-0.46 * w, y, 0.097), (0.46 * w, y, 0.097), (0.117, 0.089, 0.107)[i], mat, n=8)
    for i in range(n + 1):
        x = (i - n * 0.5) * pitch
        q.box(x, 0.886 * h, 0.037, 0.074, 0.207 * h, 0.119, q.graphite, cut=0.011)
        q.box(x, 0.882 * h, 0.154, 0.061, 0.204 * h, 0.036, q.steel, cut=0.014)
    q.box(0.0, 0.164, 0.062, w - 0.358, 0.247, 0.138, q.tire)
    q.box(0.0, 0.237, 0.126, w - 0.304, 0.069, 0.052, q.steel)
    # Cable looms drop from the upper trough through rounded unions
    # down to a second conduit, rather than ending on the sheet.
    sense = 1.0 if seed % 2 == 0 else -1.0
    b = q.moved((n - 1) * pitch * 0.5 * sense, 0.0, 0.0, side=sense)
    if pitch > 0.51:
        for i in range(2):
            v = pitch * (0.27 + i * 0.06)
            top = (v, 0.911 * h, 0.157)
            end = (0.391 * pitch, 0.334 * h, 0.199)
            run = cubic(top, (-0.227 * pitch, 0.808 * h, 0.309), (0.422 * pitch, 0.649 * h, 0.257), end, 10)
            run.extend(
                cubic(
                    end,
                    (0.376 * pitch, 0.218 * h, 0.18),
                    (-0.06 * pitch, 0.203 * h, 0.136),
                    (-0.17 * pitch, 0.089 * h, 0.116),
                    6,
                )[1:]
            )
            b.cable(run, 0.039 - i * 0.007, q.tire if i == 0 else q.bronze, 7)
            b.box(top[0], top[1], 0.134, 0.064, 0.116, 0.088, q.steel, cut=0.011)
        b.box(-0.17 * pitch, 0.091 * h, 0.084, 0.111, 0.136, 0.136, q.steel, cut=0.023)
        b.box(0.39 * pitch, 0.34 * h, 0.132, 0.08, 0.113, 0.197, q.graphite, cut=0.014)
    plant.stripe(q.moved(0.0, 0.182, 0.133), min(1.036, 0.61 * w), 0.074, 8, q.steel)
    # Indirect service light on one bay only.
    strip(
        q.moved((n - 1) * pitch * 0.5 * (-1 if seed % 2 == 0 else 1), 0.76 * h, 0.042),
        "return",
        min(0.88, pitch * 0.63),
        q.warm,
    )


def backwall(m, key, w, d, z0, top, skin, mode):
    span = w - 0.279
    opening = 2.35 if key == "dispatch" else 0.0
    for side in (1.0, -1.0) if opening else (0.0,):
        x = 0.25 * side * (span + opening)
        width = (span - opening) * 0.5 if opening else span
        g = m.moved(x, d - 0.318, z0, yaw=180.0).elevation()
        battery(g, width, top - z0, skin, mode + (1 if side < 0 else 0))
    if opening:
        q = m.moved(y=d - 0.318, yaw=180.0)
        q.box(0.0, -0.043, 3.316, opening + 0.024, 0.351, 1.367, skin, True, cut=0.052)
        plant.ribs(q.elevation(0.0, -0.216, 3.313), opening - 0.159, 0.881, q.graphite, steps=7)
        strip(q.moved(0.0, -0.029, 2.64).pitched(180.0), "exit", 1.726, q.white)


def post(m, h, slot, bottom=0.0, style=0):
    q = m.moved(z=bottom)
    q.box(0.0, 0.0, 0.5 * h, 0.293, 0.34, h, slot, cut=0.043, segments=2)
    q.solid(0.0, 0.0, 0.5 * h, 0.291, 0.336, h)
    for y in (-1.0, 1.0):
        q.box(0.0, 0.163 * y, h * 0.485, 0.173, 0.031, h * 0.714, q.graphite, cut=0.007)
    q.box(0.0, -0.18, 0.434 * h, 0.059, 0.022, h * 0.498, q.steel)
    # One removable casting, flush keyway and locating pins per jamb.
    head = q.elevation(0.0, -0.179, 1.028 + 0.524 * (style % 3))
    head.plate(0.199, 0.328, 0.034, q.tire, 0.044, 0.007, n=1)
    head.moved(z=0.03).plate(0.131, 0.231, 0.017, slot, 0.032, n=1)
    head.box(0.0, 0.0, 0.049, 0.071, 0.115, 0.023, q.graphite, cut=0.018)
    head.moved(z=0.032).studs(0.142, 0.262, 0.024, q.steel)
    if style % 2 == 0:
        head.box(0.0, 0.011, 0.062, 0.038, 0.027, 0.017, q.steel)
    else:
        head.box(0.0, 0.111, 0.047, 0.081, 0.027, 0.019, q.steel)
    for z, extent in ((0.043 * h, 0.071 * h), (0.857 * h, 0.116 * h), (0.958 * h, 0.081 * h)):
        q.box(0.0, 0.0, z, 0.316, 0.364, extent, q.tire, cut=0.047)
        q.box(0.0, 0.0, z, 0.333, 0.377, extent * 0.225, slot, cut=0.056)


def shell(m, key, skin, mode):
    w, d, x, door, reach = UNITS[key]
    sole(m, w, d, style=mode)
    roof(m, w, d, ROOF)
    for side in (-1.0, 1.0):
        sidewall(m, side, w, d, 0.023, 4.163, skin, mode + int(side))
        post(m.moved(x=side * (0.5 * w - 0.189), y=0.074), 4.137, skin, style=mode + int(side))
        g = m.moved(x=side * (0.5 * w - 0.178), y=d - 0.168)
        g.box(0.0, 0.0, 2.063, 0.258, 0.274, 4.126, m.tire, True, cut=0.047)
        g.box(0.0, 0.0, 0.254, 0.291, 0.291, 0.403, skin, cut=0.033)
    backwall(m, key, w, d, 0.032, 4.167, skin, mode)
    return w, d


def cornice(m, w, skin, variant):
    """Rain cap, cable ways and attachment gibs for the cloth canopies."""
    m.box(0.0, 0.014, 3.99, w - 0.097, 0.265, 0.419, m.graphite, True, cut=0.047)
    m.box(0.0, -0.077, 4.201, w - 0.093, 0.206, 0.113, skin, cut=0.03)
    m.box(0.0, -0.154, 4.24, w - 0.135, 0.044, 0.049, m.steel, cut=0.013)
    gap = w - 0.557
    if variant % 3 == 0:
        for y, z, r, mat in ((-0.134, 3.975, 0.083, m.steel), (-0.104, 3.881, 0.076, skin)):
            m.beam((-gap * 0.5, y, z), (gap * 0.5, y, z), r, mat, n=8)
        for i in range(5):
            x = (i - 2.0) * gap * 0.236
            m.box(x, -0.14, 3.93, 0.063, 0.072, 0.219, m.graphite, cut=0.016)
    elif variant % 3 == 1:
        pitch = gap / int(gap / 0.71)
        for i in range(int(gap / 0.71)):
            x = -gap * 0.5 + (i + 0.5) * pitch
            m.box(x, -0.124, 3.933, pitch - 0.016, 0.084, 0.216, skin, cut=0.029)
            m.box(x, -0.161, 3.927, pitch * 0.72, 0.023, 0.067, m.tire, cut=0.008)
    else:
        for s in (-1.0, 1.0):
            g = m.moved(x=s * (gap * 0.214), y=-0.11, z=3.948).elevation()
            louvres(g, 0.414 * gap, 0.267, m.steel, depth=0.053, count=4)
    for side in (-1.0, 1.0):
        x = side * (w * 0.5 - 0.184)
        m.box(x, -0.083, 3.562, 0.277, 0.141, 0.669, m.graphite, cut=0.021)
        for z in (3.392, 3.756):
            m.box(x, -0.103, z, 0.239, 0.138, 0.129, skin, cut=0.023)


def ceiling(m, key, w, d, slot, hue, tint, mode):
    """Duct returns, hung rails, cable runs and the primary working light."""
    span = w - 0.425
    depth = d - 0.666
    n = 3 if d < 3.5 else 4
    for j in range(n):
        y = 0.178 + (j + 0.5) * depth / n
        m.box(0.0, y, 3.957, span, depth / n - 0.031, 0.137, m.graphite, cut=0.043)
        if j == n - 1 or j == 0:
            m.box(0.0, y, 3.837, span, 0.124, 0.245, slot, cut=0.018)
            m.box(0.0, y, 3.752, span, 0.194, 0.05, m.steel, cut=0.01)
    for s in (-1.0, 1.0):
        x = s * (w * 0.5 - 0.489)
        m.box(x, depth * 0.5 + 0.193, 3.79, 0.398, depth + 0.098, 0.252, m.tire, cut=0.058)
        m.box(x, depth * 0.5 + 0.193, 3.671, 0.317, depth + 0.012, 0.063, slot)
        for i in range(6):
            y = 0.19 + (i + 0.5) * depth / 6.0
            m.box(x, y, 3.676, 0.354, 0.045, 0.113, m.steel)
    for i in range(3):
        x = (0.712 + i * 0.138 - w * 0.5) * (1 if mode % 2 else -1)
        m.beam(
            (x, 0.195, 3.711),
            (x, d - 0.32, 3.711),
            (0.082, 0.114, 0.074)[i],
            (m.bronze, m.graphite, slot)[i],
            n=8,
        )
    # A warm linear fixture falls across the first work surface. Its two
    # rods land on a separate suspension track, not the moving cloth top.
    anchor = UNITS[key][2] * 0.347
    lens = min(2.373, span * 0.453)
    y = 0.598 + depth * 0.429
    x = anchor
    m.box(x, y, 3.875, lens + 0.309, 0.149, 0.108, m.tire)
    for i in (-1.0, 1.0):
        m.box(x + i * lens * 0.412, y, 3.693, 0.028, 0.068, 0.399, m.steel)
    strip(
        m.moved(x, y, 3.523).pitched(180.0),
        "task",
        lens,
        hue,
        tint,
        power=round(w * d * 134.0),
        reach=3.373 + d * 0.26,
    )
