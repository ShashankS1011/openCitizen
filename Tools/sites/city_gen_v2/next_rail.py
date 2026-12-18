"""Separate rail levels, support the viaducts and time the NEXT high line.

Each train's centre follows the very same 3.5 m samples as the ground kit.
Only one time curve per line is needed. The two directions share it, as do
successive trains, keeping the minimum headway independent of frame rate.
"""
from __future__ import annotations

import math

import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.spatial import cKDTree

from .geom2d import OBB2D, OBBIndex
from .next_routes import blocked

CAB = "mktr_maglev_lead_cab_car_14m"
COACH = "mktr_maglev_passenger_coach_14m"
MAX_GRADE = .076
DECK_INTERVAL = 7.45
TERMINUS_MARGIN = 24.5
DWELL = 7.5


def _smooth_above(lower, closed):
    """Envelope of grade-limited approach ramps, then round the crests.

    Extend loops in both directions first. Finally compensate for the loss at
    convex crests to retain every clearance guarantee even after smoothing.
    """
    values = np.tile(lower[:-1], 3) if closed else lower
    # Curve samples are 3.48-3.52 m apart, including at the end of a line.
    ramp = np.arange(len(values))*3.47*MAX_GRADE
    up = np.maximum.accumulate(values + ramp) - ramp
    down = np.maximum.accumulate((values - ramp)[::-1])[::-1] + ramp
    profile = gaussian_filter1d(np.maximum(up, down), 5.5, mode="nearest")
    if closed:
        i = len(lower)-1
        profile = np.r_[profile[i:2*i], profile[i]]
    return np.round(profile + max(0., np.max(lower-profile)) + .015, 3)


def _stops(points, hubs):
    stops = []
    samples = cKDTree(points[:, :2])
    for hub in hubs:
        distance, idx = samples.query(hub["xy"])
        if distance < 2.:
            stops.append((int(idx), hub["hub_id"]))
    return sorted(stops)


def separate_lines(transit):
    """Reserve the CDI's existing escalators, platforms and berthed train.

    The tall open station's local platforms sit at +7.5 m. Its *roof* reaches
    +16.12 m. Track passing directly through the platform would hit both the
    stairs and waiting passengers. The through service runs over that roof.
    """
    hubs = transit.elevated_train_report["transit_hub_records"]
    completed = []
    for line in transit.elevated_rail_paths:
        points = np.array(line["points"])
        xy = points[:, :2]
        lower = np.maximum(points[:, 2], points[:, 3] + 11.25)
        curve = cKDTree(xy)
        for hub in hubs:
            nearby = curve.query_ball_point(hub["xy"], 26.)
            lower[nearby] = np.maximum(lower[nearby], hub["ground_z"] + 19.35)
        # Include the whole deck and the car overhangs on either side.
        for other, height in completed:
            pairs = curve.sparse_distance_matrix(other, 14., output_type="coo_matrix")
            np.maximum.at(lower, pairs.row, height[pairs.col] + DECK_INTERVAL)
        z = _smooth_above(lower, line["is_closed"])
        completed.append((curve, z))
        points[:, 2] = z
        line["stops"] = _stops(points, hubs)
        # Compute the unit tangent on the unsplit curve. Tile boundaries then
        # get identical ring vertices, supporting even the tightest bends.
        tangent = np.gradient(xy, axis=0)
        if line["is_closed"]:
            tangent[0] = tangent[-1] = xy[1] - xy[-2]
        tangent /= np.linalg.norm(tangent, axis=1)[:, None]
        for p, h, (tx, ty) in zip(line["points"], z.tolist(), tangent.tolist()):
            p[2] = h
            p.extend([round(tx, 8), round(ty, 8), 0])


def _avoid_roads_and_walks(roads, routes):
    reserved = OBBIndex(40)

    def keep(a, b, width):
        x, y = (a[0]+b[0])*.5, (a[1]+b[1])*.5
        angle = math.degrees(math.atan2(b[1]-a[1], b[0]-a[0]))
        reserved.add(OBB2D.create(x, y, math.dist(a[:2], b[:2])*.5+.4, width, angle))

    for arm in roads.edges.values():
        if arm.a < arm.b:
            keep(arm.a, arm.b, arm.road + .20)
    for *_, path, length in routes:
        for a, b in zip(path, path[1:]):
            keep(a, b, .9)
    return reserved


