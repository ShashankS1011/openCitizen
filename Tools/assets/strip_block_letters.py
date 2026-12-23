#!/usr/bin/env python3
"""Takes the raised block letters off finished ship models: names on the hull, bow numbers, words on decks and walls.

A letter is found by its make: one connected piece on a grid of 5 by 7 square cells. Strokes that stand alone (a dash, the
top of a T) go when they lie in the row of a word on the same grid. Everything else in the model stays as it is.

  python3 Tools/assets/strip_block_letters.py [--check] [--taller 0.12] [--out FILE] MODEL.glb
"""
from __future__ import annotations

import argparse
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from calm_worn_faces import calm, load, save

PLAIN = {"hull_primary", "hull_accent", "decal_dark", "pad_paint", "hazard", "sign_glow", "tarmac_paint", "strip_blue"}


def pieces(place, tri):
    _, spot = np.unique(np.round(place, 4), axis=0, return_inverse=True)
    spot = spot.reshape(-1)[tri]
    head = np.arange(spot.max()+1)

    def top(i):
        while head[i] != i:
            head[i] = head[head[i]]
            i = head[i]
        return i
    for a, b, c in spot:
        a = top(a)
        head[top(b)] = a
        head[top(c)] = a
    return np.unique([top(i) for i in spot[:, 0]], return_inverse=True)[1]


def plane(points):
    """Which way a thin piece faces: the direction most of its surface has."""
    a, b, c = points[0::3], points[1::3], points[2::3]
    way = np.cross(b-a, c-a)
    size = np.linalg.norm(way, axis=1)
    way /= np.maximum(size, 1e-12)[:, None]
    return way[np.argmax([size[np.abs(way @ w) > .999].sum() for w in way])]


def grid(points):
    """Tries the direction most of the surface has, then the thinnest: deep letters have more edge than face."""
    spots = np.unique(np.round(points, 4), axis=0)
    return on_grid(points, plane(points)) or on_grid(points, np.linalg.svd(spots-spots.mean(0), full_matrices=False)[2][2])


