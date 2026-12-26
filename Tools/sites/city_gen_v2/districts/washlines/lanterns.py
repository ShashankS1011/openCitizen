"""Strings of small lamps for the night trades and storm lanterns for the piers.

Every lamp is emissive only. Ribs, caps and cages are real geometry so a lamp
still has a silhouette by day. Wires leave the hub apart from each other, with
their own weight and thickness.
"""

from __future__ import annotations

from math import cos, pi, sin, tau
from random import Random

from .cloth import HUB
from .hardware import Slack, along, lead


def _hubs(m, half, trim):
    for s in (-1.0, 1.0):
        q = along(m, s * (half - HUB), -s)
        q.lathe(((-0.06, 0.014), (-0.045, 0.032), (0.02, 0.032), (0.045, 0.016)), trim, 8)
        q.lathe(((-0.02, 0.04), (-0.006, 0.04)), m.tire, 8)
    return -(half - HUB), half - HUB


def _hang(m, line, x, drop, r, wire=0.008):
    """A flex with a slight set from the line to the cap of a lamp."""
    x, y, z = line.at(x)
    k = r.uniform(-0.03, 0.03)
    m.cable([(x, y, z), (x + k, y + 0.4 * k, z - 0.5 * drop), (x, y, z - drop)], wire, m.tire, 3, caps=False)
    m.box(x, y, z, 0.034, 0.026, 0.034, m.tire, cut=0.008)
    return m.moved(x, y, z - drop, r.uniform(-40.0, 40.0))


def drum_lamp(q, glow, frame, size=1.0):
    """Pleated barrel. The dark hoops sit proud of the lit skin."""
    a = 0.155 * size
    h = 0.37 * size
    q.lathe(((0.0, 0.02), (-0.03, 0.045), (-0.05, 0.62 * a), (-0.07, 0.62 * a)), frame, 8)
    n = 4
    rows = []
    for i in range(n):
        z = -0.07 - h * i / n
        t = 0.66 + 0.34 * sin(pi * (i + 0.5) / n)
        rows += [(z, a * (0.6 + 0.34 * sin(pi * i / n))), (z - 0.5 * h / n, a * t)]
    rows.append((-0.07 - h, 0.6 * a))
    q.lathe(rows[::-1], glow, 8, caps=False)
    for i in range(1, n):
        t = a * (0.6 + 0.34 * sin(pi * i / n)) + 0.004
        z = -0.07 - h * i / n
        q.lathe(((z - 0.007, t), (z, t + 0.008), (z + 0.007, t)), frame, 8, caps=False)
    z = -0.07 - h
    q.lathe(((z - 0.075, 0.012), (z - 0.03, 0.5 * a), (z, 0.62 * a)), frame, 8)


def saucer(q, glow, frame, size=1.0):
    """A spun metal shade over a lit lens, the sort dock crews salvage."""
    a = 0.235 * size
    q.lathe(((-0.115 * size, 0.93 * a), (-0.105 * size, a), (-0.06 * size, 0.62 * a), (-0.035, 0.26 * a), (0.0, 0.022)), frame, 10)
    q.lathe(((-0.165 * size, 0.38 * a), (-0.135 * size, 0.66 * a), (-0.11 * size, 0.8 * a)), glow, 8)


def tube(q, glow, frame, size=1.0):
    """Caged discharge tube, hung on end."""
    h = 0.46 * size
    q.lathe(((-0.075, 0.048), (-0.02, 0.048), (0.0, 0.024)), frame, 8)
    q.lathe(((-0.07 - h, 0.033), (-0.07, 0.033)), glow, 8, caps=False)
    q.lathe(((-0.13 - h, 0.02), (-0.105 - h, 0.048), (-0.065 - h, 0.048)), frame, 8)
    for i in range(3):
        c, s = 0.047 * cos(tau * i / 3), 0.047 * sin(tau * i / 3)
        q.beam((c, s, -0.075 - h), (c, s, -0.07), 0.007, frame, n=3)


def bulb(q, glow, frame):
    q.lathe(((-0.03, 0.017), (0.0, 0.017)), frame, 5)
    q.lathe(((-0.092, 0.012), (-0.07, 0.031), (-0.045, 0.029), (-0.029, 0.014)), glow, 5)


