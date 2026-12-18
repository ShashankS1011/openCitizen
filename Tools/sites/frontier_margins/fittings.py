"""Fixtures for the vacuum plants and the rain collectors."""

from __future__ import annotations
import numpy as np
from Tools.sites.frontier_works.stock import (
    BOTH,
    band,
    bolt,
    boss,
    box,
    box_between,
    flange,
    frame,
    knee,
    lip,
    path,
    pipe,
    strip,
)
from .lighting import WARM, arch_lamps, central_pin, drain_rib, lock_lamps, pipe_rail, porter_lamp, rain_lamps
from .decks import lozenge
from .threshold import lintels, scrubber, utilities
from .lighting import inspection_lamps


def projector(p, optic, *, trim="orange", body="gun", beacon=True):
    """One measured aperture behind a visor. Local +Z is the emission axis."""
    w, h = optic.span
    q = p.place(optic.point, axes=optic.basis())
    lip(q, (0.0, 0.0, -0.128), (w + 0.183, h + 0.164, 0.178), body, "ridge", 0.036)
    lip(q, (0.0, 0.0, -0.071), (w + 0.066, h + 0.062, 0.086), "rubber", body, 0.016)
    # Face lies exactly 10 mm behind the centre in the lighting schedule.
    box(q, (0.0, 0.0, -0.024), (w, h, 0.028), "marker" if optic.colour == WARM else "luminaire")
    for s in BOTH:
        box(q, (0.0, s * (h * 0.5 + 0.049), -0.043), (w + 0.091, 0.024, 0.083), trim)
        box(q, (s * (w * 0.5 + 0.06), 0.0, -0.143), (0.043, h + 0.103, 0.19), trim)
        bolt(q, (s * (w * 0.5 + 0.061), 0.0, -0.046), 0.016, "inox")
    # Cooling pack, split for servicing. Backward-facing strips mark
    # the spill side so a technician can see a working unit from behind.
    for s in BOTH:
        box(q, (0.0, 0.079 * s, -0.221), (0.84 * w, 0.037, 0.056), "ridge")
    if beacon:
        w0 = min(0.827, 0.63 * w)
        lip(q, (0.0, 0.0, -0.223), (w0 + 0.051, 0.096, 0.056), body, "ridge", 0.012)
        box(q, (0.0, 0.0, -0.254), (w0, 0.055, 0.017), "marker")
        for s in BOTH:
            box(q, (s * w0 * 0.34, 0.0, -0.256), (0.022, 0.067, 0.024), body)
    return q


def crossbeam(p, c):
    """Grazing inspection lamps fixed to the existing lower rail, clear below."""
    for j, lamp in enumerate(arch_lamps()):
        projector(p, lamp, trim="orange" if j in (0, 4) else "inox")
        q = p.place(lamp.point, axes=lamp.basis())
        box(c.place(lamp.point, axes=lamp.basis()), (0.0, 0.0, -0.149), (1.61, 0.259, 0.211))
        # Each pair is tied to the physical +X tube of the expansion joint.
        for s in BOTH:
            y = lamp.point[1] + s * 0.431
            a = np.array([0.647, y, pipe_rail(y)[0] - 0.41])
            u = lamp.at(s * 0.443, 0.029, -0.155)
            pivot = lamp.at(s * 0.443, 0.119, -0.227)
            k = p.place(a, axes=frame((0.0, 1.0, pipe_rail(y)[1])))
            k.disc((0.0, 0.0, 0.0), 0.121, 0.157, "gun", n=10, b=0.011)
            p.brace(a, pivot, 0.083, 0.112, "ridge", bevel=0.011)
            p.brace((a[0], a[1], a[2] + 0.187), a, 0.093, 0.094, "gun", bevel=0.009)
            p.brace(pivot, u, 0.11, 0.091, "gun", bevel=0.009)
            band(p, pivot - [0.0, 0.049, 0.0], pivot + [0.0, 0.049, 0.0], 0.079, "orange", n=10, bevel=0.009)
            if s < 0:
                # Loose strain relief loop on the fixed side.
                p.tube(path(a, a + [0.25, 0.0, -0.31], u + [-0.28, 0.16, -0.07], u), 0.029, "rubber", n=7)
        # Adjacent rib on the service side. No hanging fixture spans
        # either route or door at head height.
        box(q, (0.0, -0.096, -0.214), (1.06, 0.031, 0.048), "inox")


