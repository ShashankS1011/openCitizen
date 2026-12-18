"""Fit the vertical splash guards to each actual, tapered support.

The street grade stored on a deck sample is an interpolation used to sink
the footing. A stepped terrace or a second rail can be metres above that.
Measure the current physical city instead of extending a sleeve through it.
"""

from __future__ import annotations

from functools import lru_cache
import json
import math

import numpy as np

from ..canopy import xyz
from ..walkin_survey import read_triangles, ROOT
from ....world.orbital_decks.parts import Part as M
from . import survey

TERRAIN = ROOT / "SourceAssets/generated/loc_kit/meridian_next_chunks_kit"


@lru_cache(maxsize=1)
def floors():
    """Return a conservative upper bed for the closed height of each post.

    Only the high-line's own four-sided stem is omitted. Bounds include
    adjacent tiles and the full tilted rectangle, with at least 10 cm of
    margin around the proposed flutes. A high step can shorten the guard.
    """
    lines, _ = survey.collect()
    anchors = {(line.name, i): s for line in lines for i, s in enumerate(line.samples[:-1]) if s[7] and not s[4]}
    levels = {key: s[3] for key, s in anchors.items()}
    for tile in json.loads(survey.SOURCE.read_text())["chunks"]:
        origin = np.asarray(tile["origin"])
        nearby = {key: p for key, p in anchors.items() if np.max(np.abs(p[:2] - origin[:2])) < 576.0}
        if not nearby:
            continue
        t = read_triangles((TERRAIN / (tile["chunk_id"] + "_c.glb")).read_bytes())
        low = t.min(axis=1)
        high = t.max(axis=1)
        for key, s in nearby.items():
            x, y, z = s[:3] - origin
            # The existing structural stem connects grade minus 3.50 m
            # to the neck exactly 5.20 m below rail top. Retain every other
            # obstruction up to the socket, including inclined access paths.
            z0 = s[3] - origin[2] - 3.50
            neck = z - 5.20
            nearby_xy = (
                (high[:, 0] > x - 2.0) & (low[:, 0] < x + 2.0) & (high[:, 1] > y - 2.0) & (low[:, 1] < y + 2.0)
            )
            stem = (np.abs(low[:, 2] - z0) < 0.0002) & (np.abs(high[:, 2] - neck) < 0.0002)
            valid = nearby_xy & ~stem & (low[:, 2] < neck - 0.04) & (high[:, 2] > levels[key] - origin[2])
            if not valid.any():
                continue
            # A conservative rotated box is sufficient for a bed. If an
            # edge overlaps this footprint, use its highest vertex.
            candidates = t[valid].astype(np.float64)
            tx, ty = s[5:7]
            xy = (candidates[:, :, :2] - [x, y]) @ np.array(((tx, -ty), (ty, tx)))
            extent = np.array([1.215, 1.525])
            overlap = ((xy.max(1) >= -extent) & (xy.min(1) <= extent)).all(1)
            if overlap.any():
                levels[key] = max(levels[key], candidates[overlap, :, 2].max() + origin[2])
    return levels


def panels():
    levels = floors()
    lines, _ = survey.collect()
    for line in lines:
        for i in np.flatnonzero(line.samples[:-1, 7]):
            s = line.samples[i]
            if s[4]:
                continue
            # Retain Third Bell's existing shop relief and the market's
            # bronze apron where either would share a surface.
            if any(math.dist(s[:2], centre) < 0.025 for centre in ((-359.89, 805.91), (-307.72, 857.70))):
                continue
            floor = levels[(line.name, i)]
            # Leave a clean edge above any resurfaced, stair or landing pad.
            bottom = floor + 0.26
            if s[2] - 5.35 - bottom >= 2.36:
                yield line, i, bottom


def plates(line, i, bottom, origin):
    """Two folded metal flutes on each face, in a cut-to-length taper.

    The folded edges seat 12 mm into all four concrete faces at the
    fasteners. The leading arris extends by 52 mm at most. Pair the
    enamel facing with an exposed bronze lower edge above the splash line.
    """
    x, y, z, grade, _, tx, ty, _ = line.samples[i]
    top = z - 5.297
    depth = z - grade - 1.70
    tangent = np.array((tx, ty, 0.0))
    port = np.array((-ty, tx, 0.0))
    centre = np.array((x, y, 0.0)) - origin
    public = line.name.startswith("E1_")
    stagger = 0.42 if (i // 6) % 2 else 0.21
    for hand in (1.0, -1.0):
        for end in (True, False):
            forward = hand * (tangent if end else port)
            along = hand * (port if end else -tangent)

            def position(u, h, delta):
                t = (top + 0.097 - h) / depth
                half = (0.95 + t * 0.1) if end else (1.35 - t * 0.2)
                return centre + forward * (half + delta) + along * u + [0.0, 0.0, h]

            # The shell starts below the shaft head, leaving the original
            # concrete as a narrow protected recess down the centre.
            for side in (1.0, -1.0):
                high = 1.026 if end else 0.712
                low = 0.604 if end else 0.489
                toe = bottom + (stagger if side * hand < 0 else 0.0)
                edge = min(0.32, 0.1 * (top - toe))

                def plane(a, b):
                    return [
                        position(0.104 * side, toe, a),
                        position(low * side, toe + edge, b),
                        position(high * side, top, b),
                        position(0.168 * side, top, a),
                    ]

                back, face = plane(-0.012, -0.012), plane(0.051, 0.036)
                tint = (M.hull if public else M.slate) if end else M.slate
                if line.name.startswith(("E3_", "E6_")):
                    tint = M.graphite if end else M.steel
                faces = [(tint, face)]
                for j, slot in enumerate((M.brass, M.graphite, M.slate, M.bronze)):
                    k = (j + 1) % 4
                    faces.append((slot, [back[j], back[k], face[k], face[j]]))
                for slot, quad in faces:
                    yield slot, quad if side > 0.0 else quad[::-1]


def add(groups, origins):
    """Batch all the insets in each skin mesh, keeping the original six
    material slots. No additional engine process or per-pier draw groups.
    """
    from collections import defaultdict

    tubes = defaultdict(list)
    for line, i, bed in panels():
        key = int(line.tiles[i])
        for slot, quad in plates(line, i, bed, origins[key]):
            tubes[key, slot].append(quad)
    for (key, slot), faces in tubes.items():
        p = xyz(faces).reshape(-1, 4, 3)
        # Orthogonal face projection. All four vertices on a swept course
        # have a dedicated chart, stable even at half precision.
        u = p[:, 1] - p[:, 0]
        v = p[:, 3] - p[:, 0]
        n = np.cross(u, v)
        n /= np.linalg.norm(n, axis=1, keepdims=True)
        long = np.where((np.linalg.norm(u, axis=1) > np.linalg.norm(v, axis=1))[:, None], u, v)
        long /= np.linalg.norm(long, axis=1, keepdims=True)
        axes = np.stack((np.cross(long, n), long), axis=2)
        uv = (p - p[:, :1]) @ axes * np.array([0.25, -0.25])
        uv -= np.rint(uv.mean(axis=1, keepdims=True))
        data = np.column_stack((p.reshape(-1, 3), np.repeat(n, 4, axis=0), uv.reshape(-1, 2)))
        groups[key][slot].append(data.astype("<f4"))