def loom(m, length):
    """Mixed lamps on two strands with a third, looser feed wire."""
    half = 0.5 * length
    r = Random(f"loom {length}")
    lead(m, half, HUB, m.tire)
    left, right = _hubs(m, half, m.bronze)
    reach = right - left
    main = Slack((left, 0.0, 0.0), (right, 0.0, 0.0), 0.034 * reach + 0.05, -0.16)
    fine = Slack((left, 0.0, 0.02), (right, 0.0, 0.02), 0.052 * reach + 0.07, 0.27)
    feed = Slack((left, 0.0, -0.02), (right, 0.0, -0.02), 0.075 * reach + 0.08, 0.05)
    main.draw(m, 0.017, m.tire, 0.7, 4)
    fine.draw(m, 0.009, m.tire, 0.7, 3)
    feed.draw(m, 0.026, m.tire, 0.8, 4)
    glow = (m.honey, m.rose, m.jade, m.arc)
    kinds = (drum_lamp, saucer, drum_lamp, tube, saucer)
    n = max(4, round(reach / 0.88))
    shift = r.randrange(5)
    for i in range(n):
        x = left + reach * (i + 0.5 + r.uniform(-0.2, 0.2)) / n
        kind = kinds[(i + shift) % 5]
        low = main.at(x)[2]
        size = r.uniform(1.0, 1.32)
        # Long and short flexes alternate like notes on a stave.
        room = 1.25 + low - (0.62 if kind is not saucer else 0.3) * size
        drop = min(room, (0.12, 0.38, 0.2, 0.3)[i % 4] + r.uniform(0.0, 0.1))
        q = _hang(m, main, x, drop, r)
        kind(q, glow[(i * 3 + shift) % 4] if i % 3 else m.honey, m.tire if kind is tube else m.bronze, size)
    count = max(5, round(reach / 0.68))
    for i in range(count):
        q = _hang(m, fine, left + reach * (i + 0.5) / count, 0.04 + 0.03 * (i % 3), r, 0.006)
        bulb(q, m.honey if i % 4 else m.rose, m.tire)
    m.solid(0.0, 0.0, -0.08, 2.0 * right, 0.06, 0.05)


def storm(m, q, r, glow, size):
    """A pressure-glass globe held in three crossed hoops, with a ring to grab."""
    a = 0.19 * size
    q.lathe(((-0.1, 0.07 * size), (-0.075, 0.085 * size), (-0.035, 0.06 * size), (0.0, 0.026)), m.brass, 8)
    c = -0.1 - a * 0.94
    q.lathe([(c - a * cos(pi * t), a * sin(pi * t)) for t in (0.12, 0.27, 0.42, 0.58, 0.73, 0.88)], glow, 10)
    g = a + 0.017
    for i in range(2):
        t = pi * i / 2
        ring = [(g * sin(u) * cos(t), g * sin(u) * sin(t), c - g * cos(u)) for u in (pi * (0.08 + 0.84 * k / 6) for k in range(7))]
        q.cable(ring, 0.016, m.bronze, 3, caps=False)
        q.cable([(-x, -y, z) for x, y, z in ring], 0.016, m.bronze, 3, caps=False)
    q.ring(0.0, 0.0, c, g + 0.008, g + 0.008, 0.016, 0.022, m.bronze, 10)
    q.lathe(((c - a - 0.075, 0.012), (c - a - 0.05, 0.05 * size), (c - a + 0.012, 0.07 * size)), m.brass, 8)


def float_(q, coat, trim, size):
    """Blown net float in a cord sling."""
    a = 0.085 * size
    q.lathe([(-a - a * cos(pi * t), a * sin(pi * t)) for t in (0.1, 0.3, 0.5, 0.7, 0.9)], coat, 6)
    q.lathe(((-a - 0.012, a + 0.004), (-a, a + 0.01), (-a + 0.012, a + 0.004)), trim, 6, caps=False)


def pearl(m, length):
    """Few large lanterns in a steady rhythm, with floats strung in between."""
    half = 0.5 * length
    r = Random(f"pearl {length}")
    lead(m, half, HUB, m.tire)
    left, right = _hubs(m, half, m.brass)
    reach = right - left
    main = Slack((left, 0.0, 0.0), (right, 0.0, 0.0), 0.036 * reach + 0.04)
    swag = Slack((left, 0.0, 0.01), (right, 0.0, 0.01), 0.062 * reach + 0.1, 0.14)
    main.draw(m, 0.022, m.tire, 0.6, 5)
    swag.draw(m, 0.012, m.tire, 0.6, 3)
    n = max(3, round(reach / 1.75))
    for i in range(n):
        x = left + reach * (i + 0.5) / n
        big = i % 2 == n // 2 % 2
        q = _hang(m, main, x, 0.12 if big else 0.27, r, 0.013)
        storm(m, q, r, m.warm if i % 4 != 1 else m.white, 1.08 if big else 0.82)
    count = round(1.5 * n)
    for i in range(count):
        x = left + reach * (i + 0.5 + r.uniform(-0.24, 0.24)) / count
        q = _hang(m, swag, x, 0.05 + 0.05 * (i % 3), r)
        float_(q, (m.blue, m.hull, m.blue, m.brass)[i % 4], m.tire, r.uniform(0.75, 1.15))
    m.solid(0.0, 0.0, -0.08, 2.0 * right, 0.06, 0.05)
