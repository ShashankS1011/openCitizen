"""Geometry and GLB I/O for the Wyvern refit. Runs on a CPU with NumPy, outside Blender.

Author in metres, +X forward, +Y port, +Z up. Convert to glTF Y-up only when
serialising. UE Interchange mirrors ship Y and scales to cm on import.
"""
from __future__ import annotations

import json
import math
import struct
from collections import defaultdict
from pathlib import Path

import numpy as np


_DTYPES = {5121: "u1", 5123: "<u2", 5125: "<u4", 5126: "<f4"}
_COMPONENTS = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}


def norm(v):
    v = np.asarray(v, dtype=float)
    d = np.linalg.norm(v)
    if d < 1.e-10:
        raise ValueError(f"Undefined direction {v}")
    return v / d


def to_y_up(xyz):
    return np.asarray(xyz)[..., (0, 2, 1)] * (1., 1., -1.)


class Glb:
    """Append to the existing glTF buffer. Leave all other mesh nodes and transforms intact."""

    def __init__(self, src: Path | None = None):
        if src:
            with src.open("rb") as f:
                magic, version, size, size_json, tag = struct.unpack("<4sIII4s", f.read(20))
                if magic != b"glTF" or version != 2 or tag != b"JSON" or src.stat().st_size != size:
                    raise ValueError(f"Bad glTF header in {src}")
                self.doc = json.loads(f.read(size_json))
                size_bin, tag = struct.unpack("<I4s", f.read(8))
                self.source = f.read(size_bin)
                if tag != b"BIN\0" or len(self.source) != size_bin:
                    raise ValueError(f"Missing binary chunk in {src}")
        else:
            self.doc = {"asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": []}],
                        "nodes": [], "materials": [], "meshes": [], "bufferViews": [], "accessors": []}
            self.source = b""
        self.doc["asset"]["generator"] = "Tessel Yards / Wyvern refit"
        self.extra = bytearray()
        self.slots = {mat["name"]: idx for idx, mat in enumerate(self.doc["materials"])}

    def read(self, index):
        a = self.doc["accessors"][index]
        view = self.doc["bufferViews"][a["bufferView"]]
        count = _COMPONENTS[a["type"]]
        dt = np.dtype(_DTYPES[a["componentType"]])
        offset = view.get("byteOffset", 0) + a.get("byteOffset", 0)
        if offset >= len(self.source):
            buf = self.extra
            offset -= len(self.source)
        else:
            buf = self.source
        return np.ndarray((a["count"], count), dtype=dt, buffer=buf, offset=offset,
                          strides=(view.get("byteStride", count * dt.itemsize), dt.itemsize))

    def add(self, arr, semantic, normalized=False):
        a = np.asarray(arr)
        if a.ndim == 1:
            a = a.reshape(-1, 1)
        comp = next(i for i, dt in _DTYPES.items() if a.dtype == np.dtype(dt))
        kind = next(k for k, width in _COMPONENTS.items() if width == a.shape[1])
        view_id = len(self.doc["bufferViews"])
        view = {"buffer": 0, "byteOffset": len(self.source) + len(self.extra), "byteLength": a.nbytes,
                "target": 34963 if semantic == "indices" else 34962}
        self.extra.extend(a.tobytes())
        self.extra.extend(b"\0" * (-len(self.extra) % 4))
        self.doc["bufferViews"].append(view)
        accessor = {"bufferView": view_id, "componentType": comp, "type": kind, "count": len(a)}
        if normalized:
            accessor["normalized"] = True
        if semantic == "POSITION":
            accessor.update(min=a.min(axis=0).tolist(), max=a.max(axis=0).tolist())
        self.doc["accessors"].append(accessor)
        return len(self.doc["accessors"]) - 1

    def material(self, name, color=(0.3, 0.3, 0.3), roughness=0.5, metallic=0.2):
        if name not in self.slots:
            self.slots[name] = len(self.doc["materials"])
            self.doc["materials"].append({"name": name, "pbrMetallicRoughness": {
                "baseColorFactor": [*color, 1.], "roughnessFactor": roughness, "metallicFactor": metallic}})
        return self.slots[name]

    def triangles(self):
        total = 0
        for n in self.doc["nodes"]:
            if "mesh" not in n:
                continue
            for p in self.doc["meshes"][n["mesh"]]["primitives"]:
                total += self.doc["accessors"][p["indices"]]["count"] // 3
        return total

    def compact(self):
        """Drop the vertex data that nothing refers to any more. Replacing an accessor leaves the old one behind."""
        renamed, packed, accessors, views = {}, bytearray(), [], []

        def carry(index):
            if index not in renamed:
                a, data = dict(self.doc["accessors"][index]), np.ascontiguousarray(self.read(index))
                view = {"buffer": 0, "byteOffset": len(packed), "byteLength": data.nbytes}
                old = self.doc["bufferViews"][a["bufferView"]]
                if "target" in old:
                    view["target"] = old["target"]
                packed.extend(data.tobytes())
                packed.extend(b"\0" * (-len(packed) % 4))
                a.pop("byteOffset", None)
                a["bufferView"] = len(views)
                views.append(view)
                renamed[index] = len(accessors)
                accessors.append(a)
            return renamed[index]

        for mesh in self.doc["meshes"]:
            for prim in mesh["primitives"]:
                prim["indices"] = carry(prim["indices"])
                prim["attributes"] = {k: carry(v) for k, v in prim["attributes"].items()}
        self.doc["accessors"], self.doc["bufferViews"] = accessors, views
        self.source, self.extra = bytes(packed), bytearray()

    def write(self, path):
        size_bin = len(self.source) + len(self.extra)
        self.doc["buffers"] = [{"byteLength": size_bin}]
        payload = json.dumps(self.doc, separators=(",", ":"), allow_nan=False).encode()
        payload += b" " * (-len(payload) % 4)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("wb") as f:
            f.write(struct.pack("<4sIII4s", b"glTF", 2, 28 + len(payload) + size_bin, len(payload), b"JSON"))
            f.write(payload)
            f.write(struct.pack("<I4s", size_bin, b"BIN\0"))
            f.write(self.source)
            f.write(self.extra)


