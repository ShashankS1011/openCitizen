"""Clumps of merged crowns for the woods beyond the single trees: make_far_woods.py <raw folder> <stands.txt> <out folder> [kinds]

A clump is a square cut out of a wood that really stands on Arden (Tools/planet_lab/more/stand_dump.cpp): the same trees with the same heights, crowns and
gaps. Each tree keeps a random share of its leaves, drawn as much larger as they are fewer, so that crown, cover and light stay what they were (Cook,
Halstead, Planck and Ryu, "Stochastic simplification of aggregate detail", 2007), and its trunk. Colour and light and dark are those of the far tree,
wild_plant.hlsl with far = 1, written into the points: a tree and the clump that takes its place are the same to the eye. Sides are cut open: at a
wood's edge one sees trunks and the dark between them. For slopes the squares are sheared, so the trees stay upright.
Needs numpy. Runs on the build server; import_far_woods.py brings the result into the game."""
import json
import math
import sys
from pathlib import Path

import numpy as np

PIECE = 27.35  # metres; 9 to the edge of a stand node on the world of 640 km, 7 on that of 1000 km
# Pieces to an edge; triangles for a grown tree and for the least; the widest leaf, in crowns; and how much larger they are than their share: measured, so
# that seen from above and from the side each covers as much as the wood of single leaves does (few large ones lie over one another more by chance).
SIZES = {"near": (1, 78, 4, .70, 1.25), "mid": (2, 30, 4, .95, 1.60), "far": (4, 13, 3, 1.25, 2.10)}
SLOPES = (0, 10, 20, 30)
WOODS = ("Norway_Spruce", "English_Oak", "Hornbeam", "Common_Hazel", "Utah_Juniper", "European_Beech")
# Mean colour of the leaves as the game shows them (measured from the scans over the cut-out leaf, with their tint), and FarShade of build_wild_plants.py.
LEAF = np.array([[.079, .074, .025], [.108, .121, .036], [.062, .083, .004], [.072, .089, .012], [.150, .125, .070], [.033, .044, .007]])
SHADE = np.array([.56, .64, .70, .74, .66, .62])
BARK = np.array([.070, .056, .045])
STEM = (0.0165, 0.027, 0.027, 0.020, 0.050, 0.022)
rng = np.random.default_rng(7)


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def raw(folder, name):
    with open(folder / (name + ".bin"), "rb") as f:
        h = json.loads(f.readline())
        v = np.fromfile(f, np.float32, 3 * h["v"]).reshape(-1, 3)
        np.fromfile(f, np.float32, 2 * h["uv"])
        t = np.fromfile(f, np.int32, 3 * h["t"]).reshape(-1, 3)
        m = np.fromfile(f, np.int16, h["m"])
    leafy = np.array(["Foliage" in s or "Leaf" in s for s in h["slots"]])
    return v, t, m, leafy


def leaves(v, t, keep, most):
    """Points spread over these triangles by their size, with the way each faces, and the area of all of them."""
    t = t[keep]
    a, b, c = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]
    n = np.cross(b - a, c - a)
    area = .5 * np.linalg.norm(n, axis=1)
    total = float(area.sum())
    if total <= 0:
        return np.zeros((0, 3)), np.zeros((0, 3)), 0.
    pick = rng.choice(len(t), most, p=area / area.sum())
    r = np.sqrt(rng.random(most))[:, None]; s = rng.random(most)[:, None]
    return a[pick] * (1 - r) + b[pick] * r * (1 - s) + c[pick] * r * s, n[pick] / np.maximum(2 * area[pick], 1e-9)[:, None], total


def turned(q, v):
    x, y, z, w = q
    u = np.array([x, y, z])
    return v + 2 * np.cross(u, np.cross(u, v) + w * v)


def tree_points(folder, name):
    """6000 leaves of one tree, in metres from its foot, and its leaf area in square metres."""
    v, t, m, leafy = raw(folder, name)
    own = leafy[m] if len(leafy) else np.zeros(len(m), bool)
    sets = [leaves(v, t, own, 3000)]
    twigs = json.loads((folder / (name + ".json")).read_text())
    cache = {}
    for at in twigs["at"]:
        part = twigs["parts"][at[0]]
        if part not in cache:
            pv, pt, pm, pl = raw(folder, part)
            cache[part] = leaves(pv, pt, pl[pm], 400)
        p, n, area = cache[part]
        if area <= 0:
            continue
        q, move, big = at[1:5], np.array(at[5:8]), np.array(at[8:11])
        sets.append((turned(q, p * big) + move, turned(q, n), area * float(np.prod(np.abs(big)) ** (2 / 3))))
    whole = sum(s[2] for s in sets)
    points, facing = [], []
    for p, n, area in sets:
        k = rng.binomial(6000, min(1., area / whole)) if whole > 0 else 0
        if k and len(p):
            i = rng.integers(0, len(p), k); points.append(p[i]); facing.append(n[i])
    P = np.concatenate(points) * .01
    return P, np.concatenate(facing), whole * 1e-4, float(np.percentile(P[:, 2], 99.8))


