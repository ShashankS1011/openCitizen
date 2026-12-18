"""Generate the two optional Crown Quay canopies without changing any site manifest.

Run from the project root with python3 -m Tools.sites.city_gen_v2.canopy.
The manifest and both visuals go into their own kit. The importer reuses the
original collision assets by reference. No Blender, textures or artist tools.
"""

from __future__ import annotations
import argparse
from hashlib import sha256
import json
import math
from pathlib import Path
from random import Random
import numpy as np

from . import quay_planting as quay
from .build_meridian_next_chunks import SLOTS, SLOT_IDX
from .chunk_mesh import ChunkMesh, _GLB

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "SourceAssets/generated/loc_kit/meridian_canopy"
FOLDER = "/Game/Art/Modular/MeridianCanopy"
TYPES = {"cy01_olive": quay.CROWN, "cy01_linden": quay.SHADE}
LEAF = "MI_MeridianLeaf"
WOOD = "MI_PBR_WarmWood"
Z = np.array((0.0, 0.0, 1.0))


def unit(v):
    return v / math.sqrt(float(v @ v))


def orthogonal(v):
    return unit(np.array((-v[1], v[0], 0.0)))


def xyz(v):
    a = np.float32(v).reshape(-1, 3)[:, [0, 2, 1]].copy()
    a[:, 2] *= -1
    return a


def _shape(linden):
    # Leaf frame. Origin is on a live twig. The last point is the folded rib.
    if linden:
        rim = (
            (0.0, 0.0),
            (-0.045, -0.58),
            (0.32, -1.0),
            (0.666, -0.72),
            (1.0, 0.0),
            (0.677, 0.588),
            (0.307, 0.93),
            (0.012, 0.532),
        )
    else:
        rim = ((0.0, 0.0), (0.264, -0.861), (0.648, -1.0), (1.0, 0.0), (0.642, 0.896), (0.298, 0.961))
        return np.array(rim), [(0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 5)]
    return np.array((*rim, (0.471, 0.0))), [(8, i, (i + 1) % 8) for i in range(8)]


def scaffold(pid):
    """Keep the exact original solid trunk and record the branch sockets."""
    mesh = ChunkMesh(SLOTS)
    sockets = []
    quay.make_tree(mesh, SLOT_IDX, pid, sockets=sockets)
    groups = mesh.triangles()
    bark = SLOT_IDX["mer_tree_bark"]
    foliage = np.concatenate([tri for (i, _), tri in groups.items() if i != bark])
    return (groups[bark, True], sockets, foliage.min((0, 1)), foliage.max((0, 1)))