def porter(p, c):
    """A cantilevered valve task lamp on each bottle stillage."""
    lamp = next(porter_lamp())
    projector(p, lamp)
    # Seat the stand on the actual high rail; leave the isolation valves clear.
    q = p.place((0.849, 0.304, 1.089))
    q.disc((0.0, 0.0, -0.012), 0.074, 0.158, "gun", n=12, b=0.011)
    q.disc((0.0, 0.0, 0.047), 0.081, 0.042, "orange", n=12, b=0.005)
    pipe(q, (0.0, 0.0, 0.068), (0.0, 0.0, 0.413), 0.047, "inox", bands=(0.21, 0.83))
    elbow = np.array([0.849, 0.304, 1.51])
    end = lamp.at(0.0, 0.051, -0.146)
    p.brace(elbow, end, 0.083, 0.109, "gun", bevel=0.016)
    box_between(c, elbow - [0.0, 0.0, 0.31], elbow, 0.129, 0.139)
    box_between(c, elbow, end, 0.115, 0.123)
    band(p, elbow - [0.0, 0.081, 0.0], elbow + [0.0, 0.081, 0.0], 0.094, "ridge", n=12)
    p.tube(path(elbow, elbow + [0.196, 0.131, 0.026], end + [-0.051, 0.08, -0.19], end), 0.017, "rubber", n=7)
    box(c.place(lamp.point, axes=lamp.basis()), (0.0, 0.0, -0.117), (0.674, 0.245, 0.203))


def port_light(p, c, lamp, side):
    """A foot-level cooling shoe projects up the outside of the pressure jamb."""
    projector(p, lamp, trim="blue")
    q = p.place((side * 2.339, 0.0, 0.0))
    lozenge(q, 0.0, 1.804, 1.016, 2.01, 0.267, "gun", 0.121, 0.011)
    lozenge(q, 0.0, 1.872, 0.866, 1.699, 0.214, "ridge", 0.163, 0.117)
    lip(q, (0.0, 1.877, 0.303), (0.639, 1.28, 0.32), "blue", "ridge", 0.055)
    box(c.place((2.339 * side, 0.0, 0.0)), (0.0, 1.816, 0.294), (0.702, 1.549, 0.485))
    # The pads hook around the existing pair of outer front flanges,
    # entirely outside the sliding panel recess and working doorway.
    for s in BOTH:
        link = lamp.at(s * 0.241, 0.007, -0.147)
        a = np.array([2.339 * side + s * 0.242, 1.587, 0.403])
        pivot = np.array([link[0], 2.436, 0.663])
        p.brace(a, pivot, 0.137, 0.176, "ridge", bevel=0.023)
        p.brace(pivot, link, 0.112, 0.167, "gun", bevel=0.013)
        band(p, pivot - [0.093, 0.0, 0.0], pivot + [0.093, 0.0, 0.0], 0.105, "orange", n=12)
        lip(q, (s * 0.369, 1.531, 0.137), (0.115, 0.52, 0.055), "inox", "gun", 0.012)
    p.tube(
        path(
            (2.339 * side, 1.02, 0.687),
            (2.339 * side, 1.565, 0.156),
            (2.339 * side, 2.435, 1.018),
            lamp.at(0.0, 0.027, -0.212),
        ),
        0.031,
        "rubber",
        n=10,
    )
    box(c.place(lamp.point, axes=lamp.basis()), (0.0, 0.0, -0.172), (0.72, 0.31, 0.284))
    box_between(c, (2.339 * side, 1.591, 0.208), (2.339 * side, 2.461, 0.689), 0.593, 0.434)