def stands(path):
    out = []
    for line in open(path):
        w = line.split()
        if w[0] == "node":
            out.append((float(w[1]), float(w[2]), []))
        else:
            out[-1][2].append([float(x) for x in w])
    return [(share, edge, np.array(rows)) for share, edge, rows in out]


def clump(models, trees, edge, many, least=3, widest=.62, more=1.):
    """Triangles for these trees (columns of stand_dump, places from the middle of the square)."""
    P, N, C, A = [], [], [], []
    for kind, x, y, height, crown, yaw, lot, dead in trees:
        kind = int(kind); own = models.get(kind) or models[2]
        lots = np.random.default_rng(int(lot) * 6 + kind)
        rand, group = lots.random(2)
        model = min(own, key=lambda m: abs(math.log(height / m[3])) + .15 * lots.random())
        tall = height / model[3]
        size = min(1.25, max(.12, (height * crown) / 65.))
        k = max(least, int(round(many * size)))
        c, s = math.cos(yaw), math.sin(yaw)
        wide = tall * (.90 + .22 * rand)
        if not dead:
            i = lots.integers(0, len(model[0]), k)
            if k < 200:  # (well apart from one another, or by chance they leave half the crown bare)
                some = lots.integers(0, len(model[0]), 5 * k); q = model[0][some]; i = np.empty(k, int); i[0] = some[0]; near = ((q - q[0]) ** 2).sum(1)
                for g in range(1, k):
                    j = int((near * (.35 + .65 * lots.random(len(near)))).argmax()); i[g] = some[j]; near = np.minimum(near, ((q - q[j]) ** 2).sum(1))
            p = model[0][i] * [wide, wide, tall]
            p = np.stack([p[:, 0] * c - p[:, 1] * s, p[:, 0] * s + p[:, 1] * c, p[:, 2]], 1)
            up = np.clip(p[:, 2] / height, 0, 1)
            ball = p * [1, 1, 0] / (.20 * height); ball[:, 2] += .25 + 1.3 * up * up
            ball /= np.linalg.norm(ball, axis=1)[:, None]
            # How much of the sky's half one leaf now stands for: the leaf area of the tree over the leaves that are kept, a little less where they would
            # reach out of the crown.
            face = ball * .8 + lots.normal(size=(k, 3)) * .55; face /= np.linalg.norm(face, axis=1)[:, None]
            area = min(model[2] * wide * tall, 6.0 * math.pi * crown * crown) * more / k
            side = math.sqrt(area / .433) * (1.0 - .25 * lots.random(k))
            side = np.minimum(side, widest * crown + .25)
            a = np.cross(face, lots.normal(size=(k, 3))); a /= np.maximum(np.linalg.norm(a, axis=1), 1e-6)[:, None]
            b = np.cross(face, a)
            roof = smooth(.12, .90, up)
            tone = LEAF[kind] * (.86 + .26 * (rand * 7.13 % 1)) * (1 + (np.array([1.16, 1.03, .74]) - 1) * .55 * (rand * 7.13 % 1) * group) * SHADE[kind] * (.62 + .76 * (rand * 3.77 % 1))
            for ang in (0., 2.0944, 4.18879):
                q = p + (a * math.cos(ang) + b * math.sin(ang)) * (side * .577)[:, None]
                q[:, 2] = np.maximum(q[:, 2], .04 * height)
                P.append(q + [x, y, 0]); N.append(face * .2 + ball * .8); A.append(up)
                C.append(tone[None] * (.26 + .86 * roof)[:, None])
        # The trunk goes down into the ground, for slopes; three sides.
        r = .5 * STEM[kind] * height * 1.1; top = (.78 if not dead else .92) * height
        ring = [np.array([math.cos(yaw + q * 2.0944), math.sin(yaw + q * 2.0944), 0.]) for q in range(3)]
        if many >= 20:
            for q in range(3):
                u, w = ring[q], ring[(q + 1) % 3]; out = (u + w) / np.linalg.norm(u + w)
                quad = [u * r + [0, 0, -3.], w * r + [0, 0, -3.], (u + w) * .1 * r + [0, 0, top]]
                for corner in quad:
                    P.append((corner + [x, y, 0])[None]); N.append(out[None]); A.append(np.array([max(0., corner[2] / height)]))
                    C.append((BARK * (.55 if not dead else 1.1) * (.8 + .4 * rand))[None])
    return P, N, C, A


