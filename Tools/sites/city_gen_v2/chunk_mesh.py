"""Deterministic triangle writer for Port Meridian's generated static meshes.

Construction uses the same right-handed, Z-up metres as the site generator.
The only coordinate conversion happens at the glTF boundary. A visual primitive
per named slot keeps the existing UE kit importer in charge of material choice.
"""

from __future__ import annotations

from collections import defaultdict
import json
from pathlib import Path
import struct
from typing import Sequence

import numpy as np

XYZ = tuple[float, float, float]
Material = tuple[str, XYZ]


class _GLB:
    """One node with one mesh. Accessors are tightly packed and 4-byte aligned."""

    def __init__(self, name: str):
        self.blob = bytearray()
        self.doc = {
            "asset": {"version": "2.0", "generator": "SpaceGame Meridian city_gen_v2"},
            "scene": 0,
            "scenes": [{"nodes": [0]}],
            "nodes": [{"mesh": 0, "name": name}],
            "meshes": [{"primitives": [], "name": name}],
            "accessors": [],
            "bufferViews": [],
        }

    def add(self, data: np.ndarray, *, position: bool = False) -> int:
        data = np.ascontiguousarray(data)
        assert data.nbytes % 4 == 0
        indices = data.ndim == 1
        views = self.doc["bufferViews"]
        views.append({"buffer": 0, "byteOffset": len(self.blob), "byteLength": data.nbytes,
                      "target": 34963 if indices else 34962})
        self.blob.extend(data.tobytes())
        accessor = {
            "bufferView": len(views) - 1,
            "componentType": {"f": 5126, "B": 5121, "I": 5125}[data.dtype.char],
            "count": len(data),
            "type": "SCALAR" if indices else f"VEC{data.shape[1]}",
        }
        if position:
            accessor.update(min=data.min(0).tolist(), max=data.max(0).tolist())
        if data.dtype == np.uint8:
            accessor["normalized"] = True
        self.doc["accessors"].append(accessor)
        return len(self.doc["accessors"]) - 1

    @staticmethod
    def _corner_normals(q: np.ndarray, face_normals: np.ndarray, cosine: float) -> np.ndarray:
        """Angle-weight neighbouring faces in small curved shells, before planar UV splits.

        Only coincident corners within the specified crease share a normal.
        Keep end caps, inset edges and hard bends independent.
        """
        corners = q.reshape(-1, 3)
        indices = np.unique(corners, axis=0, return_inverse=True)[1].ravel()
        order = np.argsort(indices, kind="stable")
        edges = np.roll(q, -1, axis=1) - q
        first, second = edges, -np.roll(edges, 1, axis=1)
        angles = np.arctan2(np.linalg.norm(np.cross(first, second), axis=2),
                            (first * second).sum(2)).reshape(-1, 1)
        out = np.empty_like(corners)
        for group in np.split(order, np.flatnonzero(np.diff(indices[order]))+1):
            n = face_normals[group//3]
            weight = (n @ n.T) >= cosine
            out[group] = weight @ (angles[group] * n)
        length = np.linalg.norm(out, axis=1, keepdims=True)
        if (length < 1e-7).any():
            raise ValueError("Undefined smoothed normal")
        return out / length

    @staticmethod
    def _tile_origin(uv: np.ndarray, indices: np.ndarray) -> np.ndarray:
        """Rebase repeated surface UVs by whole periods on each welded island.

        A 900 m tile can have door seals only centimetres wide. Leaving
        coordinates at +/-112 repeats loses detail even at Nanite precision.
        Move whole connected islands together *after* the material, normal,
        position and UV weld. A per-triangle shift would add false seams.
        Only use on repeating planar projections. Never use on atlases.
        """
        from scipy.sparse import coo_matrix
        from scipy.sparse.csgraph import connected_components

        ids = indices.reshape(-1, 3)
        graph = coo_matrix((np.ones(ids.size, dtype=np.int32),
                            (ids.ravel(), np.roll(ids, 1, axis=1).ravel())), shape=(len(uv), len(uv)))
        n, island = connected_components(graph, directed=False)
        lo, hi = np.full((n, 2), np.inf), np.full((n, 2), -np.inf)
        np.minimum.at(lo, island, uv)
        np.maximum.at(hi, island, uv)
        shift = np.rint((lo+hi)*.5).astype(uv.dtype)
        return uv - shift[island]

    def primitive(self, triangles: np.ndarray, material: Material | None, *, smooth_cos=None,
                  local_tiles=False) -> None:
        # Z up -> Y up, same winding. Keep sharp curb and fascia normals across
        # coincident positions by welding all attributes together.
        points = triangles.reshape((-1, 3))[:, [0, 2, 1]].copy()
        points[:, 2] *= -1
        data = points
        if material is not None:
            q = points.reshape((-1, 3, 3))
            normals = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])
            normals /= np.linalg.norm(normals, axis=1, keepdims=True)
            # Pick the most orthogonal projection. UV origin stays locked to
            # each 900 m tile, a multiple of the four-metre material repeat.
            planes = np.array([[2, 1], [0, 2], [0, 1]])[np.abs(normals).argmax(axis=1)]
            uv = np.take_along_axis(q, planes[:, None, :], axis=2)
            uv[:, :, 1] *= -1  # glTF V points down
            vertex_normals = (np.repeat(normals, 3, axis=0) if smooth_cos is None else
                              self._corner_normals(q, normals, smooth_cos))
            data = np.c_[points, vertex_normals, uv.reshape((-1, 2)) * 0.25]
        if not np.isfinite(data).all():
            raise ValueError("Non-finite vertex data")
        data = np.ascontiguousarray(data, dtype="<f4")
        keys = data.view(np.dtype((np.void, data.dtype.itemsize * data.shape[1]))).ravel()
        _, unique, indices = np.unique(keys, return_index=True, return_inverse=True)
        data = data[unique]
        if local_tiles:
            if material is None:
                raise ValueError("Tiling requires a visual surface")
            data[:, 6:8] = self._tile_origin(data[:, 6:8], indices)
        attributes = {"POSITION": self.add(data[:, :3], position=True)}
        primitive = {"attributes": attributes, "indices": self.add(indices.astype("<u4").ravel())}
        if material is not None:
            name, color = material
            colors = np.empty((len(data), 4), dtype=np.uint8)
            colors[:] = np.rint(np.array([*color, 1]) * 255)
            attributes.update(NORMAL=self.add(data[:, 3:6]), TEXCOORD_0=self.add(data[:, 6:8]),
                              COLOR_0=self.add(colors))
            materials = self.doc.setdefault("materials", [])
            primitive["material"] = len(materials)
            materials.append({
                "name": name,
                "pbrMetallicRoughness": {"baseColorFactor": [*color, 1.0],
                                          "metallicFactor": 0.0, "roughnessFactor": 0.84},
            })
        self.doc["meshes"][0]["primitives"].append(primitive)

    def write(self, path: Path) -> None:
        self.doc["buffers"] = [{"byteLength": len(self.blob)}]
        encoded = json.dumps(self.doc, separators=(",", ":"), allow_nan=False).encode()
        encoded += b" " * (-len(encoded) % 4)
        with path.open("wb") as out:
            out.write(struct.pack("<4sIII4s", b"glTF", 2, 28 + len(encoded) + len(self.blob),
                                  len(encoded), b"JSON"))
            out.write(encoded)
            out.write(struct.pack("<I4s", len(self.blob), b"BIN\0"))
            out.write(self.blob)


