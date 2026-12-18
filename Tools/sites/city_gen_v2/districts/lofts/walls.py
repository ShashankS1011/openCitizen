"""Curtain-wall repairs and the working elevations of a three-bay yard."""

from __future__ import annotations

from .metal import panel, grille, slot, tab, extrusion, spar, flat


def gable(q, s, index):
    """Local origin at the low corner. The smoked clerestory remains open."""
    # Stock glazing spans 2.46 to 5.86 and 1.05 to 3.25 in this plane.
    extrusion(q, [(0.24, 0.017), (7.95, 0.017), (7.69, 0.94), (1.108, 0.94)], -0.04, 0.187, q.slate)
    extrusion(q, [(0.27, 0.12), (2.306, 0.12), (2.306, 2.34)], -0.031, 0.204, s.cheek)
    extrusion(q, [(5.99, 0.19), (7.95, 0.19), (6.48, 6.357), (6.002, 6.013)], -0.048, 0.242, q.graphite)
    extrusion(q, [(2.314, 3.487), (6.123, 3.487), (6.345, 6.371)], -0.046, 0.18, q.graphite)
    # A returned shoulder around the upper left of the original opening.
    path = ((0.023, 0.163), (2.163, 2.344), (2.163, 3.48), (6.34, 6.887))
    for a, b in zip(path, path[1:]):
        spar(q, a, b, 0.405, 0.139, 0.296, s.skin)
        spar(q, a, b, 0.146, 0.429, 0.071, s.lip)
    spar(q, (6.366, 6.872), (7.99, 0.042), 0.349, 0.145, 0.284, s.skin)
    spar(q, (6.442, 6.63), (7.784, 0.921), 0.073, 0.414, 0.054, q.steel)
    q.box(4.16, 0.962, 0.192, 3.786, 0.123, 0.421, s.lip)
    q.box(4.16, 3.369, 0.226, 3.792, 0.192, 0.486, s.cheek)
    for a in (2.369, 5.938):
        q.box(a, 2.125, 0.167, 0.138, 2.455, 0.371, q.graphite)
    q.box(4.16, 3.519, 0.181, 3.962, 0.088, 0.38, q.steel)
    panel(q, 6.37, 6.44, 0.895, 0.872, 0.215, 0.374, s.cheek, 0.139, 0.06)
    q.box(6.371, 6.434, 0.603, 0.465, 0.193, 0.064, q.black)
    flat(q, 6.37, 6.434, 0.334, 0.081, 0.638, s.signal)
    if s.type == "quench":
        a = q.moved(5.176, 4.344, 0.061)
        a.ring(0, 0, 0.229, 0.738, 0.738, 0.153, 0.261, s.cheek, 16)
        a.drum(0, 0, 0.205, 0.594, 0.594, 0.095, q.black, 16)
        for j in range(-2, 3):
            a.box(0, j * 0.188, 0.278, 0.913 + (0.217 if abs(j) < 2 else 0.0), 0.063, 0.145, q.steel)
        spar(q, (6.482, 0.75), (6.482, 4.26), 0.19, 0.229, 0.211, s.lip)
    elif s.type == "prism":
        extrusion(q, [(3.36, 3.651), (5.92, 3.651), (5.983, 5.57), (5.762, 5.57)], 0.122, 0.338, s.skin)
        for i in range(5):
            q.box(6.641, 1.166 + i * 0.418, 0.327, 1.006 - 0.137 * i, 0.194, 0.236, s.cheek)
        spar(q, (4.523, 3.983), (5.743, 4.996), 0.074, 0.337, 0.053, s.lip)
    else:
        for i in range(5):
            a = 4.213 + 0.40 * i
            spar(q, (a - 0.49, 3.687), (a, 3.97 + i * 0.366), 0.21, 0.163, 0.194, s.cheek)
        spar(q, (6.367, 1.45), (7.12, 1.105), 0.168, 0.226, 0.184, s.lip)
    slot(q, 4.142, 0.505, 2.913 if index in (0, 3) else 2.329, 0.078, 0.194, s.lamp)


