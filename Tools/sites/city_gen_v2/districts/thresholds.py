"""Fit existing sill and gate approaches to the installed collision surfaces.

The original building routes describe a door plane. Recessed shopfronts
sometimes turn along it, and the old pavement has kerbs that aren't in the
lot elevation. Keep the registered doorway in XY and the street endpoint fixed. A rounded stair
edge may need a millimetre of registration onto the correct tread. The ordinary
whole-scene sweep still decides if the route can ship.
"""
from dataclasses import replace
from math import ceil, dist

import numpy as np
import shapely as s
from ..urban_blocks.verify.replay import contact, measure, RADIUS
from ..urban_blocks.verify.design import simplify
from .crossings_grade import footprint, floor_gaps
from .verify_walks import _read, District


def follows_floor(scene, points):
    """Trace tread elevations on both feet, respecting the original grade."""
    out = [points[0]]
    for a, b in zip(points, points[1:]):
        length = dist(a[:2], b[:2])
        if length < .18:
            out.append(b)
            continue
        path = np.linspace(a, b, max(2, ceil(length / .13)) + 1)
        cross = np.array([a[1]-b[1], b[0]-a[0], 0.]) * (.11/length)
        gap = np.maximum.reduce([contact(scene, path+off) for off in (-cross, 0., cross)])
        # Do not route onto street furniture, over missing floor or up
        # a facade. Only the tops of shallow, supported steps count.
        adjustment = np.where((gap > 0.) & (gap <= .14), gap, 0.)
        path[:, 2] += adjustment
        # Bound both the climb onto a lip and the stride back down.
        # Keep the end knots supplied by the street graph.
        climb = .58*length/(len(path)-1)
        path[0], path[-1] = a, b
        for direction in (path, path[::-1]):
            for k in range(1, len(path)-1):
                direction[k, 2] = min(direction[k, 2], direction[k-1, 2]+climb)
        for j in range(1, len(path)-1):
            if max(adjustment[j-1:j+2]) > .002:
                out.append(path[j])
        out.append(path[-1])
    return np.asarray(out)


def candidates(scene, points, lobby):
    # Rounded world coordinates on a shared stair edge can put the
    # vertical trace on the previous tread. Bracket the internal knot on
    # its own measured incline, keeping both ends of the route fixed.
    gaps = contact(scene, points)
    for i in np.flatnonzero((gaps < -.14) | (gaps > .16)):
        if i == 0 or i == len(points)-1:
            continue
        for neighbor in (i+1, i-1):
            a, b = points[i], points[neighbor]
            width = dist(a[:2], b[:2])
            if width > .08:
                traced = points.copy()
                traced[i] += (b-a)*(.014/width)
                yield traced
    yield follows_floor(scene, points)
    # On a narrow return, step away from the reveal before turning. Keep
    # both centreline endpoints connected to the original door and street.
    for i, (a, b) in enumerate(zip(points, points[1:])):
        length = dist(a[:2], b[:2])
        if length < .48:
            continue
        across = np.array([a[1]-b[1], b[0]-a[0], 0.]) / length
        if lobby and i == 0 and len(points) > 2:
            # A recorded interaction anchor can sit within one player
            # radius of a bowed reveal. Begin the turn a handspan inside
            # the lobby, keeping the complete exit leg through the door.
            for offset in (.09, -.09, .15, -.15):
                yield np.vstack((points[:2]+offset*across, points[2:]))
        for shift in (.12, -.12, .24, -.24, .42, -.42):
            step = across*shift
            yield np.vstack((points[:i+1], a + step, b + step, points[i+1:]))


def _registered(scene,points):
    """Place misregistered stair noses one millimetre onto the same tread.

    The outside edge of a GLB can round to the inside of the route point.
    Require the next surface on the actual incline to match to 2 mm. Never
    trim the last point that joins the interior or walk across a long gap.
    """
    fixed = points.copy()
    for i in np.flatnonzero(contact(scene,points)<-.14):
        if i==len(points)-1:
            return None
        a,b = points[i:i+2]
        width = dist(a[:2],b[:2])
        if width<.08:
            return None
        fixed[i] = a+(b-a)*(.001/width)
        if abs(contact(scene,fixed[i:i+1])[0])>.002:
            return None
    return fixed


def _continuous(scene,points):
    """Check the actual tread intervals, including gaps between foot probes."""
    for a,b in zip(points,points[1:]):
        length = dist(a[:2],b[:2])
        if length<.001 or abs(b[2]-a[2])>.58*length+.00002:
            return False
    return next(floor_gaps(scene,points), None) is None