class ChunkMesh:
    def __init__(self, materials: Sequence[Material]):
        self.materials = materials
        self.faces: dict[tuple[int, bool], list] = defaultdict(list)

    def face(self, vertices: Sequence[XYZ], slot: int, *, collide: bool = True) -> None:
        """Emit a triangle, quad, or convex polygon in counterclockwise order."""
        group = self.faces[slot, collide]
        for i in range(1, len(vertices) - 1):
            group.append((vertices[0], vertices[i], vertices[i + 1]))

    def translate(self, offset: XYZ) -> None:
        for key, faces in self.faces.items():
            self.faces[key] = list(np.asarray(faces, dtype=np.float64) + offset)

    def triangles(self) -> dict[tuple[int, bool], np.ndarray]:
        result = {}
        for key, faces in self.faces.items():
            q = np.asarray(faces, dtype="<f4")
            # Coincident endpoints occur where adjacent mitres converge. Do
            # this in output precision so these never become invalid normals.
            edges = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])
            q = q[np.linalg.norm(edges, axis=1) > 1e-6]
            if len(q):
                result[key] = q
        return result

    def export(self, cid: str, out_dir: Path, *, collision_source: ChunkMesh | None = None,
               local_tiles: bool = False) -> dict:
        # A render-only rebuild may cut new visible boundaries into the road.
        # In that case feed the original physical tessellation to Chaos.
        groups = self.triangles()
        visual = _GLB(cid)
        names = []
        for slot in sorted({s for s, _ in groups}):
            parts = [tris for (s, _), tris in groups.items() if s == slot]
            visual.primitive(np.concatenate(parts), self.materials[slot], local_tiles=local_tiles)
            names.append(self.materials[slot][0])
        collider = _GLB(cid + "_c")
        physics = collision_source.triangles() if collision_source is not None else groups
        solid = np.concatenate([tris for (_, collide), tris in physics.items() if collide])
        collider.primitive(solid, None)
        out_dir.mkdir(parents=True, exist_ok=True)
        visual.write(out_dir / f"{cid}.glb")
        collider.write(out_dir / f"{cid}_c.glb")
        points = np.concatenate(list(groups.values())).reshape((-1, 3))
        return {
            "id": cid,
            "glb": f"{cid}.glb", "collision_glb": f"{cid}_c.glb",
            "collision_valid": True, "has_uvs": True, "has_color_0": True,
            "tris": len(points) // 3, "collision_tris": len(solid),
            "bounds_min": [round(float(x), 3) for x in points.min(axis=0)],
            "bounds_max": [round(float(x), 3) for x in points.max(axis=0)],
            "materials": names,
        }


