"""Caravan exchange rig, sewn from mismatched remainders of filter cloth."""

from __future__ import annotations

from math import pi
import numpy as np

from ..kharis_street.sections import SIDES, boss, rim, cable
from ..kharis_windworks.canopy import cloth
from ..kharis_windworks.clay import point, path, unit
from .forms import ashlar, connector, roundel, simple, spring


WIDTH = 9.64
EAVE = 7.46


def spindle(p, c, lift, side):
    """End post and inclined fork. The winding drum is just above eye level."""
    ashlar(
        p,
        [
            (-1.416, 1.571, 1.741, 0.419),
            (0.212, 1.429, 1.615, 0.388),
            (0.307, 1.312, 1.557, 0.381),
            (1.216, 1.048, 1.358, 0.375),
            (1.436, 0.989, 1.23, 0.352),
            (1.517, 1.0, 1.17, 0.317),
            (1.65, 0.932, 1.081, 0.302),
            (1.782, 0.872, 1.029, 0.29),
        ],
        ["adobe", "sand", "sand", "adobe", "bronze", "bronze", "sand"],
        hard=True,
        hand=0.024,
    )
    ashlar(c, [(-1.386, 1.507, 1.71, 0.434), (1.721, 0.924, 1.196, 0.312)], "iron", hard=True)
    for s in SIDES:
        # Rectangular lap joints near the foot open into a shallow elbow.
        x = 0.688 * s
        bend = path(
            (x, 0.0, 1.516),
            (x, s * 0.151, 2.521),
            (x, 0.0, 3.231),
            (0.401 * s, 0.0, 4.03),
            (0.407 * s, 0.0, lift + 0.473),
        )
        spring(p, bend, 0.427, 0.696, "bronze", bevel=0.056)
        spring(c, bend[::2], 0.428, 0.648, "iron", bevel=0.0)
        p.tube(bend + (0.0, 0.321, 0.0), 0.09, "brass", n=7)
        p.tube(bend + (0.0, -0.311, 0.0), 0.108, "iron", n=7)
        for i in range(3, 12, 2):
            z = 1.816 + (lift - 1.91) * i / 12.0
            k = np.argmin(np.abs(z - bend[:, 2]))
            p.tile((bend[k, 0], bend[k, 1], z), (0.537, 0.825, 0.199), "iron", 0.043, 0.016, 1, rim="brass")
        p.rod((x, 0.0, 1.714), (x, 0.0, 3.49), 0.17, "iron", n=8)
    # Drum axle and flanges, followed by the load-bearing diagonal strands.
    axis = p.place((0.0, 0.0, 2.781), pitch=90.0)
    axis.disc((0.0, 0.0, 0.0), 0.324, 1.978, "iron", n=12, b=0.047)
    for s in SIDES:
        axis.disc((0.0, 0.0, s * 0.44), 0.671, 0.123, "brass", n=16, b=0.044)
        rim(axis, 0.725, 0.108, s * 0.44, 0.113, "bronze", n=18)
        axis.disc((0.0, 0.0, s * 0.945), 0.409, 0.15, "bronze", n=14, b=0.042)
        boss(
            axis.place((0.0, 0.0, s * 1.019), pitch=0.0 if s > 0 else 180.0), (0.0, 0.0, 0.0), 0.312, "brass", 6
        )
    for i in range(8):
        roundel(axis, 0.375, 0.095 * (i - 3.5), 0.056, "canvas", 14, 6)
    c.rod((-1.0, 0.0, 2.767), (1.0, 0.0, 2.767), 0.622, "iron", n=9)
    # Main cable is fed through the upper sheave.
    p.rod((-0.223, -0.329, 2.786), (0.0, -0.19, lift + 0.118), 0.067, "canvas", n=7)
    for s in SIDES:
        for t in (0.29, 0.51, 0.73):
            a = (s * 0.531, -0.327, 3.0 + t * (lift - 3.0))
            b = (-s * 0.531, -0.327, 3.0 + (t + 0.214) * (lift - 3.0))
            p.brace(a, b, 0.134, 0.146, "brass", bevel=0.021)
    # Grooved end wheel with the axial holes open through both faces.
    hub = p.front(0.0, 0.0, lift)
    rim(hub, 1.082, 0.157, 0.0, 0.638, "iron", n=24)
    for s in SIDES:
        rim(hub, 1.137, 0.115, s * 0.275, 0.171, "bronze", n=28)
        boss(hub.place((0.0, 0.0, s * 0.343), pitch=0.0 if s > 0 else 180.0), (0.0, 0.0, 0.0), 0.46, "sand", 6)
    for i in range(8):
        hub.place(yaw=45.0 * i).brace((0.157, 0.0, 0.0), (0.943, 0.0, 0.0), 0.127, 0.261, "brass", bevel=0.019)
    hub.disc((0.0, 0.0, 0.0), 0.364, 0.924, "iron", n=12, b=0.065)
    c.rod((0.0, -0.28, lift), (0.0, 0.28, lift), 0.968, "iron", n=12)
    # Worn low stone splays accept the ends of two bracing stays.
    for s in SIDES:
        a = (0.37 * s, 0.0, lift * 0.69)
        b = (0.774 * s, 0.0, 1.133)
        end = (1.391 * s, 0.0, 0.17)
        p.brace(b, end, 0.411, 0.462, "bronze", bevel=0.039)
        cable(p, (1.186 * s, 0.21, 0.427), a, 0.074, "iron", taps=(0.07, 0.1, 0.93))


