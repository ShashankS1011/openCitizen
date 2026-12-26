"""Generated-kit discovery and the collision contracts shared by city projects."""

from __future__ import annotations

import hashlib
import json
from collections import OrderedDict
from pathlib import Path
import struct
import numpy as np

from .....unreal.import_meridian_works import pendant
from ...quarters import survey
from ...walkin_survey import read_triangles
from .assembly import Manifest


def inactive(key):
    """Name-based exclusions mirrored from the Quarters and street runtime."""
    return (
        key.startswith(("ub49_wallfront_","ub49_loft_","ub49_sorting_","ub49_upper_","ub49_riser_","mp45_", "hv37_", "mk47_", "nl41_cape", "nl41_word_", "mg39_v_"))
        or pendant(key)
        or key.endswith("_grade")
        or key.startswith(("nl41_", "ex44_"))
        and key.endswith("_glass")
        or key.startswith("ub49_")
        and key.endswith(("_intake", "_diffuser"))
    )


def source_policy(spec, visual, proxy):
    """A missing collision file alone never declares visual-only art."""
    key = spec.get("id", "")
    count = spec.get("collision_triangles")
    if count is not None and (type(count) is not int or count < 0):
        raise ValueError(f"Invalid collision count for {key}")
    if inactive(key) or spec.get("glass") is True:
        if count or proxy:
            raise ValueError(f"Inactive part has a contradictory collider: {key}")
        return "visual_only" if visual else "missing"
    if count == 0:
        if proxy:
            raise ValueError(f"Zero-count part has a stale collider: {key}")
        return "visual_only" if visual else "missing"
    if proxy:
        return "collision" if visual else "collision_only"
    return "missing"


def annotation(spec, role):
    if spec.get("routes"):
        return "traversable"
    if spec.get("glass") is True:
        return "glass"
    if role in {"booth", "court"}:
        return "sealed" if "routes" in spec else "unannotated"
    return "non_interior"