def window(q, s, front):
    """Restore the nine lower panes that lie behind the outer wall.

    The host inserts smoked glass 84–104 mm behind opaque red steel.
    Resurface the solid face only, retaining the existing mullions. Each
    clerestory and every upper glass pitch already visible remains untouched.
    """
    w, n = (6.8, 5) if front else (4.6, 4)
    q.box(0, 0, 0.012, w, 3.802, 0.038, q.pane)
    for i in range(1, n):
        # Stock 94 mm mullions rise about 60 mm above the wall.
        q.box(w * (i / n - 0.5), 0, 0.066, 0.051, 3.796, 0.087, q.steel)
    for sign in (-1, 1):
        x = sign * (w * 0.5 + 0.199)
        q.box(x, 0, 0.216, 0.229, 4.075, 0.461, q.graphite)
        q.box(x, 0, 0.464, 0.143, 3.915, 0.068, s.cheek)
        tab(q, x, 1.582, 0.504, 0.185, s.lip)
        tab(q, x, -1.571, 0.504, 0.185, s.lip)
    # The sill abuts the existing lip at -1.90 m.
    q.box(0, -2.01, 0.246, w + 0.65, 0.232, 0.524, s.skin)
    q.box(0, -1.942, 0.516, w + 0.69, 0.051, 0.067, s.lip)
    panel(q, 0, 2.13, w + 0.98, 0.41, 0.291, 0.336, s.skin, 0.126, 0.03)
    q.box(0, 1.972, 0.563, w + 0.63, 0.089, 0.201, q.graphite)
    for x in (-0.252 * w, 0.252 * w):
        q.box(x, 1.941, 0.571, 0.43 * w, 0.041, 0.069, s.lamp)
    for i in range(n):
        q.box(w * ((i + 0.5) / n - 0.5), 2.179, 0.642, 0.11, 0.242, 0.064, s.cheek)


def sill(q, s, width):
    """Service ductwork below one window. Datum is the sill underside."""
    q.box(0, -1.124, 0.131, width, 2.151, 0.268, q.graphite)
    q.box(0, -0.146, 0.333, width - 0.12, 0.195, 0.29, s.cheek)
    q.box(0, -1.799, 0.241, width, 0.254, 0.223, s.skin)
    if s.type == "quench":
        for j in (-1, 0, 1):
            x = width * 0.323 * j
            panel(q, x, -0.927, width * 0.299, 1.107, 0.245, 0.145, s.cheek, 0.131, 0.04)
            grille(q, x, -0.927, width * 0.277, 0.759, 0.392, q.slate, 5)
    elif s.type == "prism":
        panel(q, 0, -0.899, width - 0.26, 1.223, 0.237, 0.179, s.skin, 0.218, 0.05, 1)
        grille(q, -width * 0.27, -0.869, width * 0.321, 0.741, 0.418, s.cheek, 5, True)
        q.box(0.168 * width, -0.867, 0.432, width * 0.438, 0.094, 0.083, s.lip)
    else:
        for j in range(3):
            x = (j - 1) * width * 0.314
            panel(q, x, -0.916, width * 0.295, 1.117, 0.248, 0.209, s.skin, 0.267, 0.026, -1)
            spar(q, (x - width * 0.078, -1.021), (x + width * 0.078, -0.796), 0.138, 0.446, 0.069, s.cheek)
    q.box(0, -2.038, 0.291, width - 0.154, 0.081, 0.182, s.lip)


