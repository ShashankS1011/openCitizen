"""Deck-edge consoles, public overlook bays and the high-line bypass."""

from __future__ import annotations

from math import atan2, ceil, degrees, dist

import shapely as s

from ...nightlane.metal import BULB
from ...urban_blocks.fabrication import plate


def splice(q, a, b, r, ink):
    """Tension sleeve at a wire end, with a banded rubber gland."""
    p = q.along(a, b)
    p.drum(0.0, 0.0, 0.65 * r, 0.51 * r, 0.51 * r, 1.3 * r, q.tire, 10)
    p.drum(0.0, 0.0, 1.29 * r, 0.57 * r, 0.57 * r, 0.26 * r, ink, 10)
    p.drum(0.0, 0.0, 1.55 * r, 0.37 * r, 0.37 * r, 0.42 * r, q.silver, 10)


def rail(p, a, b, y, ink, signal):
    """A continuous structural rail with a knee return and sprung infill rods."""
    length = b - a
    if length < 0.32:
        return
    centre = (a + b) / 2
    p.solid(centre, y, 0.485, length, 0.178, 1.22)
    p.box(centre, y, -0.028, length, 0.36, 0.252, p.graphite)
    p.box(centre, y - 0.135, 0.071, length, 0.092, 0.093, p.steel)
    p.box(centre, y + 0.088, 1.042, length, 0.114, 0.112, ink)
    p.beam((a, y - 0.014, 1.084), (b, y - 0.014, 1.084), 0.079, p.steel, n=8)
    p.box(centre, y - 0.025, 0.995, length, 0.043, 0.042, p.black)
    p.box(centre, y - 0.044, 0.99, length, 0.016, 0.019, signal)
    for z in (0.264, 0.438, 0.615, 0.79):
        p.beam((a, y, z), (b, y, z), 0.031, p.trim, n=6)
    n = max(1, ceil(length / 2.38))
    for i in range(n + 1):
        x = a + i * length / n
        p.beam((x, y - 0.042, 0.064), (x, y + 0.1, 1.067), 0.097, ink, depth=0.095)
        p.box(x, y, 0.126, 0.186, 0.249, 0.13, p.trim, cut=0.025)
        p.box(x, y, 0.143, 0.109, 0.277, 0.033, p.black)
        if i % 4 == 1 or i == 0 or i == n:
            p.box(x, y, 0.75, 0.155, 0.24, 0.354, p.graphite, cut=0.032)
            p.box(x, y - 0.129, 0.714, 0.102, 0.024, 0.212, p.armour)
            p.box(x, y - 0.141, 0.79, 0.067, 0.017, 0.054, signal)
        if i == 0 or i == n:
            p.box(x, y, 0.582, 0.157, 0.137, 1.043, p.steel, cut=0.02)


def haunch(q, start, end, ink, signal):
    """Hull belt built into the exposed cut above the old deck soffit."""
    centre, length = (start + end) * 0.5, end - start
    q.box(centre, 0.093, -0.85, length, 0.44, 1.45, q.graphite, True)
    q.box(centre, 0.245, -1.42, length, 0.66, 0.28, ink)
    q.box(centre, 0.278, -0.214, length, 0.55, 0.189, q.steel)
    q.box(centre, 0.471, -0.457, length, 0.148, 0.093, signal)
    q.box(centre, 0.27, -1.673, length, 0.32, 0.235, q.tire)
    nbays = max(1, round(length / 5.65))
    gap = length / nbays
    for i in range(nbays):
        x = start + (i + 0.5) * gap
        q.box(x, 0.403, -0.916, gap - 0.094, 0.316, 0.708, ink, cut=0.07)
        q.box(x, 0.586, -1.153, gap - 0.38, 0.11, 0.078, q.steel)
        q.box(x - 0.20 * gap, 0.575, -0.937, 0.416 * gap, 0.058, 0.205, q.black)
        for j in range(6):
            s = x + (0.058 * j - 0.357) * gap
            q.beam((s, 0.607, -1.037), (s + 0.084, 0.607, -0.843), 0.058, q.trim)
        q.box(x + 0.36 * gap, 0.603, -0.871, 0.74, 0.126, 0.374, q.armour)
        q.box(x + 0.36 * gap, 0.678, -0.799, 0.45, 0.051, 0.064, q.amber if i % 3 == 2 else q.tire)
        for side in (-1, 1):
            q.beam(
                (x + side * gap * 0.485, 0.4, -0.37),
                (x + side * (gap * 0.46 - 0.38), 0.51, -1.688),
                0.149,
                q.steel,
                depth=0.301,
            )


