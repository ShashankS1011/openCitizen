"""Reconstruct the inclined faces and their openings from the delivered GLBs.

Only the first fifteen metres above the datum are eligible. Never extend
the casing footprint over other visible or physical parts of the host.
In particular the cracker uses a separate collision mesh. Its foundation
must back the entire patch too.
"""

from __future__ import annotations

from dataclasses import dataclass
import json
from math import atan2, pi
import struct

import numpy as np
import shapely as s

from . import CRACKER, SIZES
from ..footings.faces import Plane
from ..roadside.measure import _box_hit


@dataclass(frozen=True)
class Bearing:
    edge: int
    plane: Plane
    support: object
    projections: np.ndarray

    def clear(self, style, mid, sill):
        w, h, d = SIZES[style]
        a, b = mid - w * 0.5, mid + w * 0.5
        t = sill + h
        if not self.support.covers(s.box(a, sill, b, t)):
            return False
        # An overhead connection can pass in front of an entire return,
        # leaving clear mounting depth below. Test the real volume rather
        # than discarding the ground plane under its long projection.
        half = np.array([w * 0.5 + 0.045, h * 0.5 + 0.052, d * 0.5 + 0.045])
        centre = np.array([mid, 0.5 * (sill + t), 0.5 * d])
        return not _box_hit(self.projections - centre, half)


def _basement(assets, path):
    t = assets.triangles(path)
    eligible = (t[:, :, 2].min(1) < 18.0) & (t[:, :, 2].max(1) > 0.03)
    return t[eligible].astype(float), eligible


def _finish(path, eligible):
    with path.open("rb") as stream:
        header = stream.read(20)
        doc = json.loads(stream.read(struct.unpack_from("<I", header, 12)[0]))
    if not doc.get("materials"):
        raise ValueError("Missing detailed industrial wall materials on " + path.stem)
    parts = doc["meshes"][0]["primitives"]
    material = "MI_PBR_StainedConcrete" if path.stem == CRACKER else "INDC_smog_dusk_concrete_dark"
    return np.repeat(
        [doc["materials"][p["material"]]["name"] == material for p in parts],
        [doc["accessors"][p["indices"]]["count"] // 3 for p in parts],
    )[eligible]


def _planes(t, wall):
    n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    area = np.linalg.norm(n, axis=1)
    broad = wall & (area > 175.0) & (n[:, 2] > 0.04 * area) & (n[:, 2] < 0.11 * area)
    # The eight bearings on each casting are two triangles apiece. Skip
    # concealed inner chamfers, including triangular return webs.
    found = {}
    for i in np.flatnonzero(broad):
        axis = n[i] / area[i]
        distance = float(axis @ t[i, 0])
        if distance < 12.0:
            continue
        edge = round(atan2(axis[0], -axis[1]) * 4.0 / pi) % 8
        if edge in found:
            other = found[edge]
            if abs(distance - other.distance) > 0.003 or np.linalg.norm(axis - other.normal) > 0.0005:
                raise ValueError("Ambiguous pressure casting")
        else:
            found[edge] = Plane(tuple(axis), distance)
    if len(found) != 8:
        raise ValueError("Unsuitable or missing cast shoulder")
    return sorted(found.items())


def _surface(t, plane, concrete=None):
    local = plane.local(t)
    x, y, z = local.transpose(2, 0, 1)
    coplanar = abs(z).max(1) < 0.001
    support = coplanar if concrete is None else coplanar & concrete
    backing = s.union_all(s.polygons(local[support, :, :2]), grid_size=0.0001)
    left, _, right, _ = backing.bounds
    # Include service pipes and adjacent mask strips on visible grilles.
    # Anything farther out than the deepest rain hood has no common volume.
    use = (z.max(1) > 0.001) | (coplanar & ~support)
    use &= (z.min(1) < 2.45) & (y.min(1) < 15.8) & (y.max(1) > 0.36)
    use &= (x.min(1) < right + 0.14) & (x.max(1) > left - 0.14)
    return backing, local[use]


def bearings(assets, key):
    path = assets.files[key]
    t, eligible = _basement(assets, path)
    concrete = _finish(path, eligible)
    pair = assets.files.get(key + "_c")
    if (pair is not None) != (key == CRACKER):
        raise ValueError("Unexpected wall collision source for " + key)
    proxy = _basement(assets, pair)[0] if pair else None
    for edge, plane in _planes(t, concrete):
        support, masks = _surface(t, plane, concrete)
        if proxy is not None:
            physical, obstacles = _surface(proxy, plane)
            support = support.intersection(physical)
            masks = np.vstack((masks, obstacles))
        safe = support.buffer(-0.10).intersection(s.box(-60.0, 0.46, 60.0, 15.55))
        if safe.is_empty or not safe.is_valid:
            raise ValueError(f"Missing physical support on {key}/{edge}")
        yield Bearing(edge, plane, safe, masks)
