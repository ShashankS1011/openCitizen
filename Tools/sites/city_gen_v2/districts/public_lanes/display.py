"""Independent art sweep including non-colliding trims, beds and signage."""

from collections import defaultdict
from types import SimpleNamespace

import numpy as np
import shapely as s

from ...urban_blocks.verify.geometry import Triangles, body_hits, intersects
from ...urban_blocks.verify.replay import HEIGHT, RADIUS
from .. import crossings_grade
from .._walk_scene import rotation
from ..roadside.stock import Stock


def _meshes(stock, segments):
    low = segments.min(1) - [.37, .37, .23]
    high = segments.max(1) + [.37, .37, HEIGHT]
    selected = defaultdict(list)
    for k, i in stock.index.query(s.linestrings(segments[:, :, :2]), predicate='dwithin', distance=.36).T:
        if stock.low[i] < high[k, 2] and stock.high[i] > low[k, 2]:
            selected[i].append(k)
    for i in sorted(selected, key=lambda i: (stock.rows[i][0], i)):
        key, row = stock.rows[i]
        turn = rotation(row) * (row[8] if len(row) == 9 else 1.)
        if key in stock.factors:
            turn = stock.factors[key][:, None] * turn
        yield stock.assets.files[key], np.asarray(row[2:5]), turn, np.array(selected[i])
    for key, offset in stock.ground:
        path = stock.assets.files[key]
        indices = np.flatnonzero(intersects(*(stock.assets.bounds(path)+offset), low, high))
        if len(indices):
            yield path, offset, None, indices


def verify(layout, folders, walks):
    if not walks:
        return {}
    table = [(i, j) for i, path in enumerate(walks) for j in range(len(path)-1)]
    segments = np.array([[walks[i][j], walks[i][j+1]] for i, j in table])
    windows = [SimpleNamespace(outline=s.LineString(path[k:k+21, :2]))
               for path in walks for k in range(0, len(path)-1, 20)]
    stock = Stock(layout, folders, windows)
    # Match urban_blocks.verify.visual.artwork. The collision replay uses
    # the smaller gameplay shoe clearance and runs independently.
    trim = .12
    edges = segments + [0., 0., trim]
    surface = []
    for path, offset, turn, selected in _meshes(stock, segments):
        mesh = stock.assets.proxy(path)
        spans = segments[selected]-offset
        lo = spans.min(1) - [.37, .37, .24]
        hi = spans.max(1) + [.37, .37, HEIGHT]
        crop = Triangles()
        crop.index_faces(mesh if turn is None else mesh @ turn)
        # Keep only selected triangles, even on full-size ground chunks.
        hits = set()
        for p, q in zip(lo, hi):
            hits.update(crop.box(p, q))
        if not hits:
            continue
        faces = crop.tri[sorted(hits)] + offset
        surface.append(faces)
        crop.index_faces(faces)
        for k, _, gap in body_hits(crop, edges[selected], RADIUS, HEIGHT-trim):
            i, j = table[selected[k]]
            raise ValueError(('Blocked by display geometry', i, j, path.stem, offset, gap))
    if not surface:
        raise ValueError('Missing rendered street geometry')
    actual = Triangles()
    actual.index_faces(np.concatenate(surface))
    for i, path in enumerate(walks):
        if gap := next(crossings_grade.floor_gaps(actual, path), None):
            raise ValueError(('Missing visible street floor', i, gap))
    if list(stock.assets.changed()):
        raise ValueError('Display sources changed during street survey')
    return dict(meshes=len(surface), faces=len(actual.tri), segments=len(segments))
