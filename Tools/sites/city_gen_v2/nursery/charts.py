"""Tissue coordinates and native-density scan pages for the city nursery.

Each midrib is marked in the original 1K photograph. Read both margins
independently so a folded leaf on a branch keeps its real asymmetry.
Use opacity only to measure the leaf and extend mip borders at build time.
The game draws opaque surfaces with three shared 2K maps.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt

SOURCES = ("shrub_03", "periwinkle_plant", "flower_gazania", "calathea_orbifolia_01")
MAPS = {"D": "diff", "N": "nor_gl", "ARM": "arm"}
# Root, middle and tip of the blade, along with a search radius in texels.
# Values lie on the blade side of the petiole. Several are naturally bent.
RIBS = {
    "q1": (0, (166, 262), (164, 155), (143, 43), 113),
    "q2": (0, (426, 326), (410, 224), (389, 128), 103),
    "q3": (0, (179, 609), (165, 477), (167, 323), 150),
    "q4": (0, (542, 554), (540, 478), (535, 393), 89),
    "q5": (0, (633, 899), (626, 762), (601, 622), 146),
    "q6": (0, (154, 893), (140, 795), (117, 694), 107),
    "b1": (1, (233, 152), (303, 156), (374, 176), 46),
    "b2": (1, (624, 96), (695, 107), (765, 119), 48),
    "b3": (1, (368, 963), (502, 894), (616, 848), 91),
    "b4": (1, (649, 967), (765, 891), (884, 849), 94),
    "b5": (1, (165, 395), (217, 300), (247, 253), 53),
    "b6": (1, (583, 730), (672, 720), (760, 714), 54),
    "a1": (1, (469, 173), (550, 191), (617, 208), 52),
    "a2": (1, (789, 203), (901, 207), (981, 215), 63),
    "g1": (2, (162, 40), (94, 42), (24, 54), 25),
    "g2": (2, (462, 44), (534, 50), (592, 53), 23),
    "g3": (2, (716, 68), (635, 105), (586, 125), 31),
    "g4": (2, (142, 94), (84, 133), (24, 170), 28),
    "g5": (2, (324, 287), (270, 245), (216, 201), 26),
    "o1": (3, (241, 415), (228, 243), (199, 30), 203),
    "o2": (3, (703, 404), (666, 185), (670, 26), 217),
    "o3": (3, (239, 922), (236, 726), (191, 543), 201),
    "o4": (3, (718, 914), (683, 725), (666, 540), 216),
}
QUINCE = tuple("q" + str(i) for i in range(1, 7))
BAY = tuple("b" + str(i) for i in range(1, 7))
GOLD = tuple("g" + str(i) for i in range(1, 6))
ORB = tuple("o" + str(i) for i in range(1, 5))


def tissue(folder: Path, i, source):
    name = SOURCES[i]
    for tag in ("opacity", "alpha") if source == "mask" else (source,):
        path = folder / name / "textures" / f"{name}_{tag}_1k.jpg"
        if path.is_file():
            return path
    raise ValueError(f"Missing {source} for {name} in {folder}")


@lru_cache(maxsize=4)
def mask(folder, i):
    a = np.asarray(Image.open(tissue(folder, i, "mask")).convert("L"))
    if a.shape != (1024, 1024):
        raise ValueError(SOURCES[i])
    return a >= 126


def atlas(folder, output):
    pages = {k: np.empty((2048, 2048, 3), np.uint8) for k in MAPS}
    for i in range(4):
        order = tuple(distance_transform_edt(~mask(folder, i), return_distances=False, return_indices=True))
        x, y = i % 2 * 1024, i // 2 * 1024
        for key, raw in MAPS.items():
            img = Image.open(tissue(folder, i, raw))
            if img.size != (1024, 1024) or img.mode != "RGB":
                raise ValueError((SOURCES[i], raw))
            array = np.asarray(img)[order]
            if key == "N":
                # Convert the original OpenGL green channel to Unreal's convention.
                array[:, :, 1] = 255 - array[:, :, 1]
            pages[key][y : y + 1024, x : x + 1024, :] = array
    for key, pixels in pages.items():
        Image.fromarray(pixels).save(output / f"T_Nursery_{key}.png")


def uv(i, texel):
    return (texel + np.array((i % 2 * 1024 + 0.5, i // 2 * 1024 + 0.5))) / 2048.0


@lru_cache(maxsize=128)
def profile(folder, key, segments):
    index, root, mid, tip, radius = RIBS[key]
    alpha = mask(folder, index)
    root, mid, tip = [np.asarray(v, dtype=float) for v in (root, mid, tip)]
    long = tip - root
    side = np.array([-long[1], long[0]]) / np.linalg.norm(long)
    t = np.linspace(0.0, 1.0, segments + 1)[:, None]
    spine = root + t * long + 4 * t * (1.0 - t) * (mid - (root + tip) * 0.5)
    edges = []
    for sign in (-1.0, 1.0):
        pts = spine[:, None, :] + side * sign * np.arange(radius + 1)[None, :, None]
        coords = np.clip(np.rint(pts).astype(int), 0, 1023)
        inside = alpha[coords[:, :, 1], coords[:, :, 0]]
        if not inside[:, 0].all():
            raise ValueError((key, "detached spine", np.where(~inside[:, 0])[0]))
        run = np.cumprod(inside, axis=1).sum(axis=1)
        edges.append(np.maximum(1.25, 0.932 * run - 2.9))
    half = np.maximum(*edges).max()
    spans = np.array((-edges[0], np.zeros(len(t)), edges[1])).T
    # Cut the very ends into a fine point. Keep enough UV area at each
    # tip for a stable tangent even on the smallest juvenile leaf.
    spans[[0, -1]] *= np.minimum(
        1.0,
        np.array([[0.15], [0.09]])
        * half
        / np.maximum(np.abs(spans[[0, -1]]).max(axis=1, keepdims=True), 0.001),
    )
    # Half UVs can sit a full texel apart at the edge of this atlas.
    # Never collapse a ray or the acute end of a folded blade there.
    spans[:, 0] = np.minimum(-1.85, spans[:, 0])
    spans[:, 2] = np.maximum(1.85, spans[:, 2])
    return t, spans / half, uv(index, spine[:, None, :] + side * spans[:, :, None])
