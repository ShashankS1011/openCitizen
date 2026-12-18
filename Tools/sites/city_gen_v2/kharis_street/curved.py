"""Service furniture made to fit the tapered bays of the old adobe shell.

Pivots are 15 cm behind the wall centre, fit from a section of the scanned
taper. Each module follows the real plinth and leaves the three original
vertical ventilation slits open.
"""

from __future__ import annotations

import numpy as np

from ..kharis_windworks.clay import path
from .sections import SIDES, arc, rim, box, lip, boss, ferrule


def _crescent(p, profile, a, b, name, n):
    # The end grain follows the curve. Keep the thickness on the trimmed ends.
    loops = np.stack([arc(r, z, a, b, n) for r, z in profile], axis=1)
    p.loft(loops, name, bottom=True, top=True, smooth=False)


def _brow(q, coat):
    """Gather the trickle of condensation and run it into either side riser."""
    _crescent(
        q,
        [
            (1.199, 2.618),
            (1.219, 2.731),
            (1.303, 2.768),
            (1.522, 2.597),
            (1.557, 2.548),
            (1.549, 2.508),
            (1.483, 2.497),
        ],
        36.0,
        144.0,
        "bronze",
        28,
    )
    rim(q, 1.355, 0.126, 2.678, 0.065, coat, n=26, start=39.0, end=141.0)
    rim(q, 1.529, 0.116, 2.523, 0.033, "brass", n=28, start=37.0, end=143.0)
    # Raised glazed pieces above the dark-brown metal drip edge.
    for i, a in enumerate(np.linspace(42.0, 138.0, 11)):
        _crescent(
            q,
            [(1.271, 2.747), (1.293, 2.79), (1.558, 2.585), (1.533, 2.566)],
            a - 4.534,
            a + 4.534,
            "slip" if i in (2, 8) else coat,
            3,
        )
    for a in (-52.0, -18.0, 18.0, 52.0):
        k = q.place(yaw=a)
        k.brace((0.0, 1.192, 2.061), (0.0, 1.482, 2.536), 0.068, 0.059, "bronze", bevel=0.01)
        f = k.front(0.0, 1.285, 2.158)
        lip(f, (0.0, 0.0, 0.0), (0.136, 0.278, 0.134), coat, "brass", 0.022)
        for y in (-0.072, 0.069):
            f.disc((0.0, y, 0.066), 0.033, 0.028, "iron", n=8, b=0.002)
    rim(q, 1.469, 0.163, 1.599, 0.068, "bronze", n=28, start=33.0, end=147.0)
    rim(q, 1.472, 0.046, 1.6, 0.018, "brass", n=28, start=34.0, end=146.0)
    # Two hand-bent pipes, held into the wall by sliding straps.
    for side in SIDES:
        t = q.place(yaw=53.0 * side)
        t.tube(
            path((0.0, 1.467, 1.166), (0.0, 1.532, 1.927), (0.0, 1.34, 2.189), (0.0, 1.466, 2.542), n=12),
            0.039,
            "brass",
            n=8,
        )
        ferrule(t, (0.0, 1.466, 2.536), (0.0, 1.427, 2.355), 0.071, "iron")
        lip(t, (0.0, 1.417, 1.805), (0.119, 0.258, 0.103), "bronze", "brass", 0.017)
        lip(t, (0.0, 1.398, 2.151), (0.117, 0.233, 0.089), "iron", "bronze", 0.016)


def _foot(q, enamel):
    # Two rigid bands with spacing cast around the original stone corbel.
    # The front stays behind its 1.59 m edge in the old shell.
    rim(q, 1.631, 0.252, 0.52, 0.131, "iron", n=29, start=29.0, end=151.0)
    rim(q, 1.641, 0.072, 0.538, 0.036, "brass", n=29, start=31.0, end=149.0)
    rim(q, 1.561, 0.205, 1.471, 0.095, "bronze", n=28, start=31.0, end=149.0)
    rim(q, 1.57, 0.048, 1.492, 0.029, enamel, n=28, start=36.0, end=144.0)
    for a in (-56.0, -40.0, -24.0, -8.0, 8.0, 24.0, 40.0, 56.0):
        k = q.place(yaw=a)
        lip(k, (0.0, 1.445, 0.987), (0.374, 0.162, 0.879), "iron", "bronze", 0.033)
        lip(k, (0.0, 1.512, 0.996), (0.318, 0.086, 0.758), enamel, "bronze", 0.032)
        for z in (0.671, 1.344):
            f = k.front(-0.076, 1.553, z)
            f.disc((0.0, 0.0, 0.0), 0.027, 0.019, "brass", n=6, b=0.002)
        # The vertical hook at the heel locks each panel into the cradle.
        k.brace((-0.155, 1.531, 0.706), (-0.155, 1.588, 0.535), 0.046, 0.053, "bronze", bevel=0.005)


