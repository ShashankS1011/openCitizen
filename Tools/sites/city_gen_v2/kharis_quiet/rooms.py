"""The seven fittings of Mos Karris rooms which had words, built with small inlays instead.

Run as a module. The kharis_craft pieces are made exactly as before; only the
call which set a word draws a picture of the same width and height. (The date stall
has its picture from the kharis_type set, see build.)
"""

from __future__ import annotations

import argparse
from hashlib import sha256
import json
from math import cos, pi, sin
from pathlib import Path
from unittest.mock import patch

from ..kharis_craft import craft
from ..kharis_craft.craft import prism
from ..kharis_craft.build import KIT as CRAFT, pieces

NAMES = ("oasis", "refuge", "brass", "notes", "shifts", "receiver", "survey")
PREFIX, QUIET = "kh01_", "kh01_quiet_"
HERE = CRAFT.with_name("kharis_quiet_rooms")
DOC, SCHEMA, FOLDER = "kharis_quiet_rooms_manifest.json", "mos_karran_quiet_rooms_v1", "/Game/Art/Modular/KharisCraft"
D = 0.009  # how far an inlay stands off the board


def lozenge(q, x, y, a, b, mat, d=D):
    prism(q, [(x - a, y), (x, y - b), (x + a, y), (x, y + b)], -0.002, d, mat)


def bead(q, x, y, r, mat, d=D):
    q.drum(x, y, -0.002, r, r, d, mat, 12)


def almond(q, x, y, a, b, turn, mat):
    """A pointed leaf or nut, long axis turned from upright."""
    side = [(a * sin(pi * k / 6), -b * cos(pi * k / 6)) for k in range(7)]
    pts = side + [(-u, v) for u, v in side[-2:0:-1]]
    c, s = cos(turn), sin(turn)
    prism(q, [(x + u * c - v * s, y + u * s + v * c) for u, v in pts], -0.002, D, mat)


def frond(p, q, w, h, mat):
    """A tamarind leaf: pairs of small leaflets along one stem."""
    q.box(0.0, 0.0, 0.001, w, h * 0.045, 0.006, p.bronze)
    n = 13
    for i in range(n):
        x = w * ((i + 0.5) / n - 0.5)
        k = 0.42 * (1.0 - 0.45 * abs(2.0 * i / (n - 1) - 1.0) ** 2)
        for s in (-1.0, 1.0):
            almond(q, x + s * 0.008, s * h * k * 0.62, h * 0.12, h * k * 0.52, -s * 0.38, mat if i % 4 != 2 else p.bronze)


def orchard(p, q, w, h, mat):
    """Round figs and pointed almonds in turn."""
    n = 11
    for i in range(n):
        x = w * ((i + 0.5) / n - 0.5)
        if i % 2:
            almond(q, x, 0.0, h * 0.2, h * 0.42, 0.5, mat)
        else:
            bead(q, x, -h * 0.05, h * 0.3, p.bronze)
            bead(q, x, h * 0.3, h * 0.09, mat)


def water(p, q, w, h, mat):
    """Two ripples of small lozenges."""
    n = 17
    for i in range(n):
        x = w * ((i + 0.5) / n - 0.5)
        y = h * 0.2 * sin(2.0 * pi * i / 4.0)
        lozenge(q, x, y + h * 0.22, w * 0.42 / n, h * 0.13, mat)
        lozenge(q, x, y - h * 0.22, w * 0.42 / n, h * 0.13, p.blue)


def beads(p, q, w, h, mat):
    """One tile in the middle of a string of beads."""
    n = 9
    for i in range(n):
        x = w * ((i + 0.5) / n - 0.5)
        if i == n // 2:
            lozenge(q, x, 0.0, w * 0.42 / n, h * 0.48, mat)
        else:
            bead(q, x, 0.0, h * (0.2 if i % 2 else 0.12), mat if i % 2 else p.bronze)