def expose_baked_wear(hull: Glb):
    """UE consumes COLOR_0. The V7 export kept white in slot zero and wear in slot one."""
    count = 0
    for mesh in hull.doc["meshes"]:
        for prim in mesh["primitives"]:
            a = prim["attributes"]
            if "COLOR_0" not in a or "COLOR_1" not in a:
                continue
            base, wear = hull.read(a["COLOR_0"]), hull.read(a["COLOR_1"])
            # Restrict this to the two documented layers. Do not replace a
            # later artist's colour data or an unrelated second colour map.
            if (base.dtype == np.dtype("u1") and wear.dtype == np.dtype("<u2")
                    and base.shape == wear.shape and base.shape[1] == 4
                    and np.all(base == 255) and np.all(wear[:, 2] == 0) and np.all(wear[:, 3] == 65535)
                    and np.any(wear[:, :2])):
                a["COLOR_0"], a["COLOR_1"] = a["COLOR_1"], a["COLOR_0"]
                count += len(wear)
    return count


def _control_masks(local, triangles):
    """Identify the two grips on a V7 pedestal. Keep entire connected solids.

    The stick, buttons, twin throttle handles and levers all extend above
    748 mm, clear of the boot and both guard rails. Grow from that plane
    through coincident seam vertices so long stems don't split at the base.
    """
    vertices, indices = np.unique(np.rint(local * 1.e6), axis=0, return_inverse=True)
    corners = indices.reshape(-1)[triangles]
    high = vertices[:, 1] > 748000
    pick = high[corners].any(axis=1)
    while pick.any() and not high[corners[pick]].all():
        high[corners[pick]] = True
        pick = high[corners].any(axis=1)
    right = local[triangles, 0] > 0.
    if np.any(pick & (right.any(axis=1) != right.all(axis=1))):
        raise ValueError("Unexpected bridge between pilot controls")
    return (~pick, pick & right[:, 0], pick & ~right[:, 0])


