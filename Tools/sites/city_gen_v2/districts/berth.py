"""Fit Crown Quay's real disembarkation strip to a published public entrance."""

import math

import numpy as np

from ..quarters import survey
from ..urban_blocks.verify.design import simplify
from ..urban_blocks.verify.layout import Walk
from ..urban_blocks.verify.replay import contact, measure
from ._walk_scene import District
from .crossings_grade import floor_gaps, footprint, seat, smooth_grade


def _guides(source, toe):
    # SpacePadArrival::Choose in site metres. Site Y is reflected in Unreal.
    pad = source['pads'][0]
    if pad['name'] != '01 Crown Quay':
        raise ValueError("Changed arrival pad")
    nose = np.array(pad['nose'], float)
    nose /= np.linalg.norm(nose)
    across = np.array([nose[1], -nose[0], 0.])
    extent = min(15.5, min(pad['size_m'])*.38)
    aft = pad['centre'] - extent*nose
    deck = np.array([aft + side*extent*across for side in (.79, -.79, .58, -.58)]).round(5)
    walks = source['walk_paths']
    west, = [r['points'] for r in walks if r['name'] == 'arrivals_to_west']
    slope, = [r['points'] for r in walks if r['name'] == 'quay_to_seawall' and r['points'][0] in west]
    # Parallel to the quay signs, down the real seawall ramp. Authored XY
    # corners skirt the monument, cross both zebra centres in order, then
    # keep to the open side of the solar pergola. The Galleries refit puts
    # its bench along the north edge of this footway, behind the monument.
    return deck, np.array([
        deck[0], west[0]-1.35*nose, slope[0]-1.35*nose, slope[2], slope[3],
        [65,272.6,3.68], [32.32,272.6,3.68], [10,272.6,3.68], [-8,272.3,3.62],
        [-32,272.3,3.81], [-37,275.1,3.86], [-49,275.1,3.86], [-55.7,275.1,3.84],
        [-57.1,270.9,3.85], [-64.5,270.9,3.85], [-66.05,272.3,3.81], [-66.05,275.2,3.84],
        [-67.75,280,3.69], [-66.05,283.8,3.8], [-66.05,288.45,3.84],
        [-68.8,288.51,3.78], [-80,288.25,3.74], [-91.1,288.91,3.82],
        [-93.2,289.8,3.91], [-93.2,304,3.91], [-93.2,316.45,3.86],
        [-91,318,3.93], [-91,321,3.93], [-94,324.5,3.93], [-102.2,331.15,3.96],
        [-110.8,340.24,3.98], toe])


def _grade(scene, guides):
    samples, knots = [guides[0]], [0]
    for a, b in zip(guides, guides[1:]):
        samples.extend(np.linspace(a, b, 1 + math.ceil(math.dist(a[:2], b[:2])/.024))[1:])
        knots.append(len(samples)-1)
    points = np.array(samples)
    for i in range(0, len(points), 16):
        strip = points[i:i+16]
        h = contact(scene, strip)
        if not np.isfinite(h).all() or abs(h).max() > .3:
            raise ValueError(f"Changed Crown Quay support near {strip[abs(h).argmax()]}")
        strip[:, 2] += h
        floor = strip[:, 2]
        floor[:] = np.minimum(floor+.117, np.maximum(floor, footprint(scene, strip))+.006)
    points[[0,-1]] = guides[[0,-1]]
    smooth_grade(points)
    keep = [0]
    for a, b in zip(knots, knots[1:]):
        keep.extend(a+i for i in simplify(points[a:b+1, 2], .002)[1:])
    return seat(scene, points[keep].round(5), guides[:1], guides[-1:])