def finish(P, N, C, A, slope):
    """Corners in threes. Each call of clump() added its three corners one after the other, so they are woven together here."""
    p, n, c, a = [], [], [], []
    i = 0
    while i < len(P):
        three = P[i:i + 3]
        p.append(np.stack(three, 1).reshape(-1, 3)); n.append(np.stack(N[i:i + 3], 1).reshape(-1, 3)); c.append(np.stack(C[i:i + 3], 1).reshape(-1, 3)); a.append(np.stack(A[i:i + 3], 1).reshape(-1))
        i += 3
    p = np.concatenate(p); n = np.concatenate(n); c = np.concatenate(c); a = np.concatenate(a)
    p[:, 2] -= p[:, 0] * math.tan(math.radians(slope))  # (downhill lies along +X)
    # The corners run round the way the leaf faces.
    t = p.reshape(-1, 3, 3); w = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); wrong = (w * n.reshape(-1, 3, 3)[:, 0]).sum(1) < 0
    for q in (p, n, c):
        r = q.reshape(-1, 3, 3); r[wrong] = r[wrong][:, [0, 2, 1]]
    return p, n / np.linalg.norm(n, axis=1)[:, None], c, a


def roof_over(rows, x0, y0, edge):
    """The share of a square that crowns stand over, those of its neighbours included; crowns over one another count once."""
    s = (np.arange(40) + .5) / 40 * edge - edge / 2
    gx, gy = np.meshgrid(x0 + s, y0 + s)
    near = rows[(np.abs(rows[:, 1] - x0) < edge / 2 + rows[:, 4]) & (np.abs(rows[:, 2] - y0) < edge / 2 + rows[:, 4])]
    if not len(near):
        return 0.
    return float((((gx[..., None] - near[:, 1]) ** 2 + (gy[..., None] - near[:, 2]) ** 2) < near[:, 4] ** 2).any(-1).mean())


def main():
    folder, listed, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]); only = sys.argv[4].split(",") if len(sys.argv) > 4 else None
    out.mkdir(parents=True, exist_ok=True)
    models = {}
    for kind, wood in enumerate(WOODS):
        for f in sorted(folder.glob(f"SM_Tree_{wood}*.json")):
            if "dead" in f.name or "ling" in f.name:
                continue
            got = tree_points(folder, f.stem); models.setdefault(kind, []).append(got)
            print(f"{f.stem}: {got[3]:.1f} m high, {got[2]:.0f} m2 of leaves", flush=True)
    made = []
    for share, name in ((0, "broad"), (1, "mixed"), (2, "needle")):
        those = [s for s in stands(listed) if (2 if s[0] > .75 else 0 if s[0] < .2 else 1) == share]
        for size, (n, *build) in SIZES.items():
            edge = PIECE * n
            squares = []
            for _, node, rows in those:
                m = int(node // edge)
                for i in range(m):
                    for j in range(m):
                        x0, y0 = -node / 2 + (i + .5) * edge, -node / 2 + (j + .5) * edge
                        inside = rows[(np.abs(rows[:, 1] - x0) <= edge / 2) & (np.abs(rows[:, 2] - y0) <= edge / 2)].copy()
                        inside[:, 1] -= x0; inside[:, 2] -= y0
                        roof = roof_over(rows, x0, y0, edge)
                        squares.append((roof, inside))
            squares.sort(key=lambda s: s[0])
            for cover, at in (("full", .66), ("open", .20)): # (the roof of a wood where a tree stands wherever one can, and of a loose stand: scatterWoodClumps draws its lots by these two)
                for variant in range(3):
                    for slope in SLOPES:
                        label = f"{name}_{size}_{cover}_{'abc'[variant]}_{slope:02d}"
                        if only and not any(label.startswith(o) for o in only):
                            continue
                        of = at + (.04 if cover == "full" else .03) * (variant - 1)
                        roof, trees = min(squares, key=lambda s: abs(s[0] - of) + (1. if len(s[1]) < 3 else 0.))
                        p, nn, c, a = finish(*clump(models, trees, edge, *build), slope)
                        np.savez_compressed(out / f"SM_FarWood_{label}.npz", p=p.astype(np.float32), n=nn.astype(np.float32), c=np.concatenate([np.clip(c * 8, 0, 1), a[:, None]], 1).astype(np.float32))
                        # (The same for the importer, whose Python has no numpy: a line of JSON, then centimetres, facings and colours, the colours as roots of eight times themselves.)
                        with open(out / f"SM_FarWood_{label}.wood", "wb") as f:
                            f.write((json.dumps({"corners": len(p), "trees": len(trees), "roof": round(roof, 3)}) + "\n").encode())
                            f.write((p * 100).astype("<f4").tobytes()); f.write(nn.astype("<f4").tobytes())
                            f.write(np.concatenate([np.sqrt(np.clip(c * 8, 0, 1)), a[:, None]], 1).astype("<f4").tobytes())
                        made.append(label); print(f"{label}: {len(trees)} trees, roof {roof:.2f}, {len(p) // 3} triangles", flush=True)
    print(len(made), "clumps")


if __name__ == "__main__":
    main()
