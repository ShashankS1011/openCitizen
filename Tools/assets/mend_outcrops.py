# mend_outcrops.py <form.npz> ...: faces that a sight line meets from behind (<form>.backs.npy, written by holes.py) get a second side; the glb is written anew.
import sys, numpy as np
sys.path.insert(0, ".")
from pathlib import Path
from build_outcrops import write_glb
for f in map(Path, sys.argv[1:]):
    D = dict(np.load(f)); b = np.load(f.with_suffix(".backs.npy")) if f.with_suffix(".backs.npy").exists() else []
    if len(b) == 0: print(f.stem, "nothing to mend"); continue
    P, F, N = D["points"], D["faces"], D["normals"]; first = len(P); t = F[b]
    face = np.cross(P[t[:, 1]] - P[t[:, 0]], P[t[:, 2]] - P[t[:, 0]]); face = -face / np.maximum(np.linalg.norm(face, axis=1, keepdims=True), 1e-12)
    D["points"] = np.concatenate([P, P[t].reshape(-1, 3)]).astype(P.dtype); D["normals"] = np.concatenate([N, np.repeat(face, 3, 0)]).astype(N.dtype)
    for k in ("uv", "marks"): D[k] = np.concatenate([D[k], D[k][t].reshape(-1, D[k].shape[1])])
    D["faces"] = np.concatenate([F, (first + np.arange(3 * len(b)).reshape(-1, 3))[:, ::-1]]).astype(F.dtype)
    np.savez(f, **D); write_glb(f.with_suffix(".glb"), D["points"], D["faces"], D["normals"], D["uv"], D["marks"]); print(f.stem, "mended", len(b))