def day(p, q, w, h, mat):
    """The sun between two short rules."""
    bead(q, 0.0, 0.0, h * 0.24, mat)
    for i in range(8):
        a = pi * i / 4.0
        bead(q, h * 0.41 * cos(a), h * 0.41 * sin(a), h * 0.065, mat)
    for s in (-1.0, 1.0):
        q.box(s * w * 0.3, 0.0, 0.002, w * 0.3, h * 0.1, 0.007, mat)
        lozenge(q, s * w * 0.48, 0.0, w * 0.02, h * 0.16, mat)


def road(p, q, w, h, mat):
    """Two houses and the steps between them."""
    for s in (-1.0, 1.0):
        x = s * w * 0.42
        prism(q, [(x - h * 0.3, -h * 0.4), (x + h * 0.3, -h * 0.4), (x + h * 0.3, h * 0.1), (x, h * 0.45), (x - h * 0.3, h * 0.1)], -0.002, D, mat)
    for i in range(7):
        bead(q, w * 0.64 * (i / 6.0 - 0.5), -h * 0.1 + h * 0.16 * (-1) ** i, h * 0.1, mat)


def pulse(p, q, w, h, mat):
    """Bars which rise and fall like a call on the set."""
    n = 15
    for i in range(n):
        k = 0.12 + 0.88 * abs(sin(1.9 * i)) * sin(pi * (i + 0.5) / n)
        q.box(w * ((i + 0.5) / n - 0.5), 0.0, 0.002, w * 0.4 / n, h * k, 0.007, mat)


def needle(p, q, w, h, mat):
    """A compass needle lying on a scale."""
    prism(q, [(-w * 0.28, 0.0), (0.0, -h * 0.26), (0.0, h * 0.26)], -0.002, D, p.bronze)
    prism(q, [(w * 0.28, 0.0), (0.0, h * 0.26), (0.0, -h * 0.26)], -0.002, D, mat)
    for s in (-1.0, 1.0):
        for i in range(4):
            q.box(s * w * (0.33 + 0.05 * i), 0.0, 0.002, w * 0.012, h * (0.7 if i == 3 else 0.35), 0.007, mat)


PICTURES = {
    "TAMARIND": frond, "FIG AND ALMOND": orchard, "SOUTH OASIS": water, "KARRIS": beads,
    "DAY SHIFT": day, "IN TRANSIT": road, "SIGNAL": pulse, "NORTH": needle,
}


def draw(part, words, x, y, z, width, height, slot):
    if part.flip:
        raise ValueError("An inlay must face the reader")
    PICTURES[words](part, part.elevation(x, y, z), width, height, slot)


def make(name, quiet=True):
    piece = craft.piece()
    if quiet:
        piece.mesh.lettering_style = "none"  # a word which slips past would fail
        with patch.object(craft.Part, "text", draw):
            dict(pieces())[name](piece)
    else:
        dict(pieces())[name](piece)
    return piece


def build(directory, quiet=True):
    rows, head = [], QUIET if quiet else PREFIX
    for name in NAMES:
        row, = make(name, quiet).export(head + name, directory)
        row["signature"] = sha256((directory / f"{head}{name}.glb").read_bytes()).hexdigest()
        row["moving"] = False
        rows.append(row)
    return rows


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("directory", type=Path, nargs="?", default=HERE)
    cli.add_argument("--letters", action="store_true", help="build them as they are today, to compare")
    args = cli.parse_args()
    rows = build(args.directory, not args.letters)
    old = {r["id"]: r for r in json.loads((CRAFT / "kharis_craft_manifest.json").read_text())["parts"]}
    for r in rows:
        o = old[PREFIX + r["id"].rsplit("_", 1)[1]]
        if r["materials"] != o["materials"] or any(r[k] != o[k] for k in ("glass", "collision_triangles") if k in o):
            raise ValueError(f"{r['id']} is not a plain replacement")
        print(r["id"], "same as installed" if r["signature"] == o["signature"] else f"{o['triangles']} -> {r['triangles']} triangles")
    if not args.letters:
        (args.directory / DOC).write_text(json.dumps(dict(schema=SCHEMA, folder=FOLDER, parts=rows), indent=2) + "\n")


if __name__ == "__main__":
    main()
