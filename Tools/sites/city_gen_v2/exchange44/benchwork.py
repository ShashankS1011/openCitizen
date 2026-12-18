"""The two street faces of the greenhouse benches.

A shallow drinking shelf is fed through the shell of the seating. At
the other bench a large physical sight port makes the sample circuit
legible from outside without another illuminated display.
"""

from __future__ import annotations

from math import cos, sin

from .forms import (
    BERRY,
    HONEY,
    JADE,
    TEAL,
    TILE,
    WET,
    WHITE,
    loop,
    oval,
    panel,
    polar,
    radial,
    revolved,
    sector,
    tube,
)
from .nursery import clump, pitcher


def cup(p, h, r, dye):
    revolved(
        p, [(-0.024, 0.587 * r), (0.083 * h, 0.684 * r), (0.806 * h, 0.939 * r), (h - 0.038, r)], dye, 13
    )
    loop(p, 0.937 * r, h - 0.029, 0.029, 0.047, p.brass, 14)
    p.drum(0.0, 0.0, h - 0.031, r * 0.724, r * 0.724, 0.032, WET, 12)


def receiver(p, r):
    """A recess beyond the upholstered seat. The bearing end stays plain."""
    a, b = 98.5, 135.5
    for i in range(6):
        start = 51.5 + 14.0 * i
        sector(p, r + 0.488, r + 0.548, start, start + 9.0, 0.547, 0.594, p.brass, 4)
    for t in (100.0, 116.0, 134.0):
        q = radial(p, 0.0, 0.0, t, r + 0.497)
        q.beam((0.0, 0.0, 0.548), (0.0, -0.294, 0.819), 0.058, p.brass, 0.074)
        q.box(0.0, 0.0, 0.681, 0.127, 0.126, 0.247, TILE, False, 0.031)
    sector(p, r + 0.421, r + 0.894, a + 0.59, b - 0.59, 0.774, 0.832, p.slate, 12)
    sector(p, r + 0.429, r + 0.949, a, b, 0.82, 0.896, WHITE, 12)
    sector(p, r + 0.423, r + 0.887, a, b, 0.764, 0.9, -1, 8, True)
    sector(p, r + 0.904, r + 0.976, a - 0.27, b + 0.27, 0.821, 0.859, p.brass, 13)
    # Two small taps share a deep slotted drain.
    for t in (104.0, 112.0):
        q = radial(p, 0.0, 0.0, t, r + 0.484, 0.885)
        panel(q, 0.0, -0.04, 0.248, 0.291, 0.391, 0.061, TILE, 0.036)
        ring = q.elevation(0.0, -0.046, 0.311)
        ring.drum(0.0, 0.0, 0.0, 0.101, 0.101, 0.122, p.steel, 11)
        ring.drum(0.0, 0.0, 0.033, 0.074, 0.074, 0.108, p.brass, 11)
        tube(
            q,
            [(0.0, -0.11, 0.311), (0.0, -0.174, 0.311), (0.0, -0.232, 0.287), (0.0, -0.232, 0.243)],
            0.044,
            p.steel,
            10,
        )
        q.drum(0.0, -0.232, 0.253, 0.054, 0.054, 0.057, p.brass, 12)
        q.box(0.0, -0.257, 0.027, 0.274, 0.246, 0.041, TILE, False, 0.027)
        for k in range(4):
            q.box(0.053 * (k - 1.5), -0.247, 0.049, 0.026, 0.178, 0.016, p.steel)
        q.drum(0.0, -0.11, 0.39, 0.041, 0.041, 0.127, p.steel, 9)
        q.drum(0.0, -0.11, 0.465, 0.063, 0.063, 0.06, TEAL if t < 110.0 else HONEY, 9)
    cup(radial(p, 0.0, 0.0, 104.0, r + 0.737, 0.959), 0.096, 0.073, p.blue)
    for j in range(4):
        q = radial(p, 0.0, 0.0, 117.1 + 3.314 * j, r + 0.708 + 0.081 * sin(j * 2.74), 0.912)
        cup(q, 0.173 + 0.034 * cos(j * 3.134), 0.081, WHITE if j < 3 else BERRY)
    plant = radial(p, 0.0, 0.0, 131.4, r + 0.723, 0.908)
    revolved(plant, [(-0.019, 0.112), (0.218, 0.167), (0.281, 0.144)], p.timber, 13)
    loop(plant, 0.163, 0.217, 0.032, 0.033, p.brass, 14)
    clump(plant.moved(z=0.273), 0.241, 0.148, 13, 99)
    pitcher(plant.moved(z=0.268), 0.356, 0.144, 235)
    # Compartment joints and a single uninterrupted brass rail behind the seat.
    sector(p, r + 0.513, r + 0.554, 48.8, 137.0, 1.318, 1.372, p.brass, 26)
    for t in (51.0, 65.0, 79.0, 93.0, 120.0, 137.0):
        q = radial(p, 0.0, 0.0, t, r + 0.516)
        q.box(0.0, 0.0, 0.918, 0.057, 0.054, 0.829, p.steel, False, 0.022)
        for z in (0.656, 1.242):
            q.elevation(0.0, -0.037, z).drum(0.0, 0.0, 0.0, 0.035, 0.035, 0.041, p.brass, 7)