def pilaster(q, s, w):
    """Transfer the lantern and duct loads to the existing concrete dado."""
    panel(q, 0, 8.057, w, 9.397, -0.019, 0.317, q.graphite, 0.233)
    q.box(0, 4.109, 0.306, w - 0.094, 1.439, 0.178, s.cheek)
    grille(q, 0, 4.108, w - 0.21, 0.926, 0.391, q.graphite, 5)
    if s.type == "prism":
        panel(q, 0, 8.829, w * 0.941, 7.792, 0.285, 0.293, s.skin, 0.335, 0.072)
        x = -w * 0.16
        panel(q, x, 9.083, w * 0.357, 6.224, 0.568, 0.066, s.lip, 0.136)
        slot(q, x, 9.337, 4.547, 0.089, 0.631, s.signal, True)
        for y in (5.431, 5.71, 12.319):
            tab(q, 0, y, 0.594, w * 0.57, q.steel)
    elif s.type == "quench":
        offset = min(w * 0.237, 0.459)
        for x in (-offset, offset):
            q.beam((x, 4.757, 0.47), (x, 12.655, 0.47), 0.31, s.cheek, n=8)
            for y in (5.273, 7.207, 10.963):
                q.beam((x, y - 0.129, 0.47), (x, y + 0.129, 0.47), 0.373, q.steel, n=8)
        for y in (5.007, 8.493, 11.624):
            q.box(0, y, 0.438, w + 0.044, 0.327, 0.357, q.slate)
            q.box(0, y, 0.616, w - 0.072, 0.189, 0.123, s.lip)
        slot(q, 0, 8.50, w * 0.466, 0.068, 0.675, s.signal)
    else:
        d = w * 0.166
        for i in range(4):
            y = 5.72 + i * 1.772
            panel(q, (-1) ** i * d, y, w * 0.64, 1.705, 0.271, 0.282, s.skin, 0.381, 0.048, -1)
            spar(q, (-w * 0.391, y - 0.516), (w * 0.391, y + 0.434), 0.283, 0.534, 0.113, s.cheek)
        panel(q, 0, 7.64, 0.269, 3.186, 0.272, 0.359, q.graphite, 0.098, 0.034)
        slot(q, 0, 7.64, 2.901, 0.077, 0.638, s.signal, True)
    panel(q, 0, 12.426, w + 0.052, 1.173, 0.402, 0.213, s.cheek, 0.158, 0.045)
    grille(q, 0, 12.472, w - 0.25, 0.751, 0.617, q.graphite, 4)


def cornice(q, s, length, n):
    q.box(0, 12.368, 0.155, length, 1.532, 0.349, q.graphite)
    width = length / n
    for j in range(n):
        a = q.moved((j - (n - 1) * 0.5) * width)
        panel(a, 0, 12.453, width - 0.041, 1.334, 0.288, 0.179, s.skin, 0.215, 0.039, (-1) ** j)
        a.box(0, 12.071, 0.477, width - 0.45, 0.153, 0.054, s.lip)
        if s.type == "quench":
            grille(a, 0, 12.648, width - 0.726, 0.49, 0.476, s.cheek, 3, True)
        else:
            for i in (-1, 1):
                tab(a, i * (width * 0.5 - 0.376), 12.625, 0.471, 0.316, q.steel)
            slot(a, 0, 12.691, width * 0.427, 0.074, 0.473, s.signal)
    q.box(0, 13.265, 0.34, length + 0.026, 0.281, 0.493, q.graphite)
    q.box(0, 13.393, 0.563, length + 0.116, 0.112, 0.128, s.cheek)


def flank(q, s):
    q.box(0, 11.256, 0.147, 23.918, 0.866, 0.304, q.graphite)
    for x in (-6.5, 0.0, 6.5):
        a = q.moved(x)
        window(a.moved(y=8.6), s, False)
        sill(a.moved(y=6.486), s, 5.351)
        grille(a, 0, 11.303, 5.123, 0.462, 0.302, s.cheek, 3)
        panel(a, 0, 3.836, 5.339, 0.932, -0.016, 0.269, q.slate, 0.126)
        slot(a, 0, 3.847, 4.27, 0.064, 0.254, s.lamp)
    cornice(q, s, 24.0, 6)
    for x in (-10.512, -3.25, 3.25, 10.512):
        w = 2.477 if abs(x) > 5 else 1.052
        pilaster(q.moved(x, side=1 if x > 0 else -1), s, w)