def _roll(scene,points, *, interval=.037):
    """Drape the same centreline over shallow lips, keeping terminal heights."""
    samples = [points[0]]
    knots = [0]
    for a,b in zip(points,points[1:]):
        length = dist(a[:2],b[:2])
        if length<.001:
            return None
        samples.extend(np.linspace(a,b,ceil(length/interval)+1)[1:])
        knots.append(len(samples)-1)
    path = np.array(samples)
    for i in range(0,len(path),24):
        part = path[i:i+24]
        feet = part.copy()
        gaps = contact(scene,feet)
        if not np.isfinite(gaps).all() or gaps.min()<-.24 or gaps.max()>.32:
            return None
        feet[:,2] += gaps
        # A sphere can contact the edge of an adjacent slab before the
        # vertical probe reaches it. Keep the probe close to its own floor.
        need = np.maximum(footprint(scene,feet),feet[:,2]+.006)
        part[:,2] = np.minimum(feet[:,2]+.119,np.maximum(part[:,2],need))
    path[[0,-1],2] = points[[0,-1],2]
    for side in (path,path[::-1]):
        for a,b in zip(side,side[1:]):
            b[2] = min(b[2],a[2]+.58*dist(a[:2],b[:2]))
    if not np.array_equal(path[[0,-1]],points[[0,-1]]):
        return None
    keep = [0]
    for i,j in zip(knots,knots[1:]):
        keep.extend(i+n for n in simplify(path[i:j+1,2],.002)[1:])
    return path[keep]


def _returns(points,segments):
    """Turn once around a protruding corner instead of sidestepping each leg."""
    a,b = min(segments),max(segments)+1
    if a<1 or b-a<2:
        return
    # A recorded polyline can follow a long wall inside the player's
    # radius. Shift just the intervening knots, anchored at both ends.
    if b-a>2:
        p,q = points[a+1],points[b-1]
        span = dist(p[:2],q[:2])
        if span>.1:
            normal = np.array([p[1]-q[1],q[0]-p[0],0.])/span
            for offset in (.12,-.12,.24,-.24):
                route = points.copy()
                route[a+1:b] += normal*offset
                yield route
    # Round a return that cuts over the corner of a stair. Retain both
    # ends and stay within one stride of every original knot.
    start,end = points[a,:2],points[b,:2]
    vector = end-start
    if .1<dist(start,end)<3.:
        at = np.clip((points[a+1:b,:2]-start)@vector/(vector@vector),0.,1.)
        error = points[a+1:b,:2]-(start+at[:,None]*vector)
        if np.linalg.norm(error,axis=1).max()<=.55:
            yield np.vstack((points[:a+1],points[b:]))


def _lobby_floor(district,walk):
    """Register a buried door to a retained plaza across the whole opening.

    Some old park decks run several metres inside a lobby. Require one
    level chunk under the full aisle and a clear sweep both inside and
    outside the door. Never stand on furniture or an isolated top face.
    """
    points = walk.points
    if len(points)<3:
        return None
    a,b = points[:2]
    width = dist(a[:2],b[:2])
    if abs(width-.82)>.001 or abs(a[2]-b[2])>.001:
        return None
    heading = (b-a)/width
    aisle = np.array([a-.5*heading,b+.5*heading])
    trial = replace(walk,points=aisle)
    scene = district.scene([trial])
    lift = contact(scene,a[None,:])[0]
    if not .06<lift<=.16:
        return None
    z = a[2]+lift
    across = RADIUS*np.array([-heading[1],heading[0]])
    zone = s.Polygon([*(aisle[:,:2]-across),*(aisle[::-1,:2]+across)])
    x,y,u,v = zone.bounds
    ids = scene.box(np.array([x,y,z-.002]),np.array([u,v,z+.002]),floor=True)
    flat = ids[(abs(scene.tri[ids,:,2]-z)<=.002).all(1)]
    keep = [i for i in flat if scene.owner(int(i)).key.startswith('meridian_next_chunk_')]
    if not keep or not s.union_all(s.polygons(scene.tri[keep,:,:2])).covers(zone):
        return None
    aisle[:,2] = z
    scene = district.scene([trial])
    if measure(scene,[trial])['failures'] or not _continuous(scene,aisle):
        return None
    corrected = points.copy()
    corrected[:2,2] = z
    return corrected


