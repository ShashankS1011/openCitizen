"""Two reusable wet-bed species at Port Meridian. Metres; Z up until glTF export.

Use only the original municipal placement, _not_ the terrain's large clump
or wind shader. All the shared texture lanes are sampled directly in UV0.
The leaf normal is continuous across its folded surface. Stem and achene
seams duplicate UVs while retaining identical normals.
"""

import hashlib
import json
from math import pi, sin, cos
from pathlib import Path
from random import Random
import struct

import numpy as np

HERE = Path(__file__).parent
MAPS = Path("SourceAssets/generated/riparian_reeds/maps")
SLOT = "MI_MeridianMarsh"
TWO_PI = 2 * pi
Z = np.array([0.0, 0.0, 1.0])
X = np.array([1.0, 0.0, 0.0])
Y = np.array([0.0, 1.0, 0.0])
BOUNDS = {"rush": (1.01380, -0.0607, 2.1228), "iris": (0.816, -0.0398, 0.9552)}


def flat(t):
    return X * cos(t) + Y * sin(t)


def norm(q):
    return q / np.linalg.norm(q, axis=-1, keepdims=True)


def ease(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3.0 - 2.0 * x)


def curve(poles, t):
    a, b, c, d = poles
    t = t[..., None]
    return a * ((1.0 - t) ** 3) + 3 * b * t * (1.0 - t) ** 2 + 3 * c * t * t * (1.0 - t) + d * t**3


def lane_coords(lane, uv):
    """Exactly the padded pixel centres used in build_reed_maps.swatch_uv."""
    # Petals and spikes are short and broad. Give them compact portions
    # of the donor tissue to keep grain scale and derivatives plausible.
    if lane in (10, 11, 14, 15):
        uv = uv * [1.0, 0.125] + [0.0, 0.25]
    return (uv * [95.0, 2015.0] + [lane * 128 + 16.5, 16.5]) / 2048.0


def emit(path, arrays, indices, slot=SLOT):
    data = bytearray()
    doc = dict(
        asset=dict(version="2.0", generator="Meridian municipal beds"),
        scene=0,
        scenes=[dict(nodes=[0])],
        nodes=[dict(name=path.stem, mesh=0)],
        materials=[
            dict(
                name=slot,
                doubleSided=True,
                alphaMode="OPAQUE",
                pbrMetallicRoughness=dict(metallicFactor=0.0, roughnessFactor=0.64),
            )
        ],
        meshes=[],
        bufferViews=[],
        accessors=[],
    )

    def section(a, typ, limits=False):
        off = len(data)
        assert not off % 4
        arr = np.ascontiguousarray(a, dtype="<u2" if typ == "SCALAR" else "<f4")
        data.extend(arr.tobytes())
        item = dict(
            bufferView=len(doc["bufferViews"]),
            componentType=5123 if typ == "SCALAR" else 5126,
            count=len(arr),
            type=typ,
        )
        if limits:
            item.update(min=arr.min(0).tolist(), max=arr.max(0).tolist())
        doc["bufferViews"].append(
            dict(buffer=0, byteOffset=off, byteLength=arr.nbytes, target=34963 if typ == "SCALAR" else 34962)
        )
        doc["accessors"].append(item)
        while len(data) % 4:
            data.append(0)
        return len(doc["accessors"]) - 1

    assert int(indices.max()) < 65535
    attributes = {
        name: section(a, "VEC2" if name == "TEXCOORD_0" else "VEC3", name == "POSITION")
        for name, a in arrays.items()
    }
    idx = section(indices.ravel(), "SCALAR")
    doc["meshes"] = [dict(name=path.stem, primitives=[dict(attributes=attributes, indices=idx, material=0)])]
    doc["buffers"] = [dict(byteLength=len(data))]
    header = json.dumps(doc, separators=(",", ":")).encode()
    header += b" " * (-len(header) % 4)
    path.write_bytes(
        struct.pack("<4sIII4s", b"glTF", 2, len(header) + len(data) + 28, len(header), b"JSON")
        + header
        + struct.pack("<I4s", len(data), b"BIN\0")
        + data
    )