def canopy(q, s, j):
    """A cantilever mounted between the original roller and the gantry."""
    half = 2.82
    # The central roller machine occupies the outer section of this span.
    reach = 1.026 if j == 1 else 1.598
    # Three-piece motor housing over the previous flat hazard plate.
    panel(q, 0, 4.172, 5.391, 0.637, 0.387, 0.208, q.graphite, 0.116, 0.029)
    for k in (-1, 1):
        x = k * 2.249
        panel(q, x, 4.181, 0.764, 0.562, 0.589, 0.144, s.skin, 0.077, 0.019)
        q.ring(x, 4.187, 0.734, 0.211, 0.211, 0.031, 0.106, s.lip, 12)
        q.drum(x, 4.187, 0.778, 0.11, 0.11, 0.169, q.steel, 8)
        q.box(x, 4.187, 0.872, 0.081, 0.063, 0.031, q.graphite)
    for h in (3.969, 4.106, 4.243, 4.38):
        q.box(0, h, 0.595, 3.584, 0.104, 0.104, s.cheek)
    for x in (-1.52, 0.0, 1.52):
        q.box(x, 4.184, 0.614, 0.103, 0.584, 0.157, q.steel)
    panel(q, 0, 5.164, 5.978, 1.123, 0.001, 0.217, q.graphite, 0.187)
    extrusion(q, [(-2.918, 4.579), (2.918, 4.579), (2.48, 5.054), (-2.48, 5.054)], 0.189, reach, q.graphite)
    q.box(0, 4.831, (reach + 0.12) * 0.5, 5.286, 0.201, reach - 0.018, s.skin)
    q.box(0, 4.601, reach, 5.808, 0.093, 0.116, s.lip)
    for x in (-1.215, 1.215):
        q.box(x, 4.562, reach - 0.222, 2.054, 0.069, 0.112, s.lamp)
        grille(q, x, 4.793, 1.884, 0.261, reach + 0.044, q.slate, 2, True)
    for k in (-1, 1):
        a = q.moved(half * k, side=k)
        a.box(0, 4.461, 0.372, 0.275, 1.464, 0.751, s.cheek)
        a.box(0, 4.114, 0.768, 0.144, 0.562, 0.091, s.signal)
        a.beam((-0.087, 4.913, reach - 0.166), (-0.087, 5.861, 0.16), 0.159, s.cheek, depth=0.176)
        for u in (-0.093, 0.093):
            a.box(u, 5.339, 0.304, 0.122, 0.934, 0.298, q.graphite)


def loading(q, s):
    cornice(q, s, 31.991, 8)
    for j, x in enumerate((-9.6, 0.0, 9.6)):
        a = q.moved(x)
        window(a.moved(y=9.4), s, True)
        sill(a.moved(y=7.263), s, 6.817)
        canopy(a, s, j)
    for x in (-14.47, -4.8, 4.8, 14.47):
        w = 2.212 if abs(x) > 10 else 1.92
        pilaster(q.moved(x, side=1 if x > 0 else -1), s, w)
    # The hoist has an active trolley just east of centre. Leave the lower
    # running flange and the entire travel path of the original hook intact.
    q.box(0, 5.916, 1.85, 30.69, 0.183, 0.288, q.graphite)
    for i in range(7):
        x = (i - 3) * 4.315
        q.box(x, 5.987, 1.938, 4.276, 0.221, 0.263, s.cheek)
        slot(q, x, 6.016, 3.522, 0.055, 2.071, s.lamp)
    for i in (-14.8, -6.4, 6.4, 14.8):
        # Double the cantilevers on their existing steel mounting axes.
        q.box(i, 5.941, 0.979, 0.351, 0.267, 1.61, q.graphite)
        q.box(i, 6.069, 1.126, 0.171, 0.082, 1.412, s.lip)
        panel(q, i, 5.893, 0.629, 0.741, 1.684, 0.449, q.graphite, 0.095, 0.046)
        panel(q, i, 5.929, 0.431, 0.529, 2.108, 0.164, s.skin, 0.064)
        tab(q, i, 5.926, 2.278, 0.249, q.steel)
