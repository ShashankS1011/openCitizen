"""Keep the original inclined piers, panel edges and full roof of the MC6 tower."""

from __future__ import annotations

import json
import math
import struct
from dataclasses import dataclass
from hashlib import sha256

import numpy as np

from ....mesh_contacts import _components
from ....urban_blocks.verify.geometry import matrix
from ....walkin_survey import read_triangles
from ...crowns.saddle import (
    ALLOY,
    BLUE,
    BRASS,
    HONEY,
    INK,
    IRON,
    PEARL,
    SLATE,
    SPAR,
    _slot,
)

HOST = "mc6_corporate_ziggurat_440m"
DIGEST = "23862cc96a94dc5829ee396929bcff5f1cc3c373fd8f695df0b883a91f157e21"
TRANSFER = 24.0
FINISHES = {
    "gunmetal_mech": SPAR,
    "slate_armor": SLATE,
    "pearl_trim": ALLOY,
    "steel_blue": BLUE,
    "pearl_cladding": PEARL,
    "brushed_champagne": BRASS,
    "emi_gold": HONEY,
    "concrete_dark": IRON,
    "curtain_window_dark": INK,
    "pad_deck": _slot("MI_PBR_SCInt_FloorDeckMatte"),
}


def survey(path):
    """Reject the reduced library copy, even though its bounds match.

    Four giant corner supports start below street level, cross the plinth
    and continue to 182 m. A planar cut would dismember all four.
    """
    raw = path.read_bytes()
    if path.stem != HOST or sha256(raw).hexdigest() != DIGEST:
        raise ValueError("Expected the high-detail corporate ziggurat survey")
    doc = json.loads(raw[20 : 20 + struct.unpack_from("<I", raw, 12)[0]])
    faces = read_triangles(raw)
    vertices, flat = np.unique(faces.reshape(-1, 3).round(5), axis=0, return_inverse=True)
    ix = flat.reshape(-1, 3)
    n, labels = _components(ix.ravel(), np.roll(ix, 1, axis=1).ravel(), len(vertices))
    low, high = np.full(n, np.inf), np.full(n, -np.inf)
    np.minimum.at(low, labels, vertices[:, 2])
    np.maximum.at(high, labels, vertices[:, 2])
    raised = high > TRANSFER + 0.01
    legs = raised & (low < TRANSFER - 0.01)
    if legs.sum() != 4 or not np.allclose(high[legs], 182.0) or not np.allclose(low[legs], -12.0):
        raise ValueError("Ziggurat feet no longer meet their original bearings")
    # Omit the filled skirt and every old prop buried inside it.
    keep = raised[labels[ix[:, 0]]]
    first = 0
    for part in doc["meshes"][0]["primitives"]:
        last = first + doc["accessors"][part["indices"]]["count"] // 3
        group = faces[first:last][keep[first:last]]
        if len(group):
            # A duplicated machine component shares all of its faces.
            _, unique = np.unique(group.reshape(-1, 9), axis=0, return_index=True)
            key = doc["materials"][part["material"]]["name"].removeprefix("MC6_alpine_day_")
            yield FINISHES[key], group[np.sort(unique)]
        first = last
    if first != len(faces):
        raise ValueError("Incomplete ziggurat shell")


def retain(m, path):
    for slot, triangles in survey(path):
        m.mesh.faces[slot, True].extend(triangles)


