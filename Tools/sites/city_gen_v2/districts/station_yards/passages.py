"""Replay the exact transfers, retained architecture, new flights and lot ties."""

from __future__ import annotations

from math import ceil, dist

import numpy as np

from ...concord import datum as civic
from ...urban_blocks.verify.layout import Walk
from ...urban_blocks.verify.replay import measure
from ..crossings_grade import floor_gaps
from ..station_links import tread
from ..station_pavement import _drape
from .datum import DOCK, LOGGIA, QUAY
from .outer import Access


def joint(site, job):
    """Require an actual street vertex, never a cast to the nearest surface."""
    if isinstance(site, Access):
        group, prefix = 15, site.anchor
    else:
        group, prefix = {QUAY: (14, "street"), DOCK: (15, "yard "), LOGGIA: (15, "entrance ")}[site]
    for label, row in zip(job["labels"], job["walks"], strict=True):
        matches = label == prefix if isinstance(site, Access) else label.startswith(prefix)
        if not matches or row[:2] != [site.block, group]:
            continue
        if any(tuple(row[j : j + 3]) == site.join for j in range(2, len(row), 3)):
            return
    raise ValueError(("Missing signed station joint", site.block, site.join))


def checked(district, walks):
    """Require the shipping knots and 8 cm probes to clear in both directions."""
    scene = district.scene(walks)
    probes = []
    for w in walks:
        p = w.points
        d = np.diff(p, axis=0)
        widths = np.linalg.norm(d[:, :2], axis=1)
        if (
            not len(widths)
            or np.any(widths < 0.001)
            or np.any(abs(d[:, 2]) > 0.58 * widths + 0.00002)
        ):
            raise ValueError(("Unsafe station balcony grade", w.index))
        gap = next(floor_gaps(scene, p), None)
        if gap is not None:
            raise ValueError(("Missing station balcony floor", w.index, gap))
        dense = np.vstack(
            [np.linspace(a, b, ceil(v / 0.08), endpoint=False) for a, b, v in zip(p, p[1:], widths)]
            + [p[-1]]
        )
        for direction in (p, p[::-1], dense, dense[::-1]):
            probes.append(Walk(w.index, 15, direction, None))
    failed = measure(scene, probes)["failures"]
    if failed:
        raise ValueError(("Obstructed station balcony", failed[0]))


def _over(district, points):
    guides = np.vstack(points).round(5)
    return _drape(district.scene([Walk(0, 15, guides, None)]), guides)


def _civic(district, entry):
    """Travel the existing Forum and the 27-riser span, then the Atlas gallery."""
    end = civic.here(civic.STREET_FRAME, 0.0, -22.549)
    approach = _over(district, (entry, end))
    steps = []
    for i, start in enumerate(civic.stair_route()):
        if i % 2:
            continue
        # The original stairs rise southward, toward the building.
        p = np.array(start)
        steps.append(p + [0.0, civic.DEPTH, 0.013])
        for k in range(civic.RISERS):
            steps.append(p + [0.0, -k * civic.DEPTH, k * civic.TREAD + 0.123])
        steps.append(p + [0.0, -civic.RISERS * civic.DEPTH, civic.RISERS * civic.TREAD + 0.013])
    top = civic.here(civic.STAIR, 0.0, -civic.END, civic.GALLERY - civic.STREET)
    # Between the curved wall of the gallery and its eastern tree surround.
    first = civic.here(civic.MURAL, civic.ENTRANCE_X, -6.49)
    turns = (
        (24.0, 385.546),
        (32.32, 384.972),
        (39.3, 385.31),
        (48.25, 385.41),
        (51.09, 385.41),
        (51.67, 383.759),
        (52.39, 382.94),
        (54.19, 382.85),
        (55.628, 383.687),
    )
    tree = (57.408, 385.18, 9.65)
    arc = _over(
        district, (first, *[(*p, civic.GALLERY) for p in turns], (56.89, 384.449, 9.65), tree)
    )
    landing = _over(
        district,
        (
            tree,
            (57.408, 386.75, 9.71),
            (61.0, 386.78, 9.71),
            (79.0, 386.78, 9.71),
            (85.52, 386.78, 9.71),
            (90.7, 386.64, 9.71),
        ),
    )
    return np.vstack((approach, steps, top, arc[:-1], landing))


def _pavilion(district, site, entry):
    # Follow the retained upper slab. Never descend the old front stair
    # into the traffic band. The corner is outside the open stairwell.
    if site is QUAY:
        turns = (
            (-11.94, -10.83),
            (-12.49, -10.29),
            (-12.49, -4.15),
            (-13.22, -3.21),
            (-14.26, -2.88),
            (-14.26, -1.28),
            (-14.24, 1.6),
        )
    else:
        turns = (
            (11.94, -10.83),
            (12.49, -10.29),
            (12.49, -7.6),
            (13.14, -6.55),
            (13.84, -6.02),
            (13.84, -4.43),
            (13.84, -1.28),
            (13.84, 3.65),
            (13.84, 6.1),
            (14.06, 6.65),
        )
    guide = [site.world(x, y, -0.02 if i < 3 else -0.004) for i, (x, y) in enumerate(turns)]
    return _over(district, (entry[:-2], site.world(0.0, -10.83, -0.02), *guide))


def itinerary(district, site, station):
    entry = tread(station)
    path = _civic(district, entry) if site is LOGGIA else _pavilion(district, site, entry)
    steps = np.array([site.world(*p) for p in site.stair.down()])
    # The original pearl planter sits across the straight line between
    # the Forum stair and gate four. Bend into the clear pavement beside
    # it so the link also works with already furnished streets.
    pavement = ()
    if site is LOGGIA:
        pavement = ((108.603, 387.595, 3.865), (110.785, 387.595, 3.865), (111.99, 386.9, 3.865))
    tail = _over(district, (steps[-1], *pavement, site.join))
    full = np.vstack((path, steps, tail[1:])).round(5)
    if (
        not np.array_equal(full[0], station[0])
        or min(dist(station[-3], p) for p in full) > 0.06
        or not np.array_equal(full[-1], site.join)
    ):
        raise ValueError(("Station walk misses its transfer, portal or street", site.block))
    return full
