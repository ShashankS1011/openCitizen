# blender -b -P holes.py -- <form.npz> ... : sight lines from points round each form at a walker's and a flyer's distance; how many meet the back of a face first (a hole in the game).
import os, sys, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
for f in sys.argv[sys.argv.index("--") + 1:]:
    D = np.load(f); P, F = D["points"].astype(float), D["faces"]; tree = BVHTree.FromPolygons(P.tolist(), F.tolist(), epsilon=0.0); rng = np.random.default_rng(int(os.environ.get("SEED","1")))
    f3 = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); size = np.linalg.norm(f3, axis=1); n = f3 / np.maximum(size[:, None], 1e-12); mid = P[F].mean(1)
    key = {}; [key.setdefault(tuple(q), []).append(i) for i, q in enumerate(np.round(mid * 2e4).astype(int).tolist())]; twin = {i for v in key.values() if len(v) > 1 for i in v}  # (a mended face has two sides)
    top = np.nonzero((mid[:, 2] > 0) & (size > 1e-6))[0]; seen = back = 0; places = {}
    for k in rng.choice(top, 150000):  # (from the open side of a spot on the rock, at 4 to 12 m, back towards a place near it)
        d = n[k] + .9 * rng.standard_normal(3); d /= np.linalg.norm(d); at = mid[k] + d * rng.uniform(4, 12)
        if at[2] < 1: continue
        inside = 0
        for way in ((0, 0, 1), (.7, .1, .7), (-.3, -.8, .5)):  # (inside the rock one looks at backs all round)
            up = tree.ray_cast(Vector(at), Vector(way).normalized()); inside += up[0] is not None and float(np.dot(n[up[2]], way)) > 0
        if inside >= 2: continue
        hit, _, i, far = tree.ray_cast(Vector(at), Vector(-d))
        if hit is None: continue
        seen += 1
        if np.dot(n[i], -d) > 1e-6 and size[i] > 1e-6 and i not in twin: back += 1; places[i] = places.get(i, 0) + 1
    worst = sorted(places, key=lambda i: -size[i])[:4]
    print("line", f.split("/")[-1], "rays", seen, "backs", back, "faces", len(places), "largest cm", [round(100 * float(np.sqrt(size[i])), 1) for i in worst], "at", [mid[i].round(1).tolist() for i in worst], flush=True)
    if os.environ.get("SAVE"): np.save(f[:-4] + ".backs.npy", np.array(sorted(places), dtype=int))