class Plant:
    def __init__(self, name):
        self.name = name
        self.rand = Random({"rush": 83471, "iris": 83109}[name])
        self.u = self.rand.uniform
        self.pieces = []
        self.family = ""
        self.count = {}
        getattr(self, name)()

    def add(self, lane, points, uv, ix, smooth=False):
        pts = np.array(points).reshape(-1, 3)
        uvs = np.array(uv).reshape(-1, 2)
        if lane is not None:
            uvs = lane_coords(lane, uvs)
        tri = pts[ix]
        raw = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        face = norm(raw)
        normal = np.zeros_like(pts)
        # Corner-angle weighting avoids a bias toward the long diagonal
        # where the two sides of the midrib have very different widths.
        for j in range(3):
            a = norm(tri[:, (j + 1) % 3] - tri[:, j])
            b = norm(tri[:, (j + 2) % 3] - tri[:, j])
            angle = np.arccos(np.clip((a * b).sum(1), -1.0, 1.0))
            np.add.at(normal, ix[:, j], face * angle[:, None])
        if smooth:
            n = normal.reshape(points.shape)
            n[:, 0] += n[:, -1]
            n[:, -1] = n[:, 0]
        normal = norm(normal)
        quality = (face[:, None, :] * normal[ix]).sum(2).min()
        if quality < 0.04 or not np.isfinite(normal).all():
            raise ValueError((self.family, len(self.pieces), lane, pts.shape, quality))
        self.pieces.append((lane, pts, normal, uvs, ix))
        self.count[self.family] = self.count.get(self.family, 0) + len(ix)

    def grid(self, lane, pos, across, v=(0.0, 1.0), closed=False):
        rows, cols = pos.shape[:2]
        center = pos[:, :-1].mean(1) if closed else pos.mean(1)
        lengths = np.r_[0.0, np.linalg.norm(np.diff(center, axis=0), axis=1).cumsum()]
        along = v[0] + (v[1] - v[0]) * lengths / lengths[-1]
        uv = np.stack(np.meshgrid(across, along), -1)
        j = (np.arange(rows - 1)[:, None] * cols + np.arange(cols - 1)).reshape(-1, 1)
        ix = (j + [0, 1, cols, cols, 1, cols + 1]).reshape(-1, 3)
        self.add(lane, pos, uv, ix, closed)

    def tube(self, lane, centres, radii, sides=8, close=(False, False), v=(0.0, 1.0)):
        """Transport each ring along its own centreline. Ends overlap where buried in a joint."""
        tangent = norm(np.gradient(centres, axis=0))
        x = norm(np.cross(np.broadcast_to(Y, tangent.shape), tangent))
        y = np.cross(tangent, x)
        u = np.linspace(0.0, 1.0, sides + 1)
        ring = np.cos(TWO_PI * u)[None, :, None] * x[:, None] + np.sin(TWO_PI * u)[None, :, None] * y[:, None]
        pos = centres[:, None] + np.asarray(radii)[:, None, None] * ring
        pos[:, -1] = pos[:, 0]
        self.grid(lane, pos, u, v, True)
        for j, cap in enumerate(close):
            if not cap:
                continue
            s = -j
            a = TWO_PI * u[:-1]
            c = np.stack([np.cos(a), np.sin(a)], 1)
            uv = np.vstack(([0.0, 0.0], c)) * [0.38, 0.018] + [0.5, 0.965 if j else 0.035]
            points = np.vstack((centres[s], pos[s, :-1]))
            ind = np.arange(1, sides + 1)
            ix = np.stack([0 * ind, ind, np.roll(ind, -1)], 1)
            self.add(lane, points, uv, ix if j else ix[:, [0, 2, 1]])

    def blade(self, origin, angle, length, breadth, tilt, arch, lane, rows, turn, *, sword=False):
        """Integrate changing tangent directions. The old outer foliage turns down
        under its own weight and the younger leaves aim almost vertically."""
        splay = self.u(-0.29, 0.29)
        arc = self.u(1.32, 2.32)
        wave = self.u(0.0, TWO_PI)
        bending = self.u(0.016, 0.083)
        t = np.linspace(0.0, 1.0, (rows - 1) * 8 + 1)
        a = angle + splay * t + 0.078 * np.sin(t * 3.21 + wave)
        b = tilt + (arch - tilt) * (0.33 * t + 0.67 * t**arc) + bending * np.sin(wave + 4.2 * t)
        dx = np.stack([np.cos(a) * np.sin(b), np.sin(a) * np.sin(b), np.cos(b)], 1)
        path = np.vstack((np.zeros((1, 3)), np.cumsum((dx[1:] + dx[:-1]) * 0.5, 0))) * (length / (len(t) - 1))
        rlim = self.u(0.742, 0.801) if sword else self.u(0.878, 0.989)
        outside = np.linalg.norm((origin + path)[:, :2], axis=1).max()
        if outside > rlim:
            # Limit only this blade's reach. The buried root never moves.
            delta = path[-1, :2]
            f = np.dot(origin[:2], delta) / np.dot(delta, delta)
            k = -f + (f * f + (rlim**2 - origin[:2] @ origin[:2]) / (delta @ delta)) ** 0.5
            path[:, :2] *= k
            dx[:, :2] *= k
        p, t, tangent = (origin + path)[::8], t[::8], norm(dx[::8])
        # A horizontal leaf needs a width axis distinct from the growth
        # direction even when the tip has curled through the horizon.
        side = flat(angle + 0.5 * pi)
        across = norm(side - tangent * (tangent @ side)[:, None])
        up = np.cross(tangent, across)
        twist = self.u(-0.43, 0.43) + turn * (0.4 * t + 0.6 * t**1.8) + 0.104 * np.sin(4.0 * t + wave)
        wide = across * np.cos(twist[:, None]) + up * np.sin(twist[:, None])
        fold = np.cross(tangent, wide)
        # The middle two rails describe the keel. Edges change width
        # independently, while the tip always retains a measurable section.
        q = np.array([-1.0, -0.13, 0.13, 1.0])
        width = (0.63 + 0.37 * ease(t / 0.24)) * (1.0 - t ** (3.7 if sword else 2.1)) ** 0.73
        width *= 1.0 + 0.039 * np.sin(7.83 * t + wave)
        # A spathe springs from inside a culm, not the air beside it.
        if self.family == "sepals":
            width *= 0.17 + 0.83 * ease(t / 0.31)
        # A 1/32 cm quantization grid must retain three faces across a
        # narrow apex. Spread the keel rails at the very tips and bracts.
        width = np.maximum(width * breadth * 0.5, 0.00118)
        y = np.maximum(0.13, 0.000327 / width)
        rails = np.column_stack((-np.ones_like(y), -y, y, np.ones_like(y)))
        asym = 0.066 * np.sin(6.18 * t + wave)
        lateral = rails * (1.0 + rails * asym[:, None])
        cup = (0.27 + 0.093 * np.sin(4.7 * t + wave)) * (1.0 - 0.53 * t)
        profile = cup[:, None] * np.abs(rails)
        pos = p[:, None] + width[:, None, None] * (
            wide[:, None] * lateral[:, :, None] + fold[:, None] * profile[:, :, None]
        )
        # Exclude the joints visible in the scanned banks. Lanes 3 and 5
        # are continuous. Lane 4 carries a root node at 18%, while the
        # dried ends of 4, 5 and 6 carry one at about 96%.
        v0, v1 = self.u(0.002, 0.138), self.u(0.843, 0.937)
        if lane == 4:
            v0 += 0.195
        self.grid(lane, pos, 0.5 + 0.5 * q, (v0, v1))

    def rush(self):
        rng, u = self.rand, self.u
        # Multiple rhizomes, each with a different spiral and generation.
        clumps = []
        for j in range(8):
            a = 2.39996 * j + 0.22
            root = flat(a) * (0.21 if j < 5 else 0.084) - Z * 0.047
            clumps.append((root, a))
            for i in range(12):
                k = (i + u(0.14, 0.92)) / 12.0
                angle = 2.39996 * i + a + u(-0.35, 0.35)
                p = root + flat(angle) * (0.021 + 0.047 * k)
                if k < 0.33:
                    length = u(1.26, 1.79)
                    tilt, arch = u(0.028, 0.178), u(0.21, 0.92)
                    width = u(0.025, 0.043)
                    rows = 11
                elif k < 0.74:
                    length = u(1.12, 1.52)
                    tilt, arch = u(0.09, 0.264), u(0.98, 2.23)
                    width = u(0.031, 0.057)
                    rows = 14
                else:
                    length = u(0.67, 1.22)
                    tilt, arch = u(0.28, 0.62), u(2.05, 2.86)
                    width = u(0.026, 0.052)
                    rows = 15
                lane = rng.choice([3, 4, 5, 5, 4, 3, 5, 3])
                if k > 0.8 and rng.random() < 0.47:
                    lane = 6  # amber outer lamina
                self.family = "blades"
                self.blade(p, angle, length, width, tilt, arch, lane, rows, u(-1.11, 1.18))
        heights = [1.864, 1.684, 1.762, 1.426, 1.889, 1.558, 1.736, 1.659]
        for j, (p, a) in enumerate(clumps):
            drift = flat(a + u(-0.45, 0.45)) * u(0.132, 0.496)
            bend = flat(a + 1.71) * u(-0.093, 0.105)
            rise = heights[j] + 0.047

            def stem(t):
                return (
                    p
                    + t[..., None] * (Z * rise + drift * (0.28 + 0.72 * t[..., None]))
                    + bend * np.sin(pi * t[..., None])
                )

            t = np.linspace(0.0, 1.0, 8)
            self.family = "culms"
            self.tube(12, stem(t), 0.0102 - 0.0054 * t**0.9, 7)
            top = stem(np.array(1.0))
            direction = norm(Z * rise + drift * 1.72 - bend * pi)
            # Russet achene spikes and the narrower, spent rachis above.
            size = u(0.139, 0.22)
            if j == 4:
                size = 0.158
            cap = u(0.014, 0.022)
            q = np.array([0.0, 0.021, 0.069, 0.191, 0.624, 0.862, 0.955, 0.985, 1.0])
            radius = cap * np.array([0.40, 0.77, 0.974, 1.0, 1.0, 0.946, 0.824, 0.632, 0.32])
            base = top - direction * 0.018
            self.family = "seed heads"
            self.tube(14, base + size * q[:, None] * direction, radius, 11, (True, True))
            q = np.array([0.0, 0.25, 0.46, 0.91, 1.0])
            length = u(0.039, 0.096) if j not in (0, 4) else 0.04
            radius = np.array([0.003, 0.0026, 0.0044, 0.0031, 0.001])
            spike = base + direction * (size - 0.005)
            self.tube(15, spike + length * q[:, None] * direction, radius, 6, (False, True))

    def blossom(self, endpoint, facing, scale, slant):
        """Three blue, recurved falls, three narrower standards and a pale style
        over each throat. Each surface has its own lobe and waving margin."""
        axis = norm(Z + flat(facing + 1.4) * slant)
        u = self.u
        for kind in ("fall", "standard", "style"):
            for j in range(3):
                angle = facing + j * TWO_PI / 3 + (pi / 3 if kind == "standard" else 0.0) + u(-0.06, 0.06)
                y = norm(np.cross(axis, flat(angle)))
                x = np.cross(y, axis)
                w = scale * u(0.94, 1.07)
                if kind == "fall":
                    poles = [[0.002, 0.001], [0.036, 0.036], [0.115, 0.016], [0.098, -0.054]]
                    width, cols, rows = 0.033, 7, 11
                    lane = 10
                elif kind == "standard":
                    poles = [[0.001, 0.001], [0.012, 0.041], [0.078, 0.079], [0.027, 0.102]]
                    width, cols, rows = 0.029, 7, 10
                    lane = 11
                else:
                    poles = [[0.0013, 0.001], [0.015, 0.024], [0.041, 0.059], [0.053, 0.040]]
                    width, cols, rows = 0.011, 5, 7
                    lane = 11
                t = np.linspace(0.0, 1.0, rows)
                radius, h = curve(np.asarray(poles), t).T
                p = endpoint + w * (x * radius[:, None] + axis * h[:, None])
                tangent = norm(np.gradient(p, axis=0))
                across = np.broadcast_to(y, p.shape)
                normal = norm(np.cross(tangent, across))
                twist = u(-0.354, 0.354) * t + u(-0.15, 0.15)
                wide = np.cos(twist[:, None]) * across + np.sin(twist[:, None]) * normal
                out = norm(np.cross(tangent, wide))
                q = np.linspace(-1.0, 1.0, cols)
                # Fully rounded ends avoid pointed stars; crisp but slightly
                # asymmetric ruffling breaks the outline of each lobe.
                envelope = 0.056 + 0.944 * np.sin(pi * t**1.43) ** 0.58
                breadth = np.maximum(width * w * envelope, 0.00031 * (cols - 1))
                wave = u(0.0, 2 * pi)
                flutter = np.sin(9.3 * t[:, None] + q[None, :] * 5.0 + wave) * t[:, None] * 0.17
                tip = (q**2)[None, :]
                cup = (-0.19 if kind == "fall" else 0.24) + flutter
                pos = p[:, None, :] + breadth[:, None, None] * (
                    wide[:, None, :] * q[None, :, None] + out[:, None, :] * tip[:, :, None] * cup[:, :, None]
                )
                self.family = kind
                self.grid(lane, pos, 0.5 + 0.5 * q, v=(0.01, 0.99) if kind != "style" else (0.02, 0.47))

    def iris(self):
        u, rng = self.u, self.rand
        # Distinct fans spring from a short, sideways-running rhizome. New
        # upright blades nest between older paired, drooping sword leaves.
        roots = []
        for j in range(4):
            a = 1.57 * j + u(-0.18, 0.18)
            p = flat(a) * u(0.245, 0.337) - Z * 0.026
            roots.append((p, a))
            orientation = a + u(-1.1, 1.1)
            for i in range(14):
                k = (i // 2 + u(0.24, 0.88)) / 7.0
                ang = orientation + pi * (i % 2) + u(-0.32, 0.32) + k * u(-0.37, 0.37)
                base = p + flat(ang) * (0.064 * k) + flat(orientation + pi / 2) * u(-0.042, 0.042)
                tilt = u(0.025, 0.149) + k * k * 0.38
                arch = u(0.33, 0.83) + k**2 * u(1.07, 1.85)
                s = (1.0 - k * 0.47) * u(0.617, 0.923)
                hue = rng.choice([4, 5, 3, 3, 5, 4])
                if k > 0.84 and rng.random() < 0.26:
                    hue = 6
                self.family = "swords"
                self.blade(base, ang, s, u(0.023, 0.048), tilt, arch, hue, 12, u(-0.87, 0.82), sword=True)
        for j, (index, h, dx, open_) in enumerate(
            [
                (0, 0.718, 0.139, True),
                (1, 0.830, -0.076, True),
                (2, 0.683, 0.171, True),
                (3, 0.596, 0.103, True),
                (3, 0.824, -0.094, True),
                (0, 0.602, -0.048, False),
                (1, 0.528, 0.116, False),
                (2, 0.801, -0.057, False),
            ]
        ):
            root, a = roots[index]
            a += u(-0.67, 0.67)
            direction = flat(a)
            origin = root + direction * dx * 0.14
            drift = flat(a + 0.5 * pi) * u(-0.135, 0.135)
            end = root + direction * dx + Z * (h - root[2]) + drift
            t = np.linspace(0.0, 1.0, 8)
            line = curve([origin, origin + Z * h * 0.44, end - Z * 0.27, end], t)
            self.family = "stems"
            self.tube(12, line, 0.0078 - 0.0038 * t, 7)
            self.family = "sepals"
            for i in range(2):
                ang = a + i * pi + 0.4
                level = h - (0.085 + i * 0.049)
                start = np.array([np.interp(level, line[:, 2], c) for c in line.T])
                self.blade(
                    start,
                    ang,
                    u(0.097, 0.164),
                    u(0.012, 0.02),
                    0.016,
                    u(0.36, 0.84),
                    3,
                    7,
                    u(-0.43, 0.43),
                    sword=True,
                )
            t = np.array([0.0, 0.24, 0.54, 0.86, 1.0])
            self.tube(
                12,
                end + Z * (0.034 * t[:, None] - 0.020),
                [0.0041, 0.009, 0.0094, 0.007, 0.004],
                7,
                (True, True),
            )
            if open_:
                self.blossom(end + 0.009 * Z, a, u(0.89, 1.08), u(0.107, 0.278))
            else:
                self.family = "buds"
                axis = norm(Z + 0.3 * direction)
                t = np.array([0.0, 0.18, 0.28, 0.47, 0.81, 1.0])
                self.tube(
                    11,
                    end + 0.006 * Z + axis * t[:, None] * 0.078,
                    [0.004, 0.011, 0.012, 0.011, 0.006, 0.0013],
                    7,
                    (False, True),
                )

    def arrays(self):
        pos, nrm, uv, tri = [], [], [], []
        offset = 0
        for lane, p, n, v, i in self.pieces:
            pos.append(p)
            nrm.append(n)
            uv.append(v)
            tri.append(i + offset)
            offset += len(p)

        def yup(points):
            p = np.vstack(points)
            return p[:, [0, 2, 1]] * [1.0, 1.0, -1.0]

        return dict(POSITION=yup(pos), NORMAL=yup(nrm), TEXCOORD_0=np.vstack(uv)), np.vstack(tri)

    def build(self, folder):
        geo, ix = self.arrays()
        k = "cp36_plant_" + self.name
        path = folder / (k + ".glb")
        p = geo["POSITION"]
        h = p[:, 1]
        cylinder = float(np.linalg.norm(p[:, [0, 2]], axis=1).max())
        r, lo, hi = BOUNDS[self.name]
        desc = dict(
            id=k,
            vertices=len(p),
            triangles=len(ix),
            materials=[SLOT],
            collision_triangles=0,
            radius_m=round(cylinder, 5),
            bottom_m=round(h.min(), 5),
            top_m=round(h.max(), 5),
            extents_m=np.ptp(p, axis=0)[[0, 2, 1]].round(5).tolist(),
            parts=self.count,
        )
        if not (cylinder <= r and h.min() >= lo and h.max() <= hi and 5000 <= len(ix) <= 10000):
            raise ValueError(desc)
        emit(path, geo, ix)
        desc["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        return desc


def generate(folder):
    folder = Path(folder)
    folder.mkdir(exist_ok=True, parents=True)
    parts = [Plant(k).build(folder) for k in BOUNDS]
    (folder / "marsh.json").write_text(json.dumps(dict(parts=parts, maps=str(MAPS)), indent=2) + "\n")
    return parts


if __name__ == "__main__":
    for q in generate(HERE / "kit"):
        print(q)
