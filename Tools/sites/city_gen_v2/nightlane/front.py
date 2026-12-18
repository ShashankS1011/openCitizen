"""Shutter pockets, toe plates and the common steel entrance hardware."""

from __future__ import annotations

from .catalogue import LEGENDS, UNITS
from .metal import AMBER, COOL, MINT, PETAL, louvres
from . import hallmarks

WORDS = {
    "dye": ("WASH", 1.241, 0.286, -0.64, 2.939),
    "splice": ("SPLICE", 1.566, 0.254, 0.717, 3.073),
    "broth": ("BROTH", 1.863, 0.381, -1.278, 2.957),
    "optic": ("OPTICS", 1.913, 0.286, 1.141, 3.132),
    "garden": ("GRAFT", 1.826, 0.338, -0.515, 2.899),
    "overhaul": ("NIGHT LIFT", 2.896, 0.327, 1.702, 3.18),
    "dispatch": ("RELAY", 2.311, 0.447, 0.0, 3.001),
    "tap": ("FILL", 1.308, 0.354, -0.448, 2.992),
    "ice": ("ICE", 1.051, 0.421, -1.111, 3.192),
}
MOUNT = {
    "dye": (0.979, 3.156, 0.845),
    "splice": (-1.038, 2.906, 0.815),
    "broth": (1.96, 3.019, 0.983),
    "optic": (-1.765, 3.126, 1.258),
    "garden": (1.906, 2.992, 0.849),
    "overhaul": (-2.696, 3.134, 1.264),
    "dispatch": (-2.785, 3.123, 1.044),
    "tap": (1.097, 3.094, 0.863),
    "ice": (1.61, 3.087, 1.169),
}
LIGHT = dict(
    dye=PETAL,
    splice=COOL,
    broth=AMBER,
    optic=COOL,
    garden=MINT,
    overhaul=PETAL,
    dispatch=AMBER,
    ice=COOL,
    tap=PETAL,
    lung=MINT,
)


def lettering(m, key, variant, tube):
    _, wide, h, x, z = WORDS[key]
    title = LEGENDS[key][variant]
    # Each letter sits on a metal pair of rails. The draw bolts join
    # those rails to the underside of the weather return.
    if variant == 1:
        wide *= 0.936
        h *= 1.083
    elif variant == 2:
        wide *= 0.924
        h *= 0.97
        z += 0.049
    for s in (-1.0, 1.0):
        post = m.moved(x + s * wide * 0.33)
        if variant == 1:
            post.beam((0.131 * s, 0.055, 3.64), (0.0, -0.058, z - 0.061), 0.038, m.steel)
            post.box(0.132 * s, 0.031, 3.634, 0.107, 0.119, 0.154, m.bronze, cut=0.021)
        else:
            post.box(0.0, 0.016, (3.759 + z - h * 0.33) * 0.5, 0.049, 0.099, 3.759 - z + h * 0.33, m.graphite)
            post.box(0.0, -0.03, 3.48, 0.084, 0.064, 0.162, m.steel, cut=0.011)
        post.box(0.0, -0.056, z, 0.034, 0.081, h * 0.83, m.bronze)
    ink = (tube, m.white, m.honey if key not in ("broth", "dispatch") else m.arc)[variant]
    hallmarks.word(m.elevation(x, -0.075, z), title, wide, h, ink, "transit" if variant == 1 else "civic")
    if variant == 2:
        q = m.elevation(x, -0.054, z)
        for s in (-1.0, 1.0):
            q.box(s * 0.472 * wide, 0.0, -0.017, 0.049, h * 1.242, 0.076, m.bronze)
            q.box(s * 0.472 * wide, 0.0, 0.019, 0.022, h * 0.78, 0.037, tube)