def _rail(source, west, main):
    """Follow the dock edge from the actual rail transfer to the seawall walk.

    The direct chord across the aft corner overlaps a reserved landing pad.
    Keep the full turn outside the rectangular footprint, including room
    for two people to pass. The street end reuses an exact published knot.
    """
    arrivals = {tuple(t['arrival']) for t in source['high_line']['transfers']
                if t['to'] == 'crown_quay'}
    if len(arrivals) != 1:
        raise ValueError("Missing or ambiguous Crown Quay rail transfer")
    start = np.array(next(iter(arrivals)))
    matches = main[np.linalg.norm(main[:, :2]-west[:2], axis=1) < .001]
    if len(matches) != 1:
        raise ValueError("Missing west dock corner")
    goal, = matches
    pad = source['pads'][0]
    if not pad['checked_clear']:
        raise ValueError("Missing berth clearance")
    centre = np.asarray(pad['centre'])
    forward = np.array(pad['nose'], float)
    forward /= np.linalg.norm(forward)
    left = np.array([forward[1], -forward[0], 0.])
    x, y = (start-centre) @ forward, (goal-centre) @ left
    radius = 1.4
    limit = .5*max(pad['size_m'])
    if not (-x > limit+1.5 and y > limit+1.5 and
            (start-centre) @ left < y-radius and (goal-centre) @ forward > x+radius):
        raise ValueError("Crown Quay rail access enters the landing pad")
    bend = [centre + forward*(x+radius*(1.-math.cos(t))) +
            left*(y-radius*(1.-math.sin(t))) for t in np.linspace(0., math.pi/2., 5)]
    return np.vstack((start, np.round(bend,5), goal))


def _rail_walk(district, source, west, main):
    guides = _rail(source, west, main)
    scene = district.scene([Walk(0, 18, guides, None)])
    route = _grade(scene, guides)
    if not np.array_equal(route[[0, -1]], guides[[0, -1]]):
        raise ValueError("Moved Crown Quay transfer anchor")
    return route


def connect(data, jobs, *, folders=()):
    """Extend the navigation graph from the four real arrival patches.

    This is the authored port approach, not a block template. Attach it to
    the public end of a generated gate and include it in the same cooked
    collision walk as that street. Smaller test districts need not contain
    the receiving block.
    """
    block = 710
    job = next((j for j in jobs if j["bid"] == block), None)
    if not job:
        return
    rows = [r for r,label in zip(job["walks"], job["labels"], strict=True)
            if label == "entrance 0" and r[:2] == [block,15]]
    if len(rows)!=1:
        raise ValueError("Missing or ambiguous Crown Quay street connection")
    toe = rows[0][2:5]
    source = survey.load()
    deck, guides = _guides(source, toe)
    keys = data["block_part_ids"]
    fixtures = [(keys[r[0]], r, f"quarter[{i}]") for i,r in enumerate(data["instances"])]
    retired = {r[0] for r in data["renewal"]["rows"]}
    district = District(folders,fixtures,retired,data["concourse_floors"],True,
                        fixtures=data.get("fixture_refits", ()))
    scene = district.scene([Walk(i,18,np.vstack([deck,guides])+[0,0,z],None)
                            for i,z in enumerate((-.5,.5))])
    # Order the four aft patches along the strip. The final point is
    # shared with the start of the long walk to the west footway.
    main = _grade(scene,guides)
    rail = _rail_walk(district, source, guides[1], main)
    paths = [main, deck[[1,3,2,0]], rail]
    if not (np.array_equal(main[0],deck[0]) and np.array_equal(main[-1],toe)):
        raise ValueError("Berth walk no longer lands on the deck and entrance")
    scene = district.scene([Walk(i, 18, path, None) for i, path in enumerate(paths)])
    checks = []
    for i,path in enumerate(paths):
        step = np.diff(path,axis=0)
        if (abs(step[:,2]) > .74*np.linalg.norm(step[:,:2],axis=1)+.001).any():
            raise ValueError("Steep berth walk")
        if next(floor_gaps(scene,path),None) is not None:
            raise ValueError("Unsupported berth walk")
        checks.append(Walk(i,18,path[::-1],None))
    reverse = measure(scene,checks)
    if reverse["failures"]:
        raise ValueError(("Blocked return to berth",reverse["failures"][0]))
    for name, path in zip(("seawall", "deck", "rail"), paths, strict=True):
        job["walks"].append([block,18,*path.flatten().tolist()])
        job["labels"].append("berth "+name)
