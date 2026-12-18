"""The working wheel and the refill bar.

Profiles on the wheel turn inwards to the bottom of the cup, leaving a
real rim, neck and recess. Restrained lighting lets these read from a
walk along the street. The side window frames serve the operator as well
as a guest at the counter.
"""

from __future__ import annotations

import numpy as np

from ..kharis_windworks.clay import path, point
from ..meridian_beacons.atelier import hoop, ringwall
from .benches import bench, counter, pail, rack
from .joinery import METALS, fit, hose


def vase(p, r, h, glaze, wire, form=0, *, n=17):
    """Thrown ceramic piece with a deep cut lip. h is total height."""
    if form == 0:  # flared bowl
        shape = [
            (-0.012, 0.46),
            (0.122, 0.495),
            (0.287, 0.773),
            (0.864, 1.0),
            (0.949, 1.0),
            (1.0, 0.968),
            (0.979, 0.901),
            (0.901, 0.897),
            (0.37, 0.649),
            (0.222, 0.316),
        ]
    elif form == 1:  # waisted carafe
        shape = [
            (-0.011, 0.52),
            (0.087, 0.556),
            (0.269, 0.941),
            (0.49, 1.0),
            (0.631, 0.784),
            (0.782, 0.383),
            (0.904, 0.32),
            (0.969, 0.471),
            (1.0, 0.401),
            (0.981, 0.285),
            (0.856, 0.219),
            (0.67, 0.474),
            (0.405, 0.789),
            (0.167, 0.445),
        ]
    else:  # low crook-handled jug
        shape = [
            (-0.011, 0.566),
            (0.116, 0.799),
            (0.407, 1.0),
            (0.647, 0.896),
            (0.741, 0.756),
            (0.821, 0.501),
            (0.932, 0.478),
            (0.973, 0.589),
            (1.0, 0.568),
            (0.994, 0.472),
            (0.804, 0.372),
            (0.669, 0.63),
            (0.534, 0.784),
            (0.171, 0.491),
        ]
    body = [(z * h, k * r) for z, k in shape]
    i = next(i for i, v in enumerate(shape) if v[0] == 1.0)
    profile = [glaze if j not in (0, i - 1, i) else wire for j in range(len(shape) - 1)]
    profile[-1] = "slate"
    p.pot((0.0, 0.0, -0.001), body, profile, n=n)
    if form == 2:
        q = path(
            (0.799 * r, 0.0, 0.308 * h),
            (1.587 * r, 0.0, 0.24 * h),
            (1.599 * r, 0.0, 0.936 * h),
            (0.329 * r, 0.0, 0.882 * h),
            n=12,
        )
        p.tube(q, 0.105 * r, wire, 7)
    if form == 1 and r > 0.089:
        for j in (2, 4, 6):
            z, v = body[j]
            hoop(p, (0.0, 0.0, z), v, v, r * 0.034, wire, n, 6)