def visor(p, c):
    """Light the existing aperture from the heater rack and both landing shoes."""
    left, right, hood = lock_lamps()
    for side, lamp in zip(BOTH, (left, right)):
        port_light(p, c, lamp, side)
    lintels(p)
    utilities(p, inspection_lamps())
    scrubber(p)
    projector(p, hood)
    header(p, hood)
    for side in BOTH:
        seal(p, side)
    # Off-axis kick struts run to the actual shutter drum supports.
    # At no point does an added part sit in front of the aperture.
    for s in BOTH:
        a = np.array([1.494 * s, 0.693, 3.861])
        corner = np.array([1.695 * s, 1.718, 4.271])
        lug = hood.at(s * 1.597, -0.036, -0.124)
        p.brace(a, corner, 0.205, 0.217, "gun", bevel=0.039)
        p.brace(corner, lug, 0.172, 0.191, "pearl", bevel=0.034)
        k = p.place(corner, pitch=s * 90.0)
        k.disc((0.0, 0.0, 0.0), 0.162, 0.24, "ridge", n=14, b=0.013)
        boss(k, (0.0, 0.0, 0.108), 0.117, "orange", n=12, bolts=4)
        pipe(
            p,
            (1.138 * s, 0.737, 3.928),
            hood.at(s * 0.815, 0.0, -0.131),
            0.061,
            "inox",
            n=12,
            bands=(0.21, 0.84),
        )
        p.tube(path(a, a + [0.0, 0.55, -0.396], corner + [0.0, 0.426, -0.095], lug), 0.029, "rubber", n=8)
    box(c.place(hood.point, axes=hood.basis()), (0.0, 0.0, -0.143), (3.581, 0.282, 0.215))
    box(c, (0.0, 1.598, 4.155), (3.655, 1.858, 0.168))
    # Ventral comb over the boot grille, below a normal step and off
    # both original warning strips. No raised threshold or dark blind.
    y = 2.498
    lozenge(p, 0.0, y, 2.775, 2.211, 0.287, "gun", 0.068, 0.053)
    for s in BOTH:
        for j in range(3):
            q = p.place((s * 0.542, y + (j - 1) * 0.649, 0.069))
            lip(q, (0.0, 0.0, 0.001), (0.996, 0.614, 0.014), "ridge", "inox", 0.013)
            for r in range(6):
                box(q, (0.132 * (r - 2.5), 0.0, 0.007), (0.058, 0.384, 0.009), "gun")
        lozenge(p, s * 1.173, y, 0.159, 1.797, 0.056, "orange", 0.079, 0.063)
        box(p, (s * 1.173, y, 0.078), (0.092, 1.168, 0.009), "ridge")
        for u in (-0.345, 0.345):
            box(p, (s * 1.173, y + u, 0.084), (0.056, 0.206, 0.007), "marker")


def header(p, hood):
    """Segmented pressure visor. The original roller and two side feeds remain exposed."""

    # Angular stepped returns from the roller clamps to the new light bar.
    def roof(x, y):
        t = (y - 0.69) / 1.89
        return 4.125 + 0.208 * np.sin(t * 2.61) - 0.097 * t - 0.048 * (x / 1.97) ** 4

    for a, b, coat in (
        (-1.746, -1.219, "ridge"),
        (-1.207, -0.384, "pearl"),
        (-0.372, 0.397, "blue"),
        (0.408, 1.207, "pearl"),
        (1.219, 1.746, "ridge"),
    ):
        x, y = np.meshgrid(np.linspace(a, b, 4), np.linspace(0.686, 2.582, 12))
        q = np.stack((x, y, roof(x, y)), axis=2)
        strip(p, q, coat, 0.102, trim="gun")
    for s in BOTH:
        # Outside guard lips turn down and tie into the mounting ears.
        x = s * 1.822
        p.brace((x, 0.617, 3.773), (x, 1.711, 4.24), 0.17, 0.29, "blue", bevel=0.023)
        p.brace((x, 1.709, 4.233), (x, 2.58, 3.936), 0.159, 0.275, "ridge", bevel=0.026)
        p.brace((x, 1.214, 3.425), (x, 2.358, 3.906), 0.126, 0.164, "orange", bevel=0.017)
        q = p.place((s * 1.669, 2.572, 3.915), pitch=90.0)
        q.disc((0.0, 0.0, 0.0), 0.161, 0.453, "gun", n=12, b=0.018)
    # The shadow at the leading edge carries a visible continuous seam,
    # narrow service screws and asymmetric operating-status slits.
    lip(p, (0.0, 2.569, 4.002), (3.674, 0.187, 0.291), "blue", "ridge", 0.042)
    box(p, (0.0, 2.658, 4.022), (2.963, 0.056, 0.147), "gun")
    for j in range(-3, 4):
        box(p, (j * 0.415, 2.688, 4.027), (0.37, 0.037, 0.037), "marker" if j in (-3, -2, 2, 3) else "inox")
    for j in range(-4, 5):
        box(p, (j * 0.161, 2.132, 4.227), (0.058, 0.378, 0.083), "ridge")
    for s in BOTH:
        p.tube(
            path(
                (s * 1.28, 0.777, 3.958),
                (s * 1.492, 0.983, 4.464),
                (s * 1.449, 2.311, 4.447),
                (s * 1.395, 2.557, 4.112),
            ),
            0.046,
            "orange",
            n=9,
        )