class Boughs:
    """Start inside the original collision stem and end at each measured socket.

    Branch radius tapers between cambium collars. The moving frame transports
    the bark around bends, so the wood grain follows a limb at every angle.
    """

    def __init__(self, solid, sockets, linden):
        self.tris = []
        self.uv = []
        self.rng = Random(15077 if linden else 95191)
        if linden:
            rings = np.unique(solid.reshape(-1, 3), axis=0).astype(float)
            z = np.unique(rings[:, 2])
            centers = np.stack([rings[rings[:, 2] == h].mean(0) for h in z])
            # Low spreading roots, with their ends buried just inside the
            # original planter. No wider than the previous tubular feet.
            for j in range(11):
                a = math.tau * j / 11.0
                along = np.array((math.cos(a), math.sin(a), 0.0))
                side = orthogonal(along) * self.rng.uniform(-0.13, 0.13)
                stem = self.rng.uniform(0.50, 0.91)
                path = [
                    along * 0.184 + Z * stem,
                    along * 0.307 + side * 0.38 + Z * (stem * 0.44),
                    along * 0.465 + side * 0.43 + Z * 0.119,
                    along * 0.607 + side + Z * 0.035,
                    along * self.rng.uniform(0.68, 0.771) + side * 0.66 - 0.068 * Z,
                ]
                self.sweep(path, (0.104, 0.122, 0.094, 0.061, 0.022), 8)
        else:
            # The graft grows from the centre of the retained solid peg,
            # then bends to support the original, slightly offset fork.
            centers = np.array(
                [
                    [0.0, 0.0, 2.14],
                    [0.0, 0.0, 2.195],
                    [0.029, 0.038, 2.287],
                    [0.044, 0.061, 2.421],
                    [0.04, 0.081, 2.513],
                    [0.029, 0.077, 2.575],
                ]
            )
            z = centers[:, 2]
            self.sweep(centers, (0.035, 0.057, 0.076, 0.073, 0.052, 0.029), 9)
        count = 4 if linden else 3
        for k in range(0, len(sockets), count):
            anchor, mid, end, _, _ = sockets[k]
            h = anchor[2]
            start = np.array([np.interp(h, z, c) for c in centers.T])
            axis = np.asarray(end) - start
            r = (0.057 if linden else 0.032) * self.rng.uniform(0.87, 1.19)
            side = orthogonal(axis) * r
            bend = self.rng.uniform(-1.52, 1.52)
            path = [
                start,
                start + 0.13 * axis + side * 0.32 * bend + r * Z,
                start + 0.31 * axis + side * bend + 1.71 * r * Z,
                0.66 * np.asarray(mid) + 0.34 * (start + 0.52 * axis),
                start + 0.72 * axis + side * 0.84 + r * Z,
                start + 0.864 * axis + 0.5 * side * bend,
                np.asarray(end),
            ]
            self.sweep(path, r * np.array([1.21, 1.14, 0.965, 0.766, 0.568, 0.439, 0.327]), 7)
            for j, (_, _, _, tip, _) in enumerate(sockets[k : k + count]):
                # Stagger forks, so the smaller shoots emerge along the bough.
                base = path[6 - j]
                tip = np.asarray(tip)
                arc = self.rng.uniform(-1.33, 1.33) * side
                nodes = [
                    base,
                    0.53 * base + 0.47 * tip + arc + Z * r,
                    0.28 * base + 0.72 * tip + 0.68 * arc,
                    tip,
                ]
                self.sweep(nodes, r * np.array([0.44, 0.33, 0.258, 0.144]), 5)

    def sweep(self, points, radii, n):
        p = np.array(points)
        axis = np.gradient(p, axis=0)
        lengths = np.linalg.norm(np.diff(p, axis=0), axis=1)
        axis /= np.linalg.norm(axis, axis=1)[:, None]
        lat = np.array((1.0, 0.0, 0.0)) if abs(axis[0, 2]) > 0.99 else orthogonal(axis[0])
        angle = np.arange(n) * math.tau / n
        rings = []
        phase = self.rng.uniform(0.0, math.tau)
        for j, (pivot, r, d) in enumerate(zip(p, radii, axis)):
            lat = unit(lat - (d @ lat) * d)
            up = np.cross(d, lat)
            spread = r * (1.0 + 0.081 * np.cos(3.0 * angle + 0.45 * j + phase))
            rings.append(pivot + np.outer(spread * np.cos(angle), lat) + np.outer(spread * np.sin(angle), up))
        q = np.array(rings)
        # Carry the seam only in the texture coordinates.
        u = 0.147 + np.arange(n + 1) * (math.tau * radii[0] * 0.36 / n)
        v = 0.214 + np.cumsum(np.r_[0.0, lengths]) * 0.36
        chart = np.stack(np.meshgrid(u, v), axis=-1)
        for array, dst in ((q[:, np.arange(n + 1) % n], self.tris), (chart, self.uv)):
            a, b, c, d = array[:-1, :-1], array[:-1, 1:], array[1:, 1:], array[1:, :-1]
            dst.append(np.stack([a, b, c, a, c, d], axis=2).reshape(-1, 3, array.shape[2]))