def circulator(q):
    """Rear filter controls. q looks out into the street."""
    # Vented side, with two copper lines to the changer underneath.
    panel(q, -1.136, -0.58, 1.777, 1.668, 0.653, 0.139, TILE, 0.132)
    for i in range(4):
        y = 1.583 + 0.126 * i
        angle = q.elevation(-1.146, -0.67, y)
        angle.box(0.0, 0.0, 0.0, 1.18 - 0.117 * i, 0.082, 0.081, q.timber, False, 0.036)
        angle.box(0.0, 0.033, 0.02, 1.188 - 0.117 * i, 0.019, 0.094, q.brass)
    for s in (-1.0, 1.0):
        x = -1.146 + 0.718 * s
        q.box(x, -0.676, 1.76, 0.062, 0.103, 0.398, q.steel, False, 0.028)
        tube(
            q,
            [
                (x, -0.636, 1.163),
                (x, -0.72, 1.062),
                (x, -0.741, 0.867),
                (x + 0.113, -0.564, 0.749),
                (x + 0.246, -0.172, 0.749),
            ],
            0.039,
            q.brass,
            7,
        )
    # No open mouth on this arrangement. The glass sits within two gaskets.
    panel(q, 0.891, -0.587, 1.768, 2.103, 0.648, 0.148, q.blue, 0.128)
    flange = q.elevation(0.743, -0.646, 1.744)
    flange.drum(0.0, 0.0, 0.0, 0.397, 0.397, 0.13, q.slate, 24)
    loop(flange, 0.348, 0.081, 0.061, 0.076, q.brass, 24)
    flange.drum(0.0, 0.0, 0.057, 0.293, 0.293, 0.051, WET, 22)
    for j in range(7):
        x = radial(flange, 0.0, 0.0, j * 360.0 / 7.0, 0.169, 0.082)
        x.box(0.0, 0.0, 0.031, 0.096, 0.171, 0.052, q.steel, False, 0.032)
        y = polar(0.348, j * 360.0 / 7.0 + 21.0, 0.131)
        flange.drum(*y, 0.025, 0.025, 0.041, q.slate, 7)
    flange.drum(0.0, 0.0, 0.107, 0.088, 0.088, 0.104, q.brass, 16)
    flange.drum(0.0, 0.0, 0.151, 0.059, 0.059, 0.044, TEAL, 14)
    loop(flange, 0.293, 0.119, 0.049, 0.111, WHITE, 22)
    flange.loft(
        [oval(0.0, 0.0, z, r, r, 22) for z, r in ((0.146, 0.279), (0.188, 0.203), (0.204, 0.107))],
        q.glass,
        False,
        False,
    )
    flange.face(oval(0.0, 0.0, 0.204, 0.107, 0.107, 22), q.glass)
    # Reserve and return. Vertical capillaries show different fill depths.
    for i in range(3):
        x = 1.323 + 0.184 * i
        g = q.moved(x, -0.694, 1.443)
        g.drum(0.0, 0.0, 0.074, 0.088, 0.088, 0.112, TILE, 10)
        g.drum(0.0, 0.0, 0.523, 0.088, 0.088, 0.097, TILE, 10)
        g.drum(0.0, 0.0, 0.465, 0.081, 0.081, 0.072, HONEY if i == 1 else q.brass, 10)
        g.loft([oval(0.0, 0.0, z, 0.078, 0.078, 10) for z in (0.121, 0.452)], q.glass, caps=False)
        g.drum(0.0, 0.0, 0.185 + 0.041 * i, 0.053, 0.053, 0.149 + 0.082 * i, JADE if i else BERRY, 10)
    # This is part of the sealed wall, not an opening between desk and hood.
    q.box(0.0, -0.63, 1.694, 3.979, 0.157, 0.81, -1, True)
    q.box(0.0, -0.503, 1.217, 3.47, 0.116, 0.521, -1, True)