def wings(m):
    """Resolve each trapezoid from its two real front faces.

    Measure mirrored sets independently. Flipped frames carry their own
    normals and room winding. Horizontal floor pitches follow the angle
    between the bottom and top of the measured wall.
    """
    plates = np.concatenate([m.mesh.faces[slot, True] for slot in (SLATE, BLUE)])
    large = plates[np.ptp(plates[:, :, 2], axis=1) > 80.0]
    for i in range(4):
        for sign in (1, -1):
            q = m.moved(yaw=i * 90.0, side=sign)
            f = large @ matrix(i * 90.0).T * (sign, 1.0, 1.0)
            n = np.cross(f[:, 1] - f[:, 0], f[:, 2] - f[:, 0]) * sign
            # The other long sloping faces are on the shaft itself and
            # cross its centre, or face a diagonal return or the back.
            choose = (n[:, 1] < -0.95 * np.linalg.norm(n, axis=1)) & (n[:, 1] < -550.0)
            front = f[
                choose
                & (f[:, :, 0].min(1) > 3.0)
                & (f[:, :, 1].max(1) < -15.0)
                & (f[:, :, 2].min(1) > TRANSFER)
            ]
            if len(front) != 6:
                raise ValueError("Missing inclined facade pair")
            for tier, cut in enumerate((28.0, 162.0, 296.0)):
                points = np.unique(
                    front[abs(front[:, :, 2].min(1) - cut) < 1.0].reshape(-1, 3), axis=0
                )
                if len(points) != 4:
                    raise ValueError("Missing pressure panel")
                low, high = sorted(set(points[:, 2]))
                a, b = (points[points[:, 2] == h] for h in (low, high))
                if len(a) != 2 or len(b) != 2 or max(np.ptp(a[:, 1]), np.ptp(b[:, 1])) > 0.001:
                    raise ValueError("Twisted pressure panel")
                delta = b[0, 1] - a[0, 1]
                frame = q.moved(y=a[0, 1], z=low).pitched(
                    math.degrees(math.atan2(-delta, high - low))
                )
                yield frame, math.hypot(delta, high - low), a[:, 0], b[:, 0], tier, i * 2 + (
                    sign < 0
                )


@dataclass(frozen=True)
class Rake:
    """One of the eight tapering planes of a diagonal support."""

    index: int
    low: float
    high: float
    start: np.ndarray
    stop: np.ndarray

    def section(self, z):
        """Centre, signed offset and width in the plane's horizontal frame."""
        return self.start + (self.stop - self.start) * ((z - self.low) / (self.high - self.low))

    def frame(self, q, z):
        x, y, _ = self.section(z)
        tilt = math.atan2(self.start[1] - self.stop[1], self.high - self.low)
        return q.moved(yaw=self.index * 45.0).moved(x, y, z).pitched(math.degrees(tilt))


def _facet(f, i):
    parts = np.unique(f.reshape(-1, 3), axis=0)
    if len(parts) != 4 or len(f) != 2:
        raise ValueError("Missing raked support")
    low, high = parts[:, 2].min(), parts[:, 2].max()

    def profile(z):
        a = parts[np.abs(parts[:, 2] - z) < 0.001]
        if len(a) != 2 or np.ptp(a[:, 1]) > 0.001:
            raise ValueError("Skewed support edge")
        return np.array([a[:, 0].mean(), a[:, 1].mean(), np.ptp(a[:, 0])])

    return Rake(i, low, high, profile(low), profile(high))


def supports(m):
    """Measure the blue octagonal feet and the white spines rising above.

    The sections change width, centre and batter independently. Fitting a
    single scaled extrusion leaves a visible gap above the first setback.
    """
    steel = np.concatenate([m.mesh.faces[slot, True] for slot in (BLUE, PEARL)])
    long = steel[np.ptp(steel[:, :, 2], axis=1) > 146.0]
    for corner in range(4):
        angle = 45.0 + 90.0 * corner
        field = long @ matrix(angle).T
        field = field[(abs(field[:, :, 0]).max(1) < 11.1) & (field[:, :, 1].max(1) < -36.0)]
        facets = []
        for i in range(8):
            f = field @ matrix(i * 45.0).T
            n = np.cross(f[:, 1] - f[:, 0], f[:, 2] - f[:, 0])
            face = f[(abs(n[:, 0]) < 0.002 * abs(n[:, 1])) & (n[:, 1] < -175.0)]
            high = face[:, :, 2].min(1) > 0.0
            facets.append(_facet(face[~high], i))
            if not i:
                upper = _facet(face[high], i)
        yield m.moved(yaw=angle), facets, upper, corner
