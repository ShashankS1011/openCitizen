"""Restore still-used downhill stairs where the new lot covers the first tread.

The old landing starts inside the lot. Its first exposed step can be
considerably lower than the new deck. Bridge just that flight using the
existing pavement kit, leaving the underlying city and all addresses intact.
"""
from __future__ import annotations

from collections import defaultdict
from math import dist
from types import SimpleNamespace

import numpy as np
import shapely as s

from ..quarters import survey
from ..urban_blocks.verify.replay import contact, measure
from . import walkways
from .formation import LIFT, nose
from .crossings_traffic import Traffic
from .crossings_grade import floor_gaps


def plate(stair, plot, alleys):
    """Slope from the actual lip to the toe, inside the original stair width."""
    a, b = (np.asarray(stair[k], float) for k in ('terrace', 'pavement'))
    flight = s.LineString([a[:2], b[:2]])
    inside = flight.intersection(plot)
    if (inside.geom_type != 'LineString' or inside.is_empty or
            not plot.covers(s.Point(a[:2])) or plot.covers(s.Point(b[:2]))):
        return None
    rise = a[2]-b[2]
    top = np.array([*inside.coords[-1], a[2]+LIFT])
    toe = b.copy()
    # Same tread envelope and clear width as formation.traction. Lap the
    # pavement by 32 mm so the final sample survives float32 GLB rounding.
    toe[2] += .026 + nose(SimpleNamespace(rise=rise))
    run = dist(top[:2], toe[:2])
    if run <= .6 or rise <= 0. or top[2]-toe[2] > .66*run:
        return None
    axis = (toe-top)/run
    flank = np.array([-axis[1], axis[0], 0.])
    radius = stair['width_m']*.401
    toe += .032*axis
    quad = np.array([top-radius*flank, toe-radius*flank, toe+radius*flank, top+radius*flank])
    bends = ()
    for alley in alleys:
        # A level parent alley can overhang the lot beside a parallel stair.
        # Keep its actual curb intact. Use only the free strip, easing back
        # to the exact registered toe as soon as the wall ends.
        ends = np.array([alley['p0'], alley['p1']])
        if alley.get('is_stair') or np.max(abs(ends[:,2]-a[2])) > .12:
            continue
        along = (ends[:, :2] - a[:2]) @ axis[:2]
        start, end = sorted(along)
        lo, hi = max(start, inside.length), min(end, flight.length)
        if hi - lo < .002:
            continue
        # Measure skew over the actual overlap. At a shallow angle the
        # far end of a 100 m wall can drift a centimetre while the edge
        # beside this stair only shifts a fraction of a millimetre.
        side = (ends - a) @ flank
        t = (np.array([lo, hi]) - along[0]) / (along[1] - along[0])
        y = side[0] + t * (side[1] - side[0])
        if abs(y[0] - y[1]) > .002:
            continue
        edge = min(abs(y)) - alley["width_m"] * .5
        if edge >= radius:
            continue
        near = edge-.014
        shift = np.sign(y[0])*(near-radius)*.5
        if (bends or near <= 0. or radius+near < .86 or abs(shift) > .55 or
                not inside.length+.45 < end < flight.length-.34):
            return None
        if y[0] > 0:
            quad[2:] += (near-radius)*flank
        else:
            quad[:2] -= (near-radius)*flank
        # A short alley can end on the upper half of a long stair.
        # Reach the offset before the wall ends and hold it past the
        # lip. Retain the usual midpoint on longer parallel runs.
        lead = min(flight.length*.5, end-.14)
        bends = tuple(tuple(a+(b-a)*(x/flight.length)+shift*flank) for x in (lead, end))
    return quad, bends


def _restore(scene, traffic, stair, proposal):
    """Confine a skew-junction repair to a physically verified old stair."""
    if not isinstance(traffic, Traffic):
        return None
    quad = proposal.copy()
    run = dist(quad[0,:2], quad[1,:2])
    slope = (quad[1]-quad[0])/run
    toe = np.asarray(stair['pavement'])
    # Stop 60 mm inside the registered flight. No new sidewalk footprint.
    trim = (quad[1,:2]-toe[:2])@slope[:2]+.060
    if trim <= 0. or run-trim <= .6:
        return None
    quad[1:3] -= trim*slope
    surface = s.Polygon(quad)
    axis = s.LineString([stair['terrace'],toe])
    inside = axis.buffer(stair['width_m']*.5-.05, cap_style='flat')
    if not inside.covers(surface) or not traffic.clear_stair(surface):
        return None
    # Require actual upward ground beneath the WHOLE plate. Separation
    # from its plane is linear on each face, so checking all three vertices
    # conservatively certifies every point on the retained triangle.
    ix = scene.box(quad.min(0)-[0.,0.,.45], quad.max(0), floor=True)
    faces = scene.tri[ix]
    dz = quad[0,2] + ((faces[:,:,:2]-quad[0,:2])@slope[:2])*slope[2] - faces[:,:,2]
    supported = ((dz>=0.) & (dz<=.45)).all(axis=1)
    treads = [s.Polygon(scene.tri[i,:,:2]) for i in ix[supported]
              if scene.who(i).startswith('ground[')]
    if not s.union_all(treads).covers(surface):
        return None
    return quad


