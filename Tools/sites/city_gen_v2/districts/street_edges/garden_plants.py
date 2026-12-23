"""Curved waxy rosettes and their flowering spires. No alpha cards or mesh lights."""

from math import cos, sin, tau

from ..crowns.saddle import _slot

EMERALD = _slot("MI_PBR_VelvetEmerald")
LEAF = _slot("MI_PBR_FoliageGreen")
CARMINE = _slot("MI_PBR_VelvetCrimson")
CREAM = _slot("MI_PBR_LinenCream")


def leaf(m, root, angle, length, height, breadth, bend, fold, coat, *, bud=False):
    # Three faces across a blade. The central fold catches the light, and
    # the solid underside is visible as the outer leaves curl over the rim.
    c, s = cos(angle), sin(angle)

    def at(u, v, z):
        return (root[0] + c * u - s * v, root[1] + s * u + c * v, root[2] + z)

    tip = at(length, bend, height)

    def section(t, w, z):
        u = length * t
        v = bend * t * t
        return (at(u, w + v, z), at(u - 0.34 * w, v, z + w * 0.42), at(u, -w + v, z))

    if bud:
        low = high = section(0.573, breadth, 0.69 * height + fold)
    else:
        low = section(0.297, breadth, 0.518 * height + fold * 0.71)
        high = section(0.614, 0.636 * breadth, 0.897 * height + fold)
        m.band(low, high, coat)
    for i in range(3):
        m.face((root, low[i], low[i - 1]), coat)
        m.face((tip, high[i - 1], high[i]), coat)


def bloom(m, x, y, z, bearing, h, colour):
    top = (x + 0.113 * cos(bearing), y + 0.113 * sin(bearing), z + h)
    m.beam((x, y, z), top, 0.024, EMERALD, n=3)
    for i in range(5):
        leaf(
            m,
            top,
            bearing + i * tau / 5.0,
            0.107 - i * 0.013,
            0.076 + 0.018 * i,
            0.057 - 0.0043 * i,
            -0.024,
            0.004,
            colour,
            bud=True,
        )


def row(m, lo, hi, z, count, seed, style, flower):
    """Offset neighbouring rosettes, filling the gaps with a shorter trailing species."""
    phase = seed.uniform(0.0, tau)
    pitch = (hi - lo) / count
    for i in range(count):
        x = lo + (i + seed.uniform(0.408, 0.592)) * pitch
        y = -0.779 + (0.071 if i % 2 else -0.074) + seed.uniform(-0.034, 0.034)
        headroom = min(1.308, 0.585 - z)
        tall = seed.uniform(0.846, 1.09) * (0.506 + 0.08 * sin(i * 1.62 + phase))
        h = tall * headroom
        phase += seed.uniform(0.67, 1.93)
        colour = EMERALD if seed.random() < 0.41 else LEAF
        for j in range(9):
            u = j / 8.0
            # The inner spears point upward. Outer blades turn down.
            length = (0.409 - 0.234 * u) * seed.uniform(0.804, 1.04)
            end = h * (0.339 + 0.62 * u) * seed.uniform(0.784, 1.107)
            breadth = seed.uniform(0.072, 0.112) * (1.0 - 0.28 * u) * style
            a = phase + j * 2.398 + seed.uniform(-0.221, 0.221)
            root = (x + 0.035 * cos(a), y + 0.031 * sin(a), z - 0.017)
            leaf(
                m,
                root,
                a,
                length,
                end,
                breadth,
                0.103 * cos(phase + j),
                (0.179 - 0.161 * u) * style,
                colour if j < 6 or j % 2 else LEAF,
            )
        if i % 3 == 1 or (count < 2 and not i):
            bloom(m, x, y, z - 0.012, phase, min(headroom - 0.179, h * 1.102 + 0.061), flower)
        if i:
            root = (lo + i * pitch, -0.902 + seed.uniform(-0.081, 0.066), z - 0.011)
            for j in range(5):
                a = phase + 0.79 + j * tau / 5.0
                leaf(
                    m,
                    root,
                    a,
                    0.28 + 0.061 * sin(a),
                    0.172 + 0.072 * cos(a),
                    0.074,
                    0.047,
                    0.147,
                    LEAF,
                    bud=True,
                )