def _fascia(m, key, w, skin, tube, mode):
    # A folded weather return from the ceiling and the roller below it.
    # Leave enough space to see suspended interior fittings through the gap.
    bar = m.moved(y=0.122)
    bar.box(0.0, 0.076, 3.724, w - 0.432, 0.32, 0.391, m.tire, True, cut=0.043)
    if key == "overhaul":
        bar.beam((-0.446 * w, 0.167, 3.513), (0.446 * w, 0.167, 3.513), 0.292, m.graphite, n=12)
        for x in (-0.394, -0.254, 0.021, 0.194, 0.374):
            bar.beam(((x - 0.009) * w, 0.167, 3.513), ((x + 0.009) * w, 0.167, 3.513), 0.329, skin, n=12)
    elif mode % 3 == 1:
        for i in range(4):
            g = m.moved((i - 1.5) * (w - 0.647) * 0.25, 0.0, 3.703).elevation()
            louvres(g, (w - 0.748) * 0.25, 0.296, skin, depth=0.046, count=4, vertical=bool(i % 2))
    elif mode % 3 == 2:
        bar.box(0.0, -0.09, 3.627, w - 0.346, 0.188, 0.221, skin, cut=0.029)
        for x in (-0.28, 0.28):
            m.box(x * w, -0.061, 3.625, 0.32 * w, 0.063, 0.081, m.graphite, cut=0.019)
            m.box(x * w, -0.083, 3.635, 0.31 * w, 0.044, 0.034, m.steel)
    else:
        for i in range(2):
            y, z = (-0.081, 3.71) if i else (-0.115, 3.588)
            bar.beam((0.156 - w * 0.5, y, z), (w * 0.5 - 0.156, y, z), 0.098, m.steel if i else skin, n=9)
        for k in (-1.0, 1.0):
            bar.box(k * (w * 0.5 - 0.518), -0.114, 3.645, 0.069, 0.094, 0.273, m.graphite, cut=0.009)
    # Only a few centimetres of the shutter hang under the circular drum.
    m.box(0.0, 0.068, 3.498, w - 0.547, 0.109, 0.071, m.steel)
    if key not in MOUNT:
        return
    # A luminous emblem on an armature outboard of the shutter pocket.
    cx, cz, dia = MOUNT[key]
    support = m.moved(cx, 0.0, cz)
    support.box(0.0, 0.002, (3.785 - cz) * 0.5, 0.093, 0.096, 3.913 - cz, m.graphite)
    support.drum(0.0, 0.0, 3.47 - cz, 0.081, 0.078, 0.068, m.steel, 12)
    support.elevation().drum(0.0, 0.0, 0.025, 0.119, 0.119, 0.089, m.bronze, 14)
    hallmarks.badge(support.elevation(y=-0.052), key, dia, tube)
    # The practical uses the actual mark's standoff and beam direction.
    # Emission falls out toward the pavement and the nearest pedestrians.
    support.fixture(
        "mark",
        (0.0, -0.199, -0.07),
        (0.0, -0.76, -0.65),
        (dia * 0.553, dia * 0.409),
        round(836 * dia),
        3.06,
        LIGHT[key],
    )


def enter(m, key, skin, hue, mode):
    w, d, x, width, deep = UNITS[key]
    _fascia(m, key, w, skin, hue, mode)
    if x is None:
        return
    q = m.moved(x, 0.129, 0.0)
    lip = width * 0.5
    # A broken edge of the floor, no hitbox or step at the brightly lit lip.
    q.box(0.0, -0.051, 0.04, width - 0.049, 0.134, 0.008, m.graphite, cut=0.025)
    q.box(0.0, -0.092, 0.044, width - 0.292, 0.014, 0.005, m.steel)
    for i in (-1.0, 1.0):
        u = i * (lip - 0.192)
        q.box(u, -0.038, 0.045, 0.251, 0.041, 0.006, hue, cut=0.012)
    if key == "overhaul":
        return
    for i in (-1.0, 1.0):
        b = q.moved(i * (lip + 0.128))
        b.box(0.0, 0.0, 1.871, 0.159, 0.277, 3.72, skin, cut=0.028, segments=2)
        b.solid(0.0, 0.0, 1.87, 0.187, 0.287, 3.71)
        b.box(0.0, -0.111, 1.526, 0.112, 0.081, 2.773, m.graphite, cut=0.016)
        b.box(0.0, -0.143, 1.362, 0.066, 0.044, 1.69, m.steel, cut=0.011)
        b.box(0.0, -0.16, 1.703, 0.049, 0.026, 0.337, m.tire, cut=0.01)
        b.box(0.0, -0.173, 1.784, 0.027, 0.017, 0.111, hue)
        for h in (0.251, 2.337):
            b.box(0.0, 0.0, h, 0.216, 0.303, 0.218, m.tire, cut=0.037)
            b.box(0.0, 0.0, h + 0.039, 0.223, 0.32, 0.039, m.steel, cut=0.028)
        # Chamfer at shoulder height, well above the swept route.
        b.beam((0.0, 0.0, 2.543), (-0.295 * i, 0.0, 2.721), 0.129, m.graphite, depth=0.155)
        b.beam((0.0, -0.078, 2.543), (-0.295 * i, -0.078, 2.721), 0.034, hue)
    q.box(0.0, 0.004, 2.736, width + 0.283, 0.273, 0.173, skin, True, cut=0.039)
    q.box(0.0, -0.017, 2.661, width - 0.402, 0.228, 0.067, m.graphite, cut=0.028)
    q.box(0.0, -0.033, 2.628, width - 0.476, 0.086, 0.031, m.white, cut=0.014)
    if key == "dispatch":
        # Light trail points at the illuminated rear exit. Recessed,
        # flush geometry leaves the entire central 2.20 m clear.
        for side in (-1.0, 1.0):
            for j in range(6):
                q.box(side * 1.027, 0.529 + 0.698 * j, 0.04, 0.052, 0.578, 0.006, hue)