def sill(scene, stair, gate):
    """Ease one tall lower edge onto the actual paving in front of a flight.

    Some surveyed toes represent the top of the first riser. If the last
    bit of sidewalk below it is too low, no walk can reach the fixed knot
    while staying over ground. Continue the tread with a short gripped
    plate across the width of the stair. Both ends must have real support.
    """
    toe = np.asarray(gate[0], float)
    run = dist(*gate[:2, :2])
    if run < .5 or gate[1, 2] <= toe[2]:
        return None
    axis = (gate[1]-toe)/run
    half = min(.80, .40*stair["width_m"])
    if half < .5:
        return None
    side = np.array([-axis[1], axis[0], 0.])*half
    high = toe + .024*axis
    points = np.linspace(-side, side, 17)
    upper = contact(scene, high+points)
    # Reject an absent, tilted or raised landing. This is a kerb-scale
    # splice, never a platform over a hole or over a second stair.
    if not np.isfinite(upper).all() or abs(upper).max() > .025:
        return None
    high[2] += max(.0, upper.max())+.004
    for length in (.82, .64, .49, .408):
        # At acute crossings there can be a second 16 cm drop beyond
        # a narrow ledge. Use the longest plate with purchase left on
        # that ledge, never land part-way across the second riser.
        direction = np.array([*axis[:2], 0.])
        low = toe - length*direction
        lower = contact(scene, low+points)
        extra = contact(scene, low-.035*direction+points)
        if (not np.isfinite([lower, extra]).all() or lower.min() < -.26 or
                lower.max() > -.08 or np.ptp(lower) > .075 or abs(extra-lower).max() > .028):
            continue
        low[2] += lower.max()+.005
        samples = np.linspace(low+points, high+points, 17).reshape(-1,3)
        height = contact(scene,samples)
        if height.min() >= -.28 and height.max() <= .02 and (high[2]-low[2]) < .60*length:
            return np.array([low-side, high-side, high+side, low+side])
    return None


def street_sills(plates, district, world, traffic, gates, parsed, crossings):
    """Fit only first steps that break continuous support on a signed link."""
    stairs = defaultdict(list)
    for stair in survey.chunks(world, "terrace_access"):
        stairs[stair["block_id"]].append(stair)
    done = set()
    for link in crossings:
        walk = parsed[link["a"]][1][link["walk"]]
        for bid, i, path in ((link["a"], link["start"], walk.points),
                             (link["b"], link["end"], walk.points[::-1])):
            gate = gates[bid,i]
            if (bid,i) in done or gate[1,2] <= gate[0,2]:
                continue
            stair = next((q for q in stairs[bid] if dist(q["pavement"][:2],gate[0,:2]) < .015),None)
            if stair is None:
                continue
            outside = path[len(gate)-1:]
            scene = district.scene([walk])
            if not any(dist(gate[0,:2],outside[j,:2]) < .23
                       for j, _, _ in floor_gaps(scene,outside[:5])):
                continue
            quad = sill(scene,stair,gate)
            if quad is None:
                continue
            shape = s.Polygon(quad)
            if traffic.reserve(shape).intersects(shape):
                continue
            plates.setdefault(bid,[]).append((quad, f"street sill {i}"))
            done.add((bid,i))


def propose(district, world, plans, traffic, gates):
    """Try only surveyed pairs where a complete grade-only fit still fails."""
    from .crossings_repairs import _Trial

    plots = {p['bid']:s.geometry.shape(p['layers']['plot']) for p in plans}
    flights = {(tuple(r['terrace']),tuple(r['pavement'])):r
               for r in survey.chunks(world, 'terrace_access')
               if r['block_id'] in plots and r['terrace'][2] > r['pavement'][2]}
    alleys = list(survey.chunks(world, 'alleys'))
    plates, approaches = defaultdict(list), {}
    for layer in (None, *survey.LAYERS):
        for row in survey.load(layer).get('walk_paths', ()):
            raw, closed = row['points'], row.get('closed', True)
            points = raw + (raw[:1] if closed else [])
            pairs = {(tuple(a),tuple(b)) for a,b in zip(points, points[1:])}
            pairs |= {pair[::-1] for pair in pairs}
            for pair in sorted((pairs & flights.keys()) - approaches.keys()):
                stair = flights[pair]
                bid = stair['block_id']
                if any(dist(p[0,:2],pair[1][:2]) < .05 for (owner,_),p in gates.items() if owner==bid):
                    continue  # Already covered by a registered public entrance.
                path = np.array(points, float)
                walk, scene = walkways._corridor(district, path)
                if not any(f'/ub49_lot{bid}_base ' in f.get('owner','')
                           for f in measure(scene,[walk])['failures']):
                    continue
                if walkways._drape(scene, path, closed) is not None:
                    continue
                proposal = plate(stair, plots[bid], alleys)
                if proposal is None:
                    continue
                quad, bends = proposal
                surface = s.Polygon(quad)
                restore = traffic.reserve(surface).intersects(surface)
                if restore:
                    quad = None if bends else _restore(scene, traffic, stair, quad)
                    if quad is None:
                        continue
                if bends:
                    path,_ = walkways._stair_points(path, {pair:bends})
                    _, scene = walkways._corridor(district, path)
                    if walkways.landing_grade(scene, path, closed) is not None:
                        approaches[pair] = bends
                        continue
                _, scene = walkways._corridor(_Trial(district,quad), path)
                fitted = walkways.landing_grade(scene, path, closed)
                if fitted is not None:
                    approaches[pair] = bends
                    plates[bid].append((quad, row['name']))
    return plates, approaches
