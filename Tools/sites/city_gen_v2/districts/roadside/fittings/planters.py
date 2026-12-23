"""Stormwater-fed street beds. The live Nursery crowns remain separate HISMs."""

from __future__ import annotations

from ....nightlane.metal import cubic
from .hardware import shoe, pin, service_patch


# Soil surfaces are measured from the root pivot of each paired GLB.
BEDS = {
    "pearl": (0.634, 0.634),
    "wharf": (0.567, 0.567),
    "dusk": (0.487, 0.771),
    "garden": (0.609, 0.609),
}


def bed(m, f, h):
    for x in (-0.421, 0.421):
        shoe(m, f, x)
        m.box(x, 0, 0.104, 0.135, 0.191, 0.093, f.trim, cut=0.038)
    m.taper(
        0,
        0,
        0,
        1.299,
        0.514,
        0.158,
        [(0.124, 0.115), (0.196, 0.081), (h - 0.135, 0.013), (h - 0.053, 0.0)],
        f.shell,
        n=4,
    )
    m.rim(0, 0, h - 0.081, 1.315, 0.529, 0.052, 0.163, 0.108, f.center, 4)
    m.rim(0, 0, h - 0.026, 1.324, 0.538, 0.039, 0.168, 0.028, f.trim, 4)
    m.box(0, 0, h - 0.043, 1.231, 0.454, 0.086, m.tire, cut=0.106, segments=3)
    m.solid(0, 0, (h + 0.075) * 0.5, 1.213, 0.439, h - 0.018, cut=0.109)
    m.solid(0, 0, h - 0.061, 1.308, 0.518, 0.162, cut=0.134)


def pearl(m, f, h):
    bed(m, f, h)
    for j in range(2):
        p = m.moved(yaw=180.0 * j)
        # A milled fan runs from foot to lip on the long sides.
        for i in range(-5, 6):
            x = i * 0.089
            path = cubic(
                (x * 0.67, -0.165, 0.205),
                (x * 0.76, -0.207, 0.361),
                (x, -0.233, 0.368),
                (x, -0.249, h - 0.053),
                8,
            )
            p.cable(path, 0.019, f.trim if i % 4 else f.light, 7)
    m.rim(0, 0, 0.201, 1.184, 0.395, 0.031, 0.123, 0.039, f.trim, 4)
    m.rim(0, 0, 0.169, 1.154, 0.367, 0.023, 0.114, 0.021, f.light, 4)


def wharf(m, f, h):
    bed(m, f, h)
    for i in (-1.0, 1.0):
        x = 0.462 * i
        m.beam((x, -0.164, 0.146), (x, -0.239, 0.526), 0.094, m.darkport, 0.056)
        m.beam((x, 0.164, 0.146), (x, 0.239, 0.526), 0.094, m.darkport, 0.056)
        pin(m.elevation(x, -0.229, 0.417), f, 0.039)
        # Battered steel wound over a lifting bail on either end.
        path = cubic(
            (0.586 * i, -0.127, 0.328),
            (0.702 * i, -0.137, 0.333),
            (0.702 * i, 0.137, 0.333),
            (0.586 * i, 0.127, 0.328),
            9,
        )
        m.cable(path, 0.027, m.oxide, 7)
    for i in range(6):
        z = 0.232 + 0.041 * i
        m.box(0, 0.171 + 0.012 * i, z, 0.794, 0.06, 0.021, f.center, cut=0.009)
    service_patch(m.elevation(-0.041, -0.213, 0.344), f, 0.497)
    for i in (0, 1):
        m.box(0.277 + i * 0.047, -0.221, 0.362, 0.026, 0.019, 0.069, f.light if i else m.oxide, cut=0.006)


def dusk(m, f):
    # Split hydroponic vessels, with a visible pressure equalisation line.
    for i, h in zip((-1.0, 1.0), BEDS[f.kind], strict=True):
        p = m.moved(0.282 * i)
        shoe(p, f, 0.0, wide=True)
        p.taper(
            0,
            0,
            0,
            0.56,
            0.499,
            0.224,
            [(0.064, 0.122), (0.126, 0.103), (0.361, 0.022), (h - 0.041, 0.0)],
            f.center,
            n=5,
        )
        p.rim(0, 0, h - 0.069, 0.57, 0.523, 0.063, 0.221, 0.101, f.shell, 5)
        p.rim(0, 0, h - 0.043, 0.579, 0.529, 0.021, 0.224, 0.021, f.light if i == 1.0 else m.arc, 5)
        p.box(0, 0, h - 0.027, 0.468, 0.423, 0.054, m.tire, cut=0.163, segments=4)
        for k in (0.0, 31.0, -31.0, 149.0, 180.0, 211.0):
            q = p.moved(yaw=k)
            q.cable([(0, -0.137, 0.103), (0, -0.225, 0.362), (0, -0.248, h - 0.062)], 0.029, f.trim, 7)
        p.solid(0, 0, 0.5 * (h + 0.082), 0.542, 0.493, h - 0.029, cut=0.169)
    for side in (-1.0, 1.0):
        m.beam((-0.142, 0.044 * side, 0.246), (0.132, 0.044 * side, 0.246), 0.059, m.steel, n=8)
    m.solid(0, 0, 0.247, 0.308, 0.163, 0.052)


def garden(m, f, h):
    bed(m, f, h)
    for i in range(2):
        p = m.moved(yaw=i * 180.0)
        for j in range(-7, 8):
            x = j * 0.066
            p.beam((x * 0.875, -0.157, 0.177), (x, -0.24, h - 0.055), 0.055, f.insert, 0.035)
        p.box(0, -0.256, h - 0.072, 1.013, 0.028, 0.023, f.trim, cut=0.011)
    m.rim(0, 0, 0.176, 1.166, 0.369, 0.033, 0.131, 0.043, f.center, 4)
    m.rim(0, 0, 0.204, 1.171, 0.382, 0.024, 0.131, 0.023, f.light, 4)


def planter(m, f):
    if f.kind == "dusk":
        dusk(m, f)
    else:
        {"pearl": pearl, "garden": garden, "wharf": wharf}[f.kind](m, f, BEDS[f.kind][0])
