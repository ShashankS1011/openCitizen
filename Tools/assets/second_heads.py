"""How the second head of every crowd body differs from the first, point by point, for the figures in the distance (build_street_wear.py).

    blender -b -P second_heads.py -- <MetaHumanCrowdContent/Content/Characters/Assembled> <folder of the tailoring forms>

The bodies were exported once, with the first head. The other head lies in its DNA file: the same points in the same order,
as big endian floats, each axis with its count in front. Writes <form>_Head02.npy, one row for each point of <form>_Face.fbx.
"""
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.kdtree import KDTree

FORMS = ("AverageMale", "AverageFemale", "ShortMale", "ShortFemale", "TallMale", "TallFemale")
SKIN = 24049


def shapes(path):
    """Every mesh of the file: head, teeth, eyes, ..."""
    data, found, at = path.read_bytes(), [], 0
    # The meshes lie one after the other: three arrays of equal length are a set of points, further sets after it are normals.
    first = data.index(SKIN.to_bytes(4, "big"))
    while int.from_bytes(data[first+4*(SKIN+1):first+4*(SKIN+1)+4], "big") != SKIN or int.from_bytes(data[first+8*(SKIN+1):first+8*(SKIN+1)+4], "big") != SKIN:
        first = data.index(SKIN.to_bytes(4, "big"), first+1)
    for count in (SKIN, 4246, 770, 770):      # head, teeth, both eyes
        first = data.index(count.to_bytes(4, "big"), first)
        while True:
            step = 4*(count+1)
            if all(int.from_bytes(data[first+k*step:first+k*step+4], "big") == count for k in (1, 2)):
                points = np.stack([np.frombuffer(data, ">f4", count, first+k*step+4) for k in range(3)], 1).astype(float)
                if np.isfinite(points).all() and np.abs(points).max() < 250. and np.ptp(points[:, 1]) > 1.:
                    break
            first = data.index(count.to_bytes(4, "big"), first+1)
        found.append(points)
        first += 3*step
    return found


def main():
    heads, forms = map(Path, sys.argv[sys.argv.index("--")+1:][:2])
    for form in FORMS:
        one, two = [np.concatenate(shapes(heads/f"{form}_{h}/Face"/next(p.name for p in (heads/f"{form}_{h}/Face").glob("*_DNA.uasset")))) for h in ("Head01", "Head02")]
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.fbx(filepath=str(forms/f"{form}_Face.fbx"), use_anim=False)
        ob = max((o for o in bpy.data.objects if o.type == "MESH"), key=lambda o: len(o.data.vertices))
        mine = np.array([(ob.matrix_world@v.co)[:] for v in ob.data.vertices])
        scale = 1. if np.ptp(mine[:, 2]) > 5. else .01
        best = None
        for sx in (1., -1.):
            for sy in (1., -1.):      # (upright is their y, counted downwards; which way they look and which side is right is tried)
                turned = lambda p: np.stack((sx*p[:, 0], sy*p[:, 2], -p[:, 1]), 1)*scale
                tree = KDTree(len(one))
                for i, p in enumerate(turned(one)): tree.insert(Vector(p), i)
                tree.balance()
                near = [tree.find(Vector(p)) for p in mine]
                far = np.array([n[2] for n in near])/scale
                if best is None or np.median(far) < best[0]:
                    best = float(np.median(far)), float((far < .02).mean()), np.array([n[1] for n in near]), turned
        off, share, index, turned = best
        move = (turned(two)-turned(one))[index]
        print(f"HEAD02 {form}: {len(mine)} points, {share:.1%} found, off by {off:.4f} cm; moved {np.linalg.norm(move, axis=1).mean()/scale:.2f} cm on average, {np.linalg.norm(move, axis=1).max()/scale:.2f} at most", flush=True)
        np.save(forms/f"{form}_Head02.npy", (move/scale).astype(np.float32))


if __name__ == "__main__":
    main()
