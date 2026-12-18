"""Resolve a project's placements into geometry in its own local metre frame."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
import hashlib
import json
import math
from pathlib import Path

import numpy as np

from ..plans import PITCH
from ..concourse import STATION, SHA as STATION_SHA
from .geometry import Triangles, intersects, matrix
from .sources import Sources, annotation, source_policy


@dataclass(frozen=True)
class Part:
    key: str
    plot: str
    pose: tuple
    role: str
    scale: float = 1.0

    @classmethod
    def read(cls, item):
        pose = tuple(map(float, item.pose()))
        if len(pose) != 4 or not all(map(math.isfinite, pose)) or not item.key:
            raise ValueError(f"Invalid placement {item}")
        return cls(str(item.key), str(item.plot), pose, str(item.role))


@dataclass(frozen=True)
class Host:
    part: Part
    source: Path

    @property
    def key(self):
        return self.part.key

    def label(self):
        return f"{self.part.plot}/{self.key} at {tuple(round(v, 3) for v in self.part.pose)}"


class Frame:
    """One rigid block-to-site transform. All distances are metres."""

    def __init__(self, town):
        axis = town.basis
        self.origin = np.array([axis.x, axis.y, town.ground], float)
        self.angle = float(axis.angle)
        self.rotation = matrix(self.angle)
        if not np.isfinite(self.origin).all() or not math.isfinite(self.angle):
            raise ValueError("Invalid project frame")

    def local(self, site_xyz):
        return np.subtract(site_xyz, self.origin) @ self.rotation.T

    def site(self, xyz):
        return np.asarray(xyz) @ self.rotation + self.origin

    def row(self, part):
        x, y, z, yaw = part.pose
        return [
            part.key,
            [
                round(float(v), 5)
                for v in (*self.site((x, y, z)), (self.angle + yaw + 180.0) % 360.0 - 180.0)
            ],
        ]

    def placed(self, key, row, role):
        if len(row) < 6 or not np.isfinite(row).all() or any(row[6:8]):
            raise ValueError(f"Unsupported or tilted source placement {key} {row}")
        scale = float(row[8]) if len(row) > 8 else 1.0
        if scale <= 0.0:
            raise ValueError(f"Invalid source scale for {key}")
        pose = (*map(float, self.local(row[2:5])), float(row[5] - self.angle))
        return Part(key, role, pose, role, scale)


def ground_parts(frame, sources):
    count = sources.city()["counts"]["procedural_ground_chunks"]
    for key, row in sources.active()[:count]:
        if not key.startswith("meridian_next_chunk_") and key != "th01_pier":
            raise ValueError(f"Unexpected ground source {key}")
        yield frame.placed(key, row, "ground")


def transformed_bounds(part, bounds):
    lo, hi = bounds
    transform = matrix(part.pose[3]) * part.scale
    centre = (lo + hi) * 0.5 @ transform + part.pose[:3]
    size = (hi - lo) * 0.5 @ abs(transform)
    return centre - size, centre + size


class Scene(Triangles):
    """An iterable of real placements plus their compiled source meshes.

    The optional ground iterable holds (key, local XYZ+yaw, scale) triples.
    Pass ground=False for an isolated test building with its own floor.
    """

    def __init__(
        self, town, placements, *, folders=(), ground=True, sources=None, route_only=False
    ):
        self.town = town
        self.frame = Frame(town)
        self.block = int(town.bid)
        self.parts = tuple(p if isinstance(p, Part) else Part.read(p) for p in placements)
        if not self.parts and not route_only:
            raise ValueError("Empty project")
        self.sources = sources or Sources(folders)
        self._signatures = set()
        self.notes = []
        self.missing = Counter()
        self.companions = Counter()
        self.annotations = {}
        self.spec = {}
        self.host = []
        self.art = []
        self.visual_only = []
        self.ground = []
        self._ground_installed = False
        self.neighbors = []
        self.complex = set()
        self._identities = {(p.key, p.pose) for p in self.parts}
        if len(self._identities) != len(self.parts):
            self.notes.append("Duplicate project placements")
        self.site_rows = [self.frame.row(p) for p in self.parts]
        self._load(self.parts)
        self.structures = len(self.host)
        self.study = False
        for path, manifest in self.sources.assemblies.items():
            if self.parts and self.block in manifest.blocks:
                self.study |= manifest.study
                if manifest.blocks[self.block] != self.site_rows:
                    self.notes.append(f"Project placements differ from {path.name}")
        self.add_ground(ground)

    def add_ground(self, ground, points=()):
        """Crop ground only after including off-site approach and film paths."""
        if ground is False:
            return
        if self._ground_installed:
            raise ValueError("Ground has already been installed")
        self._ground_installed = True
        tiles = (
            ground_parts(self.frame, self.sources)
            if ground is True
            else (Part(k, "ground", tuple(pose), "ground", scale) for k, pose, scale in ground)
        )
        self._load(tiles, bounds=self._ground_bounds(points))

    def _ground_bounds(self, points):
        # Keep the actual approach surface beyond each wall. Include low and
        # high parts of the lot even when a tower has a very small footprint.
        bounds = np.array([p.pose[:3] for p in self.parts] or [(0.0, 0.0, 0.0)])
        lo, hi = bounds.min(0), bounds.max(0)
        lo[2] = min(lo[2], 0.0)
        if len(self.tri):
            lo = np.minimum(lo, self.tri.min((0, 1)))
            hi = np.maximum(hi, self.tri.max((0, 1)))
        if getattr(self.town, "site", None) is not None:
            a, b, c, d = self.town.site.bounds
            lo[:2] = np.minimum(lo[:2], [a, b])
            hi[:2] = np.maximum(hi[:2], [c, d])
        for route in points:
            lo = np.minimum(lo, route.min(0))
            hi = np.maximum(hi, route.max(0))
        return lo - [18.0, 18.0, 0.7], hi + [18.0, 18.0, 3.5]

    def _register(self, p, visual, proxy):
        if visual and proxy and visual.parent != proxy.parent:
            self.notes.append("Mixed visual and collision export directories for " + p.key)
        spec = (
            self.sources.contract(p.key, (visual or proxy).parent)
            if visual or proxy
            else {"id": p.key}
        )
        kind = source_policy(spec, visual, proxy)
        if "signature" in spec:
            self._signatures.add((visual, proxy))
            if spec["signature"] != self.sources.signed(visual, proxy):
                self.notes.append("GLB signature differs from manifest for " + p.key)
        if p.role == "venue":
            from ... import soundhall

            if p.key == soundhall.KEY:
                spec = dict(spec, routes=soundhall.ROUTES, exits=soundhall.DOORS)
        if p.role != "neighbor":
            self.spec[p.key] = spec
            row = self.annotations.setdefault(
                p.key,
                dict(
                    kind=kind,
                    purpose=annotation(spec, p.role),
                    uses=0,
                    roles={},
                    declared_collision=spec.get("collision_triangles"),
                    routes=len(spec.get("routes", ())),
                    exits=len(spec.get("exits", ())),
                    companions=list(spec.get("companions", ())),
                ),
            )
            row["uses"] += 1
            row["roles"][p.role] = row["roles"].get(p.role, 0) + 1
            for companion in row["companions"]:
                if (companion, p.pose) not in self._identities:
                    self.companions[companion] += 1
        if kind == "missing":
            self.missing[p.key] += 1
        return kind, spec

    def _load(self, parts, bounds=None):
        arrays = []
        owners = []
        if hasattr(self, "tri"):
            arrays.append(self.tri)
            owners.append(self.ix)
        for p in parts:
            proxy = self.sources.files.get(p.key + "_c")
            visual = self.sources.files.get(p.key)
            # The legacy civic hall uses its imported source surface for
            # complex collision. Restrict this to the surveyed, pinned GLB.
            if p.key == STATION and visual and not proxy:
                current = self.sources.signed(visual, None)
                if current != STATION_SHA:
                    raise ValueError(
                        f"Concourse {visual} SHA-256 {current}, expected {STATION_SHA}. "
                        "Use --folder with the installed station source"
                    )
                proxy = visual
                self._signatures.add((visual, None))
                self.complex.add(p.key)
            if bounds is not None:
                if proxy is None:
                    self.missing[p.key] += 1
                    continue
                if not intersects(*transformed_bounds(p, self.sources.bounds(proxy)), *bounds):
                    continue
                kind, spec = "collision", {}
            else:
                kind, spec = self._register(p, visual, proxy)
                if p.role == "neighbor":
                    self.neighbors.append(p.key)
            if visual:
                art = Host(p, visual)
                self.art.append(art)
                if kind == "visual_only":
                    self.visual_only.append(art)
            if kind not in {"collision", "collision_only"}:
                continue
            raw = self.sources.proxy(proxy)
            expected = spec.get("collision_triangles")
            if expected is not None and expected != len(raw):
                self.notes.append("Proxy triangle count differs from manifest for " + p.key)
            t = raw @ (matrix(p.pose[3]) * p.scale) + p.pose[:3]
            if bounds is not None:
                t = t[intersects(t.min(1), t.max(1), *bounds)]
                if not len(t):
                    continue
                self.ground.append(p.key)
            owners.append(np.full(len(t), len(self.host), np.int32))
            arrays.append(t)
            self.host.append(Host(p, proxy))
        self.index_faces(np.concatenate(arrays) if arrays else [])
        self.ix = np.concatenate(owners) if owners else np.empty(0, np.int32)

    def add_neighbors(self, parts):
        """Append a prefiltered nearby layer before running any checks."""
        if self.neighbors:
            raise ValueError("Neighbors have already been installed")
        if parts:
            self._load(parts)

    def add_background(self, part):
        """An earlier building near a lens, outside every physical test."""
        path = self.sources.files.get(part.key)
        if path is not None:
            self.art.append(Host(part, path))
        else:
            self.notes.append("Missing neighboring artwork for " + part.key)

    def owner(self, i):
        return self.host[self.ix[i]]

    def who(self, i):
        return self.owner(i).label()

    def owns_stair(self, host, index):
        flight = self.town.stairs[index]
        p = self.host[host].part
        origin = (flight.axis.x, flight.axis.y, flight.lower * PITCH)
        return (p.role in {"stair", "stairs"} or p.key.endswith("_stair")) and math.dist(
            p.pose[:3], origin
        ) < 0.01

    def summary(self):
        fingerprint = hashlib.sha256()
        for h in self.host:
            record = [h.key, h.part.pose, h.part.scale, self.sources.digests[h.source]]
            fingerprint.update(json.dumps(record, separators=(",", ":")).encode())
        notes = set(self.notes)
        if not self.host:
            notes.add("No collision meshes resolved")
        if self.companions:
            notes.add("Missing one or more declared companion placements")
        notes.update("Source changed during verification: " + f for f in self.sources.changed())
        counts = Counter()
        for row in self.annotations.values():
            counts[row["kind"]] += row["uses"]
        return dict(
            block=self.block,
            study=self.study,
            sha256=fingerprint.hexdigest(),
            signatures_checked=len(self._signatures),
            complex_surfaces=sorted(self.complex),
            placements=len(self.parts),
            colliders=self.structures,
            triangles=len(self.tri),
            ground=self.ground,
            neighbors=dict(Counter(self.neighbors)),
            categories=dict(counts),
            missing=dict(self.missing),
            notes=sorted(notes),
            unplaced_companions=dict(self.companions),
        )