def throwing(p, g, c):
    # The deep collector tray and wheel sit on a sealed barrel. The
    # collision shape covers the stand and rack only.
    root = p.place((-1.858, 0.007, 0.0), yaw=11.0)
    root.pot(
        (0.0, 0.0, 0.0),
        [
            (0.03, 0.571),
            (0.143, 0.591),
            (0.282, 0.404),
            (0.722, 0.353),
            (0.828, 0.546),
            (0.932, 0.629),
            (0.998, 0.606),
        ],
        c.shoe if p.collision else [c.shoe, c.pin, c.lining, c.shoe, c.body, c.pin],
        n=14 if p.collision else 24,
    )
    root.disc((0.0, 0.0, 1.019), 0.467, 0.139, c.shoe, n=14 if p.collision else 24)
    s = path(
        (-0.396, 0.288, 0.346),
        (-0.451, 0.381, 1.861),
        (-0.464, 0.411, 2.136),
        (-0.228, 0.128, 2.341),
        (0.0, 0.0, 2.179),
        n=9 if p.collision else 16,
    )
    root.oval_bar(s, 0.139, 0.217, c.shoe, n=7)
    if p.collision:
        return
    for z, r, col in (
        (0.173, 0.538, c.heat),
        (0.321, 0.397, c.shoe),
        (0.436, 0.391, c.pin),
        (0.683, 0.361, c.pin),
        (0.906, 0.618, c.lining),
        (0.964, 0.62, c.heat),
    ):
        hoop(root, (0.0, 0.0, z), r, r, 0.034, col, n=24, lathe=6)
    for k in range(9):
        q = root.place(yaw=k * 40.0)
        q.brace((0.467, 0.0, 0.184), (0.351, 0.0, 0.68), 0.053, 0.064, c.shoe, bevel=0.0)
        q.block((0.579, 0.0, 0.881), (0.104, 0.104, 0.122), c.shoe)
    ringwall(
        root,
        (0.0, 0.0, 0.0),
        [(0.421, 1.008), (0.603, 0.971), (0.628, 1.047), (0.619, 1.088), (0.53, 1.045), (0.463, 1.041)],
        c.pin,
        24,
    )
    for j in range(12):
        q = root.place(yaw=j * 30.0)
        q.block((0.589, 0.0, 1.056), (0.061, 0.061, 0.079), c.lining)
    root.disc((0.0, 0.0, 1.08), 0.399, 0.074, "slate", 24)
    vase(root.place((0.0, 0.0, 1.115)), 0.274, 0.627, c.body, c.heat, 1, n=24)
    # Pivoting measure frame with an open pressure ring.
    root.tube(s + [0.041, 0.059, 0.0], 0.041, c.pin, n=6)
    root.tube(s - [0.049, 0.031, 0.0], 0.021, c.lamp2, n=6)
    root.place((0.0, 0.0, 2.17)).pot(
        (0.0, 0.0, 0.0),
        [(-0.138, 0.189), (-0.054, 0.236), (0.014, 0.184), (0.142, 0.083)],
        [c.lining, c.pin, c.shoe],
        n=16,
    )
    root.disc((0.0, 0.0, 2.036), 0.157, 0.047, c.lamp, n=18)
    for j in range(3):
        q = root.place(yaw=120.0 * j + 72.0)
        q.brace((0.168, 0.0, 2.135), (0.329, 0.0, 1.833), 0.047, 0.061, c.shoe, bevel=0.0)
        q.brace((0.319, 0.0, 1.836), (0.188, 0.0, 1.682), 0.046, 0.054, c.pin, bevel=0.0)
        q.place((0.322, 0.0, 1.83), roll=90.0).disc((0.0, 0.0, 0.0), 0.069, 0.089, c.shoe, 12)
        q.rod((0.187, 0.0, 1.699), (0.128, 0.0, 1.583), 0.019, c.heat, 7)
    hoop(root, (0.0, 0.0, 1.818), 0.316, 0.316, 0.018, c.pin, 26, 6)
    a = root.place((0.0, -0.427, 0.51), roll=61)
    a.disc((0.0, 0.0, 0.0), 0.147, 0.202, c.shoe, 16)
    a.disc((0.0, 0.0, 0.096), 0.128, 0.063, c.pin, 16)
    a.disc((0.0, 0.0, 0.14), 0.099, 0.039, c.lining, 16)
    a.place(yaw=17).block((0.0, 0.039, 0.16), (0.024, 0.114, 0.022), c.lamp)


def rack_tiles(p, c):
    """A fitted display of turned shallow bowls, with a glazed back inlay."""
    v = p.place((0.0, 0.0, 1.186))
    # Back panel is divided into six broad ceramic courses.
    x = np.linspace(-0.991, 0.991, 19)
    for i in range(7):
        row = (i - 3) * 0.208 - 0.014
        sin = 0.078 * np.sin(4.52 * x + i * 0.841)
        low = point(x, -0.079 + sin * 0.101, row + sin)
        high = point(x, -0.079 + sin * 0.101, row + sin + 0.144)
        face = np.stack((low, high))
        v.ribbon(face, face + [0.0, 0.091, 0.0], c.body if i % 3 != 2 else c.lining, c.shoe, c.pin)
    for x, z, r, g in (
        (-0.346, 0.021, 0.454, "cobalt"),
        (0.451, 0.241, 0.279, "blue"),
        (0.422, -0.242, 0.174, "wine"),
    ):
        a = v.place((x, -0.072, z), roll=84.0)
        a.disc((0.0, 0.0, 0.0), r * 0.409, 0.087, c.pin, n=14)
        vase(a, r, r * 0.332, g, "brass", n=22)
        for ratio, depth, col in ((0.41, 0.088, "pale"), (0.72, 0.177, c.pin)):
            hoop(a, (0.0, 0.0, r * depth), r * ratio, r * ratio, 0.011, col, 22, 6)
        for j in range(6):
            b = a.place(yaw=60 * j)
            b.rod((0.0, 0.0, r * 0.051), (0.91 * r, 0.0, r * 0.22), 0.009, c.pin, n=6)