def on_grid(points, out):
    """(cell, right, up) if the piece is a letter of 5 by 7 cells or a narrower one, else None."""
    spots = np.unique(np.round(points, 4), axis=0)
    if len(spots) < 12:
        return None
    # The edges of the cells give the two directions.
    ways = {}
    for i in range(len(points)//3):
        a, b, c = points[3*i:3*i+3]
        for w in (b-a, c-b, a-c):
            n = np.linalg.norm(w)
            if n > 1e-4 and abs(w @ out) < .02*n:
                w = w/n
                key = next((k for k in ways if abs(np.dot(k, w)) > .9995), None)
                if key is None:
                    key = tuple(w)
                ways[key] = ways.get(key, 0.)+n
    if len(ways) < 2:
        return None
    first = np.array(max(ways, key=ways.get))
    second = np.cross(out, first)
    if not any(abs(np.dot(k, second)) > .999 for k in ways):
        return None
    for up, right in ((first, second), (second, first)):
        v, u = spots @ up, spots @ right
        high, wide = np.ptp(v), np.ptp(u)
        cell = high/7.
        if cell < 1e-3 or not any(abs(wide-k*cell) < .06*cell for k in (3, 4, 5)):
            continue
        # (some strokes are cut at half a cell)
        offs = [np.abs((x-x.min())/cell*2.-np.round((x-x.min())/cell*2.)).max()*.5 for x in (u, v)]
        rows = len(np.unique(np.round((v-v.min())/cell)))
        if max(offs) < .06 and rows >= 3 and np.ptp(spots @ out) < 1.2*cell:
            return cell, right, up, out
    return None


def letters(place, tri, taller):
    """Twice: as the pieces are, then with strokes joined that only touch at a corner (the 1, 2 and 4 are made so)."""
    piece = pieces(place, tri)
    hit, n, notes = _letters(place, tri, piece, taller)
    for largest in (9., 1.9):               # (a number can touch the painted square it stands beside)
        rest = np.where(~hit)[0]
        if len(rest):
            joined = np.unique(touching(place, tri[rest], piece[rest], largest), return_inverse=True)[1]
            more, m, also = _letters(place, tri[rest], joined, taller)
            hit[rest[more]] = True
            n, notes = n+m, notes+also
    return hit, n, notes


def touching(place, tri, piece, largest):
    """Small pieces whose bounds meet within three millimetres count as one."""
    ids, piece = np.unique(piece, return_inverse=True)
    corner = place[tri]
    low, high = np.full((len(ids), 3), 1e9), np.full((len(ids), 3), -1e9)
    for k in range(3):
        np.minimum.at(low, piece, corner[:, k])
        np.maximum.at(high, piece, corner[:, k])
    small = np.where((np.bincount(piece) <= 200) & ((high-low).max(1) < largest))[0]
    small = small[np.argsort(low[small, 0])]
    head = np.arange(len(ids))

    def top(i):
        while head[i] != i:
            head[i] = head[head[i]]
            i = head[i]
        return i
    for n, i in enumerate(small):
        end = np.searchsorted(low[small, 0], high[i, 0]+.003, side="right")
        near = small[n+1:end]
        for j in near[((low[near] <= high[i]+.003) & (high[near] >= low[i]-.003)).all(1)]:
            head[top(j)] = top(i)
    return np.array([top(i) for i in range(len(ids))])[piece]


def _letters(place, tri, piece, taller):
    count = np.bincount(piece)
    corner = place[tri]
    order = np.argsort(piece, kind="stable")
    starts = np.r_[0, np.cumsum(count)]
    gone, found, low, high = np.zeros(len(count), bool), [], [], []
    for i in range(len(count)):
        points = corner[order[starts[i]:starts[i+1]]].reshape(-1, 3)
        low.append(points.min(0))
        high.append(points.max(0))
        if count[i] < 36 or count[i] > 400:
            continue
        got = grid(points)
        if got and got[0]*7. >= taller:
            gone[i] = True
            found.append((i, got))
    middle = (np.array(low)+np.array(high))*.5
    reach = np.linalg.norm(np.array(high)-np.array(low), axis=1)
    # (from letter to letter: a word's own strays, at most two letters away in its row)
    for i, (cell, right, up, out) in found:
        near = np.where(~gone & (count <= 96) & (reach < 9.*cell))[0]
        for j in near:
            d = middle[j]-middle[i]
            if abs(d @ out) < cell and abs(d @ up) < 3.6*cell and abs(d @ right) < 13.*cell:
                points = corner[order[starts[j]:starts[j+1]]].reshape(-1, 3)
                a, b = np.ptp(points @ right)/cell, np.ptp(points @ up)/cell
                if max(abs(a-round(a)), abs(b-round(b))) < .06 and round(a) >= 1 and round(b) >= 1:
                    gone[j] = True
    return gone[piece], len(found), [(middle[i], g[0]*7.) for i, g in found]


def strip(path, out, taller, slots_of=PLAIN):
    doc, data, arrays = load(path)
    total, notes = 0, []
    for mesh in doc["meshes"]:
        for prim in mesh["primitives"]:
            name = doc["materials"][prim["material"]]["name"]
            if name not in slots_of:
                continue
            slots, place = prim["attributes"], arrays[prim["attributes"]["POSITION"]].astype(float)
            tri = arrays[prim["indices"]].astype(np.int64).reshape(-1, 3)
            hit, n, where = letters(place, tri, taller)
            if not hit.any():
                continue
            total += n
            notes += [(name, *w) for w in where]
            kept, tri = np.unique(tri[~hit], return_inverse=True)
            for index in set(slots.values()):
                arrays[index] = arrays[index][kept]
            box = doc["accessors"][slots["POSITION"]]
            box["min"], box["max"] = arrays[slots["POSITION"]].min(0).tolist(), arrays[slots["POSITION"]].max(0).tolist()
            wide = len(kept) > 65535
            doc["accessors"][prim["indices"]]["componentType"] = 5125 if wide else 5123
            arrays[prim["indices"]] = tri.reshape(-1, 1).astype("<u4" if wide else "<u2")
    if out and total:
        save(out, doc, data, arrays)
    return total, notes


def finish(path):
    """For the ships' builders, after the export: no letters on the hull, no chips all over flat plates."""
    strip(Path(path), Path(path), .12)
    calm(Path(path), Path(path))


def finish_place(path):
    """For a base's builder: no numbers painted on the ground. The names over its doors stay, they are signs."""
    strip(Path(path), Path(path), .12, {"tarmac_paint", "pad_paint"})
    calm(Path(path), Path(path))


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("models", nargs="+", type=Path)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--taller", type=float, default=.12, help="letters lower than this (metres) stay")
    parser.add_argument("--out", type=Path, help="write one model here instead of over itself")
    args = parser.parse_args()
    for path in args.models:
        total, notes = strip(path, None if args.check else args.out or path, args.taller)
        print(f"{path}: {total} letters")
        if args.check:
            for name, at, tall in notes:
                print(f"   {name:13s} {tall:5.2f} m at {at.round(2)}")


if __name__ == "__main__":
    main()