def place_piers(lines, scene, roads, verified):
    """Shift piers onto the nearest free strip. Never support a viaduct in
    a road lane, through a train on another line or across a walking route.
    """
    clear = _avoid_roads_and_walks(roads, verified)
    all_points = [np.asarray(line["points"]) for line in lines]
    lower = []
    total = 0
    for line, array in zip(lines, all_points):
        points = line["points"]
        xy = array[:, :2]
        rejected = np.zeros(len(points), bool)
        for curve in lower:
            rejected |= curve.query(xy)[0] < 10.
        lower.append(cKDTree(xy))
        choices = set()
        for index, (x, y, z, gz, at_station, tx, ty, _) in enumerate(points):
            if at_station or rejected[index] or index == len(points)-1:
                continue
            footprint = OBB2D.create(x, y, 1.35, 1.55, math.degrees(math.atan2(ty, tx)))
            if next(iter(clear.intersecting_items(footprint)), None) is not None:
                continue
            if not blocked(scene, footprint, gz-2., z):
                choices.add(index)
        previous = -5
        for target in range(5, len(points), 10):
            candidates = [i for i in range(target-5, target+5) if i in choices and i-previous >= 6]
            if candidates:
                previous = min(candidates, key=lambda i: abs(i-target))
                points[previous][7] = 1
                total += 1
    return total


def timetable(line):
    points = np.array(line["points"])[:, :3]
    loop = line["is_closed"]
    segment = np.diff(points, axis=0)
    distance = np.linalg.norm(segment, axis=1)
    station = np.r_[0., np.cumsum(distance)]
    direction = segment / distance[:, None]
    # Cap lateral acceleration at 1.75 m/s². Slow down continuously through
    # curves and honour both acceleration and braking distance at each stop.
    curvature = np.r_[0., np.linalg.norm(np.diff(direction, axis=0), axis=1)/distance[1:], 0.]
    cap = np.minimum(30., np.sqrt(1.75/np.maximum(.001, curvature)))
    start = 0 if loop else int(np.searchsorted(station, TERMINUS_MARGIN))
    end = len(points)-1 if loop else int(np.searchsorted(station, station[-1]-TERMINUS_MARGIN)-1)
    stops = {start, end} | {idx for idx, _ in line["stops"] if start < idx < end}
    velocity = cap.copy()
    velocity[list(stops)] = 0.
    for i in range(start+1, end+1):
        velocity[i] = min(velocity[i], math.sqrt(velocity[i-1]**2 + 2.*2.15*distance[i-1]))
    for i in reversed(range(start, end)):
        velocity[i] = min(velocity[i], math.sqrt(velocity[i+1]**2 + 2.*2.15*distance[i]))
    elapsed = 0.
    motion = []
    names = {max(start, min(idx, end)): name for idx, name in line["stops"]}
    arrivals = []

    def key(i):
        return [round(elapsed, 4), round(float(station[i]), 4), round(float(velocity[i]), 4)]

    for index in range(start, end+1):
        motion.append(key(index))
        if index in stops:
            if index != end:
                arrivals.append({"hub": names[index], "time_s": round(elapsed, 4)})
            elif not loop:
                arrivals.append({"hub": names[index], "time_s": round(elapsed, 4)})
            # A shuttle plays this curve in reverse for its return trip, so
            # give each terminal half the dwell on either side of reversal.
            hold = (0. if loop else .5) if index == end else (.5 if not loop and index == start else 1.)
            if hold > 0.:
                elapsed += DWELL*hold
                motion.append(key(index))
        if index < end:
            elapsed += 2.*distance[index]/(velocity[index]+velocity[index+1])
    # One shuttle each way on the open lines. Evenly spaced loop departures
    # have their own parallel tracks, and at least one minute of headway.
    count = max(1, int(elapsed/70.)) if loop else 1
    return {"id": line["route_id"], "closed": loop, "pairs": count, "stops": arrivals,
            "track": points.tolist(), "motion": motion}


def high_line(site, profile, lines, scene, roads, verified):
    piers = place_piers(lines, scene, roads, verified)
    services = [timetable(line) for line in lines]
    site["high_line"] = {"cab": profile.assets[CAB].ue_path, "coach": profile.assets[COACH].ue_path,
                         "piers": piers, "lines": services}
    report = site["stage5_elevated_train_report"]
    report["in_service_trainsets"] = sum(line["pairs"]*2 for line in services)
    report["min_vertical_deck_interval_m"] = DECK_INTERVAL
    report["pier_count"] = piers