def _alternatives(district,scene,walk,lobby,segments):
    points = walk.points if lobby else _registered(scene,walk.points)
    if points is None:
        return
    if not lobby:
        yield points
    yield _roll(scene,points)
    if lobby:
        for candidate in _returns(points,segments):
            yield candidate
            yield _roll(scene,candidate)
        registered = _lobby_floor(district,walk)
        if registered is not None:
            yield _roll(scene,registered,interval=.024)


def _repair(district,scene,walk,lobby,failures):
    segments = {(ref['section']-5)//3 for issue in failures
                for ref in issue.get('routes',[issue]) if ref['index']==walk.index}
    for candidate in _alternatives(district,scene,walk,lobby,segments):
        if candidate is None:
            continue
        path = candidate.round(5)
        if not _continuous(scene,path):
            continue
        trial = replace(walk,points=path)
        # Include every asset beside the changed centreline, even if
        # originally just outside the narrow survey corridor.
        fresh = district.scene([trial])
        if not measure(fresh,[trial])['failures'] and _continuous(fresh,path):
            return path
    return None


def _treads(scene, points):
    """Keep straight-through transfer knots just inside their supporting tread.

    A ray exactly on a shared edge can hit in the survey but miss after a
    transform in game. Test one and ten units of route precision on both
    legs. Never cut a corner, change an endpoint or bridge an unsupported
    interval. The complete edited walk still has to pass on its own.
    """
    path = points.copy()
    for i, p in enumerate(points[1:-1], 1):
        legs = points[[i-1, i+1]] - p
        widths = np.linalg.norm(legs[:, :2], axis=1)
        if widths.min() < .08:
            continue
        along = legs / widths[:, None]
        if along[0, :2] @ along[1, :2] > -.999:
            continue
        taps = np.vstack((p, p + along*.00001, p + along*.0001))
        gaps = contact(scene, taps)
        inside = (gaps >= -.14) & (gaps <= .16)
        supported = inside[1:3] & inside[3:]
        if not inside[0] or supported.sum() != 1:
            continue
        side = int(supported[1])
        if abs(gaps[1+side] - gaps[0]) > .002:
            continue
        target = (p + along[side]*.018).round(5)
        # Leave a margin on the actual tread, including across the flight.
        probes = target + np.array([(x, y, 0.) for x in (-.008, 0., .008)
                                   for y in (-.008, 0., .008)])
        margin = contact(scene, probes)
        if ((margin >= -.14) & (margin <= .16)).all():
            path[i] = target
    return path


def fit(jobs, *, folders=()):
    """Return an audit list. Never discard a failed route or move its doors."""
    rows, additions, removed, floors = _read(jobs)
    from . import fixture_refits
    district = District(folders, additions, removed, floors, True, fixtures=fixture_refits.records(rows, folders=folders))
    edits = []
    for job in jobs:
        bid = job["bid"]
        _, walks, labels = rows[bid]
        entries = [w for w in walks if w.group == 15 and
                   labels[w.index].startswith(("existing ", "entrance "))]
        if not entries:
            continue
        scene = district.scene(entries)
        failures = measure(scene, entries)["failures"]
        retry = {ref["index"] for f in failures for ref in f.get("routes", [f])}
        # An oblique riser can lose floor between two regular probes.
        # A crossing reuses this entrance verbatim, including the final
        # half-step, so fit its complete support before routing the street.
        retry.update(w.index for w in entries if labels[w.index].startswith("entrance ")
                     and next(floor_gaps(scene, w.points), None) is not None)
        fitted = {}
        for i in sorted(retry):
            walk = walks[i]
            for points in candidates(scene, walk.points, labels[i].startswith("existing ")):
                path = points.round(5)
                if measure(scene, [replace(walk, points=path)])["failures"] or not _continuous(scene, path):
                    continue
                break
            else:
                path = _repair(district, scene, walk, labels[i].startswith("existing "), failures)
                if path is None:
                    continue
            fitted[i] = path
        for walk in entries:
            i = walk.index
            if not labels[i].startswith("existing door") or (i in retry and i not in fitted):
                continue
            points = fitted.get(i, walk.points)
            path = _treads(scene, points)
            if np.array_equal(path, points):
                continue
            trial = replace(walk, points=path)
            fresh = district.scene([trial])
            if _continuous(fresh, path) and not measure(fresh, [trial])["failures"]:
                fitted[i] = path
        for i, path in sorted(fitted.items()):
            job["walks"][i][2:] = path.flatten().tolist()
            edits.append([bid, labels[i], len(path)-len(walks[i].points)])
    return edits
