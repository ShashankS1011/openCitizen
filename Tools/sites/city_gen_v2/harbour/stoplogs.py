"""Replaceable rub rails, pile collars, drains and access rings on the wet dock.

The lower timbers stay attached to the caisson as the water rises and
falls. Eye-level guards and the two sets of cleats give the berth a scale.
"""

from __future__ import annotations

from .metal import GRATE, PILE


def dolphin(p):
    # Load through two broad straps to a deep core. End collars keep
    # the fore and aft fender shoes above the crests.
    p.drum(0.0, 0.0, -6.94, 0.734, 0.734, 12.278, p.tire, n=12, solid=True)
    p.drum(0.0, 0.0, -2.05, 0.961, 0.961, 5.271, p.graphite, n=12, solid=True)
    p.drum(0.0, 0.0, 0.449, 1.031, 1.031, 0.406, p.slate, n=12)
    p.drum(0.0, 0.0, 0.767, 0.659, 0.659, 0.358, p.bronze, n=12)
    p.box(0.0, 0.0, 0.862, 1.783, 0.57, 0.257, p.steel, cut=0.179)
    for z in (-0.526, -2.16, -3.794, -5.428, -7.062):
        p.drum(0.0, 0.0, z, 1.112, 1.112, 1.508, p.tire, n=12)
        p.drum(0.0, 0.0, z + 0.663, 1.137, 1.137, 0.153, p.slate, n=12)


def nose(p):
    p.box(0.0, 0.383, -1.221, 3.669, 2.021, 1.402, p.graphite, True, cut=0.432)
    p.box(0.0, -0.281, -1.238, 3.237, 0.941, 0.902, p.slate, cut=0.381)
    p.box(0.0, -0.596, -1.315, 2.943, 0.624, 0.497, p.tire, cut=0.235)
    p.box(0.0, -0.879, -1.452, 2.426, 0.118, 0.086, p.lit)
    for k in range(-3, 4):
        p.box(k * 0.382, -0.877, -1.181, 0.226, 0.141, 0.24, p.steel, cut=0.048)
    p.box(0.0, 0.216, 0.215, 3.307, 0.804, 0.312, GRATE, cut=0.147)
    for sign in (-1.0, 1.0):
        p.box(1.643 * sign, 0.428, 0.352, 0.144, 0.396, 0.241, p.steel, cut=0.047)
        p.box(1.396 * sign, 0.642, -4.098, 0.447, 1.576, 4.631, PILE, cut=0.166)
        p.box(0.872 * sign, 0.618, -4.321, 0.488, 1.527, 4.762, PILE, cut=0.152)
    for z in (-2.766, -5.637):
        p.box(0.0, 0.024, z, 4.503, 0.941, 0.275, p.graphite, cut=0.093)
        p.box(0.0, -0.405, z - 0.029, 3.957, 0.154, 0.119, p.bronze, cut=0.056)
    # The shore light is sheltered by the crown of the corner chock.
    p.box(0.0, 0.506, 0.625, 1.667, 0.461, 0.734, p.graphite, cut=0.107)
    p.box(0.0, 0.393, 0.877, 1.516, 0.487, 0.134, p.lit, cut=0.063)
    p.box(0.0, 0.54, 1.073, 1.718, 0.567, 0.242, p.steel, cut=0.127)


def breast(m):
    # A cluster of vertical fenders at each end of the clear water slot.
    for i, y in enumerate((-7.48, -24.671)):
        p = m.moved(8.45, y, yaw=-90.0)
        p.box(0.0, 0.18, -2.483, 4.272, 1.072, 4.637, m.slate, True, cut=0.394)
        for j in range(6):
            p.box(-1.497 + 0.611 * j, -0.363, -3.438, 0.552, 0.479, 6.605, PILE, cut=0.147)
        for z in (-0.867, -3.916, -5.712):
            p.box(0.0, -0.324, z, 3.966, 0.786, 0.312, m.tire, cut=0.131)
            p.box(0.0, -0.729, z + 0.03, 3.619, 0.097, 0.064, m.bronze)
        p.box(0.0, -0.232, -0.171, 4.192, 0.768, 0.449, m.graphite, cut=0.167)
    dolphin(m.moved(14.121, -26.936))
    dolphin(m.moved(14.489, -10.741))
    nose(m.moved(11.219, -28.383))
    # A run of drainage louvres below the inner maintenance grille.
    p = m.moved(9.23, -15.637, yaw=-90.0)
    p.box(0.0, 0.013, -0.52, 6.604, 0.79, 1.467, m.graphite, True, cut=0.239)
    for j in range(11):
        p.box(-2.714 + j * 0.541, -0.353, -0.593, 0.471, 0.288, 0.692, GRATE, cut=0.065)
    p.box(0.0, -0.481, -0.087, 5.922, 0.232, 0.183, m.bronze, cut=0.058)
    p.box(0.0, -0.536, 0.003, 5.488, 0.191, 0.099, m.lit, cut=0.027)


def ledge(m):
    # A maintenance shelf and independently anchored handrail above
    # the valves at the outside of the caisson.
    p = m.moved(14.516, -16.116, yaw=90.0)
    p.box(0.0, 0.495, 0.163, 10.581, 1.647, 0.536, m.slate, True, cut=0.267)
    p.box(0.0, 0.48, 0.467, 10.439, 1.534, 0.13, GRATE, cut=0.192)
    p.box(0.0, 0.371, 0.534, 7.236, 1.04, 0.04, m.graphite, cut=0.217)
    for k in (-4.532, -2.394, 0.0, 2.397, 4.531):
        p.box(k, -0.137, 0.916, 0.113, 0.137, 1.262, m.steel)
        p.box(k, -0.137, 0.573, 0.251, 0.261, 0.241, m.graphite, cut=0.062)
        p.box(k, -0.137, 1.442, 0.157, 0.167, 0.119, m.bronze, cut=0.047)
        p.beam((k, 0.082, 0.201), (k, 1.754, -1.421), 0.217, m.slate, depth=0.271)
    for height in (1.018, 1.52):
        p.box(0.0, -0.121, height, 9.284, 0.092, 0.088, m.bronze, cut=0.027)
    for x in (-4.123, 4.123):
        p.box(x, 0.558, 0.66, 1.229, 0.875, 0.321, m.graphite, cut=0.125)
        for d in (-0.266, 0.266):
            p.drum(x + d, 0.565, 0.978, 0.16, 0.16, 0.552, m.steel, 8)
            p.drum(x + d, 0.565, 1.224, 0.211, 0.211, 0.144, m.bronze, 8)
