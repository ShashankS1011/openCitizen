"""Traversing crabs, sockets and continuous rope paths of the two recovery slings."""

from __future__ import annotations

import numpy as np

from .metal import bend, flank, pin


def carrier(m):
    # End trucks. Each axle can be followed right back to the running
    # surface. Tall side skirts keep the rollers captive under the beam.
    p = m.moved(x=10.733)
    p.box(0.0, 0.0, 21.241, 3.221, 2.263, 3.74, m.graphite, True, cut=0.437)
    p.box(0.039, 0.0, 19.411, 3.228, 2.384, 0.429, m.slate, True, cut=0.264)
    p.box(0.11, 0.0, 23.094, 3.326, 2.911, 0.512, m.bronze, True, cut=0.359)
    p.box(1.581, 0.0, 21.363, 0.644, 2.781, 3.815, m.slate, cut=0.176)
    p.box(1.733, 0.0, 21.523, 0.473, 1.795, 2.475, m.hull, cut=0.124)
    p.box(1.721, 0.0, 21.34, 0.581, 0.911, 0.857, m.graphite, cut=0.167)
    p.box(1.99, 0.0, 21.303, 0.281, 0.809, 0.156, m.lit, cut=0.056)
    for sign in (-1.0, 1.0):
        d = 1.336 * sign
        p.section().drum(d, 22.749, 0.0, 0.712, 0.712, 2.846, m.tire, n=14)
        p.section().drum(d, 22.749, 1.522, 0.662, 0.662, 0.712, m.graphite, n=16)
        pin(p.section(), d, 22.749, 1.89, 0.486)
        p.box(1.482, d, 20.81, 0.583, 0.466, 1.691, m.bronze, cut=0.113)
        pin(p.section(), d, 20.147, 1.788, 0.249)


def sheave(m):
    # Fixed cheek plates and the insulated sheave. The two suspension
    # cables leave the drum tangentially, 834 mm between centres.
    m.box(0.0, 0.0, 19.731, 2.117, 2.634, 1.748, m.graphite, True, cut=0.386)
    m.box(0.0, 0.0, 19.434, 2.258, 2.787, 0.652, m.slate, cut=0.318)
    m.box(0.0, 0.0, 18.771, 1.357, 1.591, 1.258, -1, True)
    m.section().drum(0.0, 18.737, 0.0, 0.443, 0.443, 1.533, m.steel, n=16)
    m.section().drum(0.0, 18.737, 0.0, 0.387, 0.387, 0.365, m.tire, n=16)
    for side in flank(m):
        face = side.section()
        face.drum(0.0, 18.737, 0.473, 0.669, 0.669, 0.151, m.bronze, n=16)
        side.box(0.698, 0.0, 19.06, 0.311, 1.482, 1.271, m.slate, cut=0.092)
        face.drum(0.0, 18.737, 0.733, 0.721, 0.721, 0.283, m.hull, n=16)
        pin(face, 0.0, 18.737, 0.906, 0.409)


def weight(p):
    # Lower block, boot and flared load plate around the sling mouth.
    p.box(0.0, 0.0, 3.839, 0.811, 1.166, 1.823, p.slate, True, cut=0.228)
    p.box(0.0, 0.0, 4.583, 0.852, 1.384, 0.477, p.graphite, cut=0.141)
    for z in (4.323, 4.543):
        p.box(0.0, 0.0, z, 0.884, 1.422, 0.138, p.bronze, cut=0.116)
    p.box(0.0, 0.0, 3.198, 0.907, 1.239, 0.348, p.bronze, cut=0.115)
    p.box(0.0, 0.0, 3.193, 0.954, 1.263, 0.122, p.steel, cut=0.115)
    p.section().drum(0.0, 3.783, 0.0, 0.374, 0.374, 1.033, p.tire, n=12)
    pin(p.section(), 0.0, 3.783, 0.548, 0.271)
    for y in (-0.417, 0.417):
        p.drum(0.0, y, 4.831, 0.166, 0.166, 0.355, p.steel, n=8)
        p.drum(0.0, y, 4.979, 0.214, 0.214, 0.131, p.graphite, n=8)


def curtain(m, height):
    x = np.linspace(-7.24, 7.24, 29)
    sag = height + 3.198 * (np.cosh(0.278 * x) - 1.0) / (np.cosh(0.278 * 7.24) - 1.0)
    pts = np.column_stack((x, np.zeros_like(x), sag))
    bend(m, pts, 0.854, 0.118, m.tire, along=(0.0, 1.0, 0.0), solid=True)
    for sign in (-1.0, 1.0):
        seg = pts[1:-1].copy()
        seg[:, 1] += 0.417 * sign
        bend(m, seg, 0.084, 0.129, m.bronze, along=(0.0, 1.0, 0.0))
    for side in flank(m):
        p = side.moved(x=7.228)
        sheave(p)
        weight(p.moved(z=height))
        for y in (-0.417, 0.417):
            p.beam((0.0, y, height + 4.516), (0.0, y, 18.674), 0.137, m.tire, n=8, solid=True)


def carriage(m, y, height):
    p = m.moved(y=y)
    p.box(0.0, 0.0, 20.743, 21.34, 2.16, 1.727, m.slate, True, cut=0.508)
    p.box(0.0, 0.0, 21.47, 20.227, 2.545, 0.922, m.steel, True, cut=0.358)
    p.box(0.0, 0.0, 20.181, 20.716, 2.311, 0.543, m.graphite, cut=0.219)
    for d in (-1.041, 1.041):
        p.box(0.0, d, 20.491, 11.741, 0.391, 0.777, m.graphite, cut=0.184)
        p.box(0.0, d * 1.104, 20.539, 10.74, 0.257, 0.417, m.bronze, cut=0.125)
        p.box(0.0, d * 1.236, 20.552, 8.955, 0.127, 0.084, m.lit, cut=0.061)
    for i in (-1, 0, 1):
        p.box(3.737 * i, 0.0, 21.938, 3.594, 2.42, 0.135, m.slate, cut=0.147)
    for side in flank(p):
        carrier(side)
    curtain(p, height)


def build(m):
    for y, height in ((-19.39, 2.844), (-37.428, 4.284)):
        carriage(m, y, height)