def stump(p, c, end):
    x, y, z = end
    base = (x * 0.966, y * 0.934)
    q = p.place((*base, 0.0))
    q.pot(
        (0.0, 0.0, 0.0),
        [(-1.377, 0.94), (0.179, 0.908), (0.284, 0.871), (0.992, 0.559), (1.131, 0.508), (1.226, 0.469)],
        ["adobe", "sand", "sand", "bronze", "brass"],
        n=16,
    )
    connector(p, (*base, 0.841), end, 0.181, "bronze", "brass")
    c.pot((*base, 0.0), [(-1.42, 0.933), (0.289, 0.811), (1.212, 0.48)], "iron", 10)
    c.rod((*base, 0.844), end, 0.22, "iron", n=7)
    p.disc(end, 0.293, 0.562, "bronze", n=11, b=0.048)
    p.pot(
        end,
        [(0.193, 0.147), (0.63, 0.112), (0.767, 0.225), (0.852, 0.236), (0.928, 0.11)],
        ["brass", "adobe", "brass", "bronze"],
        n=10,
    )
    # External diagonal to a half-buried shoe. The foot and the guy
    # stay inside one collision envelope on the blind side of the post.
    shoe = (base[0] + np.sign(x) * 1.324, base[1] + np.sign(y) * 0.551)
    p.disc((*shoe, -0.437), 0.342, 1.576, "adobe", n=10, b=0.076)
    connector(p, (*shoe, 0.236), end, 0.081, "iron", "brass", n=7)
    c.rod((*shoe, -1.11), (*shoe, 0.368), 0.31, "iron", 7)
    c.rod((*shoe, 0.221), end, 0.082, "iron", 6)


def roof(u, v, s):
    """u runs between winches. v runs from the ridge to each outside cable."""
    m = 4.0 * u * (1.0 - u)
    arch = 4.0 * v * (1.0 - v)
    x = 2.0 * WIDTH * (u - 0.5) + v * 0.157 * m * s
    y = EAVE * v * s - 0.651 * m * v * s + 0.266 * m * np.sin(3.46 * v + 0.637)
    ridge = 14.376 - 5.949 * u - 2.081 * m
    rim = 6.339 - 0.533 * u - 0.431 * (s > 0.0) - 1.394 * m
    h = (1.0 - v) * ridge + v * rim - 0.601 * arch + arch * 0.397 * np.sin(5.147 * u)
    return point(x, y, h)


def skin(u, v, s, j):
    seams = (0.0, 0.175, 0.22, 0.28, 0.463, 0.596, 0.754, 0.909, 1.0)
    a = seams[j] + (seams[j + 1] - seams[j]) * u
    seam = 4.0 * u * (1.0 - u)
    belly = 4.0 * v * (1.0 - v)
    ripple = 0.066 * np.sin(4.0 * pi * u + 2.436 * v + 0.27 * j) + 0.036 * np.cos(6.0 * pi * u + 0.5 * v)
    shift = seam * v**3 * (0.187 + 0.091 * np.cos(2.17 * j))
    return roof(a, v, s) + point(
        0.031 * seam * belly, -s * shift, seam * (0.67 * belly * ripple - 0.145 * belly - 0.094 * v)
    )