def split_pilot_controls(hull: Glb):
    """Move the original controls to two independent meshes, retaining their full attributes."""
    node = next(n for n in hull.doc["nodes"] if n["name"] == "wyv7_pilot_hotas")
    if (sum(n.get("mesh") == node["mesh"] for n in hull.doc["nodes"]) != 1
            or not np.allclose(node["rotation"], (0., -math.sqrt(.5), 0., math.sqrt(.5)))
            or not np.allclose(node["translation"], (7.02, 0., 0.))
            or not np.allclose(node.get("scale", 1.), 1.)):
        raise ValueError("Check pedestal pose and pivots against new Wyvern cockpit")
    mesh = hull.doc["meshes"][node["mesh"]]
    targets = (Glb(), Glb())
    for target, name in zip(targets, ("stick", "throttle")):
        target.doc["nodes"].append({"mesh": 0, "name": name})
        target.doc["scenes"][0]["nodes"].append(0)
        target.doc["meshes"].append({"name": name, "primitives": []})
    kept = []
    for prim in mesh["primitives"]:
        faces = hull.read(prim["indices"]).reshape(-1, 3)
        position = hull.read(prim["attributes"]["POSITION"])
        static, stick, throttle = _control_masks(position, faces)
        if static.any():
            if not static.all():
                prim["indices"] = hull.add(faces[static].reshape(-1), "indices")
            kept.append(prim)
        for target, mask in zip(targets, (stick, throttle)):
            if not mask.any():
                continue
            referenced, new_indices = np.unique(faces[mask].reshape(-1), return_inverse=True)
            attributes = {}
            for key, index in prim["attributes"].items():
                data = hull.read(index)[referenced]
                if key in ("POSITION", "NORMAL", "TANGENT"):
                    # Bake the pedestal's -90 degree Y orientation once. The
                    # result is in the same hull frame as the live MFDs.
                    data[:, :3] = data[:, [2, 1, 0]] * (-1., 1., 1.)
                    if key == "POSITION":
                        data += node["translation"]
                normalized = hull.doc["accessors"][index].get("normalized", False)
                attributes[key] = target.add(data, key, normalized)
            paint = hull.doc["materials"][prim["material"]]
            mat = target.material(paint["name"])
            target.doc["materials"][mat] = paint.copy()
            target.doc["meshes"][0]["primitives"].append({
                "material": mat, "attributes": attributes,
                "indices": target.add(new_indices.astype("<u4"), "indices")})
    mesh["primitives"] = kept
    if not kept or min(t.triangles() for t in targets) == 0:
        raise ValueError("Empty pilot pedestal or control")
    return targets


def restore_airframe(hull: Glb, unsplit: Path):
    """Recover original face assignments from the pre-partition V7 blueprint.

    Some V7 exports clear all material IDs to white during canopy extraction. Match
    original triangles on a 0.1 mm grid, including permutations. On retriangulated
    polygons accept only an unambiguous common material at all three vertices.
    Reuse the split mesh's own linked attributes. No original geometry is replaced,
    so the deployed gear, turrets, boarding ramp and canopy never enter this hull.
    """
    airframe = "wyvern_v7_airframe"

    def mesh(glb):
        return next(m for m in glb.doc["meshes"] if m["name"] == airframe)

    def data(glb, p):
        positions = glb.read(p["attributes"]["POSITION"])
        keys = [tuple(pt) for pt in np.rint(positions.astype("f8") * 10000.).astype("i4")]
        return keys, glb.read(p["indices"]).reshape(-1, 3)

    frame = mesh(hull)
    prims = frame["primitives"]
    if len(prims) > 1:
        return {"restored": False, "materials": len(prims)}
    source = Glb(unsplit)
    face_slots = defaultdict(set)
    vertex_slots = defaultdict(set)
    for prim in mesh(source)["primitives"]:
        name = source.doc["materials"][prim["material"]]["name"]
        if "glass" in name.lower():
            continue
        keys, triangles = data(source, prim)
        for key in keys:
            vertex_slots[key].add(name)
        for tri in triangles:
            face_slots[tuple(sorted(keys[i] for i in tri))].add(name)
    prim = prims[0]
    keys, faces = data(hull, prim)
    exact, regrouped = 0, defaultdict(list)
    for face_id, tri in enumerate(faces):
        key = tuple(sorted(keys[i] for i in tri))
        options = face_slots.get(key)
        if options:
            exact += 1
        else:
            options = set.intersection(*(vertex_slots[k] for k in key))
        if len(options) != 1:
            raise ValueError(f"No unique material at face {face_id} of {airframe}: {options}")
        regrouped[next(iter(options))].append(face_id)
    if len(regrouped) < 20:
        raise ValueError("Expected the original multi-material Wyvern airframe")
    # Give each primitive only its used vertices. The UE importer's node flattener
    # expands shared accessors once per material, which otherwise duplicates 62k
    # airframe vertices for every single trim colour.
    recovered = []
    for slot, indices in sorted(regrouped.items()):
        subset, local = np.unique(faces[indices].reshape(-1), return_inverse=True)
        attrs = {}
        for semantic, idx in prim["attributes"].items():
            attrs[semantic] = hull.add(hull.read(idx)[subset], semantic, hull.doc["accessors"][idx].get("normalized", False))
        recovered.append({"material": hull.material(slot), "attributes": attrs,
                          "indices": hull.add(local.astype("<u4"), "indices")})
    frame["primitives"] = recovered
    return {"restored": True, "materials": len(recovered), "faces": len(faces), "exact": exact,
            "unique_vertex_matches": len(faces) - exact, "counts": {k: len(v) for k, v in sorted(regrouped.items())}}


