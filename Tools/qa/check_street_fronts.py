#!/usr/bin/env python3
"""Which side do the stalls, lockers, booths, benches and cafe tables of a town turn to their walk, and is there room before it?
Follows SpaceStreetFronts.h: what stands with its back to the walk is turned, but not where the front would then have less than 80 cm
clear (and had more before), where the piece would stand in its neighbour, or where those who queue would come to stand off the paving.
check_street_fronts.py [--table]    --table: the lines for Stays[] in the header. Ends with 1 if the header's own list is not the right one."""
import json, math, re, sys
from pathlib import Path
from check_paving_clear import PAVING, ROOT, sizes

HEADER = (ROOT / "Source/SpaceGame/Private/SpaceStreetFronts.h").read_text()
KINDS = re.findall(r'TEXT\("(\w+)"\)', re.search(r"Known\[\] = \{(.*?)\};", HEADER, re.S)[1])
TOWNS = re.findall(r'TEXT\("(\w+)"\)', re.search(r"Towns\[\] = \{(.*?)\};", HEADER, re.S)[1])
STAYS = {(t, float(x), float(y)) for t, x, y in re.findall(r'\{TEXT\("(\w+)"\), (-?[\d.]+), (-?[\d.]+)\}', HEADER)}
# Ground, and what hangs overhead: their boxes are not what one walks into.
OPEN = PAVING + ["junction", "dirt_track", "promenade_quay", "cable_festoon"]
SIZE = sizes()


def quad(i, x0, y0, x1, y1, yaw):
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    return [(i[2] + x * c - y * s, i[3] + x * s + y * c) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]


def overlap(P, Q):
    best = 1e9
    for A in (P, Q):
        for k in range(4):
            nx, ny = A[(k + 1) % 4][1] - A[k][1], A[k][0] - A[(k + 1) % 4][0]; n = math.hypot(nx, ny) or 1
            p, q = [(x * nx + y * ny) / n for x, y in P], [(x * nx + y * ny) / n for x, y in Q]
            best = min(best, min(max(p), max(q)) - max(min(p), min(q)))
    return best


def inside(p, Q):
    s = [(Q[(k + 1) % 4][0] - Q[k][0]) * (p[1] - Q[k][1]) - (Q[(k + 1) % 4][1] - Q[k][1]) * (p[0] - Q[k][0]) for k in range(4)]
    return min(s) >= 0 or max(s) <= 0


def town(key):
    d = json.load(open(ROOT / f"Content/Places/{key}.json")); ids = d["block_part_ids"]
    rows = [(str(ids[i[0]]), i) for i in d["instances"]]
    walks = [w.get("points") or w.get("waypoints") if isinstance(w, dict) else w for w in (d.get("walk_paths") or d.get("walks") or [])]
    floors = [quad(i, *SIZE[m][0][:2], *SIZE[m][1][:2], i[5]) for m, i in rows if m in SIZE and any(k in m for k in PAVING)]
    yaw = {n: i[5] for n, (_, i) in enumerate(rows)}

    def state(n, turn):
        m, i = rows[n]; lo, hi = SIZE[m]; front = lo[1]
        ahead, body = quad(i, lo[0] + .15, front - .8, hi[0] - .15, front - .02, turn), quad(i, lo[0] + .1, lo[1] + .1, hi[0] - .1, hi[1] - .1, turn)
        free, into, by = .8, 0., ""
        for k, (other, j) in enumerate(rows):
            if k == n or other not in SIZE or any(o in other for o in OPEN) or math.hypot(j[2] - i[2], j[3] - i[3]) > 40: continue
            l, h = SIZE[other]; up = j[4] - i[4]
            if up + h[2] < .3 or up + l[2] > 1.9: continue
            box = quad(j, l[0], l[1], h[0], h[1], yaw[k])
            gap = .8 - max(0., overlap(ahead, box))
            if gap < free - .01: free, by = gap, other
            into = max(into, overlap(body, box))
        c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        stand = sum(any(inside((i[2] + x * c - (front - .9) * s, i[3] + x * s + (front - .9) * c), q) for q in floors) for x in (lo[0] * .5, 0, hi[0] * .5))
        return free, into, stand, by

    known, turned = 0, []
    for n, (m, i) in enumerate(rows):
        if not any(k in m for k in KINDS): continue
        known += 1; best = (1e9, 0, 0)
        for w in walks:
            for p, q in zip(w, w[1:]):
                dx, dy = q[0] - p[0], q[1] - p[1]; u = max(0, min(1, ((i[2] - p[0]) * dx + (i[3] - p[1]) * dy) / (dx * dx + dy * dy or 1)))
                gx, gy = p[0] + dx * u - i[2], p[1] + dy * u - i[3]; best = min(best, (math.hypot(gx, gy), gx, gy))
        a = math.radians(i[5])
        if 1 <= best[0] <= 9 and (math.sin(a) * best[1] - math.cos(a) * best[2]) / best[0] < -.5: turned.append(n); yaw[n] = i[5] + 180
    back = []
    while True:
        # The worst one first: two that face each other are often mended by turning one back.
        worst = (0., None, "")
        for n in turned:
            now, was = state(n, yaw[n]), state(n, yaw[n] - 180)
            why = [(was[0] - now[0], f"{now[0] * 100:.0f} cm clear before it: {now[3]}") if now[0] < .79 and now[0] < was[0] - .005 else (0, ""),
                   (now[1] - was[1], f"{now[1] * 100:.0f} cm into its neighbour") if now[1] > max(.1, was[1] + .1) else (0, ""),
                   ((was[2] - now[2]) * .3, "queue off the paving") if now[2] < was[2] else (0, "")]
            worst = max(worst, (max(why)[0], n, max(why)[1]), key=lambda x: x[0])
        if worst[1] is None: break
        n = worst[1]; turned.remove(n); yaw[n] -= 180; back.append((key, round(rows[n][1][2], 1), round(rows[n][1][3], 1), rows[n][0], worst[2]))
    left = [(rows[n][0], round(rows[n][1][2], 1), round(rows[n][1][3], 1), s) for n in turned for s in [state(n, yaw[n])] if s[0] < .79]
    off = sum(state(n, yaw[n])[2] == 0 for n in turned)
    return known, turned, back, left, off


def main():
    right = set()
    for key in TOWNS:
        known, turned, back, left, off = town(key); right |= {b[:3] for b in back}
        if "--table" in sys.argv:
            for b in back: print(f'\t\t\t{{TEXT("{b[0]}"), {b[1]}, {b[2]}}}, // {b[3].split("_", 1)[1]}: {b[4]}')
            continue
        print(f"{key}: {known} with a front, {len(turned)} turned, {len(back)} left as planned; of the turned {len(left)} still tight before (as they were), {off} with nobody's place before them paved (neither side is)")
        for l in left: print("   tight:", l[0], l[1], l[2], f"{l[3][0] * 100:.0f} cm to", l[3][3])
    if "--table" in sys.argv: return 0
    for s in sorted(right - STAYS): print("missing in Stays[]:", s)
    for s in sorted(STAYS - right): print("not needed in Stays[]:", s)
    return 1 if right != STAYS else 0


if __name__ == "__main__": sys.exit(main())