def counter(q, width, depth, height, skin, *, ribbed=True, top=None):
    """Front at Y=0, floor top at Z=.04. Keeps a full physical proxy."""
    h = height - 0.04
    q.solid(0.0, depth * 0.5, 0.04 + h * 0.5, width - 0.041, depth - 0.036, h, cut=0.039)
    q.box(0.0, depth * 0.5, 0.15, width - 0.12, depth - 0.123, 0.22, q.tire, cut=0.051)
    q.box(
        0.0,
        depth * 0.5,
        0.5 * (height + 0.119),
        width - 0.051,
        depth - 0.057,
        height - 0.209,
        skin,
        cut=0.047,
    )
    q.box(0.0, depth * 0.5, height - 0.087, width - 0.019, depth - 0.027, 0.058, q.graphite, cut=0.041)
    q.box(
        0.0,
        depth * 0.5,
        height - 0.031,
        width,
        depth,
        0.062,
        top if top is not None else q.steel,
        cut=0.056,
        segments=2,
    )
    if ribbed:
        pitch = (width - 0.241) / max(3, round((width - 0.241) / 0.145))
        for i in range(round((width - 0.241) / pitch) + 1):
            x = -0.5 * (width - 0.241) + i * pitch
            q.box(x, 0.026, 0.5 * (height + 0.063), 0.037, 0.038, height - 0.394, q.graphite, cut=0.008)
    q.box(0.0, 0.021, 0.206, width - 0.146, 0.048, 0.041, q.steel, cut=0.009)


def cubby(q, w, h, skin, *, rows=3, cols=2, depth=0.267):
    """Thin open shelving. Front face points to -Y, back attached at y=0."""
    q.box(0.0, -0.012, 0.0, w, 0.041, h, q.graphite, cut=0.012)
    for i in range(cols + 1):
        x = (i / cols - 0.5) * (w - 0.036)
        q.box(x, -depth * 0.51, 0.0, 0.036, depth, h, skin)
    for i in range(rows + 1):
        z = (i / rows - 0.5) * (h - 0.044)
        q.box(0.0, -depth * 0.5, z, w, depth, 0.044, skin)
        q.box(0.0, -depth, z + 0.007, w - 0.041, 0.031, 0.053, q.steel, cut=0.006)


def bottle(q, r, h, mat, label=None, n=10):
    q.lathe(
        (
            (-0.004, 0.933 * r),
            (0.033 * h, r),
            (0.679 * h, r),
            (0.765 * h, 0.924 * r),
            (0.803 * h, 0.512 * r),
            (0.977 * h, 0.448 * r),
        ),
        mat,
        n,
    )
    q.drum(0.0, 0.0, 0.954 * h, 0.529 * r, 0.529 * r, 0.102 * h, q.graphite, n)
    if label is not None:
        q.drum(0.0, 0.0, 0.424 * h, r * 1.06, r * 1.06, 0.30 * h, label, n)


def hook(q, reach, slot):
    """Short beam supporting a small trade pendant or hanging basket."""
    q.box(0.0, 0.0, 0.0, 0.084, 0.062, 0.242, q.graphite, cut=0.018)
    q.beam((0.0, 0.014, 0.09), (0.0, -reach, 0.09), 0.048, slot, n=7)
    q.beam((0.0, 0.0, -0.081), (0.0, -reach * 0.601, 0.09), 0.024, q.steel, n=6)
