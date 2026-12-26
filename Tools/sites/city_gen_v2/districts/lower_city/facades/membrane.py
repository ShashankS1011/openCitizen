"""Replace exactly the exposed part of the post-cut terrace membrane."""

from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass, replace as amend

import numpy as np
import shapely as s

from .. import cutting
from . import courses


@dataclass(frozen=True)
class Coverage:
    walls: int
    featured: int
    fields: int
    area: float
    extra_faces: int
    masked_m2: float
    untreated: tuple


def _boundary(t):
    """Oriented edges after conversion to the same float32 positions as the GLB."""
    vertices = np.asarray(t, dtype="<f4").reshape(-1, 3, 3)
    marks = Counter()
    for row in vertices:
        a, b, c = map(tuple, row)
        marks[a, b] += 1
        marks[b, c] += 1
        marks[c, a] += 1
    return {e: n - marks[e[::-1]] for e, n in marks.items() if n > marks[e[::-1]]}


def _portions(field, membrane):
    """Preserve the older station openings, including partially exposed abutments."""
    shape = s.Polygon(field.outline)
    if membrane.contains(shape) and membrane.boundary.distance(shape) > 0.024:
        yield field
        return
    lost = shape.difference(membrane.buffer(-0.042, join_style="mitre"))
    x = field.start
    blocked = sorted((p.bounds[0] - 0.004, p.bounds[2] + 0.004) for p in s.get_parts(lost))

    def drop(k):
        return field.left + (field.right - field.left) * (k - field.start) / (
            field.end - field.start
        )

    for a, b in (*blocked, (field.end, field.end)):
        if a - x > 0.804:
            yield amend(field, start=x, end=a, left=drop(x), right=drop(a))
        x = max(x, b)


def _panel(w, source, local):
    """Truncate the liner against the actual wall and openings before tessellation."""
    # Existing station subtraction produced some near-identical double
    # vertices. Only coalesce those welded by the exporter's float32 packing.
    _, first, index = np.unique(
        source.astype("<f4").reshape(-1, 3), axis=0, return_index=True, return_inverse=True
    )
    xz = local.reshape(-1, 3)[first][index.ravel()].reshape(-1, 3, 3)[:, :, [0, 2]]
    cells = s.polygons(xz)
    membrane = s.union_all(cells)
    if not membrane.is_valid:
        raise ValueError("Overlapping terrace plates")
    fields = [q for field in w.fields for q in _portions(field, membrane)]
    if not fields:
        return None
    holes = [s.Polygon(f.outline) for f in fields]
    if any(not membrane.contains(h) or membrane.boundary.distance(h) < 0.022 for h in holes):
        raise ValueError("Inset at an open wall")
    remaining = membrane.difference(s.coverage_union_all(holes))
    if not remaining.is_valid:
        raise ValueError("Intersecting fields")
    # Use the same remesher as the room lining. Aperture corners and the old
    # terrace outer boundary remain exact, including skew 45-degree walls.
    cut = np.asarray(cutting._lift(source, xz, remaining, {}, primary=True))
    positions = cut.reshape(-1, 3)
    names = []
    pieces = []
    for field in fields:
        # Each new opening has four vertices. Match to the actual packed loop,
        # including the cutter's correction for a near-tied UV projection.
        keys = np.column_stack((field.outline[:, 0], np.zeros(4), field.outline[:, 1]))
        d = np.linalg.norm((keys @ w.basis + w.foot)[:, None] - positions, axis=2)
        if d.min(axis=1).max() > cutting.TOL:
            raise ValueError("Lost boundary during membrane triangulation")
        rim = positions[d.argmin(axis=1)]
        block = []
        for name, tri in courses.skin(w, field):
            names.append(name)
            block.append(tri)
        local_patch = np.asarray(block)
        fresh = local_patch @ w.basis + w.foot
        for old, corner in zip(keys, rim):
            fresh[(local_patch == old).all(axis=2)] = corner
        pieces.append(fresh)
    added = np.concatenate(pieces)
    combined = np.concatenate((cut, added))
    # Positive projected faces and the identical oriented boundary together
    # certify complete single coverage with no gaps or extra layer.
    exported = combined.astype("<f4").astype(float)
    if _boundary(source) != _boundary(exported):
        raise ValueError("Lost 3D edge pairing")
    if (-cutting._normal(exported) @ w.basis[1]).min() <= 1.1e-6:
        raise ValueError("Folded or degenerate panel")
    plane = (exported - w.foot) @ w.basis[1]
    if plane.min() <= -0.015 or plane.max() >= cutting.TOL:
        raise ValueError("Lost relief depth")
    return cut, zip(names, added), fields