def subtract_plazas(mesh, plazas, origin):
    """Trim overlapping terrain, streets and risers to the station perimeter.

    Cutting only the flat parcel triangles leaves raised streets passing
    through the building or seals the escalator shaft at pavement height.
    Work in three dimensions so the cut edges retain the street grade.
    """
    if not plazas:
        return

    def clipped(poly, base, nx, ny, sign):
        if not poly:
            return []
        output = []
        a = poly[-1]
        sa = sign * ((a[0] - base[0]) * nx + (a[1] - base[1]) * ny)
        for b in poly:
            sb = sign * ((b[0] - base[0]) * nx + (b[1] - base[1]) * ny)
            if (sa < 0) != (sb < 0):
                output.append(a + (b - a) * (sa / (sa - sb)))
            if sb >= 0:
                output.append(b)
            a, sa = b, sb
        return output

    for key, faces in mesh.faces.items():
        q = np.asarray(faces, dtype="f8")
        if not len(q):
            continue
        for plaza in plazas:
            ring = np.asarray(plaza["ring"]) - origin[:2]
            z = plaza["origin"][2] - origin[2]
            low = np.r_[ring.min(axis=0), z-9.]
            high = np.r_[ring.max(axis=0), z+3.8]
            inside = ((q.max(axis=1) >= low) & (q.min(axis=1) <= high)).all(axis=1)
            if not np.any(inside):
                continue
            triangles = []
            for tri in q[inside]:
                poly = list(tri)
                for i, b in enumerate(ring):
                    a = ring[i-1]
                    dx, dy = b-a
                    keep = clipped(poly, a, -dy, dx, -1.)
                    for j in range(1, len(keep)-1):
                        triangles.append((keep[0], keep[j], keep[j+1]))
                    poly = clipped(poly, a, -dy, dx, 1.)
                    if len(poly) < 3:
                        break
            q = q[~inside]
            if triangles:
                q = np.concatenate((q, np.asarray(triangles)))
        mesh.faces[key] = list(q)