def _cell(q, angle, coat):
    """Oval water jacket and spring-return clips facing the street."""
    k = q.place(yaw=angle)
    v = k.place((0.019, 1.599, 0.562))
    v.pot(
        (0.0, 0.0, 0.0),
        [
            (0.0, 0.097, 0.074),
            (0.043, 0.135, 0.091),
            (0.118, 0.151, 0.098),
            (0.157, 0.159, 0.104),
            (0.679, 0.156, 0.104),
            (0.718, 0.148, 0.094),
            (0.782, 0.112, 0.081),
            (0.795, 0.082, 0.064),
        ],
        ["bronze", "brass", "iron", coat, "iron", "bronze", "brass"],
        n=16,
    )
    for z in (0.182, 0.624):
        v.pot(
            (0.0, 0.0, z),
            [(-0.023, 0.163, 0.108), (-0.016, 0.166, 0.113), (0.016, 0.166, 0.113), (0.024, 0.163, 0.108)],
            "bronze",
            n=16,
        )
        lip(k, (0.019, 1.702, 0.562 + z), (0.091, 0.046, 0.079), "iron", "brass", 0.009)
    for x in SIDES:
        k.brace(
            (x * 0.101 + 0.019, 1.595, 0.752),
            (x * 0.093 + 0.019, 1.59, 1.204),
            0.026,
            0.025,
            "brass",
            bevel=0.0,
        )
    ferrule(k, (0.019, 1.6, 1.33), (0.019, 1.527, 1.482), 0.062, "bronze")


def _heatsink(q, a):
    k = q.place(yaw=a).front(0.0, 1.555, 0.992)
    lip(k, (0.0, 0.0, 0.018), (0.315, 0.711, 0.055), "bronze", "iron", 0.027)
    lip(k, (0.0, 0.0, 0.049), (0.259, 0.656, 0.041), "iron", "bronze", 0.018)
    for i in range(8):
        z = -0.232 + i * 0.069
        h = k.place((0.0, z, 0.087), roll=27.0)
        box(h, (0.0, 0.0, 0.0), (0.239, 0.024, 0.106), "bronze")
        box(h, (0.0, 0.0, 0.052), (0.241, 0.019, 0.014), "brass")
    box(k, (0.066, 0.0, 0.123), (0.018, 0.563, 0.026), "iron")


def _lock(q, coat):
    # Paired struts carry the broad circular end of the storage cartridge.
    k = q.front(0.0, 1.525, 1.006)
    lip(k, (0.0, 0.0, 0.0), (0.729, 0.646, 0.164), "bronze", "iron", 0.067)
    k.pot(
        (0.0, 0.0, 0.036),
        [(0.0, 0.319), (0.039, 0.384), (0.066, 0.381), (0.118, 0.324), (0.138, 0.297)],
        ["iron", "brass", coat, "bronze"],
        n=30,
    )
    k.disc((0.0, 0.0, 0.159), 0.291, 0.037, "iron", n=26, b=0.003)
    rim(k, 0.31, 0.034, 0.173, 0.027, "brass", n=28)
    for z in (0.0, 180.0):
        f = k.place(yaw=z)
        # Broken bands expose the dark recess between the brass shoulders.
        rim(f, 0.281, 0.047, 0.182, 0.028, coat, n=11, start=16.0, end=147.0)
        for j in range(7):
            t = f.place(yaw=161.0 + 4.8 * j)
            box(t, (0.259, 0.0, 0.181), (0.036, 0.012, 0.018), "slip")
        for j in (39.0, 104.0, 164.0):
            t = f.place(yaw=j - 17.0)
            t.disc((0.342, 0.0, 0.117), 0.026, 0.024, "iron", n=6)
    boss(k, (0.0, 0.0, 0.175), 0.185, "bronze", 5, tip="brass", n=20)
    k.brace((-0.182, 0.0, 0.202), (0.163, 0.0, 0.202), 0.046, 0.051, "iron", bevel=0.009)
    lip(k, (0.0, 0.0, 0.234), (0.196, 0.063, 0.053), coat, "brass", 0.011)