def rounded_rect(width, height, cut=0.):
    """A counterclockwise ring in the local XY plane of a part."""
    a, b = width / 2., height / 2.
    c = min(cut, a * 0.85, b * 0.85)
    if c <= 0.:
        return np.array([(-a, -b), (a, -b), (a, b), (-a, b)])
    return np.array([(-a+c, -b), (a-c, -b), (a, -b+c), (a, b-c),
                     (a-c, b), (-a+c, b), (-a, b-c), (-a, -b+c)])


def ring(center, x_axis, y_axis, width, height, cut=0.):
    uv = rounded_rect(width, height, cut)
    return np.asarray(center) + np.outer(uv[:, 0], x_axis) + np.outer(uv[:, 1], y_axis)


def disc(center, n, radius, count=16):
    n = norm(n)
    right = norm(np.cross(n, (0., 1., 0.) if abs(n[1]) < 0.95 else (1., 0., 0.)))
    up = np.cross(n, right)
    angles = np.arange(count) * (math.tau / count)
    return np.asarray(center) + radius * (np.outer(np.cos(angles), right) + np.outer(np.sin(angles), up))


class Mesh:
    def __init__(self):
        self.groups = defaultdict(list)
        self.round = defaultdict(set)      # facets of turned and bent parts, by paint: shaded as one surface

    def lathe(self, base, axis, profile, paint, n=40, start=None):
        """Turned part. The profile is (height along the axis, radius); a radius of 0 closes an end."""
        axis = norm(axis)
        rings = [disc(np.asarray(base)+axis*h, axis, max(radius, 1.e-5), n) for h, radius in profile]
        first = len(self.groups[paint])
        for lower, upper in zip(rings[:-1], rings[1:]):
            for i in range(n):
                quad = [lower[i-1], lower[i], upper[i], upper[i-1]]
                for tri in (quad[:3], [quad[0], quad[2], quad[3]]):
                    if np.linalg.norm(np.cross(tri[1]-tri[0], tri[2]-tri[0])) > 1.e-9:
                        self.groups[paint].append(tuple(tri))
        self.round[paint].update(range(first, len(self.groups[paint])))

    def tube(self, points, radius, paint, bend=.03, n=14, steps=6):
        """Bent pipe or cable: straight runs with an arc of the given radius at every corner, and flat ends."""
        points = [np.asarray(p, dtype=float) for p in points]
        path = [points[0]]
        for a, b, c in zip(points, points[1:], points[2:]):
            u, v = norm(a-b), norm(c-b)
            reach = min(bend, .49*np.linalg.norm(a-b), .49*np.linalg.norm(c-b))
            for t in np.linspace(0., 1., steps+1):
                path.append((1.-t)**2*(b+u*reach) + 2.*t*(1.-t)*b + t*t*(b+v*reach))
        path.append(points[-1])
        path = [p for i, p in enumerate(path) if not i or np.linalg.norm(p-path[i-1]) > 1.e-6]
        way = [norm(path[min(i+1, len(path)-1)]-path[max(i-1, 0)]) for i in range(len(path))]
        side = norm(np.cross(way[0], (0., 0., 1.) if abs(way[0][2]) < .9 else (1., 0., 0.)))
        turn = np.linspace(0., 2.*np.pi, n, endpoint=False)
        rings = []
        for p, d in zip(path, way):
            side = norm(side-d*np.dot(side, d))      # (carried along, so that the tube never twists)
            up = np.cross(d, side)
            rings.append(p+radius*(np.outer(np.cos(turn), side)+np.outer(np.sin(turn), up)))
        first = len(self.groups[paint])
        for lower, upper in zip(rings[:-1], rings[1:]):
            for i in range(n):
                self.groups[paint] += [(lower[i-1], lower[i], upper[i]), (lower[i-1], upper[i], upper[i-1])]
        self.round[paint].update(range(first, len(self.groups[paint])))
        self.face(rings[0][::-1], paint, -way[0])
        self.face(rings[-1], paint, way[-1])

    def face(self, points, paint, towards=None):
        """Flat facet, convex, optionally oriented by a supplied outward normal."""
        p = np.asarray(points, dtype=float)
        if towards is not None and np.dot(np.cross(p[1] - p[0], p[2] - p[0]), towards) < 0.:
            p = p[::-1]
        self.groups[paint].extend((p[0], p[i], p[i+1]) for i in range(1, len(p)-1))

    def loft(self, rings, paint, cap=True, inward=False):
        """Sweep convex cross-sections, correcting winding on mirrored pieces."""
        points = np.asarray(rings, dtype=float)
        normal = np.cross(points[0, 1] - points[0, 0], points[0, 2] - points[0, 0])
        if (np.dot(normal, (points[-1] - points[0]).mean(axis=0)) < 0.) != inward:
            points = points[:, ::-1]
        if cap:
            self.face(points[0, ::-1], paint)
            self.face(points[-1], paint)
        for first, last in zip(points[:-1], points[1:]):
            for i in range(len(first)):
                self.face((first[i-1], first[i], last[i], last[i-1]), paint)

    def plate(self, top, direction, depth, paint, edge=0.):
        """An edge break catches the sun at grazing angles, even on small raised panels."""
        p = np.asarray(top, dtype=float)
        vec = norm(direction)
        if edge > 0.:
            edge = min(depth * 0.48, edge)
            center = p.mean(axis=0)
            distances = np.linalg.norm(p - center, axis=1)
            inset = p - (p - center) * (edge / np.maximum(distances[:, None], edge))
            self.loft([p - vec * depth, p - vec * edge, inset], paint)
        else:
            self.loft([p - vec * depth, p], paint)

    def box(self, center, dims, paint, cut=0.0, edge=0., basis=np.eye(3)):
        w, h, depth = dims
        x, y, z = basis
        self.plate(ring(np.array(center) + z * (depth / 2.), x, y, w, h, cut), z, depth, paint, edge)

    def beam(self, a, b, width, height, paint, up=(0., 0., 1.), cut=0.):
        x = norm(np.subtract(b, a))
        y = norm(np.cross(up, x))
        z = np.cross(x, y)
        self.loft([ring(v, y, z, width, height, cut) for v in (a, b)], paint)

    def pipe(self, a, b, r, paint, n=12):
        axis = np.subtract(b, a)
        self.loft([disc(v, axis, r, n) for v in (a, b)], paint)

    def sleeve(self, rings, inner_rings, paint, lining=None):
        """Open-ended hollow housing from a set of matched inner and outer rings."""
        outer, inner = np.asarray(rings), np.asarray(inner_rings)
        self.loft(outer, paint, cap=False)
        self.loft(inner, lining or paint, cap=False, inward=True)
        for end in (0, -1):
            a, b = outer[end], inner[end]
            direction = (outer[end] - outer[-1 if end == 0 else 0]).mean(axis=0)
            for i in range(len(a)):
                self.face((a[i-1], a[i], b[i], b[i-1]), paint, direction)

    def keeper(self, centre, facing, radius, paint="Steel", count=8):
        """Recess, catch bevel, and dark hex socket in the centre."""
        def circle(offset, scale, n):
            return disc(centre + facing*(offset * radius), facing, radius * scale, n)
        self.loft([circle(-.16, 1.26, count), circle(.08, 1.26, count)], "Seal", cap=False)
        self.face(circle(.08, 1.26, count), "Seal", facing)
        self.loft([circle(.08, 1., count), circle(.29, .86, count)], paint, cap=False)
        self.face(circle(.29, .86, count), paint, facing)
        self.face(circle(.32, .51, 6), "Seal", facing)

    @staticmethod
    def rounded(p, n, area, soft, normals, crease=.72):
        """Share normals between neighbouring facets of round parts, up to an edge sharper than about 44 degrees."""
        corners = defaultdict(list)
        keys = [tuple(k) for k in np.rint(p[soft].reshape(-1, 3)*1.e5).astype("i8")]
        for at, key in enumerate(keys):
            corners[key].append(soft[at//3])
        for at, key in enumerate(keys):
            i = soft[at//3]
            near = [j for j in corners[key] if np.dot(n[i], n[j]) > crease]
            normals[i, at % 3] = norm(np.sum([n[j]*area[j] for j in near], axis=0))
        return normals

    def add_to(self, doc: Glb, name, palette, *, smooth=()):
        """Serialize hard surfaces and optional smooth fabric slots with UVs in metres/4."""
        out = []
        counts = {}
        bounds = []
        for paint, group in sorted(self.groups.items()):
            if not group:
                continue
            p = np.asarray(group)
            n = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
            area = np.linalg.norm(n, axis=1)
            if not np.isfinite(p).all() or np.any(area < 1.e-10):
                raise ValueError(f"Invalid {paint} facet in {name}: {p[np.argmin(area)]}")
            n /= area[:, None]
            uv = np.empty((len(p), 3, 2))
            for axis in range(3):
                subset = np.abs(n).argmax(axis=1) == axis
                uv[subset] = p[subset][..., ((axis+1) % 3, (axis+2) % 3)] * 0.25
            normals = np.repeat(n[:, None, :], 3, axis=1)
            if paint in smooth:
                # Sew coincident corners even when their chart differs. Corner
                # angles keep the large panels from flattening tight piping.
                _, index = np.unique(p.reshape(-1, 3).astype("<f4"), axis=0, return_inverse=True)
                index = index.reshape(-1)
                seam = np.zeros((int(index.max()) + 1, 3))
                u = np.roll(p, 1, axis=1) - p
                v = np.roll(p, -1, axis=1) - p
                angle = np.arctan2(area[:, None], np.sum(u*v, axis=2))
                np.add.at(seam, index, (normals * angle[:, :, None]).reshape(-1, 3))
                magnitude = np.linalg.norm(seam, axis=1)
                if np.any(magnitude < 1.e-6):
                    raise ValueError(f"Opposed fabric surfaces in {name}: {paint}")
                normals = (seam / magnitude[:, None])[index].reshape(p.shape)
            soft = sorted(self.round.get(paint, ()))
            if soft:
                normals = self.rounded(p, n, area, np.array(soft), normals)
            vectors = np.concatenate([to_y_up(p), to_y_up(normals), uv], axis=2)
            vertices, indices = np.unique(vectors.astype("<f4").reshape(-1, 8), axis=0, return_inverse=True)
            color, rough, metal = palette[paint]
            rgba = [(int(color[k:k+2], 16) / 255.) ** 2.2 for k in (0, 2, 4)]
            out.append({"material": doc.material("TYR_" + paint, rgba, rough, metal),
                        "attributes": {"POSITION": doc.add(vertices[:, :3], "POSITION"),
                                       "NORMAL": doc.add(vertices[:, 3:6], "NORMAL"),
                                       "TEXCOORD_0": doc.add(vertices[:, 6:8], "TEXCOORD_0")},
                        "indices": doc.add(indices.reshape(-1).astype("<u4"), "indices")})
            counts[paint] = len(p)
            bounds.extend((p.min(axis=(0, 1)), p.max(axis=(0, 1))))
        doc.doc["scenes"][doc.doc["scene"]]["nodes"].append(len(doc.doc["nodes"]))
        doc.doc["nodes"].append({"name": name, "mesh": len(doc.doc["meshes"])})
        doc.doc["meshes"].append({"name": name, "primitives": out})
        return {"materials": counts, "added_triangles": sum(counts.values()),
                "min_bl": np.round(np.min(bounds, axis=0), 4).tolist(), "max_bl": np.round(np.max(bounds, axis=0), 4).tolist()}
