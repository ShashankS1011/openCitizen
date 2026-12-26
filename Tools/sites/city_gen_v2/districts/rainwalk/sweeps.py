"""Movement and service reservations on all three occupied levels."""

from __future__ import annotations

from collections import defaultdict
from functools import lru_cache
from itertools import islice

import numpy as np

from ...quarters.renewal_space import Corridors
from ...harbour.metal import plate
from ...urban_blocks.fabrication import studio
from ...urban_blocks.verify.geometry import body_hits, matrix, Triangles
from ...urban_blocks.verify.replay import SHOE
from .. import deck_pockets
from . import flights

PUBLIC = {"district", "walks", "survey_walks"}


@lru_cache(maxsize=1)
def stair_model():
    """Circumscribe *both* meshes. Keep the clear underside of the rising conduits."""
    model = studio()
    a = flights.SLOPE
    plate(
        model.elevation(),
        [(0.976, -0.013), (3.192, -0.013), (3.192, a * 3.192 - 0.3), (0.976, a * 0.976 - 0.3)],
        -1.245,
        1.245,
        -1,
        True,
    )
    model.solid(5.6, 0.0, 2.315, 1.164, 0.376, 0.129)
    for y in (-0.649, 0.649):
        profile = [
            (x, a * x + h)
            for x, h in ((7.28, -1.42), (10.68, -1.42), (10.68, -1.18), (7.28, -1.18))
        ]
        plate(model.elevation(), profile, y - 0.186, y + 0.186, -1, True)
    shape = Triangles()
    triangles = np.concatenate(list(model.mesh.triangles().values()))
    shape.index_faces(triangles)
    return shape


def stair_passage(site, segments):
    """A sloping stair shares XY with its lower bay. Test it in all three axes."""
    p = site.pose
    strokes = (np.asarray(segments).reshape(-1, 2, 3) - p[:3]) @ matrix(-p[3])
    contacts = body_hits(stair_model(), strokes + [0.0, 0.0, SHOE], 0.54, 2.17, tolerance=0.0)
    return next(iter(contacts), None) is None


def protect(assets, data, jobs, proposals):
    """Physical entrances, door approaches, interactions and rail stay reserved.

    The inboard access aisle must remain *empty* of walls and fittings, and
    may cross pedestrian routes. It cannot cross any active rail or threshold.
    """
    from types import SimpleNamespace

    traffic = iter(deck_pockets._uses(SimpleNamespace(assets=assets), data, jobs))
    owners = []
    footprints = []
    access = []
    for i, site in enumerate(proposals):
        for j, group in enumerate(site.volumes()):
            owners.append(i)
            footprints.append(group)
            access.append(site.kind == "edge" and j == 1)
    if not footprints:
        return {}
    shapes, lo, hi = map(np.asarray, zip(*footprints))
    # Batch by route count to avoid holding a second city-sized movement graph.
    rejected = {}
    while rows := list(islice(traffic, 4096)):
        # Full two-way public width on the open deck. Separate 3D test
        # on stair geometry where a traversable tread overlaps a lower bay.
        paths = Corridors(
            (use, pts, r, b, t, max(1.24, width) if use in PUBLIC else width)
            for use, pts, r, b, t, width in rows
        )
        ids, segments, _, _ = paths.cuts(shapes, lo, hi, True)
        recheck = defaultdict(set)
        for idx, seg in zip(ids, segments):
            i = owners[idx]
            if i in rejected:
                continue
            site = proposals[i]
            use = paths.use[seg]
            if access[idx] and use in PUBLIC | {"walk", "approach"}:
                continue
            if site.kind == "flight" and use in PUBLIC:
                recheck[i].add(seg)
            else:
                rejected[i] = "protected " + use
        for i, segments in recheck.items():
            if i not in rejected and not stair_passage(
                proposals[i], paths.data[sorted(segments), :6]
            ):
                rejected[i] = "stair passage"
    return rejected