def rain(p):
    """A pair of pressure cells feeding through a service hatch."""
    q = p.place((0.0, -0.151, 0.0))
    _brow(q, "lagoon")
    _foot(q, "clay")
    _lock(q, "lagoon")
    for a in (-56.0, -24.0, 24.0, 56.0):
        _heatsink(q, a)
    for a in (-40.0, 40.0):
        _cell(q, a, "slip")
    # A used, slightly uneven return line instead of identical clips across the whole run.
    for s in SIDES:
        k = q.place(mirror=s < 0.0)
        k.tube(
            path((0.969, 1.127, 1.368), (0.8, 1.467, 1.511), (0.508, 1.598, 1.522), (0.19, 1.608, 1.267), n=12),
            0.037,
            "brass",
            n=8,
        )
        lip(k, (0.526, 1.513, 1.413), (0.102, 0.099, 0.125), "iron", "bronze", 0.011)


def cistern(p):
    """A dark, fluted still, with four detachable ceramic water flasks."""
    q = p.place((0.0, -0.151, 0.0))
    _brow(q, "slate")
    _foot(q, "slate")
    for a in (-40.0, -8.0, 24.0, 56.0):
        _heatsink(q, a)
    for i, a in enumerate((-56.0, -24.0, 8.0, 40.0)):
        _cell(q, a, "clay" if i != 1 else "slip")
    # Split upper pressure manifold. Casting seams and releasing handle at one end.
    q.tube(arc(1.57, 1.415, 47.0, 146.0, 24), 0.036, "brass", n=9)
    q.tube(arc(1.626, 0.631, 35.0, 132.0, 24), 0.029, "bronze", n=9)
    for a in (-28.0, -6.0, 13.0, 33.0):
        lip(q.place(yaw=a), (0.0, 1.558, 1.422), (0.063, 0.159, 0.119), "bronze", "brass", 0.018)
    boss(q.place(yaw=-44.0).front(0.0, 1.536, 1.394), (0.0, 0.0, 0.0), 0.132, "slate")


def scuppers(p):
    """The raised gutter alone where supplies occupy the lower plinth."""
    q = p.place((0.0, -0.151, 0.0))
    _brow(q, "clay")
    # Return into the reservoir in the masonry without obstructing the
    # nearby shopkeeper's stacked crates, casks or hanging service cart.
    for a in (-53.0, 53.0):
        k = q.place(yaw=a)
        lip(k, (0.0, 1.36, 1.227), (0.149, 0.281, 0.239), "bronze", "brass", 0.021)
        ferrule(k, (0.0, 1.461, 1.282), (0.0, 1.482, 1.457), 0.075, "iron")
        f = k.front(0.0, 1.488, 1.207)
        boss(f, (0.0, 0.0, 0.0), 0.113, "clay", 4)
    for a in (-32.0, 0.0, 32.0):
        # Dust plates are fixed to the two flanking edges of each slit.
        f = q.place(yaw=a).place((0.0, 1.339, 2.08), roll=6.0)
        for s in SIDES:
            lip(f, (s * 0.138, 0.0, 0.0), (0.047, 0.129, 0.687), "bronze", "brass", 0.011)
            lip(f, (s * 0.137, 0.031, 0.289), (0.066, 0.146, 0.109), "clay", "bronze", 0.011)
        for j in range(5):
            lip(
                f.place((0.0, 0.054, 0.139 * j - 0.278), roll=-18.0),
                (0.0, 0.0, 0.0),
                (0.285, 0.096, 0.035),
                "bronze",
                "brass",
                0.007,
            )