def seal(p, side):
    """Twist bolts, exposed thermal return and light guides beside the open cassette."""
    x = 1.577 * side
    lip(p, (x, 0.041, 1.309), (0.269, 0.132, 2.206), "ridge", "gun", 0.026)
    lip(p, (x, 0.123, 1.278), (0.173, 0.088, 1.619), "blue", "gun", 0.017)
    for k in range(3):
        box(p, (x, 0.174, 0.798 + 0.468 * k), (0.058, 0.022, 0.421), "luminaire" if k else "marker")
    for v in (0.344, 2.243):
        lip(p, (x, 0.154, v), (0.227, 0.163, 0.266), "orange", "gun", 0.039)
        bolt(p.front(x, 0.229, v), (0.0, 0.0, 0.009), 0.048, "inox")
    knee(
        p, (side * 1.771, 0.019, 0.557), (side * 1.771, 0.38, 0.556), (side * 1.771, 0.38, 1.058), 0.034, "inox"
    )
    pipe(
        p,
        (side * 1.771, 0.38, 1.043),
        (side * 1.771, 0.38, 1.866),
        0.043,
        "gun",
        bands=(0.095, 0.845),
        trim="orange",
    )
    knee(
        p, (side * 1.771, 0.38, 1.865), (side * 1.771, 0.38, 2.145), (side * 1.771, 0.025, 2.145), 0.034, "inox"
    )
    # The arm holding this shoulder lamp ends on the existing pressure frame.
    for h in (0.76, 1.73):
        p.brace((side * 1.622, 0.079, h), (side * 1.771, 0.386, h), 0.072, 0.053, "ridge", bevel=0.012)
    for j in (-1, 1):
        y = 2.53 + j * 0.26
        # Lower guard wraps over the cable shoe, outside the lane.
        lip(p, (side * 2.339, y, 0.143), (0.754, 0.111, 0.133), "gun", "ridge", 0.017)