def _main(w, source):
    # Work exclusively on the exact, outward-facing vertical membrane.
    # Reversed skirts of adjacent streets stay untouched at the cut sill.
    local = (source - w.foot) @ w.basis.T
    valid = np.abs(local[:, :, 1]).max(axis=1) < 1.0e-7
    valid &= (local[:, :, 0].min(1) >= -1.0e-7) & (local[:, :, 0].max(1) <= w.width + 1.0e-7)
    valid &= (local[:, :, 2].max(1) <= 1.0e-7) & (local[:, :, 2].min(1) >= -w.height - 1.0e-7)
    ids = np.flatnonzero(valid)
    ids = ids[cutting._normal(local[ids])[:, 1] < -1.0e-8]
    if len(ids):
        # Do not retessellate an unrelated fragment on the far side of a
        # station opening, even where the rest of the edge is coplanar.
        zones = s.coverage_union_all([s.Polygon(f.outline) for f in w.fields])
        ids = ids[s.dwithin(s.polygons(local[ids][:, :, [0, 2]]), zones, 0.09)]
    return ids, local[ids]


def _finishes(mesh, slots):
    """The ground receiver requires the same ordered slots as the undressed tile."""
    wanted = {name for row in courses.COATS.values() for name in row}
    candidates = wanted | {"mn_retaining_wall"}
    active = {}
    for (i, _), faces in mesh.faces.items():
        name = mesh.materials[i][0]
        if name not in candidates or not len(faces):
            continue
        # Empty and collapsed primitives do not establish a slot at export.
        sample = np.asarray(faces[:24], dtype="<f4")
        if (np.linalg.norm(cutting._normal(sample), axis=1) > 1.0e-6).any():
            active[name] = i
    if not active:
        return {}
    # Warm sandstone replaces marine timber where the timber isn't installed.
    if "mn_alley_pave" in active:
        active.setdefault("mer_maritime_timber", active["mn_alley_pave"])
    for name in sorted(wanted - active.keys()):
        tint = np.asarray(mesh.materials[slots[name]][1])
        active[name] = min(
            set(active.values()),
            key=lambda i: (np.linalg.norm(np.asarray(mesh.materials[i][1]) - tint), i),
        )
    return active


def replace(mesh, walls):
    """Operate on the visible mesh only. Export must use a separate collision_source."""
    slots = {name: i for i, (name, _) in enumerate(mesh.materials)}
    key = slots["mn_retaining_wall"], True
    original = mesh.faces.get(key, ())
    source = np.asarray(original, float).reshape((-1, 3, 3))
    finish_slots = _finishes(mesh, slots)
    changed = {}
    new = defaultdict(list)
    missed = []
    count = featured = fields = extra = 0
    area = masked = 0.0
    for wall in walls:
        ids, local = _main(wall, source)
        try:
            parts = _panel(wall, source[ids], local) if len(ids) else None
            if parts is None:
                masked += wall.area
                continue
            patch, finish, sections = parts
        except ValueError as error:
            # Leave the original wall intact when its actual geometry disagrees
            # with the proposed treatment. Make every such case reportable.
            missed.append((wall.bid, wall.edge, str(error)))
            continue
        for i in ids:
            if i in changed:
                raise ValueError("Two finishes claim the same membrane")
            changed[i] = ()
        changed[ids[0]] = patch
        extra += len(patch) - len(ids)
        for name, t in finish:
            new[finish_slots[name], False].append(t)
            extra += 1
        count += 1
        fields += len(sections)
        exposed = sum(t.area for t in sections)
        area += exposed
        masked += wall.area - exposed
        featured += int(wall.featured)
    if changed:
        mesh.faces[key] = [q for i, t in enumerate(original) for q in changed.get(i, (t,))]
        for slot, faces in new.items():
            mesh.faces[slot].extend(faces)
    return Coverage(count, featured, fields, area, extra, masked, tuple(missed))