def ledge(p, start, end, y, bypass):
    """Angled returns to the pavement. Outward edges sit on real frames."""
    margin = min(3.4, (end - start) * 0.22)
    outer = [(start, 0.0), (start + margin, y), (end - margin, y), (end, 0.0)]
    # Tread falls on the same plane as the original outer edge. A 37 mm
    # scarf inboard covers independent quantisation of two collision sources.
    plan = [(start, -0.037), (end, -0.037), (end - margin, y), (start + margin, y)]
    if bypass:
        # The surveyed viaduct column passes through the original sidewalk.
        # Take the floor around its three exposed faces and clear the lip.
        plan[1:1] = [(112.277, -0.037), (112.277, 1.578), (115.577, 1.515), (115.577, -0.037)]
    plate(p, s.Polygon(plan), -0.35, 0.013, p.deck, p.slate, p.graphite, True)
    centre = (start + end) * 0.5
    for h, w in ((0.195, 0.054), (0.30, 0.028)):
        p.box(centre, y - h, 0.021, end - start - 2 * margin, w, 0.014, p.bronze)
    for i in range(round((end - start - 2 * margin) / 0.7)):
        x = start + margin + 0.35 + i * 0.7
        if not bypass or x < 112.23 or x > 115.61:
            p.box(x, y * 0.47, 0.020, 0.017, y * 0.87, 0.014, p.graphite)
    for (x0, y0), (x1, y1) in zip(outer, outer[1:]):
        q = p.moved(x0, y0, 0.0, yaw=degrees(atan2(y1 - y0, x1 - x0)))
        length = dist((x0, y0), (x1, y1))
        rail(q, 0.0, length, 0.0, q.cobalt, q.warm)
        q.box(0.5 * length, 0.0, -0.227, length, 0.243, 0.366, q.steel)
        q.box(0.5 * length, 0.126, -0.26, length, 0.086, 0.072, q.arc)
    n = max(3, int((end - start - 2 * margin) / 3.5))
    for i in range(n + 1):
        x = start + margin + i * (end - start - 2 * margin) / n
        if bypass and 111.85 < x < 116.0:
            continue
        p.box(x, 0.5 * y, -0.45, 0.42, y + 0.4, 0.294, p.graphite)
        p.beam((x, 0.07, -2.43), (x, y - 0.126, -0.46), 0.271, p.steel, depth=0.341)
        p.box(x, 0.035, -2.294, 0.483, 0.404, 0.681, p.trim, cut=0.093)
    return margin


def seat(p, x, y):
    """Raked teak battens on cast feet with a warm task light below the lip."""
    p.solid(x, y, 0.22, 2.403, 0.575, 0.464)
    for k in (-1, 1):
        p.box(x + 0.86 * k, y, 0.21, 0.231, 0.565, 0.41, p.graphite, cut=0.059)
        p.box(x + 0.86 * k, y, 0.052, 0.319, 0.64, 0.115, p.trim, cut=0.044)
    p.box(x, y, 0.352, 2.401, 0.562, 0.116, p.cobalt, cut=0.06)
    p.box(x, y - 0.284, 0.325, 2.177, 0.04, 0.041, p.honey)
    for i in range(5):
        p.box(x, y - 0.23 + 0.115 * i, 0.434, 2.442, 0.095, 0.077, p.timber, cut=0.021)
    for k in (-1, 1):
        p.beam((x + k, y + 0.175, 0.37), (x + k, y + 0.334, 0.87), 0.083, p.steel)
        p.beam((x + k, y + 0.25, 0.601), (x + k, y - 0.168, 0.601), 0.063, p.steel, n=8)
    for k in range(3):
        p.box(x, y + 0.225 + 0.036 * k, 0.592 + 0.107 * k, 2.346, 0.071, 0.092, p.timber, cut=0.024)
    p.solid(x, y + 0.264, 0.684, 2.346, 0.146, 0.416)


def turnout(q, bounds, bypass):
    """Keep the high-line return clear over its full length. Others are belvederes."""
    a, b = bounds
    width = 4.95 if bypass else 3.37
    ledge(q, a, b, width, bypass)
    if not bypass:
        for x in (a + 4.84, b - 4.84):
            seat(q, x, width - 0.591)
        centre = 0.5 * (a + b)
        q.box(centre, width - 0.539, 0.508, 0.514, 0.525, 1.0, q.graphite, True, cut=0.092)
        q.box(centre, width - 0.539, 0.094, 0.63, 0.651, 0.186, q.cobalt, cut=0.127)
        q.box(centre, width - 0.539, 1.041, 0.842, 0.646, 0.103, q.bronze, cut=0.083)
        q.box(centre, width - 0.539, 1.102, 0.498, 0.51, 0.043, q.black, cut=0.061)
        for x in (-0.165, 0.165):
            p = q.moved(centre + x, width - 0.539, 1.207)
            p.beam((0.0, -0.257, 0.0), (0.0, 0.327, 0.059), 0.216, p.armour, n=12)
            for y, r, ink in ((-0.237, 0.155, p.tire), (0.23, 0.266, p.graphite), (0.305, 0.202, p.cobalt)):
                p.beam((0.0, y - 0.05, y * 0.1 + 0.026), (0.0, y + 0.05, y * 0.1 + 0.037), r, ink, n=12)
        q.fixture(
            "bench",
            (centre, width - 0.96, 1.12),
            (0.0, -1.0, -0.4),
            (0.64, 0.08),
            230,
            3.9,
            BULB,
            axis=(0.0, -0.4, 1.0),
        )