def rain(p, c, high):
    """Gimballed counterweights hung on the as-built water collectors.

    The upper reflector warms the sailcloth. A roll rim, twin status
    arcs and a drip shoe leave a very different silhouette from the
    inspection lights on the industrial yards.
    """
    *bells, rake = rain_lamps(high)
    for side, lamp in zip(BOTH, bells):
        q = projector(p, lamp, trim="brass", body="lagoon", beacon=False)
        k = c.place(lamp.point, axes=lamp.basis())
        k.disc((0.0, 0.0, -0.233), 0.765, 0.268, "gun", n=10, b=0.0)
        k.disc((0.0, 0.0, -0.479), 0.266, 0.38, "gun", n=8, b=0.0)
        for s in BOTH:
            # Spring link on the actual bridle tube, below the upper chord
            # for the lee collector, on the narrow rib of the trade canopy.
            t = 11 + s
            rib = drain_rib(side, t, high)
            axis = drain_rib(side, t + 1, high) - drain_rib(side, t - 1, high)
            drop = 0.13 + 0.391 * np.sin(np.pi * t / 16.0) if high else 0.081
            pin = rib - (0.0, 0.0, drop)
            k = p.place(pin, axes=frame(axis))
            k.disc((0.0, 0.0, 0.0), 0.148, 0.213, "brass", b=0.015, n=12)
            k.disc((0.0, 0.0, 0.0), 0.153, 0.084, "ridge", b=0.011, n=12)
            for j in BOTH:
                near = pin + [0.044 * j, 0.0, -0.077]
                shoe = lamp.at(0.749 * j, 0.115 * s, -0.156)
                control = (shoe + near) * 0.5 + [0.407 * j, 0.134 * s, 0.0]
                p.tube(path(near, control, shoe, n=8), 0.039, "lagoon", n=7)
                band(p, shoe - (0.0, 0.054, 0.0), shoe + (0.0, 0.054, 0.0), 0.103, "brass", n=10)
        # Pair of dropped eyelids separated by a fine amber band.
        for j in BOTH:
            a, b = (6.0, 174.0) if j < 0 else (186.0, 354.0)
            flange(q, (0.0, 0.0, -0.239), 0.793, 0.103, 0.146, "brass", a=a, b=b, n=19)
            flange(q, (0.0, 0.0, -0.227), 0.811, 0.042, 0.048, "marker", a=a + 9, b=b - 9, n=18)
            flange(q, (0.0, 0.0, -0.334), 0.737, 0.107, 0.082, "lagoon", a=a + 3, b=b - 3, n=18)
            for s in BOTH:
                q.tube(
                    path(
                        (0.536 * s, 0.432 * j, -0.288),
                        (0.397 * s, 0.401 * j, -0.502),
                        (0.189 * s, 0.115 * j, -0.614),
                        n=7,
                    ),
                    0.049,
                    "brass",
                    n=8,
                )
        q.pot(
            (0.0, 0.0, -0.52),
            [(-0.161, 0.176), (-0.124, 0.294), (-0.067, 0.306), (0.126, 0.248), (0.295, 0.124)],
            "lagoon",
            n=16,
        )
        q.disc((0.0, 0.0, -0.582), 0.313, 0.041, "ivory", n=16, b=0.007)
        flange(q, (0.0, 0.0, -0.671), 0.249, 0.095, 0.048, "brass", n=15)
        q.disc((0.0, 0.0, -0.678), 0.163, 0.051, "luminaire", n=15, b=0.012)

    # Suspended head below the channel where the glazed ribs narrow.
    # Two formed returns divide the dry wiring from the drain chamber.
    q = projector(p, rake, trim="brass", body="ivory", beacon=False)
    k0 = c.place(rake.point, axes=rake.basis())
    box(k0, (0.0, 0.0, -0.21), (3.594, 0.362, 0.354))
    box(k0, (0.0, 0.0, -0.419), (1.876, 0.772, 0.221))
    box(k0, (0.0, 0.0, -0.583), (0.419, 0.391, 0.298))
    for k in BOTH:
        a, axis = central_pin(k, high)
        b = rake.at(1.781 * k, 0.0, -0.117)
        t = p.place(a, axes=frame(axis))
        t.disc((0.0, 0.0, 0.0), 0.143, 0.197, "brass", b=0.018, n=12)
        t.disc((0.0, 0.0, 0.0), 0.162, 0.077, "lagoon", b=0.011, n=12)
        for s in BOTH:
            top = a + [0.0, 0.066 * s, 0.0]
            foot = b + [0.0, 0.215 * s, 0.0]
            p.brace(top, foot, 0.076, 0.105, "lagoon", bevel=0.01)
        band(p, b - [0.0, 0.29, 0.0], b + [0.0, 0.29, 0.0], 0.11, "brass", n=12)
        x, y = np.meshgrid(np.linspace(-1.0, 1.0, 27), np.linspace(0.0, 1.0, 6))
        web = np.stack(
            (
                1.746 * x,
                k * (0.144 + 0.321 * y) * (0.554 + 0.446 * np.cos(x * 1.571)),
                -0.169 - 0.126 * y - 0.233 * (1.0 - x * x) * np.sin(y * 1.571),
            ),
            axis=2,
        )
        strip(q, web, "lagoon", 0.027, trim="brass")
        q.tube(web[-1], 0.037, "brass", n=8)
        q.tube(web[-1][3:-3] - [0.0, 0.0, 0.036], 0.021, "luminaire", n=6)
        for u in (-1.54, -0.74, 0.74, 1.54):
            v = web[-1, int(round(13.0 + 13 * u / 1.746))]
            q.brace((u, 0.118 * k, -0.149), v, 0.068, 0.092, "ivory", bevel=0.012)
        q.tube(
            path(
                (1.616 * k, 0.063, -0.158),
                (1.369 * k, 0.159, -0.368),
                (0.359 * k, 0.03, -0.499),
                (0.262 * k, 0.018, -0.538),
            ),
            0.038,
            "brass",
            n=7,
        )
    q.pot((0.0, 0.0, -0.524), [(-0.213, 0.109), (-0.077, 0.281), (0.147, 0.264), (0.297, 0.091)], "ivory", n=16)
    q.disc((0.0, 0.0, -0.614), 0.282, 0.103, "brass", n=16, b=0.019)
    q.disc((0.0, 0.0, -0.701), 0.153, 0.125, "marker", n=14, b=0.011)
