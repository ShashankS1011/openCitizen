"""Glazed friezes which stand where the lettering kit sets words.

Same bench as kharis_type.foundry: X runs right, Y up, Z towards the reader. A
word becomes a short run of small glazed tiles on the word's own carrying rail,
a price becomes that many beads. Every tile is a closed solid with a pin to the
rail. The run keeps inside the width and height the word had, so the mounts, the
trade marks and all clearances stay as they were fitted.
"""

from __future__ import annotations

from math import cos, pi, radians, sin
from zlib import crc32

from ..kharis_type import foundry, seals

ACCENT = ("lagoon", "clay", "blue")
SMALL = 0.1  # second lines up to this height become a row of beads


def _lozenge(g, x, y, a, b, depth, coat):
    g.polygon(((x - a, y), (x, y - b), (x + a, y), (x, y + b)), 0.0, depth, coat, chamfer=0.12)


def _chain(g, x, y, half, h, depth, accent, i, n, foot):
    """A band of touching lozenges with a bead where two tiles meet."""
    _lozenge(g, x, y, half, h * 0.27, depth, "slip" if i % 2 else accent)
    if i:
        seals.rivet(g, x - half, y, depth * 0.6, h * 0.075)


def _arches(g, x, y, half, h, depth, accent, i, n, foot):
    """Medina cresting: pointed arches of bronze wire, a glass drop in each."""
    t = 0.5 + 0.5 * cos(pi * (i - (n - 1) / 2) / n)
    top = y + h * (0.12 + 0.36 * t)
    if foot > y:
        top = 2 * y - top
    z = depth * 0.35
    r = max(0.0045, h * 0.04)
    for s in (-1.0, 1.0):
        seals.curve(g, ((x + s * half, foot), (x + s * half * 1.02, foot + (top - foot) * 0.62),
                        (x + s * half * 0.3, foot + (top - foot) * 0.72), (x, top)), z, r, "bronze", 9)
    seals.rivet(g, x, top, z, r * 1.9)
    g.rod((x, top, z), (x, foot + (top - foot) * 0.45, z), r * 0.45, "brass", 5)
    seals.drop(g, x, foot + (top - foot) * 0.4, z, half * 0.6, "slip" if i % 2 else accent, 0.0 if top > foot else 180.0)


def _leaves(g, x, y, half, h, depth, accent, i, n, foot):
    """A sprig: leaves lean out from the middle, alternately up and down."""
    side = 1.0 if x >= 0.0 else -1.0
    up = 1.0 if i % 2 else -1.0
    q = g.place((x, y + up * h * 0.1, 0.0), yaw=-side * up * 38.0)
    b = h * 0.32
    a = min(half * 0.6, b * 0.5)
    pts = [(a * sin(k * pi / 5) * (1 if k <= 5 else 1), -b * cos(k * pi / 5)) for k in range(11)]
    q.polygon(pts[:10], 0.0, depth, accent if i % 4 == 1 else "slip", chamfer=0.1)


def _peaks(g, x, y, half, h, depth, accent, i, n, foot):
    """Woven triangles, point up and point down, like the edge of a kilim."""
    up = 1.0 if i % 2 else -1.0
    a, b = half * 1.35, h * 0.36
    g.polygon(((x - a, y - up * b), (x + a, y - up * b), (x, y + up * b)), 0.0, depth, accent if i % 4 == 2 else ("slip" if i % 2 else "brass"), chamfer=0.1)


KINDS = (_arches, _chain, _leaves, _peaks)
PITCH = (0.66, 0.5, 0.46, 0.62)  # of the height


def title(g, words, width, height, depth, *, face="slip", lip="brass", wall="iron", back=None, stud=False,
          tracking=0.168, leading=1.0, gap=0.36, camber=0.0, crest=0.0, from_top=False):
    """Same call and same answer as foundry.title, with tiles in place of letters."""
    chars = foundry.setting(words, width, height, tracking=tracking, leading=leading, gap=gap)
    seed = crc32(" ".join(words.upper().split()).encode())
    # A high crest over a stall gets arches, a low board a band of tiles.
    kind = 0 if height > 0.15 and back and not callable(back) else 1 + seed % 3
    rail = 0.0 if not back or callable(back) else back[0]
    # Keep to a glaze the sign already has, so its frame and its tiles belong together.
    used = {c: len(g.groups[c]) for c in ACCENT if g.groups.get(c)}
    accent = max(used, key=used.get) if used else ACCENT[(seed >> 5) % 3]
    # Where each word stood.
    spans, k = [], 0
    for word in words.upper().split():
        row = chars[k:k + len(word)]
        k += len(word)
        spans.append((min(x - 0.5 * foundry.size(c) * a for c, x, a, _ in row),
                      max(x + 0.5 * foundry.size(c) * a for c, x, a, _ in row)))
    if len(spans) > 1 and gap <= 0.5:
        spans = [(spans[0][0], spans[-1][1])]
    for lo, hi in spans:
        beads = height < SMALL
        pitch = height * (0.72 if beads else PITCH[kind])
        n = max(3, int((hi - lo) / pitch))
        n -= 1 - n % 2
        half = 0.5 * (hi - lo) / n
        for i in range(n):
            x = lo + half * (2 * i + 1)
            y = -camber * (2.0 * x / width) ** 2 + crest
            if beads:
                if i == n // 2:
                    _lozenge(g, x, y, min(half * 0.9, height * 0.42), height * 0.42, depth, accent)
                else:
                    g.disc((x, y, depth * 0.5), height * (0.2 if i % 2 else 0.13), depth, face if i % 2 else "brass", 10)
            else:
                KINDS[kind](g, x, y, half, height, depth, accent, i, n, rail)
            if back and (beads or kind):
                stop = (y, back(x, y)) if callable(back) else back
                a = (x, y, depth * 0.3)
                if abs(a[1] - stop[0]) + abs(a[2] - stop[1]) > 0.004:
                    g.rod(a, (x, *stop), min(0.006, height * 0.045), wall, 6)
    return chars


def letter(g, ch, width, height, depth, face="slip", lip="brass", wall="iron", double=False):
    """A figure becomes that many beads, a single letter a small eight-point star."""
    if ch.isdigit():
        n = int(ch)
        r = height * (0.15 if n < 4 else 0.125)
        ring = height * (0.0 if n == 1 else 0.24 if n < 4 else 0.31)
        for i in range(n):
            a = radians(90.0 + 360.0 * i / n)
            g.disc((ring * cos(a), ring * sin(a), depth * 0.5), r, depth, face, 10)
        return
    for turn in (0.0, 45.0):
        q = g.place(yaw=turn)
        a = height * 0.29
        q.polygon(((-a, -a), (a, -a), (a, a), (-a, a)), 0.0, depth * (1.0 if turn else 0.94), face, chamfer=0.1)
    g.disc((0.0, 0.0, depth), height * 0.13, depth * 0.5, lip, 10)