class Sources:
    """Per-run caches. Rebuilding a mesh in another process invalidates the result."""

    def __init__(self, folders):
        folders = tuple(map(Path, folders))
        for folder in folders:
            if not folder.is_dir():
                raise FileNotFoundError(folder)
        self.files = survey.files(*folders)
        self.manifests = {}
        self.assemblies = {}
        self.watched = {}
        self.envelopes = {}
        self.digests = {}
        self.signatures = {}
        self._city = None
        self._active = None
        self._proxies = OrderedDict()
        self._bytes = 0

    def city(self):
        if self._city is None:
            self.watch(survey.source())
            self._city = survey.load()
        return self._city

    def active(self):
        if self._active is None:
            for layer in survey.LAYERS:
                self.watch(survey.source(layer))
            self.watch(survey.SOURCE / "SpaceMeridianSkyline.h")
            self._active = survey.instances(self.city())[0]
        return self._active

    def preload(self, keys):
        for key in sorted(set(keys)):
            path = self.files.get(key) or self.files.get(key + "_c")
            if path:
                self.contract(key, path.parent)

    @staticmethod
    def epoch(path):
        info = path.stat()
        return info.st_mtime_ns, info.st_size, info.st_ino

    def watch(self, path):
        epoch = self.epoch(path)
        if self.watched.setdefault(path, epoch) != epoch:
            raise ValueError(f"Input changed during verification: {path}")

    def changed(self):
        for file, epoch in self.watched.items():
            if not file.is_file() or self.epoch(file) != epoch:
                yield str(file)

    def signed(self, visual, proxy):
        """Kit signatures hash the complete visual followed by its collision GLB."""
        pair = (visual, proxy)
        if pair not in self.signatures:
            digest = hashlib.sha256()
            for path in pair:
                if path:
                    self.watch(path)
                    with path.open("rb") as fp:
                        while chunk := fp.read(1 << 20):
                            digest.update(chunk)
            self.signatures[pair] = digest.hexdigest()
        return self.signatures[pair]

    def contract(self, key, folder):
        if folder not in self.manifests:
            rows = {}
            docs = sorted(folder.glob("*.json"), key=lambda p: (p.name != "inventory.json", p.name))
            for path in docs:
                self.watch(path)
                data = json.loads(path.read_bytes())
                if not isinstance(data, dict):
                    continue
                if ("placements" in data and "block" in data) or (
                    "assemblies" in data and "parts" in data
                ):
                    self.assemblies[path] = Manifest.read(data)
                # Inventories can supply entrances while the export manifest
                # supplies collision counts. Join only by the exact part ID.
                for part in data.get("parts", ()):
                    if not isinstance(part, dict) or "id" not in part:
                        continue
                    old = rows.setdefault(part["id"], {})
                    for field in ("collision_triangles", "routes", "exits", "glass", "signature"):
                        if field in part and field in old and part[field] != old[field]:
                            raise ValueError(f"Conflicting {field} for {part['id']} in {folder}")
                    old.update(part)
            self.manifests[folder] = rows
        return self.manifests[folder].get(key, {"id": key})

    def bounds(self, path):
        """Read accessor bounds without allocating a whole city tile."""
        if path not in self.envelopes:
            self.watch(path)
            with path.open("rb") as fp:
                header = fp.read(20)
                if len(header) != 20:
                    raise ValueError(f"Short GLB header in {path}")
                magic, version, size, length, kind = struct.unpack("<4sIII4s", header)
                if (
                    (magic, version, kind) != (b"glTF", 2, b"JSON")
                    or size != self.watched[path][1]
                    or length > size - 20
                ):
                    raise ValueError(f"Invalid GLB in {path}")
                doc = json.loads(fp.read(length))
            if (
                len(doc["nodes"]) != 1
                or doc["nodes"][0].get("mesh") != 0
                or set(doc["nodes"][0]) - {"mesh", "name", "extras"}
            ):
                raise ValueError(f"Bake transforms before verifying {path}")
            bounds = []
            for p in doc["meshes"][0]["primitives"]:
                if p.get("mode", 4) != 4 or "indices" not in p:
                    raise ValueError(f"Expected indexed triangles in {path}")
                pos = doc["accessors"][p["attributes"]["POSITION"]]
                bounds.append((pos["min"], pos["max"]))
            values = np.asarray(bounds, dtype=float)
            if (
                values.shape != (len(bounds), 2, 3)
                or not np.isfinite(values).all()
                or (values[:, 0] > values[:, 1]).any()
            ):
                raise ValueError(f"Invalid position bounds in {path}")
            lo, hi = values[:, 0].min(0), values[:, 1].max(0)
            self.envelopes[path] = np.array([[lo[0], -hi[2], lo[1]], [hi[0], -lo[2], hi[1]]])
        return self.envelopes[path]

    def triangles(self, path):
        self.watch(path)
        lo, hi = self.bounds(path)
        raw = path.read_bytes()
        faces = read_triangles(raw)
        if not len(faces) or not np.isfinite(faces).all():
            raise ValueError(f"Missing or invalid triangles in {path}")
        if (faces.min((0, 1)) < lo - 0.001).any() or (faces.max((0, 1)) > hi + 0.001).any():
            raise ValueError(f"Mesh extends beyond declared bounds in {path}")
        self.digests[path] = hashlib.sha256(raw).hexdigest()
        return faces

    def proxy(self, path):
        """Retain a small working set when several towns use the same kit."""
        if path in self._proxies:
            self.watch(path)
            self._proxies.move_to_end(path)
            return self._proxies[path]
        tri = self.triangles(path)
        budget = 64 * 1024 * 1024
        if tri.nbytes <= budget:
            while self._bytes + tri.nbytes > budget:
                self._bytes -= self._proxies.popitem(last=False)[1].nbytes
            self._bytes += tri.nbytes
            self._proxies[path] = tri
        return tri