def membrane(p, c, s):
    tones = (
        ("canvas", "canvas", "linen", "linen", "canvas", "canvas", "canvas", "madder")
        if s > 0.0
        else ("madder", "madder", "canvas", "canvas", "canvas", "canvas", "linen", "canvas")
    )
    u, v = np.meshgrid(np.linspace(0.0, 1.0, 10), np.linspace(0.0, 1.0, 11))
    for j, coat in enumerate(tones):
        fabric = skin(u, v, s, j)
        cloth(p, fabric, coat, 0.034)
        # Hand-stitched cord on both hems. One or two repairs follow
        # the exact ripples of the cloth under the patch.
        if j in ((2, 5) if s < 0 else (0, 1, 6)):
            first = 2 + ((j * 2 + int(s)) % 5)
            part = fabric[first : first + 4, 2:8]
            axis = unit(np.cross(np.gradient(part, axis=1), np.gradient(part, axis=0)))
            repair = part + axis * s * 0.033
            cloth(p, repair, "linen" if coat != "linen" else "canvas", 0.024)
            for q in (repair[0], repair[-1]):
                p.tube(q, 0.019, "bronze", n=6)
        colour = "canvas" if coat != "canvas" else "linen"
        p.tube(fabric[-1], 0.071, colour, n=7)
        p.tube(fabric[-2], 0.035, colour, n=6)
        p.tube(fabric[:, 0], 0.073, "bronze", n=8)
        if j == 7:
            p.tube(fabric[:, -1], 0.073, "bronze", n=8)
        # Narrow strips of undyed cotton stitched over the loaded seam.
        strap = fabric[:, :2]
        axis = unit(np.cross(np.gradient(strap, axis=1), np.gradient(strap, axis=0)))
        cloth(p, strap + axis * s * 0.027, colour, 0.018)
        # The side ropes continue up at the hem. Copper cleats hold
        # each seam to the curved runner below.
        # The left and right pitch share the same ridge cleats.
        for i in (0, -1) if s > 0 else (-1,):
            q = fabric[i, 0]
            p.disc(q, 0.14, 0.246, "brass", n=8, b=0.012)
        # The outer end of alternate seams carries a short bound tail.
        if j in (1, 4, 5, 7):
            q = fabric[-1, 0]
            p.tube(path(q, q + (0.0, s * 0.12, -0.39), q + (-0.26, s * 0.21, -0.657)), 0.046, "canvas", n=6)
            p.disc(q + (-0.26, s * 0.21, -0.657), 0.091, 0.177, "bronze", n=8, b=0.018)
    us = np.linspace(0.0, 1.0, 33)
    p.tube(roof(us, 1.0, s), 0.083, "bronze", n=8)
    p.tube(roof(us, 0.623, s) - (0.0, 0.0, 0.476), 0.072, "bronze", n=7)
    for scan in (0.0, 0.175, 0.22, 0.28, 0.463, 0.596, 0.754, 0.909, 1.0):
        hook = roof(scan, 0.623, s)
        p.rod(hook - (0.0, 0.0, 0.49), hook, 0.042, "bronze", n=6)
        p.disc(hook - (0.0, 0.0, 0.427), 0.093, 0.107, "brass", n=7, b=0.014)
    a, b = np.meshgrid(np.linspace(0.0, 1.0, 13), np.linspace(0.0, 1.0, 6))
    cloth(c, roof(a, b, s) - (0.0, 0.0, 0.041), "iron", 0.121)