def ceramics(p, g, c):
    throwing(p, g, c)
    desk = p.place((1.857, 0.413, 0.0), yaw=-8.0)
    counter(desk, 1.441, 0.781, 1.027, c)
    if p.collision:
        return
    vase(desk.place((-0.304, 0.054, 1.026), yaw=63), 0.166, 0.367, c.lining, c.pin, 2)
    vase(desk.place((0.03, 0.057, 1.025)), 0.117, 0.464, c.accent, c.body, 1)
    for j in range(3):
        vase(
            desk.place((0.393, -0.049, 1.026 + 0.0328 * j)),
            0.196,
            0.133,
            c.body,
            c.shoe if j % 2 else c.heat,
        )
    wall = p.place((0.0, 1.236, 0.0))
    rack_tiles(wall, c)
    for side in (-1.0, 1.0):
        q = wall.place((1.832 * side, 0.0, 0.0))
        for j in range(2):
            h = 1.024 + 0.453 * j
            rack(q, 1.411, 0.297, h, c)
            for k in range(4):
                a = q.place((-0.491 + k * 0.326, -0.123, h - 0.003), yaw=38 * side + 11 * k)
                coat = (c.lining, c.accent, c.body, c.shoe)[(j + k + (side > 0)) % 4]
                form = (2 * k + j + 1) % 3
                vase(a, 0.103, 0.219 + 0.103 * form if form != 2 else 0.293, coat, c.pin, form, n=12)
    # A row of hanging test tiles runs around one opening. The other
    # keeps its full sight line to the turning wheel.
    bar = p.place((1.889, g.frontage, 2.746))
    bar.rod((-0.749, 0.0, 0.0), (0.749, 0.0, 0.0), 0.03, c.pin, 8)
    for j in range(5):
        a = bar.place(
            (0.241 * (j - 2), -0.033, -0.23 - 0.058 * np.cos(1.157 * j)), yaw=j * 12 - 24, pitch=j * 5 - 8.0
        )
        a.front().tile(
            (0.0, 0.0, 0.0),
            (0.163, 0.217, 0.056),
            [c.heat, c.lining, c.shoe, c.body, c.accent][j],
            0.048,
            0.012,
            2,
        )
        a.front(0.0, -0.031, 0.0).disc((0.0, 0.0, 0.0), 0.047, 0.032, c.pin, n=9)
        a.rod((0.0, 0.0, 0.067), (0.0, 0.061, 0.376), 0.013, c.pin, n=6)
    # Fired relief roundels on the solid aprons.
    for side in (-1.0, 1.0):
        for j in range(3):
            a = p.place((side * (1.561 + 0.328 * j), g.frontage - 0.125, 0.377), roll=90)
            a.disc((0.0, 0.0, 0.0), 0.14, 0.111, c.shoe, n=12)
            a.disc((0.0, 0.0, 0.054), 0.119, 0.054, c.body, n=12)
            a.disc((0.0, 0.0, 0.087), 0.071, 0.036, c.heat if j == 1 else c.lining, n=9)