class Crown:
    def __init__(self, pid):
        self.host = pid
        self.linden = pid == quay.SHADE
        self.rng = Random(141411 if self.linden else 160135)
        self.solid, sockets, self.lo, self.hi = scaffold(pid)
        limbs = Boughs(self.solid, sockets, self.linden)
        self.wood = np.concatenate([self.solid, *limbs.tris]).astype("<f4")
        self.branch_uv = np.concatenate(limbs.uv)
        self.blades, self.stems, self.tone, self.joints = [], [], [], []
        self.shape, self.faces = _shape(self.linden)
        for _, _, parent, tip, radius in sockets:
            self.spray(np.array(parent), np.array(tip), radius)
        self.finish()

    def spray(self, parent, seat, radius):
        # Match the direction of the existing bough. A central lead grows
        # outward and three lateral shoots fork from each smaller limb.
        rng = self.rng
        axis = unit(seat - parent)
        turn = rng.uniform(0.0, math.tau)
        handed = rng.choice((1.0, -1.0))
        n = 5 if self.linden else 6
        for j in range(n):
            phi = turn + j * 2.399963
            h = (j + rng.uniform(0.29, 0.72)) * 1.8 / n - 0.82
            delta = np.array(
                (math.cos(phi) * math.sqrt(1.0 - h * h), math.sin(phi) * math.sqrt(1.0 - h * h), h * 0.90)
            )
            direction = unit(delta + 0.121 * axis)
            first = seat + radius * ((0.49 if self.linden else 0.54) * direction + 0.032 * Z)
            width = radius * rng.uniform(0.0098, 0.0131)
            self.stems.append((seat, first, 1.36 * width, width))
            side = orthogonal(direction)
            up = np.cross(direction, side)
            roll = rng.uniform(-1.1, 1.1)
            normal = math.cos(roll) * side + math.sin(roll) * up
            turn_age = rng.uniform(0.12, 0.56)
            for k in (-1, 0, 1):
                heading = unit(direction + normal * k * 0.732 + up * rng.uniform(-0.239, 0.29))
                advance = rng.uniform(0.84, 1.01) if self.linden else rng.uniform(0.93, 1.13)
                if not k:
                    advance += 0.084
                last = seat + radius * advance * heading
                last[2] = seat[2] + (0.90 if self.linden else 0.86) * (last[2] - seat[2])
                bend = 0.515 * last + 0.485 * first + radius * (0.058 * Z + 0.053 * side * handed)
                self.stems.append((first, bend, width, width * 0.57))
                self.stems.append((bend, last, width * 0.57, width * 0.21))
                count = rng.randint(10, 12) if self.linden else rng.randint(10, 13)
                phyllotaxy = rng.uniform(-0.82, 0.82)
                age = turn_age + rng.uniform(-0.18, 0.13)
                light = rng.uniform(0.18, 0.43) + 0.11 * direction[2]
                size = rng.uniform(0.907, 1.15)
                for index in range(count):
                    t = (index + rng.uniform(0.37, 0.82)) / count
                    a, b = (first, bend) if t < 0.5 else (bend, last)
                    w = 2.0 * t - int(t >= 0.5)
                    self.joints.append((len(self.stems) - 2 + int(t >= 0.5), w))
                    joint = a + (b - a) * w
                    growth = unit(b - a)
                    if index % 2 == 0:
                        phyllotaxy += handed * rng.uniform(0.31, 1.0)
                    sweep = phyllotaxy + (math.pi if index % 2 else 0.0) + rng.uniform(-0.23, 0.23)
                    f = orthogonal(growth)
                    across = math.cos(sweep) * f + math.sin(sweep) * np.cross(growth, f)
                    lean = rng.uniform(0.32, 0.62) + 0.373 * t
                    blade = unit(growth * lean + across * (1.0 - 0.37 * t) + Z * rng.uniform(-0.47, 0.31))
                    coloring = age + 0.44 * t + rng.uniform(-0.17, 0.17)
                    shade = light + 0.53 * t + rng.uniform(-0.21, 0.13)
                    scale = 0.75 + 0.48 * t if self.linden else 1.05 - 0.16 * t * t
                    self.leaf(joint, blade, size * scale, coloring, shade)

    def leaf(self, joint, d, size, age, shade):
        rng = self.rng
        tangent = orthogonal(d)
        lean = rng.uniform(-0.68, 0.68)
        width_dir = tangent * math.cos(lean) + np.cross(d, tangent) * math.sin(lean)
        normal = np.cross(d, width_dir)
        length = size * (rng.uniform(0.156, 0.224) if self.linden else rng.uniform(0.125, 0.177))
        half = length * (rng.uniform(0.378, 0.51) if self.linden else rng.uniform(0.168, 0.246))
        curl = rng.uniform(0.012, 0.089)
        bend = rng.uniform(-0.102, 0.143)
        skew = rng.uniform(-0.092, 0.092)
        u, v = self.shape.T
        lift = length * (bend * u * (1.0 - u) * 2.72 + curl * v * v + skew * v * (u - 0.33))
        self.blades.append(
            joint + np.outer(u * length, d) + np.outer(v * half, width_dir) + np.outer(lift, normal)
        )
        self.tone.append((age, shade))

    def finish(self):
        # Preserve original clearances. Restrict only the outer tips, past
        # the most distant existing socket. Each shared stem joint receives
        # the same deformation, including the root of its leaf.
        b = np.array(self.blades)
        stems = np.array([t[:2] for t in self.stems])
        a = stems[::7, 0]
        base_lo = a.min(0)
        base_hi = a.max(0)
        assert np.all(base_lo > self.lo) and np.all(base_hi < self.hi)
        under = (self.lo - base_lo) / (np.minimum(b.min((0, 1)), stems.min((0, 1))) - base_lo)
        over = (self.hi - base_hi) / (np.maximum(b.max((0, 1)), stems.max((0, 1))) - base_hi)

        def fit(x):
            return (
                x + np.minimum(x - base_lo, 0.0) * (under - 1.0) + np.maximum(x - base_hi, 0.0) * (over - 1.0)
            )

        self.stem_lines = fit(stems).astype("<f4")
        # Fit the leaf back onto the transformed stem segment. Fitting a
        # joint and its endpoints independently can leave a small gap.
        pos = fit(b)
        own, t = zip(*self.joints)
        first, last = self.stem_lines[list(own)].transpose(1, 0, 2)
        joint = first + (last - first) * np.array(t)[:, None]
        tip = pos - pos[:, :1]
        limit = np.minimum(
            (self.hi - joint) / np.maximum(1.0e-6, tip.max(1)),
            (self.lo - joint) / np.minimum(-1.0e-6, tip.min(1)),
        )
        self.positions = (joint[:, None] + tip * np.minimum(limit[:, None], 1.0)).astype("<f4")
        # Geometric silhouettes and smooth normals, no alpha cutout.
        index = np.array(self.faces)[None] + (np.arange(len(b)) * b.shape[1])[:, None, None]
        self.indices = index.astype("<u4").ravel()
        x = self.positions.reshape(-1, 3)
        f = x[self.indices].reshape(-1, 3, 3)
        face = np.cross(f[:, 1] - f[:, 0], f[:, 2] - f[:, 0])
        n = np.zeros_like(x)
        # Equal-weight face normals avoid pulling the narrow edge of the
        # lamina toward a much larger face on the opposite side of the rib.
        face /= np.linalg.norm(face, axis=1)[:, None]
        np.add.at(n, self.indices, np.repeat(face, 3, axis=0))
        n /= np.linalg.norm(n, axis=-1)[:, None]
        self.normals = n.reshape(b.shape)
        # Keep atlas islands well away from tile boundaries. Even if the
        # importer discards colors or uses half UVs each leaf keeps its tint.
        tone = np.clip(self.tone, 0.0, 1.0)
        tile = np.rint(tone * (7.0, 3.0)) + (8.0 if self.linden else 0.0, 0.0)
        uv0 = (self.shape * (0.764, 0.421) + (0.114, 0.5))[None, :, :] + tile[:, None, :]
        self.uv = uv0.astype("<f4")
        self.twig, self.twig_uv = self.stem_surfaces()
        self.count = len(self.indices) // 3 + len(self.wood) + len(self.twig)

    def stem_surfaces(self):
        # Three-sided, tapered, opaque branchlets. The cut ends meet the host
        # boughs and the blade tips. All colour stays on physical surfaces.
        start, end = self.stem_lines.transpose(1, 0, 2)
        d = end - start
        d /= np.linalg.norm(d, axis=1)[:, None]
        a = np.cross(d, Z)
        a /= np.linalg.norm(a, axis=1)[:, None]
        b = np.cross(d, a)
        points = np.stack((a, -0.5 * a + 0.8660254 * b, -0.5 * a - 0.8660254 * b), axis=1)
        radius = np.array([t[2:] for t in self.stems])
        u = start[:, None] + points * radius[:, 0, None, None]
        v = end[:, None] + points * radius[:, 1, None, None]
        s = np.roll(u, -1, axis=1)
        t = np.roll(v, -1, axis=1)
        triangles = np.stack((u, s, t, u, t, v), axis=2).reshape(-1, 3, 3)
        # A cylindrical strip avoids projecting submillimetre forks onto
        # almost identical coordinates in a cooked half-precision UV buffer.
        angle = (np.arange(3)[None, :] + np.array([0.0, 1.0, 1.0, 0.0, 1.0, 0.0])[:, None]).T
        chart = np.zeros((len(u), 3, 6, 2))
        run = np.linalg.norm(end - start, axis=1)
        chart[:, :, :, 0] = 0.125 + angle[None] * radius[:, 0, None, None] * 1.73
        chart[:, :, :, 1] = 0.25 + np.array([0.0, 0.0, 1.0, 0.0, 1.0, 1.0]) * run[:, None, None]
        return triangles.astype("<f4"), chart.reshape(-1, 3, 2).astype("<f4")

    def write(self, directory, name):
        if TYPES[name] != self.host:
            raise ValueError("Mismatched canopy and trunk")
        g = _GLB(name)
        # Bake the top surface pigment into normalized linear vertex colors
        # for GLB viewers. The game uses the chart below for both sides.
        tile = np.floor(self.uv)
        chart = self.uv - tile
        old, new = (
            ((0.023, 0.057, 0.018), (0.094, 0.179, 0.039))
            if self.linden
            else ((0.043, 0.067, 0.017), (0.118, 0.160, 0.047))
        )
        along = (chart[:, :, 0] - 0.114) / 0.764
        outer = tile[:, :, 1] / 3.0
        young = np.clip(0.86 * (tile[:, :, 0] % 8) / 7.0 + 0.14 * outer + 0.094 * (along - 0.5), 0.0, 1.0)
        tint = old + np.outer(young, np.subtract(new, old))
        rgb = tint * (0.83 + 0.2 * outer + 0.063 * along).reshape(-1, 1)
        colors = np.ones((len(rgb), 4), np.uint8) * 255
        colors[:, :3] = np.rint(rgb * 255)
        attributes = {
            "POSITION": g.add(xyz(self.positions), position=True),
            "COLOR_0": g.add(colors),
            "NORMAL": g.add(xyz(self.normals)),
            "TEXCOORD_0": g.add(self.uv.reshape(-1, 2)),
        }
        g.doc["materials"] = [
            {
                "name": LEAF,
                "doubleSided": True,
                "pbrMetallicRoughness": {
                    "baseColorFactor": [1.0, 1.0, 1.0, 1.0],
                    "metallicFactor": 0.0,
                    "roughnessFactor": 0.69,
                },
            }
        ]
        g.doc["meshes"][0]["primitives"].append(
            {"attributes": attributes, "indices": g.add(self.indices), "material": 0}
        )
        # The scaffold retains the same UV convention as its host.
        bark = xyz(np.concatenate([self.wood, self.twig])).reshape(-1, 3, 3)
        normals = np.cross(bark[:, 1] - bark[:, 0], bark[:, 2] - bark[:, 0])
        normals /= np.linalg.norm(normals, axis=1)[:, None]
        planes = np.array([[2, 1], [0, 2], [0, 1]])[np.abs(normals).argmax(axis=1)]
        uv = np.take_along_axis(bark, planes[:, None, :], axis=2) * (0.25, -0.25)
        uv[len(self.solid) : len(self.wood)] = self.branch_uv
        uv[len(self.wood) :] = self.twig_uv
        bark_color = np.uint8(np.rint(np.array([0.235, 0.14, 0.06, 1.0]) * 255))
        attributes = {
            "POSITION": g.add(bark.reshape(-1, 3), position=True),
            "COLOR_0": g.add(np.broadcast_to(bark_color, (len(bark) * 3, 4))),
            "NORMAL": g.add(np.repeat(normals, 3, axis=0)),
            "TEXCOORD_0": g.add(uv.reshape(-1, 2).astype("<f4")),
        }
        g.doc["materials"].append(
            {
                "name": WOOD,
                "pbrMetallicRoughness": {
                    "baseColorFactor": [1.0, 1.0, 1.0, 1.0],
                    "metallicFactor": 0.0,
                    "roughnessFactor": 0.84,
                },
            }
        )
        g.doc["meshes"][0]["primitives"].append(
            {"attributes": attributes, "indices": g.add(np.arange(len(bark) * 3, dtype="<u4")), "material": 1}
        )
        path = directory / (name + ".glb")
        g.write(path)
        source = ROOT / "SourceAssets/generated/loc_kit/meridian_next_chunks_kit"
        stem = source / (self.host + "_c.glb")
        return {
            "id": name,
            "materials": [LEAF, WOOD],
            "triangles": self.count,
            "glass": False,
            "moving": False,
            "host": self.host,
            "collision_sha256": sha256(stem.read_bytes()).hexdigest(),
            "signature": sha256(path.read_bytes()).hexdigest(),
        }


def publish(directory):
    directory.mkdir(parents=True, exist_ok=True)
    manifest = {"folder": FOLDER, "schema": "meridian_canopy_v1", "parts": []}
    for name, pid in TYPES.items():
        crown = Crown(pid)
        part = crown.write(directory, name)
        manifest["parts"].append(part)
        print(name, len(crown.positions), "blades", part["triangles"], "triangles", part["signature"])
    (directory / "meridian_canopy_manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True, allow_nan=False) + "\n"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=OUT)
    publish(parser.parse_args().out)