def traveller(p, c):
    # Two bowed tracks under the ridge support a triple-sheave carrier.
    # All slings terminate above the entrance height.
    def profile(u):
        return 6.91 - 1.073 * u - 0.384 * 4.0 * u * (1.0 - u)

    us = np.linspace(0.0, 1.0, 31)
    r = point(2.0 * WIDTH * (us - 0.5), 0.0, profile(us))
    for s in SIDES:
        p.tube(r + (0.0, s * 0.379, 0.0), 0.143, "bronze", n=10)
    for s in SIDES:
        at = (s * WIDTH, 0.0, profile((s + 1.0) * 0.5))
        p.tile(at, (1.55, 0.912, 0.222), "bronze", 0.076, 0.039, 1)
        for v in SIDES:
            p.rod(np.add(at, (v * 0.48, 0.0, -0.857)), np.add(at, (0.0, 0.0, 0.0)), 0.131, "brass", n=7)
    for u in np.linspace(0.0, 1.0, 8):
        x = 2.0 * WIDTH * (u - 0.5)
        z = profile(u)
        p.rod((x, -0.445, z), (x, 0.445, z), 0.082, "bronze", n=8)
        for s in SIDES:
            cable(p, (x, s * 0.364, z), roof(u, 0.041, s), 0.048, "iron", taps=(0.12, 0.936), n=6)
        if u < 0.999:
            c.rod((x, 0.0, z), r[min(30, int(np.ceil(u * 30 + 4.28)))], 0.362, "iron", 6)
    t = 0.307
    foot = (2.0 * WIDTH * (t - 0.5), 0.0, profile(t))
    q = p.place(foot, pitch=5.0)
    r = c.place(foot, pitch=5.0)
    q.tile((0.0, 0.0, -0.551), (2.472, 1.079, 0.694), "bronze", 0.13, 0.047, 2, rim="brass")
    q.tile((0.0, 0.0, -0.716), (2.524, 1.142, 0.237), "madder", 0.094, 0.052, 2, rim="brass")
    simple(r, (0.0, 0.0, -0.268), (2.458, 1.182, 1.12))
    for s in SIDES:
        for x in (-0.843, 0.843):
            q.disc((x, s * 0.422, -0.113), 0.261, 0.377, "iron", n=9, b=0.047)
            boss(q.place((x, s * 0.471, -0.014), roll=-90.0 * s), (0.0, 0.0, 0.0), 0.292, "sand", 6)
        face = q.place((0.0, s * 0.32, -1.177), roll=-90.0 * s)
        rim(face, 0.484, 0.064, 0.0, 0.176, "iron", n=22)
        face.disc((0.0, 0.0, 0.0), 0.448, 0.173, "bronze", n=16, b=0.03)
        boss(face, (0.0, 0.0, 0.099), 0.298, "sand", 6)
        connector(q, (s * 0.78, 0.0, -0.837), (s * 0.371, 0.0, -1.818), 0.113, "brass", "bronze", 8)
    q.rod((-0.862, 0.0, -1.782), (0.862, 0.0, -1.782), 0.146, "bronze", 8)
    for x in (-0.611, 0.611):
        qr = q.front(x, 0.0, -1.928)
        rim(qr, 0.228, 0.062, 0.0, 0.136, "brass", n=18)
    simple(r, (0.0, 0.0, -1.419), (1.578, 0.65, 1.251))
    # Bare mineral-weight blocks keep the frame under tension. Runners
    # keyed to each end of the western post prevent side swing.
    for s in SIDES:
        finger = (-WIDTH, s * 1.572)
        for z in (10.216, 11.22):
            q = p.place((*finger, z))
            q.tile((0.0, 0.0, 0.0), (1.148, 0.918, 0.908), "sand", 0.198, 0.065, 3, rim="bronze")
            q.tile((0.0, 0.0, -0.153), (1.21, 0.949, 0.184), "madder", 0.11, 0.03, 2, rim="bronze")
        simple(c, (*finger, 10.69), (1.139, 0.88, 1.911))
        cable(p, (-WIDTH, s * 0.16, 11.838), (*finger, 10.195), 0.079, "iron", n=8, taps=(0.089,))
        high = roof(0.0, 0.2, s)
        p.rod((*finger, 11.136), high, 0.132, "brass", 8)


def exchange(m):
    p, c = m.pair()
    for hand in SIDES:
        membrane(p, c, hand)
        lift = roof(0.5 * (hand + 1.0), 0.0, 1.0)[2] - 0.096
        at = (hand * WIDTH, 0.0, 0.0)
        spindle(p.place(at), c.place(at), lift, hand)
        for s in SIDES:
            end = roof(0.5 * (hand + 1.0), 1.0, s)
            stump(p, c, end)
            cable(p, end, np.array(at) + (0.0, 0.0, lift), 0.076, "bronze", taps=(0.141, 0.24, 0.81, 0.872))
            cable(
                p,
                (at[0], 0.0, lift - 0.318),
                (end[0] - 0.17 * hand, end[1] * 0.966, 3.376),
                0.059,
                "iron",
                taps=(0.08, 0.93),
            )
    traveller(p, c)
    us = np.linspace(0.0, 1.0, 39)
    p.tube(roof(us, 0.0, 1.0), 0.137, "bronze", n=10)