def dispenser(p, c):
    """Backed refill bar with a twin intake manifold and removable flasks."""
    a = p.place((-1.846, 0.411, 0.0), yaw=11.0)
    counter(a, 1.482, 0.848, 0.918, c, folded=True)
    a.tile((0.0, 0.246, 1.534), (1.219, 0.268, 1.382), c.shoe, 0.121, 0.0 if p.collision else 0.024, 2)
    a.tile((0.0, 0.029, 2.251), (1.384, 0.749, 0.241), c.body, 0.098, 0.0 if p.collision else 0.032, 2)
    if p.collision:
        return
    a.tile((0.0, 0.088, 1.61), (1.09, 0.163, 1.091), c.body, 0.063, 0.021, 2)
    for s in (-1.0, 1.0):
        b = a.place((0.306 * s, -0.103, 0.919))
        b.disc((0.0, 0.0, 0.013), 0.241, 0.047, c.lining, 20)
        hoop(b, (0.0, 0.0, 0.041), 0.194, 0.194, 0.014, c.pin, n=18, lathe=6)
        pail(b.place((0.0, 0.0, 0.032), yaw=s * 19.0), 0.452, 0.119, c, jacket=c.accent if s > 0 else c.body)
        b.pot(
            (0.0, 0.0, 0.975),
            [
                (-0.231, 0.047),
                (-0.164, 0.072),
                (-0.104, 0.072),
                (-0.039, 0.116),
                (0.147, 0.173),
                (0.261, 0.152),
            ],
            [c.shoe, c.pin, c.lamp, c.lining, c.shoe],
            14,
        )
        b.rod((0.0, 0.0, 1.026), (0.0, 0.263, 1.026), 0.126, c.body, n=10)
        b.block((0.0, 0.091, 0.511), (0.037, 0.041, 0.689), c.lamp)
        a.tile((0.664 * s, 0.0, 2.236), (0.062, 0.681, 0.192), c.shoe, 0.021, 0.0, 1)
    a.tile((0.0, -0.334, 2.256), (1.195, 0.084, 0.133), c.shoe, 0.037, 0.01, 2)
    for col in (-1.0, 1.0):
        a.block((0.307 * col, -0.376, 2.255), (0.482, 0.023, 0.044), c.lamp)
    for i in range(9):
        x = -0.566 + i * 0.139
        a.block((x, -0.392, 0.899), (0.058, 0.096, 0.042), c.pin)


