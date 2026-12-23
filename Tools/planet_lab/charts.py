#!/usr/bin/env python3
"""charts.py <places log or list>...: draws up PlanetChartTable.inl, the ground every group of settlements brings along.

Reads "[planet-site] world x y z radius blend height grade ..." rows (a game log) or the same without the mark.
Places whose surroundings would touch share one chart, so that no ground belongs to two."""
import math, re, sys
KIND = {2: ("Earthlike", 42, 640000.), 16: ("Desert", 73, 380000.), 17: ("Alpine", 79, 210000.), 18: ("Ocean", 89, 510000.), 1: ("Volcanic", 53, 260000.)}
CLEAR, EASE = 4000., 18000.
OUT = "Source/PlanetCore/Private/Core/PlanetChartTable.inl"
found = {}
for path in sys.argv[1:]:
    for line in open(path, errors="replace"):
        if "[planet-site]" in line: line = line.split("[planet-site]")[1]
        elif path.endswith(".log"): continue
        f = line.split()
        if len(f) < 8 or int(f[0]) not in KIND: continue
        w, d = int(f[0]), tuple(map(float, f[1:4]))
        size = math.sqrt(sum(x * x for x in d)); d = tuple(x / size for x in d)
        reach = float(f[4]) + 1.25 * float(f[5])
        if int(f[7]): reach = max(reach, 8950.) # a city's terraces and pads
        name = line.split("|")[1].strip() if "|" in line else ""
        key = (w, *(round(x, 7) for x in d))
        found[key] = (d, max(reach, found[key][1] if key in found else 0.), name or (found[key][2] if key in found else ""))
found[(2, "valley")] = ((0.878127888489217, 0.07035735322302682, -0.4732243171107328), 22000., "the home valley")
rows = []
for w, (kind, seed, r) in KIND.items():
    groups = [[p] for k, p in found.items() if k[0] == w]
    apart = lambda a, b: 2. * math.asin(min(1., .5 * math.dist(a, b))) * r
    def chart(g):
        mid = next((p for p in g if p[2] == "the home valley"), max(g, key=lambda p: p[1]))
        return mid[0], max(apart(mid[0], p[0]) + p[1] for p in g)
    again = True
    while again:
        again = False
        for i in range(len(groups)):
            for j in range(i):
                (a, ra), (b, rb) = chart(groups[i]), chart(groups[j])
                if apart(a, b) < ra + rb + 2.04 * (CLEAR + EASE):
                    groups[j] += groups.pop(i); again = True; break
            if again: break
    for g in groups:
        d, reach = chart(g)
        rows.append(f"    {{EPlanetTerrainKind::{kind}, {seed}u, {d[0]:.15f}, {d[1]:.15f}, {d[2]:.15f}, {math.ceil(reach / 10.) * 10:.1f}}}, // {len(g)}: " + ", ".join(sorted({p[2] for p in g if p[2]}))[:90])
    print(kind, sum(map(len, groups)), "places,", len(groups), "charts, widest", round(max((chart(g)[1] for g in groups), default=0.) / 1000, 1), "km")
open(OUT, "w").write("// Written by Tools/planet_lab/charts.py; do not edit by hand.\n" + "\n".join(rows) + "\n")
