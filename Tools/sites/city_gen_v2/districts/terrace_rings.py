"""Build the road tile on the same horizontal parcel as quarters.survey.

The original survey is shared by legacy streets and the district releases.
Some offset boundaries double back through a corner. Feeding those edges to
the old unconstrained fan gives overlapping caps and a retaining wall in the
footway. Re-cut at the exporter, before the station aperture pass, so visible
and blocking faces have one source. No changes to the archived survey.
"""

from __future__ import annotations

from math import fsum

import shapely as s


def _ccw(p, indices):
    a, b, c = (p[k] for k in indices)
    return (b[0] - a[0]) * (c[1] - a[1]) > (c[0] - a[0]) * (b[1] - a[1])


def _sheet(poly, lot):
    if (
        poly.geom_type != "Polygon"
        or not poly.is_valid
        or poly.interiors
        or poly.area <= 0
    ):
        raise ValueError(f"Unsupported terrace shape on {lot}")
    # A deterministic start corner and order remove GEOS traversal from the
    # vertex and face indices. Keep double precision until the origin shift.
    ring = list(s.orient_polygons(poly).exterior.coords[:-1])
    k = ring.index(min(ring))
    ring = ring[k:] + ring[:k]
    lookup = {p: i for i, p in enumerate(ring)}
    if len(lookup) != len(ring):
        raise ValueError(f"Repeated terrace corner on {lot}")
    faces = []
    cells = s.get_parts(s.constrained_delaunay_triangles(poly))
    for cell in cells:
        ids = [lookup[p] for p in s.orient_polygons(cell).exterior.coords[:-1]]
        if len(ids) != 3 or not _ccw(ring, ids):
            raise ValueError(f"Folded terrace triangle on {lot}")
        first = ids.index(min(ids))
        faces.append(ids[first:] + ids[:first])
    if (
        len(faces) != len(ring) - 2
        or abs(fsum(s.area(cells)) - poly.area) > 1e-6
        or s.symmetric_difference(poly, s.union_all(cells)).area > 1e-6
    ):
        raise ValueError(f"Incomplete terrace at {lot}")
    return [list(p) for p in ring], sorted(faces)


def repair(terrace):
    """Return one or more render records for a single logical land parcel."""
    lot = terrace["block_id"]
    ring = terrace["poly"]
    raw = s.Polygon(ring)
    if (
        raw.is_valid
        and raw.exterior.is_ccw
        and all(_ccw(ring, t) for t in terrace["tris"])
    ):
        return (terrace,)
    if "cut_surface" in terrace:
        raise ValueError(f"Terrace {lot} needs its authored aperture preserved")
    # This is the same operation as survey.terraces. make_valid can retain
    # an opposite-winding spur as an extra patch of concrete.
    parcel = raw if raw.is_valid else s.buffer(raw, 0)
    if parcel.is_empty:
        raise ValueError(f"Empty parcel at {lot}")
    sheets = []
    for poly in sorted(s.get_parts(parcel), key=lambda p: (-p.area, p.bounds)):
        points, faces = _sheet(poly, lot)
        sheets.append({**terrace, "poly": points, "tris": faces})
    return tuple(sheets)


def repair_chunk(chunk, bids=None):
    """Create only the geometry input to build_chunk, preserving all other features."""
    allowed = None if bids is None else frozenset(bids)
    planes = []
    changed = False
    for t in chunk.get("terraces", ()):
        if allowed is not None and t["block_id"] not in allowed:
            planes.append(t)
            continue
        sheets = repair(t)
        changed |= sheets[0] is not t
        planes.extend(sheets)
    if not changed:
        return chunk
    return {**chunk, "terraces": planes}