def still(p, g, c):
    dispenser(p, c)
    bench(p, g)
    q = p.place((0.0, 1.224, 0.0))
    if p.collision:
        return
    # Three filtration stages sit between a sealed central spine and
    # two angled returns to the upper condensers.
    for k in range(5):
        a = q.place(((k - 2) * 0.412, -0.077, 0.198))
        height = 1.509 - 0.152 * abs(k - 2)
        a.pot(
            (0.0, 0.0, 0.0),
            [
                (0.0, 0.111),
                (0.069, 0.152),
                (0.161, 0.142),
                (height - 0.233, 0.133),
                (height - 0.076, 0.157),
                (height, 0.093),
            ],
            [c.lining, c.pin, c.body, c.shoe, c.pin],
            n=14,
        )
        a.block((0.0, -0.139, height * 0.51), (0.057, 0.041, height * 0.53), c.accent)
        a.block((0.0, -0.157, height * 0.504), (0.023, 0.033, height * 0.49), c.lamp)
        b = path((0.0, 0.0, height - 0.039), (0.0, 0.0, height + 0.26), (0.0, 0.173, height + 0.312), n=7)
        a.tube(b, 0.053, c.heat, n=8)
    q.tile((0.0, 0.0, 0.263), (2.058, 0.274, 0.281), c.shoe, 0.064, 0.021, 1)
    for side in (-1.0, 1.0):
        a = q.place((1.186 * side, -0.031, 0.0))
        hose(a, (0.0, 0.0, 0.219), (0.0, 0.0, 1.943), 0.066, c.pin, c.heat)
        for z in (0.696, 1.006, 1.453):
            a.block((0.0, 0.0, z), (0.223, 0.127, 0.091), c.shoe)
    # The one waiting chair faces a reinforced circular opening.
    service = p.place((1.885, g.frontage, 1.628), roll=90.0)
    ringwall(
        service,
        (0.0, 0.0, 0.0),
        [(0.582, -0.111), (0.68, -0.111), (0.724, 0.0), (0.694, 0.096), (0.599, 0.134), (0.569, 0.086)],
        [c.shoe, c.pin, c.lining, c.body, c.pin, c.lining],
        n=32,
    )
    hoop(service, (0.0, 0.0, 0.098), 0.636, 0.636, 0.031, c.lamp, n=28, lathe=7)
    for i in range(12):
        fit(service.place(yaw=i * 30), (0.673, 0.0, 0.081), 0.027, c.shoe, n=6, side=(0.0, 0.0, 1.0))
    for s in (-1.0, 1.0):
        service.brace((0.0, 0.64 * s, 0.0), (0.0, 1.225 * s, 0.0), 0.129, 0.128, c.shoe, bevel=0.009)
        service.brace((s * 0.473, 0.456, 0.0), (s * 0.737, 0.869, 0.018), 0.138, 0.131, c.body, bevel=0.017)
    # Frosted bottle lattice on the second window.
    for k in range(3):
        h = p.place((-1.872 + 0.35 * (k - 1), g.frontage - 0.035, 0.897))
        h.disc((0.0, 0.0, 0.022), 0.162, 0.068, c.shoe, n=12)
        pail(
            h.place((0.0, 0.0, 0.048)),
            0.481 - 0.119 * abs(k - 1),
            0.119,
            c,
            jacket=c.accent if k % 2 else c.body,
        )
    # Flexible intake lines sweep from an upright manifold into the
    # three collars on the dispenser. Both ends are positively located.
    reclaim = p.place((-2.647, -0.934, 2.658))
    reclaim.tile((0.0, 0.0, 0.336), (0.216, 0.224, 1.217), c.shoe, 0.057, 0.026, 2)
    for i in range(3):
        h = 3.226 - 0.232 * i
        stop = (-1.662 - 0.238 * i, 0.403 - 0.061 * i, 2.311)
        lead = path(
            (-2.674, -0.937, h),
            (-2.08, -1.461, h - 0.284),
            (-1.036, -1.283, h - 0.361),
            (-1.077, -0.46, h - 0.012),
            (stop[0], stop[1], 2.889),
            stop,
            n=22,
        )
        p.tube(lead, 0.051 if i == 0 else 0.039, c.pin if i == 1 else c.shoe, n=8)
        p.place(lead[0], pitch=90.0).disc((0.0, 0.0, 0.091), 0.088, 0.133, c.heat, 12)
        p.disc(stop, 0.106, 0.196, c.pin, 12, 0.016)
        p.disc((stop[0], stop[1], 2.399), 0.094, 0.056, c.shoe, 10, 0.0)
    # A pressure gauge returns along the wall over the filling bench.
    instr = p.place((1.928, 1.211, 1.465), roll=90.0)
    instr.pot(
        (0.0, 0.0, 0.0),
        [(-0.061, 0.327), (0.028, 0.374), (0.081, 0.331), (0.093, 0.229), (0.069, 0.212)],
        [c.shoe, c.pin, c.body, c.shoe],
        n=26,
    )
    hoop(instr, (0.0, 0.0, 0.089), 0.269, 0.269, 0.012, c.accent, n=22, lathe=6)
    for i in range(17):
        a = instr.place(yaw=(i - 8) * 14.2)
        a.block(
            (0.0, 0.179, 0.075), (0.014, 0.068 if i % 4 == 0 else 0.031, 0.018), c.lamp if i < 12 else c.pin
        )
    instr.place(yaw=-37.0).block((0.0, 0.063, 0.091), (0.019, 0.216, 0.023), c.heat)
    instr.disc((0.0, 0.0, 0.092), 0.055, 0.059, c.body, 12)
    for s in (-1.0, 1.0):
        q = p.place((1.928, 1.19, 1.471), mirror=s < 0)
        q.tube(
            path(
                (0.236, 0.0, 0.0),
                (0.542, 0.0, 0.0),
                (0.406, 0.0, 0.317),
                (0.473, 0.0, 0.431),
                (0.772, 0.0, 0.411),
                n=12,
            ),
            0.038,
            c.pin,
            n=8,
        )
        q.tube(
            path(
                (0.214, 0.0, -0.087), (0.529, 0.0, -0.096), (0.46, 0.0, -0.334), (0.724, 0.0, -0.352), n=12
            ),
            0.027,
            c.accent,
            n=7,
        )
        for z in (0.411, -0.352):
            q.front(0.69, 0.019, z).tile((0.0, 0.0, 0.0), (0.144, 0.141, 0.107), c.shoe, 0.061, 0.013, 2)


def build(p, g):
    c = METALS[g.family]
    {"tideglaze": ceramics, "saltstill": still}[g.family](p, g, c)
